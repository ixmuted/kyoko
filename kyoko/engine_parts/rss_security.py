# kyoko/engine_parts/rss_security.py — RssSecurityMixin for ParallelTorrentManager.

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
    scan_path_security, create_safe_zip, get_crypto,
    encrypt_e2ee_vault, decrypt_e2ee_vault,
    validate_safe_external_url, panic_wipe_traces,
)
from kyoko.config import (
    DEFAULT_SETTINGS, DEFAULT_SHORTCUTS, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
    IN_COLAB, CONFIG, colab_drive, fmt_bytes, sanitize_filename,
    get_free_space, is_drive_mounted, find_free_port,
    parse_batch_text_inputs, canonical_uri_key, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from kyoko.engine_parts.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words, _plain_query,
)


class RssSecurityMixin:
    def add_rss_feed(self, name, url, pattern="", category="Default", enabled=True):
        url = str(url or "").strip()
        if not url.startswith(("http://", "https://")):
            return {"ok": False, "error": "Enter a valid http:// or https:// RSS feed URL."}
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
            feeds = list(self.settings.get("rss_feeds") or [])
        total_added = 0
        for feed in feeds:
            if not feed.get("enabled", True):
                continue
            try:
                req = urllib.request.Request(feed["url"], headers={"User-Agent": "KYOKO-RSS/1.0"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    xml_bytes = resp.read()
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
        targets = self._collect_paths_for_zip(paths=paths, job_ids=job_ids, history_ids=history_ids)
        if not targets:
            return {"ok": False, "error": "No existing files found on disk for the selected items."}
        roots = [
            self.settings.get("download_dir", CONFIG["WORK_DIR"]),
            CONFIG["WORK_DIR"],
            CONFIG["STATE_DIR"],
        ]
        zip_mode = "always_zip" if force_zip else str(self.settings.get("save_device_zip_mode", "multi_only")).lower()
        comp_lvl = str(self.settings.get("zip_compression_level", "store")).lower()

        # Zero-duplication direct streaming for a single file unless Always ZIP is chosen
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
        return scan_path_security(
            target,
            blocked_exts=self.settings.get("blocked_extensions", ""),
            magic_scan=bool(self.settings.get("malware_magic_scan", True)),
        )

    def export_signed_backup(self):
        payload = {
            "version": "KYOKO-2.5",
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

    def import_signed_backup(self, bundle):
        if not isinstance(bundle, dict):
            return {"ok": False, "error": "Invalid backup JSON."}
        payload = bundle.get("backup") if "backup" in bundle else bundle
        sig = bundle.get("rsa_signature_sha512")
        sig_verified = None
        if sig and isinstance(payload, dict):
            canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
            sig_verified = get_crypto().verify_sha512(canonical, sig)
        if isinstance(payload.get("settings"), dict):
            self.update_settings(payload["settings"])
        if isinstance(payload.get("shortcuts"), dict):
            save_shortcuts(payload["shortcuts"])
        if isinstance(payload.get("history"), list):
            with self.lock:
                self.history = payload["history"][:500]
            save_history(self.history)
        if isinstance(payload.get("search_history"), dict):
            save_search_history(payload["search_history"])
        return {"ok": True, "signature_verified": sig_verified}

    def export_e2ee_backup(self, passphrase):
        payload = {
            "version": "KYOKO-2.5",
            "exported_at": time.time(),
            "settings": dict(self.settings),
            "shortcuts": load_shortcuts(),
            "history": list(self.history),
            "uploads": load_uploads(),
        }
        return encrypt_e2ee_vault(payload, passphrase)

    def import_e2ee_backup(self, vault, passphrase):
        dec = decrypt_e2ee_vault(vault, passphrase)
        if not dec.get("ok"):
            return dec
        data = dec["data"]
        if isinstance(data.get("settings"), dict):
            self.update_settings(data["settings"])
        if isinstance(data.get("shortcuts"), dict):
            save_shortcuts(data["shortcuts"])
        if isinstance(data.get("history"), list):
            with self.lock:
                self.history = data["history"][:500]
            save_history(self.history)
        if isinstance(data.get("uploads"), list):
            save_uploads(data["uploads"][:300])
        return {"ok": True, "decrypted": True}

    def panic_wipe(self):
        with self.lock:
            self.history = []
        res = panic_wipe_traces()
        return res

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

