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
    parse_batch_text_inputs, canonical_uri_key, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from app.engine.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words, _plain_query,
    effective_proxy_url,
)

class RssSecurityMixin:
    def add_rss_feed(self, name, url, pattern="", category="Default", enabled=True):
        url = str(url or "").strip()
        if not url.startswith(("http://", "https://")):
            return {"ok": False, "error": "Enter a valid http:// or https:// RSS feed URL."}
        ok_u, clean_u, err_u = validate_safe_external_url(url)
        if not ok_u:
            return {"ok": False, "error": err_u or "Blocked RSS feed URL (SSRF protection)."}
        url = clean_u
        feed = {
            "id": uuid.uuid4().hex[:8],
            "name": str(name or url).strip()[:60],
            "url": url,
            "pattern": str(pattern or "").strip(),
            "category": str(category or "Default").strip() or "Default",
            "enabled": bool(enabled),
            "last_checked": 0,
            "matched": 0,
        }
        with self.lock:
            feeds = list(self.settings.get("rss_feeds") or [])
            feeds.append(feed)
            self.settings["rss_feeds"] = feeds
            save_settings(self.settings)
        return {"ok": True, "feed": feed}

    def remove_rss_feed(self, feed_id):
        with self.lock:
            feeds = [f for f in (self.settings.get("rss_feeds") or []) if f.get("id") != feed_id]
            self.settings["rss_feeds"] = feeds
            save_settings(self.settings)
        return {"ok": True}

    def poll_rss_feeds(self):
        """Fetch enabled RSS feeds and auto-queue matching magnet/.torrent items."""
        with self.lock:
            st = dict(self.settings)
            feeds = list(st.get("rss_feeds") or [])
        _eff_proxy = effective_proxy_url(st)
        if getattr(self, "_kill_switch_tripped", False) or (
            st.get("privacy_kill_switch") and not _eff_proxy
        ):
            return 0
        total_added = 0
        for feed in feeds:
            if not feed.get("enabled", True):
                continue
            try:
                from app.core.security import open_safe_external_url
                from app.core.guards import is_safe_xml
                bports = {int(p) for p in (self.settings.get("lan_port"), os.environ.get("KYOKO_PORT"), 8000) if str(p or "").isdigit() and int(p) > 0}
                with open_safe_external_url(
                    feed["url"],
                    headers={"User-Agent": "KYOKO-RSS/1.0"},
                    timeout=8,
                    proxy=effective_proxy_url(self.settings),
                    allow_lan=bool(self.settings.get("allow_lan_indexers", False)),
                    allow_loopback=bool(self.settings.get("allow_loopback_indexers", False)),
                    blocked_ports=bports,
                ) as resp:
                    xml_bytes = resp.read(2 * 1024 * 1024)
                if not is_safe_xml(xml_bytes):
                    continue
                root = ET.fromstring(xml_bytes)
                pat = feed.get("pattern") or ""
                rx = re.compile(pat, re.IGNORECASE) if pat else None

                items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
                for it in items[:40]:
                    title_el = it.find("title")
                    if title_el is None:
                        title_el = it.find("{http://www.w3.org/2005/Atom}title")
                    title = (title_el.text or "").strip() if title_el is not None else ""
                    if rx and not rx.search(title):
                        continue

                    link = ""
                    enc = it.find("enclosure")
                    if enc is not None and enc.attrib.get("url"):
                        link = enc.attrib["url"]
                    if not link:
                        lk = it.find("link")
                        if lk is not None:
                            link = (lk.text or lk.attrib.get("href") or "").strip()
                    if not link or not (link.startswith("magnet:?") or link.lower().endswith(".torrent") or "torrent" in link.lower()):
                        continue

                    sig = f"{feed['id']}:{link}"
                    if sig in self._rss_seen:
                        continue
                    self._rss_seen.add(sig)
                    res = self.add_batch(raw_text=link, category=feed.get("category", "Default"))
                    if res.get("added", 0) > 0:
                        total_added += res["added"]
                        feed["matched"] = int(feed.get("matched", 0)) + res["added"]
                feed["last_checked"] = int(time.time())
            except Exception:
                continue

        with self.lock:
            self.settings["rss_feeds"] = feeds
            save_settings(self.settings)
        return {"ok": True, "added": total_added}

    def get_shortcuts(self):
        return {"ok": True, "shortcuts": load_shortcuts(), "defaults": dict(DEFAULT_SHORTCUTS)}

    def save_shortcuts_map(self, shortcuts):
        saved = save_shortcuts(shortcuts)
        return {"ok": True, "shortcuts": saved}

    def reset_shortcuts_map(self):
        saved = save_shortcuts(DEFAULT_SHORTCUTS)
        return {"ok": True, "shortcuts": saved}

    def _collect_paths_for_zip(self, paths=None, job_ids=None, history_ids=None):
        collected = []
        for p in (paths or []):
            if p and os.path.exists(p):
                collected.append(str(p))
        with self.lock:
            for jid in (job_ids or []):
                j = self.jobs.get(jid)
                if not j:
                    continue
                if j.get("files"):
                    for f in j["files"]:
                        fp = f.get("path") if isinstance(f, dict) else str(f)
                        if fp and os.path.exists(fp):
                            collected.append(fp)
                elif j.get("job_dir") and os.path.exists(j["job_dir"]):
                    collected.append(j["job_dir"])
            if history_ids:
                hset = set(str(x) for x in history_ids)
                for h in self.history:
                    if str(h.get("id")) in hset:
                        sp = h.get("save_path") or h.get("path") or ""
                        if sp and os.path.exists(sp):
                            collected.append(sp)
        return collected

    def zip_items(self, paths=None, job_ids=None, history_ids=None, archive_name="kyoko_bundle.zip", force_zip=False):
        from app.core.guards import MAX_ZIP_FILES
        targets = self._collect_paths_for_zip(paths=paths, job_ids=job_ids, history_ids=history_ids)
        if not targets:
            return {"ok": False, "error": "No existing files found on disk for the selected items."}
        if len(targets) > MAX_ZIP_FILES:
            return {"ok": False, "error": f"Too many items selected for zip (max {MAX_ZIP_FILES})."}
        roots = [
            self.settings.get("download_dir", CONFIG["WORK_DIR"]),
            CONFIG["WORK_DIR"],
            CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "cache", "uploads"),
            CONFIG.get("CREATED_DIR") or os.path.join(CONFIG["STATE_DIR"], "engine", "created"),
        ]
        zip_mode = "always_zip" if force_zip else str(self.settings.get("save_device_zip_mode", "multi_only")).lower()
        comp_lvl = str(self.settings.get("zip_compression_level", "store")).lower()

        if len(targets) == 1 and os.path.isfile(targets[0]) and zip_mode != "always_zip":
            real_f = os.path.realpath(targets[0])
            norm_roots = [os.path.realpath(os.path.abspath(r)) for r in roots if r]
            if any(real_f == r or real_f.startswith(r + os.sep) for r in norm_roots):
                return {
                    "ok": True,
                    "mode": "direct",
                    "zipped": False,
                    "filename": os.path.basename(real_f),
                    "path": real_f,
                    "size_bytes": os.path.getsize(real_f),
                    "url": f"/download_file?path={urllib.parse.quote(real_f, safe='')}",
                }

        if zip_mode == "never_zip":
            return {
                "ok": False,
                "open_inspector": True,
                "error": "ZIP packaging is disabled (Never ZIP mode). Use Inspect & Files or Open in Folder to access individual files directly.",
            }

        res = create_safe_zip(targets, roots, archive_name=archive_name, compression_level=comp_lvl)
        if res.get("ok"):
            res["mode"] = "zip"
            res["zipped"] = True
            res["url"] = f"/download_zip?id={res['zip_id']}"
        return res

    def scan_item(self, job_id=None, history_id=None, path=None):
        target = None
        if path and os.path.exists(path):
            target = path
        elif job_id:
            with self.lock:
                j = self.jobs.get(job_id)
                if j:
                    if j.get("files"):
                        f0 = j["files"][0]
                        cand = f0.get("path") if isinstance(f0, dict) else str(f0)
                        if cand and os.path.exists(cand):
                            target = cand
                    if not target and j.get("job_dir") and os.path.exists(j["job_dir"]):
                        target = j["job_dir"]
        elif history_id:
            with self.lock:
                for h in self.history:
                    if str(h.get("id")) == str(history_id):
                        sp = h.get("save_path") or h.get("path") or ""
                        if sp and os.path.exists(sp):
                            target = sp
                        break
        if not target:
            return {"ok": False, "error": "File or folder not found on disk."}
        prot_level = str(self.settings.get("security_protection_level", "normal") or "normal").lower()
        res = scan_path_security(
            target,
            blocked_exts=self.settings.get("blocked_extensions", ""),
            magic_scan=bool(self.settings.get("malware_magic_scan", True)),
            strict=(prot_level == "strict"),
            level=prot_level,
            settings=self.settings,
            allow_native_av=True,
            allow_online_hash=True,
            remediate_av=bool(job_id and self.settings.get("malware_guard", True)),
        )
        if job_id and res.get("ok") and res.get("risk") == "high":
            findings = res.get("findings") or []
            reason = findings[0].get("reason") if findings else "High-risk threat detected by manual scan"
            flagged_files = [f.get("file") for f in findings if isinstance(f, dict) and f.get("file")]
            g_pause = None
            with self.lock:
                j = self.jobs.get(job_id)
                if j:
                    g_pause = j.get("gid")
            if g_pause:
                try:
                    self.engine.rpc("aria2.forcePause", [g_pause])
                except Exception:
                    pass
            q_ok = False
            q_dir = ""
            if self.settings.get("malware_guard", True) and os.path.exists(target):
                try:
                    from app.core.deep_scan import quarantine_threat_files
                    qres = quarantine_threat_files(
                        target,
                        state_dir=CONFIG.get("STATE_DIR"),
                        flagged_files=flagged_files,
                        reason=reason,
                    )
                    q_ok = bool(qres.get("ok"))
                    q_dir = str(qres.get("quarantine_dir") or "")
                except Exception:
                    pass
            with self.lock:
                j = self.jobs.get(job_id)
                if j:
                    j["malware_detected"] = True
                    j["malware_reason"] = reason
                    if q_ok:
                        j["quarantined"] = True
                        j["quarantine_dir"] = q_dir
                    if j.get("status") in ("downloading", "resolving", "seeding"):
                        j["status"] = "paused"
                    j["user_paused"] = True
                    j["dl_speed"] = 0
                    j["ul_speed"] = 0
                    j["note"] = f"Malware quarantined: {reason}" if q_ok else f"Malware detected: {reason}"
                    j["note_level"] = "err"
            try:
                self._persist_queue(force=True)
            except Exception:
                pass
            if q_ok:
                res["quarantined"] = True
                res["quarantine_dir"] = q_dir
            self._log("err", f"Manual scan flagged transfer: {reason}")
        return res

    def _scan_jobs_map(self):
        with self.lock:
            m = getattr(self, "_scan_jobs", None)
            if m is None:
                m = {}
                self._scan_jobs = m
            return m

    def start_scan_job(self, job_id=None, history_id=None, path=None):
        """Launch a security scan in a background thread that persists if the UI drawer closes."""
        key = str(job_id or history_id or path or "").strip()
        if not key:
            return {"ok": False, "error": "Missing scan target."}
        jobs = self._scan_jobs_map()
        with self.lock:
            cur = jobs.get(key)
            if cur and cur.get("status") == "running":
                return {"ok": True, "scan_key": key, "status": "running", "started_at": cur.get("started_at", time.time())}
            jobs[key] = {"status": "running", "started_at": time.time(), "result": None}

        def _worker():
            try:
                res = self.scan_item(job_id=job_id, history_id=history_id, path=path)
            except Exception as exc:
                res = {"ok": False, "error": str(exc)}
            with self.lock:
                jobs[key] = {
                    "status": "done" if res.get("ok") else "error",
                    "started_at": jobs.get(key, {}).get("started_at", time.time()),
                    "finished_at": time.time(),
                    "result": res,
                }

        threading.Thread(target=_worker, name=f"kyoko-scan-{key[:8]}", daemon=True).start()
        return {"ok": True, "scan_key": key, "status": "running", "started_at": jobs[key]["started_at"]}

    def get_scan_status(self, scan_key=None, job_id=None, history_id=None, path=None):
        key = str(scan_key or job_id or history_id or path or "").strip()
        jobs = self._scan_jobs_map()
        with self.lock:
            entry = jobs.get(key)
            if not entry:
                return {"ok": True, "scan_key": key, "status": "idle", "result": None}
            return {
                "ok": True,
                "scan_key": key,
                "status": entry.get("status", "idle"),
                "started_at": entry.get("started_at", 0),
                "finished_at": entry.get("finished_at", 0),
                "result": entry.get("result"),
            }

    def export_signed_backup(self):
        payload = {
            "version": "1.4.0",
            "exported_at": time.time(),
            "settings": dict(self.settings),
            "shortcuts": load_shortcuts(),
            "history": list(self.history),
            "search_history": load_search_history(),
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        crypto = get_crypto()
        pub = crypto.get_public_info()
        return {
            "ok": True,
            "backup": payload,
            "sha512": hashlib.sha512(canonical).hexdigest(),
            "rsa_signature_sha512": crypto.sign_sha512(canonical),
            "rsa_fingerprint": pub.get("fingerprint_short", ""),
            "algorithm": pub.get("algorithm", ""),
        }

    def import_signed_backup(self, bundle, allow_unsigned=False):
        if not isinstance(bundle, dict):
            return {"ok": False, "error": "Invalid backup JSON."}
        payload = bundle.get("backup") if "backup" in bundle else bundle
        if not isinstance(payload, dict):
            return {"ok": False, "error": "Invalid backup payload."}
        sig = bundle.get("rsa_signature_sha512")
        sig_verified = False
        if sig:
            canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
            sig_verified = bool(get_crypto().verify_sha512(canonical, sig))
        if not sig_verified and not allow_unsigned:
            return {"ok": False, "error": "Backup signature missing or invalid.", "signature_verified": sig_verified}
        if isinstance(payload.get("settings"), dict):
            self.update_settings(payload["settings"])
        if isinstance(payload.get("shortcuts"), dict):
            save_shortcuts(payload["shortcuts"])
        if isinstance(payload.get("history"), list):
            from app.core.config import MAX_HISTORY_ENTRIES, MAX_BOOKMARKS_ENTRIES, count_history_and_bookmarks
            h_cnt, b_cnt = count_history_and_bookmarks(payload["history"])
            if h_cnt > MAX_HISTORY_ENTRIES:
                return {"ok": False, "error": f"Backup has {h_cnt:,} history entries (max {MAX_HISTORY_ENTRIES:,}). Delete older items before restoring."}
            if b_cnt > MAX_BOOKMARKS_ENTRIES:
                return {"ok": False, "error": f"Backup has {b_cnt:,} bookmarks (max {MAX_BOOKMARKS_ENTRIES:,}). Delete older bookmarks before restoring."}
            with self.lock:
                self.history = list(payload["history"])
            save_history(self.history)
        if isinstance(payload.get("search_history"), dict):
            save_search_history(payload["search_history"])
        return {"ok": True, "signature_verified": sig_verified}

    def export_e2ee_backup(self, passphrase):
        payload = {
            "version": "1.4.0",
            "exported_at": time.time(),
            "settings": dict(self.settings),
            "shortcuts": load_shortcuts(),
            "history": list(self.history),
            "uploads": load_uploads(),
        }
        return encrypt_e2ee_vault(payload, passphrase)

    @staticmethod
    def _safe_vault_int(val):
        try:
            f = float(val)
            if f != f or f in (float("inf"), float("-inf")) or f < 0:
                return 0
            return int(f)
        except (TypeError, ValueError, OverflowError):
            return 0

    @staticmethod
    def _safe_vault_ts(val):
        try:
            f = float(val)
            if f != f or f in (float("inf"), float("-inf")):
                return 0.0
            return f
        except (TypeError, ValueError, OverflowError):
            return 0.0

    @classmethod
    def _normalize_vault_history_item(cls, raw):
        rec = dict(raw)
        size = cls._safe_vault_int(rec.get("size"))
        if size <= 0:
            size = cls._safe_vault_int(rec.get("total_bytes"))
        rec["size"] = size
        if not str(rec.get("size_h") or "").strip():
            rec["size_h"] = fmt_bytes(size) if size > 0 else ""
        if not str(rec.get("save_path") or "").strip() and rec.get("job_dir"):
            rec["save_path"] = str(rec.get("job_dir") or "")
        if not str(rec.get("source_uri") or "").strip() and rec.get("magnet"):
            rec["source_uri"] = str(rec.get("magnet") or "")
        raw_tags = rec.get("tags")
        status = str(rec.get("status") or "").strip()
        if isinstance(raw_tags, list) and any(str(t).strip() for t in raw_tags):
            rec["tags"] = [str(t).strip() for t in raw_tags if str(t).strip()]
        else:
            note = str(rec.get("note") or "").strip()
            if note and not (status == "uploaded" and note == "Published"):
                rec["tags"] = [t.strip() for t in note.split(",") if t.strip()]
            elif not isinstance(raw_tags, list):
                rec["tags"] = []
        added_at = cls._safe_vault_ts(rec.get("added_at"))
        finished_at = cls._safe_vault_ts(rec.get("finished_at"))
        ts = cls._safe_vault_ts(rec.get("ts"))
        if not ts:
            ts = finished_at or added_at
        if not added_at and ts:
            added_at = ts
        if not finished_at and status == "bookmarked":
            finished_at = added_at
        rec["added_at"] = added_at
        rec["finished_at"] = finished_at
        rec["ts"] = ts
        return rec

    @classmethod
    def _normalize_vault_upload_record(cls, raw):
        rec = dict(raw)
        size = cls._safe_vault_int(rec.get("size"))
        if size <= 0:
            size = cls._safe_vault_int(rec.get("total_size"))
        rec["size"] = size
        if not str(rec.get("size_h") or "").strip():
            rec["size_h"] = fmt_bytes(size) if size > 0 else ""
        if not str(rec.get("source_path") or "").strip() and rec.get("target_path"):
            rec["source_path"] = str(rec.get("target_path") or "")
        rec["created_at"] = cls._safe_vault_ts(rec.get("created_at"))
        return rec

    def import_e2ee_backup(self, vault, passphrase):
        from app.core.config import (
            MAX_HISTORY_ENTRIES, MAX_BOOKMARKS_ENTRIES, MAX_UPLOADS_ENTRIES,
            count_history_and_bookmarks,
        )
        dec = decrypt_e2ee_vault(vault, passphrase)
        if not dec.get("ok"):
            return dec
        data = dec["data"]
        if not isinstance(data, dict):
            return {"ok": False, "error": "Invalid backup payload."}
        if isinstance(data.get("history"), list):
            h_cnt, b_cnt = count_history_and_bookmarks(data["history"])
            if h_cnt > MAX_HISTORY_ENTRIES:
                return {"ok": False, "error": f"Backup has {h_cnt:,} history entries (max {MAX_HISTORY_ENTRIES:,}). Delete older items first."}
            if b_cnt > MAX_BOOKMARKS_ENTRIES:
                return {"ok": False, "error": f"Backup has {b_cnt:,} bookmarks (max {MAX_BOOKMARKS_ENTRIES:,}). Delete older bookmarks first."}
        if isinstance(data.get("uploads"), list) and len(data["uploads"]) > MAX_UPLOADS_ENTRIES:
            return {"ok": False, "error": f"Backup has {len(data['uploads']):,} published torrents (max {MAX_UPLOADS_ENTRIES:,}). Delete older items first."}
        if isinstance(data.get("settings"), dict):
            self.update_settings(data["settings"])
        if isinstance(data.get("shortcuts"), dict):
            save_shortcuts(data["shortcuts"])
        if isinstance(data.get("history"), list):
            normalized = [
                self._normalize_vault_history_item(item)
                for item in data["history"]
                if isinstance(item, dict)
            ]
            sanitized = _sanitize_imported_records(normalized, is_upload=False)
            with self.lock:
                self.history = sanitized
            save_history(self.history)
        if isinstance(data.get("uploads"), list):
            normalized_ups = [
                self._normalize_vault_upload_record(item)
                for item in data["uploads"]
                if isinstance(item, dict)
            ]
            sanitized_ups = _sanitize_imported_records(normalized_ups, is_upload=True)
            save_uploads(sanitized_ups)
        return {"ok": True, "decrypted": True}

    def panic_wipe(self):
        with self.lock:
            self.history = []
        res = panic_wipe_traces()
        return res

    def clear_downloaded_files(self):
        """Delete all stored files inside the active download directory while keeping settings and history intact."""
        dl_dir = CONFIG.get("WORK_DIR") or self.settings.get("download_dir")
        state_dir = CONFIG.get("STATE_DIR")
        if not dl_dir or not os.path.isdir(dl_dir):
            return {"ok": True, "removed": 0, "freed_bytes": 0, "message": "Download folder is already empty."}
        dl_real = os.path.realpath(dl_dir)
        state_real = os.path.realpath(state_dir) if state_dir else ""
        if state_real and (dl_real == state_real or state_real.startswith(dl_real + os.sep)):
            return {"ok": False, "error": "Refused to clear app state directory."}
        removed = 0
        freed_bytes = 0
        errors = 0
        for name in os.listdir(dl_real):
            if name.startswith(".kyoko"):
                continue
            fp = os.path.join(dl_real, name)
            try:
                if os.path.islink(fp) or os.path.isfile(fp):
                    try:
                        freed_bytes += os.path.getsize(fp)
                    except OSError:
                        pass
                    os.unlink(fp)
                    removed += 1
                elif os.path.isdir(fp):
                    for root_d, _dirs, files_d in os.walk(fp):
                        for fn in files_d:
                            try:
                                freed_bytes += os.path.getsize(os.path.join(root_d, fn))
                            except OSError:
                                pass
                    shutil.rmtree(fp)
                    removed += 1
            except OSError:
                errors += 1
        if removed == 0 and errors == 0:
            msg = "No stored files to delete."
        elif errors > 0:
            msg = f"Deleted {removed} stored item{'s' if removed != 1 else ''} ({errors} skipped)."
        else:
            msg = f"Deleted {removed} stored item{'s' if removed != 1 else ''}."
        self._last_storage_scan = 0.0
        return {"ok": True, "removed": removed, "freed_bytes": freed_bytes, "message": msg}

    def delete_all_user_data(self):
        """Permanently delete KYOKO history, search history, saved uploads, temp zips, and logs."""
        with self.lock:
            self.history = []
            self.logs.clear()
        save_history([])
        save_search_history({})
        save_uploads([])
        wiped = ["history", "search_history", "uploads", "logs"]
        for dkey in ("UPLOADS_DIR", "TORRENTS_DIR", "TMP_ZIPS_DIR"):
            dpath = CONFIG.get(dkey)
            if dpath and os.path.isdir(dpath):
                try:
                    for fn in os.listdir(dpath):
                        fp = os.path.join(dpath, fn)
                        if os.path.isfile(fp) or os.path.islink(fp):
                            os.unlink(fp)
                        elif os.path.isdir(fp):
                            shutil.rmtree(fp, ignore_errors=True)
                    wiped.append(dkey.lower())
                except OSError:
                    pass
        panic_wipe_traces()
        return {"ok": True, "wiped": wiped, "message": "All KYOKO user data (history, search logs, saved uploads, and temp archives) has been deleted."}
