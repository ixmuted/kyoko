"""Transfer history, search history, regex matching, and runtime logs."""

import os
import re
import json
import time
import uuid
import shutil
import base64
import hashlib
import zipfile
import threading
import subprocess
import urllib.parse
import urllib.request
import http.client
import urllib.error
import xml.etree.ElementTree as ET
from collections import deque, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from kyoko.security import (
    scan_path_security,
    create_safe_zip,
    get_crypto,
    encrypt_e2ee_vault,
    decrypt_e2ee_vault,
    validate_safe_external_url,
    panic_wipe_traces,
)
from kyoko.config import (
    DEFAULT_SHORTCUTS,
    load_shortcuts,
    save_shortcuts,
    load_search_history,
    save_search_history,
    load_uploads,
    save_uploads,
    IN_COLAB,
    CONFIG,
    colab_drive,
    fmt_bytes,
    sanitize_filename,
    get_free_space,
    is_drive_mounted,
    find_free_port,
    parse_batch_text_inputs,
    canonical_uri_key,
    list_job_files,
    ensure_aria2_installed,
    load_settings,
    save_settings,
    list_network_interfaces,
    load_history,
    save_history,
    reset_settings_to_defaults,
)


class HistoryOpsMixin:
    """Transfer history, search history, regex matching, and runtime logs."""

    def _log(self, level, message):
        self.logs.append({
            "ts": time.strftime("%H:%M:%S"),
            "level": str(level or "info"),
            "msg": str(message or ""),
        })

    def _record_history(self, job, event="added"):
        try:
            jid = job.get("id") or uuid.uuid4().hex[:8]
            entry = {
                "id": jid,
                "name": job.get("name") or "Unknown",
                "category": job.get("category") or "Default",
                "tags": list(job.get("tags") or []),
                "status": event,
                "size": int(job.get("total_bytes") or job.get("done_bytes") or 0),
                "source_uri": job.get("source_uri") or "",
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "ts": time.time(),
            }
            with self.lock:
                self.history = [h for h in self.history if h.get("id") != jid]
                self.history.insert(0, entry)
                self.history = self.history[:500]
            save_history(self.history)
        except Exception:
            pass

    def get_history(self, query="", category="all", status="all", page=1, page_size=15, use_regex=True):
        q_raw = str(query or "").strip()
        q = q_raw.lower()
        rx = None
        if q_raw and use_regex:
            try:
                rx = re.compile(q_raw, re.IGNORECASE)
            except re.error:
                rx = re.compile(re.escape(q_raw), re.IGNORECASE)
        cat = str(category or "all")
        st = str(status or "all")
        pg = max(1, int(page or 1))
        ps = max(5, min(100, int(page_size or 15)))
        with self.lock:
            items = list(self.history)
        filtered = []
        for it in items:
            if cat != "all" and (it.get("category") or "Default") != cat:
                continue
            if st != "all" and (it.get("status") or "") != st:
                continue
            hay = f"{it.get('name') or ''} {it.get('category') or ''}"
            if rx is not None:
                if not (rx.search(str(it.get("name") or "")) or rx.search(str(it.get("category") or ""))):
                    continue
            elif q and not self._keyword_match(hay, q):
                continue
            filtered.append(it)
        total = len(filtered)
        start = (pg - 1) * ps
        chunk = filtered[start:start + ps]
        return {
            "ok": True,
            "items": chunk,
            "total": total,
            "page": pg,
            "page_size": ps,
            "total_pages": max(1, (total + ps - 1) // ps),
        }

    def delete_history_entry(self, entry_id):
        with self.lock:
            before = len(self.history)
            self.history = [h for h in self.history if h.get("id") != entry_id]
        save_history(self.history)
        return {"ok": True, "deleted": before - len(self.history)}

    def clear_history(self):
        with self.lock:
            self.history = []
        save_history(self.history)
        self._log("info", "Cleared transfer history")
        return {"ok": True}

    def delete_history_range(self, start_ts=None, end_ts=None):
        """Delete history entries whose finished_at falls between start_ts and end_ts."""
        try:
            s_ts = float(start_ts) if start_ts not in (None, "") else 0.0
            e_ts = float(end_ts) if end_ts not in (None, "") else float("inf")
        except Exception:
            return {"ok": False, "error": "Invalid date/time range."}
        if s_ts > e_ts:
            return {"ok": False, "error": "Start time must be before end time."}
        with self.lock:
            before = len(self.history)
            kept = []
            for h in self.history:
                ts = float(h.get("finished_at") or h.get("added_at") or 0)
                if s_ts <= ts <= e_ts:
                    continue
                kept.append(h)
            removed = before - len(kept)
            self.history = kept
            save_history(self.history)
        return {"ok": True, "removed": removed, "remaining": len(self.history)}

    def get_logs(self):
        return {"ok": True, "logs": list(self.logs)}

    def _keyword_match(text, query):
        """Fast tokenized multi-keyword AND matcher (order-independent)."""
        q = str(query or "").strip().lower()
        if not q:
            return True
        hay = str(text or "").lower()
        tokens = [t for t in re.split(r"[\s._\-/]+", q) if t]
        return all(tok in hay for tok in tokens)

    def get_search_history(self, scope="all"):
        data = load_search_history()
        if scope and scope != "all":
            return {"ok": True, "items": list(data.get(scope, []))}
        return {"ok": True, "buckets": data}

    def add_search_history(self, scope, query):
        if self.settings.get("ephemeral_mode", False):
            return {"ok": True, "ephemeral": True, "items": []}
        q = str(query or "").strip()
        sc = re.sub(r"[^a-zA-Z0-9_-]", "", str(scope or "global")) or "global"
        if not q or len(q) > 200:
            return {"ok": False}
        data = load_search_history()
        items = [x for x in data.get(sc, []) if x.lower() != q.lower()]
        items.insert(0, q)
        data[sc] = items[:20]
        save_search_history(data)
        return {"ok": True, "items": data[sc]}

    def delete_search_history(self, scope, query):
        q = str(query or "").strip()
        sc = re.sub(r"[^a-zA-Z0-9_-]", "", str(scope or "global")) or "global"
        data = load_search_history()
        items = [x for x in data.get(sc, []) if x != q]
        data[sc] = items
        save_search_history(data)
        return {"ok": True, "items": items}

    def clear_search_history(self, scope="all"):
        data = load_search_history()
        if scope and scope != "all":
            data[scope] = []
        else:
            data = {}
        save_search_history(data)
        return {"ok": True}

    def bulk_delete_history(self, entry_ids):
        ids = set(str(x) for x in (entry_ids or []) if x)
        if not ids:
            return {"ok": False, "error": "No history items selected."}
        with self.lock:
            before = len(self.history)
            self.history = [h for h in self.history if str(h.get("id")) not in ids]
            removed = before - len(self.history)
        save_history(self.history)
        return {"ok": True, "removed": removed}

