"""Settings updates, speed limits, schedules, shortcuts, directory browsing, backups, and panic wipe."""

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


class SettingsOpsMixin:
    """Settings updates, speed limits, schedules, shortcuts, directory browsing, backups, and panic wipe."""

    def _apply_active_speed_limits(self):
        dl = self.settings["alt_dl_limit"] if self.alt_speed_enabled else self.settings["dl_limit"]
        ul = self.settings["alt_ul_limit"] if self.alt_speed_enabled else self.settings["ul_limit"]
        try:
            self.engine.rpc("aria2.changeGlobalOption", [{
                "max-overall-download-limit": str(dl or "0"),
                "max-overall-upload-limit": str(ul or "0"),
            }])
        except Exception:
            pass

    def update_settings(self, patch):
        """Validate, persist, and live-apply settings from /settings."""
        if not isinstance(patch, dict):
            return {"ok": False, "error": "Invalid settings payload."}

        restart_needed = False
        with self.lock:
            s = dict(self.settings)

            if "download_dir" in patch and str(patch["download_dir"]).strip():
                new_dir = os.path.abspath(os.path.expanduser(str(patch["download_dir"]).strip()))
                os.makedirs(new_dir, exist_ok=True)
                s["download_dir"] = new_dir
                CONFIG["WORK_DIR"] = new_dir

            if "max_parallel" in patch:
                s["max_parallel"] = max(1, min(16, int(patch["max_parallel"])))
                self.max_parallel = s["max_parallel"]

            for key in ("dl_limit", "ul_limit", "alt_dl_limit", "alt_ul_limit"):
                if key in patch:
                    val = str(patch[key] or "0").strip().upper()
                    if not re.fullmatch(r"(0|\d+[KM])", val):
                        return {"ok": False, "error": f"Invalid speed value for {key}: use 0, 512K, 2M, 10M."}
                    s[key] = val

            if "alt_speed_enabled" in patch:
                s["alt_speed_enabled"] = bool(patch["alt_speed_enabled"])
            if "sequential" in patch:
                s["sequential"] = bool(patch["sequential"])
            if "start_paused" in patch:
                s["start_paused"] = bool(patch["start_paused"])
            if "first_last_piece" in patch:
                s["first_last_piece"] = bool(patch["first_last_piece"])
            if "auto_drive" in patch:
                s["auto_drive"] = bool(patch["auto_drive"])
            if "seed_ratio" in patch:
                s["seed_ratio"] = max(0.0, min(100.0, float(patch["seed_ratio"] or 0.0)))
                restart_needed = True
            if "seed_time" in patch:
                s["seed_time"] = max(0, min(525600, int(patch["seed_time"] or 0)))
                restart_needed = True
            if "bt_port" in patch:
                new_port = max(1024, min(65535, int(patch["bt_port"] or 6881)))
                if new_port != s.get("bt_port"):
                    s["bt_port"] = new_port
                    restart_needed = True
            if "max_peers" in patch:
                s["max_peers"] = max(10, min(500, int(patch["max_peers"] or 200)))
            for bkey in ("enable_dht", "enable_pex", "enable_lpd", "require_crypto"):
                if bkey in patch:
                    nv = bool(patch[bkey])
                    if nv != s.get(bkey):
                        s[bkey] = nv
                        restart_needed = True
            if "proxy_url" in patch:
                np = str(patch["proxy_url"] or "").strip()
                if np != s.get("proxy_url", ""):
                    s["proxy_url"] = np
            if "net_interface" in patch:
                ni = str(patch["net_interface"] or "").strip()
                if ni != s.get("net_interface", ""):
                    s["net_interface"] = ni
                    restart_needed = True
            if "categories" in patch and isinstance(patch["categories"], list):
                cats = [str(c).strip() for c in patch["categories"] if str(c).strip()]
                if "Default" not in cats:
                    cats.insert(0, "Default")
                s["categories"] = list(dict.fromkeys(cats))
            if "rss_feeds" in patch and isinstance(patch["rss_feeds"], list):
                s["rss_feeds"] = patch["rss_feeds"]
            if "rss_poll_minutes" in patch:
                s["rss_poll_minutes"] = max(1, min(1440, int(patch["rss_poll_minutes"] or 15)))
            if "theme" in patch and patch["theme"] in ("dark", "light"):
                s["theme"] = patch["theme"]

            self.settings = s
            self.speed_limit = s["dl_limit"]
            self.ul_limit = s["ul_limit"]
            self.alt_speed_enabled = s["alt_speed_enabled"]
            self.sequential = s["sequential"]
            self.auto_drive = s["auto_drive"]
            save_settings(s)

        # Apply live aria2 global options
        global_opts = {
            "max-concurrent-downloads": str(self.max_parallel),
            "bt-max-peers": str(self.settings["max_peers"]),
            "all-proxy": self.settings.get("proxy_url", ""),
        }
        try:
            self.engine.rpc("aria2.changeGlobalOption", [global_opts])
        except Exception:
            pass
        self._apply_active_speed_limits()
        return {"ok": True, "settings": dict(self.settings), "restart_needed": restart_needed}

    def set_max_parallel(self, count):
        return self.update_settings({"max_parallel": int(count)})

    def set_speed_limit(self, limit_str):
        return self.update_settings({"dl_limit": str(limit_str or "0")})

    def set_ul_limit(self, limit_str):
        return self.update_settings({"ul_limit": str(limit_str or "0")})

    def toggle_alt_speed(self, enabled=None):
        nxt = (not self.alt_speed_enabled) if enabled is None else bool(enabled)
        return self.update_settings({"alt_speed_enabled": nxt})

    def set_sequential(self, enabled):
        return self.update_settings({"sequential": bool(enabled)})

    def set_auto_drive(self, enabled):
        enabled = bool(enabled)
        res = self.update_settings({"auto_drive": enabled})
        synced = 0
        if enabled and is_drive_mounted():
            synced = self.sync_all_unsynced()["started"]
        res["synced"] = synced
        return res

    def browse_dir(self, path=None, include_files=False):
        """Safely list subdirectories for the interactive Folder Picker."""
        raw = str(path or "").strip() or os.path.expanduser("~")
        target = os.path.abspath(os.path.expanduser(raw))
        if not os.path.isdir(target):
            target = os.path.expanduser("~")
        parent = os.path.dirname(target) if target != os.path.dirname(target) else ""
        dirs = []
        try:
            with os.scandir(target) as it:
                for entry in it:
                    if entry.name.startswith("."):
                        continue
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            dirs.append({"name": entry.name, "path": entry.path})
                    except Exception:
                        continue
            dirs.sort(key=lambda d: d["name"].lower())
        except Exception as e:
            return {"ok": False, "error": str(e), "current": target, "parent": parent, "dirs": []}
        files = []
        if include_files:
            try:
                with os.scandir(target) as it2:
                    for entry in it2:
                        if entry.name.startswith("."):
                            continue
                        try:
                            if entry.is_file(follow_symlinks=False):
                                files.append({"name": entry.name, "path": entry.path, "size": entry.stat().st_size, "size_h": fmt_bytes(entry.stat().st_size)})
                        except Exception:
                            continue
                files.sort(key=lambda x: x["name"].lower())
            except Exception:
                pass
        return {"ok": True, "current": target, "parent": parent, "dirs": dirs[:200], "files": files[:200]}

    def create_dir(self, parent_path, name):
        clean = re.sub(r'[/\\<>:"|?*]+', "_", str(name or "").strip())
        if not clean or clean in (".", ".."):
            return {"ok": False, "error": "Invalid folder name."}
        base = os.path.abspath(os.path.expanduser(str(parent_path or os.path.expanduser("~"))))
        new_path = os.path.join(base, clean)
        try:
            os.makedirs(new_path, exist_ok=True)
            return {"ok": True, "path": new_path}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def reset_settings(self):
        fresh = reset_settings_to_defaults()
        res = self.update_settings(fresh)
        self._log("info", "Reset settings to defaults")
        return res

    def export_settings_json(self):
        return {"ok": True, "config": dict(self.settings)}

    def import_settings_json(self, data):
        if not isinstance(data, dict):
            return {"ok": False, "error": "Expected a JSON settings object."}
        res = self.update_settings(data)
        self._log("info", "Imported settings JSON")
        return res

    def _check_bandwidth_schedule(self):
        now = time.time()
        if (now - self._last_sched_check) < 20.0:
            return
        self._last_sched_check = now
        if not self.settings.get("alt_schedule_enabled"):
            return
        start_s = str(self.settings.get("alt_schedule_start") or "09:00")
        end_s = str(self.settings.get("alt_schedule_end") or "23:00")
        try:
            sh, sm = (int(x) for x in start_s.split(":")[:2])
            eh, em = (int(x) for x in end_s.split(":")[:2])
            lt = time.localtime()
            cur = lt.tm_hour * 60 + lt.tm_min
            s_min = sh * 60 + sm
            e_min = eh * 60 + em
            in_window = (s_min <= cur < e_min) if s_min <= e_min else (cur >= s_min or cur < e_min)
            if in_window != self.alt_speed_enabled:
                self.toggle_alt_speed(in_window)
                self._log("info", f"Bandwidth scheduler switched Alt-Speed {'ON' if in_window else 'OFF'}")
        except Exception:
            pass

    def get_shortcuts(self):
        return {"ok": True, "shortcuts": load_shortcuts(), "defaults": dict(DEFAULT_SHORTCUTS)}

    def save_shortcuts_map(self, shortcuts):
        saved = save_shortcuts(shortcuts)
        return {"ok": True, "shortcuts": saved}

    def reset_shortcuts_map(self):
        saved = save_shortcuts(DEFAULT_SHORTCUTS)
        return {"ok": True, "shortcuts": saved}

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

