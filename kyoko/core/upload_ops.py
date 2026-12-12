"""Torrent creation, publishing, listing, and deletion."""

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


class UploadOpsMixin:
    """Torrent creation, publishing, listing, and deletion."""

    def create_torrent(self, target_path="", uploaded_files=None, name="", trackers="", comment="", piece_length=0, private=False, web_seeds="", auto_seed=True):
        """Create a real .torrent file and Magnet URI from a local path or uploaded files."""
        from kyoko.torrent_maker import build_torrent_from_path
        src_path = str(target_path or "").strip()
        if uploaded_files:
            up_base = CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads")
            os.makedirs(up_base, exist_ok=True)
            saved = []
            if len(uploaded_files) == 1:
                uf = uploaded_files[0]
                fn = sanitize_filename(os.path.basename(str(uf.get("name") or "file.bin")))
                raw = base64.b64decode(str(uf.get("content_b64") or ""))
                digest = hashlib.sha256(raw).hexdigest()[:12]
                dest = os.path.join(up_base, f"{digest}_{fn}")
                if not os.path.isfile(dest):
                    with open(dest, "wb") as f:
                        f.write(raw)
                saved.append(dest)
                src_path = dest
            else:
                batch_h = hashlib.sha256()
                decoded = []
                for uf in uploaded_files:
                    fn = sanitize_filename(os.path.basename(str(uf.get("name") or "file.bin")))
                    raw = base64.b64decode(str(uf.get("content_b64") or ""))
                    batch_h.update(fn.encode("utf-8"))
                    batch_h.update(hashlib.sha256(raw).digest())
                    decoded.append((fn, raw))
                up_root = os.path.join(up_base, f"bundle_{batch_h.hexdigest()[:12]}")
                os.makedirs(up_root, exist_ok=True)
                for fn, raw in decoded:
                    dest = os.path.join(up_root, fn)
                    if not os.path.isfile(dest):
                        with open(dest, "wb") as f:
                            f.write(raw)
                    saved.append(dest)
                src_path = up_root
        if not src_path:
            return {"ok": False, "error": "Select a local file/folder or drop files to package."}

        tr_list = [t.strip() for t in re.split(r"[\r\n,]+", str(trackers or "")) if t.strip()]
        if not tr_list:
            tr_list = list(self.trackers[:16]) or list(CONFIG["FALLBACK_TRACKERS"][:12])
        ws_list = [w.strip() for w in re.split(r"[\r\n,]+", str(web_seeds or "")) if w.strip()]
        out_dir = os.path.join(CONFIG["STATE_DIR"], "created")
        try:
            res = build_torrent_from_path(
                src_path,
                out_dir,
                name=name or None,
                trackers=tr_list,
                comment=comment or "",
                piece_length=int(piece_length or 0),
                private=bool(private),
                web_seeds=ws_list,
            )
        except Exception as e:
            return {"ok": False, "error": str(e)}

        b64p = base64.urlsafe_b64encode(res["torrent_path"].encode("utf-8")).decode("ascii").rstrip("=")
        res["download_url"] = f"/download?p={b64p}"
        res["total_size_h"] = fmt_bytes(res["total_size"])
        res["source_path"] = src_path
        now_ts = time.time()
        up_id = "up_" + uuid.uuid4().hex[:10]
        rec = {
            "id": up_id,
            "name": res.get("name") or os.path.basename(src_path),
            "info_hash": res.get("info_hash", ""),
            "magnet": res.get("magnet", ""),
            "torrent_path": res.get("torrent_path", ""),
            "source_path": src_path,
            "download_url": res["download_url"],
            "size": int(res.get("total_size") or 0),
            "size_h": res["total_size_h"],
            "created_at": now_ts,
            "private": bool(private),
        }
        res["upload_id"] = up_id
        res["created_at"] = now_ts
        with self.lock:
            ups = [u for u in load_uploads() if u.get("info_hash") != rec["info_hash"]]
            ups.insert(0, rec)
            save_uploads(ups[:300])
            # Also record in unified History without duplicating file data
            self.history = [h for h in self.history if h.get("id") != up_id]
            self.history.insert(0, {
                "id": up_id,
                "name": rec["name"],
                "category": "Uploads",
                "status": "uploaded",
                "size": rec["size"],
                "size_h": rec["size_h"],
                "magnet": rec["magnet"],
                "save_path": rec["source_path"],
                "torrent_path": rec["torrent_path"],
                "finished_at": now_ts,
                "added_at": now_ts,
            })
            save_history(self.history[:500])
        if auto_seed:
            try:
                self.add_batch(raw_text=res["magnet"], category="Uploads", start_paused=False)
                res["seeding_queued"] = True
            except Exception:
                res["seeding_queued"] = False
        return res

    def get_uploads(self, query="", page=1, page_size=12, use_regex=True):
        q_raw = str(query or "").strip()
        rx = None
        if q_raw and use_regex:
            try:
                rx = re.compile(q_raw, re.IGNORECASE)
            except re.error:
                rx = re.compile(re.escape(q_raw), re.IGNORECASE)
        pg = max(1, int(page or 1))
        ps = max(5, min(100, int(page_size or 12)))
        items = load_uploads()
        filtered = []
        for it in items:
            hay = f"{it.get('name','')} {it.get('info_hash','')} {it.get('source_path','')}"
            if rx is not None:
                if not (rx.search(str(it.get("name") or "")) or rx.search(str(it.get("info_hash") or "")) or rx.search(str(it.get("source_path") or ""))):
                    continue
            elif q_raw and not self._keyword_match(hay, q_raw):
                continue
            filtered.append(it)
        total = len(filtered)
        start = (pg - 1) * ps
        return {
            "ok": True,
            "items": filtered[start:start + ps],
            "total": total,
            "page": pg,
            "page_size": ps,
            "total_pages": max(1, (total + ps - 1) // ps),
            "uploads_dir": CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads"),
            "torrents_dir": os.path.join(CONFIG["STATE_DIR"], "created"),
        }

    def delete_upload(self, upload_id, delete_file=True):
        uid = str(upload_id or "").strip()
        if not uid:
            return {"ok": False, "error": "Missing upload_id"}
        items = load_uploads()
        target = None
        kept = []
        for it in items:
            if str(it.get("id")) == uid:
                target = it
            else:
                kept.append(it)
        if not target:
            return {"ok": False, "error": "Upload record not found"}
        if delete_file:
            tp = target.get("torrent_path") or ""
            if tp and os.path.isfile(tp):
                try:
                    os.remove(tp)
                except OSError:
                    pass
            sp = target.get("source_path") or ""
            up_base = os.path.realpath(CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads"))
            if sp and os.path.exists(sp) and os.path.realpath(sp).startswith(up_base + os.sep):
                try:
                    if os.path.isdir(sp):
                        shutil.rmtree(sp, ignore_errors=True)
                    else:
                        os.remove(sp)
                except OSError:
                    pass
        save_uploads(kept)
        with self.lock:
            self.history = [h for h in self.history if str(h.get("id")) != uid]
            save_history(self.history)
        return {"ok": True}

    def bulk_delete_uploads(self, upload_ids, delete_files=True):
        removed = 0
        for uid in (upload_ids or []):
            if self.delete_upload(uid, delete_file=delete_files).get("ok"):
                removed += 1
        return {"ok": True, "removed": removed}

