
def _mgr_call(name, *args, **kwargs):
    import app.engine.manager as _m
    return getattr(_m, name)(*args, **kwargs)

from app.engine.manager_common import (  # noqa: F401
    _MAX_RSS_FEEDS,
    _MAX_RSS_SEEN,
    _SECRET_FILENAMES,
    _SECRET_SUFFIXES,
    _WIN_RESERVED_NAMES,
    _chmod_private,
    _harden_downloaded_files,
    _is_blocked_system_dir,
    _is_safe_torrent_store_path,
    _is_state_secret_or_dotfile,
    _is_strict_child,
    _is_unsafe_clear_dir,
    _make_torrent_job_dir,
    _parse_batch_inputs_safe,
    _redact_settings_for_view,
    _sanitize_imported_records,
    _validate_category_name,
)

import os
import sys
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

from app.core.security import (
    scan_path_security, create_safe_zip, get_crypto,
    encrypt_e2ee_vault, decrypt_e2ee_vault,
    validate_safe_external_url, panic_wipe_traces,
)
from app.core.config import (
    DEFAULT_SETTINGS, DEFAULT_SHORTCUTS, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
    IN_COLAB, CONFIG, colab_drive, fmt_bytes, sanitize_filename,
    get_free_space, is_drive_mounted, find_free_port,
    parse_batch_text_inputs, canonical_uri_key, normalize_btih_hex,
    has_real_payload_files, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
    MAX_HISTORY_ENTRIES, MAX_BOOKMARKS_ENTRIES, MAX_UPLOADS_ENTRIES,
    count_history_and_bookmarks,
)
from app.engine.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words,
    fuzzy_score, _plain_query,
)

from app.core.guards import clamp_page, sanitize_display_name


def _fast_match_score(q_raw, q_low, q_tokens, hay_lower, allow_fuzzy=True):
    if not q_raw:
        return 0
    if all(tok in hay_lower for tok in q_tokens):
        if hay_lower.startswith(q_low):
            return 1000
        if q_low in hay_lower:
            return 920
        return 820
    if not allow_fuzzy:
        return 0
    return fuzzy_score(q_raw, hay_lower)


class HistoryUploadsMixin:
    def _log(self, level, message):
        from app.core.security import sanitize_log_text
        self.logs.append({
            "ts": time.strftime("%H:%M:%S"),
            "level": str(level or "info"),
            "msg": sanitize_log_text(message),
        })

    def get_logs(self):
        return {"ok": True, "logs": list(self.logs)[-100:]}

    def _record_history(self, job, event="added"):
        try:
            jid = job.get("id") or uuid.uuid4().hex[:8]
            src_uri = str(job.get("source_uri") or "")
            magnet = str(job.get("magnet") or (src_uri if src_uri.lower().startswith("magnet:") else ""))
            ih = str(job.get("info_hash") or "").strip()
            if ih:
                ih = normalize_btih_hex(ih) or ih.lower()
            if not ih and magnet:
                m = re.search(r"btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})", magnet, re.I)
                if m:
                    ih = normalize_btih_hex(m.group(1)) or m.group(1).lower()
            if ih and not magnet:
                dn = urllib.parse.quote(str(job.get("name") or "Torrent"))
                magnet = f"magnet:?xt=urn:btih:{ih}&dn={dn}"
            size_b = int(job.get("total_bytes") or job.get("done_bytes") or 0)
            now = time.time()
            ih_low = ih.lower() if ih else ""
            limit_hit = False
            with self.lock:
                prev = next(
                    (
                        h for h in self.history
                        if str(h.get("status") or "") != "bookmarked"
                        and (
                            h.get("id") == jid
                            or (ih_low and str(h.get("info_hash") or "").strip().lower() == ih_low)
                        )
                    ),
                    None,
                )
                if prev is None:
                    non_bm_cnt, _bm_cnt = count_history_and_bookmarks(self.history)
                    if non_bm_cnt >= MAX_HISTORY_ENTRIES:
                        limit_hit = True
                if not limit_hit:
                    eff_ih = ih or (prev or {}).get("info_hash", "")
                    eff_ih_low = str(eff_ih or "").strip().lower()
                    added_at = float((prev or {}).get("added_at") or job.get("created_at") or now)
                    entry = {
                        "id": jid,
                        "name": job.get("name") or (prev or {}).get("name") or "Unknown",
                        "category": job.get("category") or (prev or {}).get("category") or "Default",
                        "tags": list(job.get("tags") or (prev or {}).get("tags") or []),
                        "status": event,
                        "size": size_b or int((prev or {}).get("size") or 0),
                        "size_h": fmt_bytes(size_b) if size_b > 0 else (prev or {}).get("size_h", ""),
                        "source_uri": src_uri or (prev or {}).get("source_uri", ""),
                        "magnet": magnet or (prev or {}).get("magnet", ""),
                        "info_hash": eff_ih,
                        "save_path": job.get("job_dir") or job.get("save_path") or (prev or {}).get("save_path", ""),
                        "added_at": added_at,
                        "finished_at": now if event in ("complete", "error", "removed") else float((prev or {}).get("finished_at") or 0.0),
                        "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "ts": now,
                    }
                    self.history = [
                        h for h in self.history
                        if str(h.get("status") or "") == "bookmarked"
                        or (
                            h.get("id") != jid
                            and not (eff_ih_low and str(h.get("info_hash") or "").strip().lower() == eff_ih_low)
                        )
                    ]
                    self.history.insert(0, entry)
                    snap = list(self.history)
            if limit_hit:
                self._log("warn", f"History limit reached ({MAX_HISTORY_ENTRIES:,}). Delete older history entries before saving new ones.")
                return
            _mgr_call('save_history', snap)
        except Exception as e:
            try:
                self._log("warn", f"History save failed: {e}")
            except Exception:
                pass

    def get_history(self, query="", category="all", status="all", page=1, page_size=15, use_regex=False, sort="newest", offset=None):
        q_raw = str(query or "").strip()
        q_low = q_raw.lower()
        q_tokens = q_low.split() if q_low else []
        cat = str(category or "all")
        st = str(status or "all")
        raw_pg, raw_ps = page, page_size
        with self.lock:
            items = list(self.history)
        hist_cnt, bm_cnt = count_history_and_bookmarks(items)
        allow_fuzzy = len(items) <= 2000
        scored = []
        for it in items:
            if cat != "all" and (it.get("category") or "Default") != cat:
                continue
            it_st = str(it.get("status") or "")
            if st == "all":
                if it_st == "bookmarked":
                    continue
            elif it_st != st:
                continue
            if q_raw:
                hay_low = f"{it.get('name') or ''} {it.get('category') or ''} {it.get('info_hash') or ''}".lower()
                sc = _fast_match_score(q_raw, q_low, q_tokens, hay_low, allow_fuzzy=allow_fuzzy)
                if sc <= 0:
                    continue
            else:
                sc = 0
            scored.append((sc, it))
        if sort == "oldest":
            scored.sort(key=lambda pair: (-(pair[0] if q_raw else 0), float(pair[1].get("finished_at") or pair[1].get("ts") or pair[1].get("added_at") or 0)))
        elif sort == "largest":
            scored.sort(key=lambda pair: (pair[0] if q_raw else 0, int(pair[1].get("size") or 0)), reverse=True)
        elif sort == "name":
            scored.sort(key=lambda pair: (-(pair[0] if q_raw else 0), str(pair[1].get("name") or "").lower()))
        else:
            scored.sort(key=lambda pair: (pair[0] if q_raw else 0, float(pair[1].get("finished_at") or pair[1].get("ts") or pair[1].get("added_at") or 0)), reverse=True)
        total = len(scored)
        try:
            ps = max(1, min(100, int(raw_ps or 15)))
        except (TypeError, ValueError):
            ps = 15
        if offset is not None:
            try:
                start = max(0, int(offset))
            except (TypeError, ValueError):
                start = 0
            if start >= total and total > 0:
                start = max(0, total - ps)
            total_pages = max(1, (total + ps - 1) // ps)
            pg = (start // ps) + 1
            chunk = [dict(pair[1]) for pair in scored[start:start + ps]]
        else:
            pg, ps, total_pages, start = clamp_page(raw_pg, raw_ps, total, min_ps=5, max_ps=100, default_ps=15)
            chunk = [dict(pair[1]) for pair in scored[start:start + ps]]
        active_seed_hashes = set()
        with self.lock:
            for j in self.jobs.values():
                st_j = str(j.get("status") or "").lower()
                if st_j != "seeding":
                    continue
                dk = str(j.get("dedupe_key") or "")
                if dk.startswith("seed:"):
                    active_seed_hashes.add(dk[5:].lower())
                ih_j = str(j.get("info_hash") or "").strip().lower()
                if ih_j:
                    active_seed_hashes.add(ih_j)
        bookmarked_hashes = set()
        bookmarked_magnets = set()
        if chunk:
            chunk_hashes = set()
            chunk_mags = set()
            for it in chunk:
                ih_c = str(it.get("info_hash") or "").strip().lower()
                if not ih_c:
                    mag_c = str(it.get("magnet") or it.get("source_uri") or "")
                    m_c = re.search(r"btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})", mag_c, re.I)
                    if m_c:
                        ih_c = (normalize_btih_hex(m_c.group(1)) or m_c.group(1)).lower()
                if ih_c:
                    chunk_hashes.add(ih_c)
                mag_low_c = str(it.get("magnet") or it.get("source_uri") or "").strip().lower()
                if mag_low_c:
                    chunk_mags.add(mag_low_c)
            for it in items:
                if str(it.get("status") or "") != "bookmarked":
                    continue
                bm_ih = str(it.get("info_hash") or "").strip().lower()
                bm_mag = str(it.get("magnet") or it.get("source_uri") or "").strip().lower()
                if bm_ih and bm_ih in chunk_hashes:
                    bookmarked_hashes.add(bm_ih)
                if bm_mag and bm_mag in chunk_mags:
                    bookmarked_magnets.add(bm_mag)
        from app.engine.helpers import has_real_payload_files
        for it in chunk:
            ih_h = str(it.get("info_hash") or "").strip().lower()
            if not ih_h:
                mag_h = str(it.get("magnet") or it.get("source_uri") or "")
                m_ih = re.search(r"btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})", mag_h, re.I)
                if m_ih:
                    ih_h = (normalize_btih_hex(m_ih.group(1)) or m_ih.group(1)).lower()
            mag_h_low = str(it.get("magnet") or it.get("source_uri") or "").strip().lower()
            it["seeding"] = bool(ih_h and ih_h in active_seed_hashes)
            it["bookmarked"] = bool(
                str(it.get("status") or "") == "bookmarked"
                or (ih_h and ih_h in bookmarked_hashes)
                or (mag_h_low and mag_h_low in bookmarked_magnets)
            )
            sp = str(it.get("save_path") or "").strip()
            it["files_present"] = bool(
                sp and (os.path.isfile(sp) or (os.path.isdir(sp) and has_real_payload_files(sp)))
            )
        return {
            "ok": True,
            "items": chunk,
            "total": total,
            "offset": start,
            "page": pg,
            "page_size": ps,
            "total_pages": total_pages,
            "has_more": (start + len(chunk)) < total,
            "has_prev": start > 0,
            "history_count": hist_cnt,
            "bookmark_count": bm_cnt,
        }

    def toggle_bookmark(self, name="", magnet="", info_hash="", size=0, category="Default", source=""):
        """Toggle a bookmarked torrent entry stored in history under status='bookmarked'."""
        mag = str(magnet or "").strip()
        ih = str(info_hash or "").strip()
        if ih:
            ih = normalize_btih_hex(ih) or ih.lower()
        if not ih and mag:
            m = re.search(r"btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})", mag, re.I)
            if m:
                ih = normalize_btih_hex(m.group(1)) or m.group(1).lower()
        if ih and not mag:
            dn = urllib.parse.quote(str(name or "Torrent"))
            mag = f"magnet:?xt=urn:btih:{ih}&dn={dn}"
        if not mag and not ih:
            return {"ok": False, "error": "Missing magnet link or infohash."}
        ih_low = ih.lower() if ih else ""
        mag_low = mag.lower()
        clean_name = sanitize_display_name(name) or "Bookmarked torrent"
        try:
            size_b = max(0, int(size or 0))
        except Exception:
            size_b = 0
        cat = str(category or "Default").strip() or "Default"
        src_lbl = str(source or "").strip()
        now = time.time()
        with self.lock:
            existing_idx = None
            for idx, h in enumerate(self.history):
                if str(h.get("status") or "") != "bookmarked":
                    continue
                h_ih = str(h.get("info_hash") or "").strip().lower()
                h_mag = str(h.get("magnet") or h.get("source_uri") or "").strip().lower()
                if (ih_low and h_ih == ih_low) or (mag_low and h_mag == mag_low):
                    existing_idx = idx
                    break
            if existing_idx is not None:
                removed = self.history.pop(existing_idx)
                snap = list(self.history)
                _mgr_call('save_history', snap)
                return {"ok": True, "bookmarked": False, "id": removed.get("id", "")}
            _hist_cnt, bm_cnt = count_history_and_bookmarks(self.history)
            if bm_cnt >= MAX_BOOKMARKS_ENTRIES:
                return {
                    "ok": False,
                    "error": f"Bookmarks limit reached ({MAX_BOOKMARKS_ENTRIES:,}). Delete older bookmarks first.",
                }
            entry = {
                "id": "bm_" + uuid.uuid4().hex[:8],
                "name": clean_name,
                "category": cat,
                "tags": [src_lbl] if src_lbl else [],
                "status": "bookmarked",
                "size": size_b,
                "size_h": fmt_bytes(size_b) if size_b > 0 else "",
                "source_uri": mag,
                "magnet": mag,
                "info_hash": ih_low,
                "save_path": "",
                "added_at": now,
                "finished_at": now,
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "ts": now,
            }
            self.history.insert(0, entry)
            snap = list(self.history)
        _mgr_call('save_history', snap)
        return {"ok": True, "bookmarked": True, "id": entry["id"], "entry": entry}

    def rename_history_entry(self, entry_id, new_name):
        eid = str(entry_id or "").strip()
        name = sanitize_display_name(new_name)
        if not eid or not name:
            return {"ok": False, "error": "Please enter a valid name."}
        if name in (".", "..") or "/" in name or "\\" in name:
            return {"ok": False, "error": "Name cannot contain slashes."}
        found = False
        is_bm = False
        ih = ""
        with self.lock:
            for h in self.history:
                if str(h.get("id")) == eid:
                    is_bm = str(h.get("status") or "").lower() == "bookmarked"
                    if not is_bm:
                        ih = str(h.get("info_hash") or "").strip().lower()
                        if not h.get("disk_name"):
                            h["disk_name"] = str(h.get("name") or "")
                    h["name"] = name
                    found = True
                    break
            if found and not is_bm and ih:
                for h in self.history:
                    if str(h.get("status") or "").lower() != "bookmarked" and str(h.get("info_hash") or "").strip().lower() == ih:
                        if not h.get("disk_name"):
                            h["disk_name"] = str(h.get("name") or "")
                        h["name"] = name
                for j in self.jobs.values():
                    if str(j.get("id")) == eid or str(j.get("info_hash") or "").strip().lower() == ih:
                        j["name"] = name
                        j["custom_name"] = True
            elif found and not is_bm:
                for j in self.jobs.values():
                    if str(j.get("id")) == eid:
                        j["name"] = name
                        j["custom_name"] = True
            if found:
                _mgr_call('save_history', self.history)
        if not found:
            return {"ok": False, "error": "History entry not found."}
        if not is_bm and ih:
            items = load_uploads()
            changed = False
            for u in items:
                if str(u.get("info_hash") or "").strip().lower() == ih:
                    if not u.get("disk_name"):
                        u["disk_name"] = str(u.get("name") or "")
                    u["name"] = name
                    changed = True
            if changed:
                save_uploads(items)
        return {"ok": True, "name": name}

    def delete_history_entry(self, entry_id):
        with self.lock:
            before = len(self.history)
            self.history = [h for h in self.history if h.get("id") != entry_id]
        _mgr_call('save_history', self.history)
        return {"ok": True, "deleted": before - len(self.history)}

    def clear_history(self):
        with self.lock:
            self.history = []
        _mgr_call('save_history', self.history)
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
                ts = float(h.get("finished_at") or h.get("added_at") or h.get("ts") or 0)
                if s_ts <= ts <= e_ts:
                    continue
                kept.append(h)
            removed = before - len(kept)
            self.history = kept
            _mgr_call('save_history', self.history)
        return {"ok": True, "removed": removed, "remaining": len(self.history)}

    def bulk_delete_history(self, entry_ids):
        ids = set(str(x) for x in (entry_ids or []) if x)
        if not ids:
            return {"ok": False, "error": "No history items selected."}
        with self.lock:
            before = len(self.history)
            self.history = [h for h in self.history if str(h.get("id")) not in ids]
            removed = before - len(self.history)
        _mgr_call('save_history', self.history)
        return {"ok": True, "removed": removed}

    def open_in_folder(self, path=None, job_id=None):
        from app.engine.helpers import open_folder_target
        return open_folder_target(self, path=path, job_id=job_id)

    def create_torrent(self, target_path="", uploaded_files=None, upload_batch="", name="", trackers="", comment="", piece_length=0, private=False, web_seeds="", auto_seed=False):
        """Create a real .torrent file and Magnet URI from a local path, streamed batch, or uploaded files."""
        from app.core.guards import clamp_piece_length, consume_upload_batch, filter_tracker_urls, filter_web_seeds
        from app.core.torrent_builder import build_torrent_from_path
        src_path = str(target_path or "").strip()
        if upload_batch:
            try:
                up_base = CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads")
                src_path = consume_upload_batch(upload_batch, up_base)
            except Exception as e:
                return {"ok": False, "error": str(e)}
        elif uploaded_files:
            up_base = CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads")
            os.makedirs(up_base, exist_ok=True)
            saved = []
            if len(uploaded_files) == 1:
                uf = uploaded_files[0]
                fn = sanitize_filename(os.path.basename(str(uf.get("name") or "file.bin")))
                raw = base64.b64decode(str(uf.get("content_b64") or ""))
                digest = hashlib.sha256(raw).hexdigest()[:12]
                item_dir = os.path.join(up_base, digest)
                os.makedirs(item_dir, exist_ok=True)
                dest = os.path.join(item_dir, fn)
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
        if not upload_batch and not uploaded_files:
            real_src = os.path.realpath(os.path.abspath(src_path))
            allowed_ct_roots = [
                os.path.realpath(os.path.abspath(r))
                for r in (
                    self.settings.get("download_dir", CONFIG["WORK_DIR"]),
                    CONFIG["WORK_DIR"],
                    CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads"),
                )
                if r
            ]
            if not any(real_src == r or real_src.startswith(r + os.sep) for r in allowed_ct_roots):
                return {"ok": False, "error": "Target path must be inside your downloads or uploads directory."}
            src_path = real_src

        tr_list = filter_tracker_urls(re.split(r"[\r\n,]+", str(trackers or "")))
        if not tr_list:
            tr_list = filter_tracker_urls(list(self.trackers[:16]) or list(CONFIG["FALLBACK_TRACKERS"][:12]))
        ws_list = filter_web_seeds(re.split(r"[\r\n,]+", str(web_seeds or "")))
        out_dir = CONFIG.get("CREATED_DIR") or os.path.join(CONFIG["STATE_DIR"], "engine", "created")
        custom_name = str(name).strip()[:180] if name and str(name).strip() else None
        # For a single file, keep its real filename in info.name so downloaders keep the extension and seeding matches disk.
        torrent_name_arg = None if os.path.isfile(src_path) else custom_name
        try:
            res = build_torrent_from_path(
                src_path,
                out_dir,
                name=torrent_name_arg,
                trackers=tr_list,
                comment=comment or "",
                piece_length=clamp_piece_length(piece_length),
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
            "name": custom_name or res.get("name") or os.path.basename(src_path),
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
            ih_low = str(rec.get("info_hash") or "").strip().lower()
            existing_ups = load_uploads()
            had_up = bool(ih_low and any(str(u.get("info_hash") or "").strip().lower() == ih_low for u in existing_ups))
            if not had_up and len(existing_ups) >= MAX_UPLOADS_ENTRIES:
                return {
                    "ok": False,
                    "error": f"Published torrents limit reached ({MAX_UPLOADS_ENTRIES:,}). Delete older uploads first.",
                }
            ups = [
                u for u in existing_ups
                if not (ih_low and str(u.get("info_hash") or "").strip().lower() == ih_low)
            ]
            ups.insert(0, rec)
            save_uploads(ups)
            had_hist = any(
                str(h.get("status") or "").lower() != "bookmarked"
                and (
                    h.get("id") == up_id
                    or (ih_low and str(h.get("info_hash") or "").strip().lower() == ih_low)
                )
                for h in self.history
            )
            non_bm_cnt, _bm_cnt = count_history_and_bookmarks(self.history)
            if had_hist or non_bm_cnt < MAX_HISTORY_ENTRIES:
                self.history = [
                    h for h in self.history
                    if str(h.get("status") or "").lower() == "bookmarked"
                    or not (
                        h.get("id") == up_id
                        or (ih_low and str(h.get("info_hash") or "").strip().lower() == ih_low)
                    )
                ]
                self.history.insert(0, {
                    "id": up_id,
                    "name": rec["name"],
                    "category": "Uploads",
                    "status": "uploaded",
                    "size": rec["size"],
                    "size_h": rec["size_h"],
                    "magnet": rec["magnet"],
                    "info_hash": rec["info_hash"],
                    "save_path": rec["source_path"],
                    "torrent_path": rec["torrent_path"],
                    "finished_at": now_ts,
                    "added_at": now_ts,
                })
                _mgr_call('save_history', self.history)
            else:
                self._log("warn", f"History limit reached ({MAX_HISTORY_ENTRIES:,}). Published torrent was saved, but delete older history items to log new entries.")
        if auto_seed:
            try:
                from app.engine.helpers import seed_created_torrent
                seed_mins = max(0, min(525600, int(self.settings.get("seed_time", 360) or 0)))
                res["seeding_queued"] = bool(seed_created_torrent(self, res["torrent_path"], src_path, rec, seed_minutes=seed_mins))
            except Exception:
                res["seeding_queued"] = False
        return res

    def _fs_allowed_roots(self):
        roots = []
        for d in (
            CONFIG.get("WORK_DIR"),
            (self.settings or {}).get("download_dir"),
        ):
            if d:
                roots.append(os.path.realpath(os.path.abspath(os.path.expanduser(str(d)))))
        return list(dict.fromkeys(roots))

    def _is_sensitive_fs_path(self, target):
        real_t = os.path.realpath(os.path.abspath(os.path.expanduser(str(target or ""))))
        blocked = [
            "/proc", "/sys", "/dev",
            os.path.realpath(os.path.expanduser("~/.ssh")),
            os.path.realpath(os.path.expanduser("~/.gnupg")),
            os.path.realpath(os.path.expanduser("~/.aws")),
        ]
        st_dir = CONFIG.get("STATE_DIR")
        if st_dir:
            blocked.append(os.path.realpath(os.path.abspath(st_dir)))
        for b in blocked:
            if not b:
                continue
            try:
                if real_t == b or os.path.commonpath([real_t, b]) == b:
                    return True
            except ValueError:
                continue
        if bool((self.settings or {}).get("lan_enabled", False)):
            allowed = self._fs_allowed_roots()
            in_root = False
            for r in allowed:
                try:
                    if os.path.commonpath([real_t, r]) == r:
                        in_root = True
                        break
                except ValueError:
                    continue
            if not in_root:
                return True
        return False

    def browse_dir(self, path=None, include_files=False):
        """Safely list subdirectories with LAN-mode root containment and sensitive-dir blocking."""
        roots = []
        default_dir = CONFIG.get("WORK_DIR") or os.path.expanduser("~")
        raw = str(path or "").strip() or default_dir
        target = os.path.realpath(os.path.abspath(os.path.expanduser(raw)))
        if self._is_sensitive_fs_path(target):
            return {"ok": False, "error": "Directory is restricted for security.", "current": default_dir, "parent": "", "dirs": [], "roots": roots}
        if not os.path.isdir(target):
            target = default_dir
        parent = os.path.dirname(target) if target != os.path.dirname(target) else ""
        if parent and (not os.access(parent, os.R_OK | os.X_OK) or self._is_sensitive_fs_path(parent)):
            parent = ""
        dirs, files = [], []
        try:
            with os.scandir(target) as it:
                for entry in it:
                    if entry.name.startswith("."):
                        continue
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            if self._is_sensitive_fs_path(entry.path):
                                continue
                            dirs.append({"name": entry.name, "path": entry.path})
                        elif include_files and entry.is_file(follow_symlinks=False):
                            sz = entry.stat().st_size
                            files.append({"name": entry.name, "path": entry.path, "size": sz, "size_h": fmt_bytes(sz)})
                    except Exception:
                        continue
            dirs.sort(key=lambda d: d["name"].lower())
            files.sort(key=lambda x: x["name"].lower())
        except PermissionError:
            if roots:
                return {"ok": True, "current": "Storage", "parent": "", "dirs": roots, "files": [], "roots": roots}
            return {"ok": False, "error": "Permission denied for this folder.", "current": target, "parent": parent, "dirs": [], "roots": roots}
        except Exception as e:
            return {"ok": False, "error": str(e), "current": target, "parent": parent, "dirs": [], "roots": roots}
        return {"ok": True, "current": target, "parent": parent, "dirs": dirs[:200], "files": files[:200], "roots": roots}

    def create_dir(self, parent_path, name):
        clean = re.sub(r'[/\\<>:"|?*]+', "_", str(name or "").strip())
        if not clean or clean in (".", ".."):
            return {"ok": False, "error": "Invalid folder name."}
        default_dir = CONFIG.get("WORK_DIR") or os.path.expanduser("~")
        base = os.path.realpath(os.path.abspath(os.path.expanduser(str(parent_path or default_dir))))
        new_path = os.path.realpath(os.path.join(base, clean))
        if self._is_sensitive_fs_path(base) or self._is_sensitive_fs_path(new_path):
            return {"ok": False, "error": "Target folder is restricted for security."}
        try:
            os.makedirs(new_path, exist_ok=True)
            return {"ok": True, "path": new_path}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def get_uploads(self, query="", page=1, page_size=12, use_regex=False, offset=None):
        q_raw = str(query or "").strip()
        q_low = q_raw.lower()
        q_tokens = q_low.split() if q_low else []
        raw_pg, raw_ps = page, page_size
        from app.engine.helpers import annotate_upload_seeding
        items = load_uploads()
        allow_fuzzy = len(items) <= 2000
        if q_raw:
            scored = []
            for idx, it in enumerate(items):
                hay_low = f"{it.get('name','')} {it.get('info_hash','')} {it.get('source_path','')}".lower()
                sc = _fast_match_score(q_raw, q_low, q_tokens, hay_low, allow_fuzzy=allow_fuzzy)
                if sc > 0:
                    scored.append((sc, -idx, it))
            scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
            filtered = [x[2] for x in scored]
        else:
            filtered = list(items)
        total = len(filtered)
        try:
            ps = max(1, min(100, int(raw_ps or 12)))
        except (TypeError, ValueError):
            ps = 12
        if offset is not None:
            try:
                start = max(0, int(offset))
            except (TypeError, ValueError):
                start = 0
            if start >= total and total > 0:
                start = max(0, total - ps)
            total_pages = max(1, (total + ps - 1) // ps)
            pg = (start // ps) + 1
            raw_chunk = filtered[start:start + ps]
        else:
            pg, ps, total_pages, start = clamp_page(raw_pg, raw_ps, total, min_ps=5, max_ps=100, default_ps=12)
            raw_chunk = filtered[start:start + ps]
        chunk = annotate_upload_seeding(self, raw_chunk)
        return {
            "ok": True,
            "items": chunk,
            "total": total,
            "offset": start,
            "page": pg,
            "page_size": ps,
            "total_pages": total_pages,
            "has_more": (start + len(chunk)) < total,
            "has_prev": start > 0,
            "uploads_dir": CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads"),
            "torrents_dir": CONFIG.get("CREATED_DIR") or os.path.join(CONFIG["STATE_DIR"], "engine", "created"),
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
        try: from app.engine.helpers import toggle_upload_seed; toggle_upload_seed(self, uid, enable=False)
        except Exception: pass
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
                        parent_dir = os.path.dirname(os.path.realpath(sp))
                        if parent_dir != up_base and parent_dir.startswith(up_base + os.sep):
                            try:
                                os.rmdir(parent_dir)
                            except OSError:
                                pass
                except OSError:
                    pass
        save_uploads(kept)
        with self.lock:
            self.history = [h for h in self.history if str(h.get("id")) != uid]
            _mgr_call('save_history', self.history)
        return {"ok": True}

    def rename_upload(self, upload_id, new_name):
        uid = str(upload_id or "").strip()
        name = sanitize_display_name(new_name)
        if not uid or not name:
            return {"ok": False, "error": "Please enter a valid name."}
        if name in (".", "..") or "/" in name or "\\" in name:
            return {"ok": False, "error": "Name cannot contain slashes."}
        items = load_uploads()
        found = False
        ih = ""
        for u in items:
            if str(u.get("id")) == uid:
                ih = str(u.get("info_hash") or "").strip().lower()
                if not u.get("disk_name"):
                    u["disk_name"] = str(u.get("name") or "")
                u["name"] = name
                found = True
                break
        if not found:
            return {"ok": False, "error": "Publication not found."}
        save_uploads(items)
        with self.lock:
            for h in self.history:
                if str(h.get("id")) == uid or (ih and str(h.get("status") or "").lower() != "bookmarked" and str(h.get("info_hash") or "").strip().lower() == ih):
                    if not h.get("disk_name"):
                        h["disk_name"] = str(h.get("name") or "")
                    h["name"] = name
            _mgr_call('save_history', self.history)
            if ih:
                for j in self.jobs.values():
                    if str(j.get("info_hash") or "").strip().lower() == ih:
                        j["name"] = name
                        j["custom_name"] = True
        return {"ok": True, "name": name}

    def bulk_delete_uploads(self, upload_ids, delete_files=True):
        removed = 0
        for uid in (upload_ids or []):
            if self.delete_upload(uid, delete_file=delete_files).get("ok"):
                removed += 1
        return {"ok": True, "removed": removed}

    def get_history_details(self, entry_id):
        from app.engine.helpers import fetch_history_details
        return fetch_history_details(self, entry_id)

    def get_upload_details(self, upload_id):
        from app.engine.helpers import fetch_upload_details
        return fetch_upload_details(self, upload_id)

