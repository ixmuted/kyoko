# kyoko/engine_parts/settings_queue.py — SettingsQueueMixin for ParallelTorrentManager.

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


class SettingsQueueMixin:
    def _persist_queue(self, force=False):
        now = time.time()
        if not force and (now - self._last_queue_save) < 4.0:
            return
        self._last_queue_save = now
        try:
            os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
            with self.lock:
                data = []
                for j in self.jobs.values():
                    data.append({
                        "id": j["id"],
                        "source_uri": j.get("source_uri") or "",
                        "torrent_path": j.get("torrent_path") or "",
                        "dedupe_key": j.get("dedupe_key") or "",
                        "job_dir": j.get("job_dir") or "",
                        "name": j.get("name") or "",
                        "category": j.get("category") or "Default",
                        "tags": list(j.get("tags") or []),
                        "status": j.get("status") or "queued",
                        "dl_limit": j.get("dl_limit") or "0",
                        "ul_limit": j.get("ul_limit") or "0",
                        "sequential": bool(j.get("sequential", False)),
                        "drive_path": j.get("drive_path"),
                        "zip_path": j.get("zip_path"),
                        "created_at": j.get("created_at", now),
                    })
            tmp = CONFIG["QUEUE_FILE"] + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
            os.replace(tmp, CONFIG["QUEUE_FILE"])
        except Exception:
            pass

    def _restore_queue(self):
        if not os.path.isfile(CONFIG["QUEUE_FILE"]):
            return
        try:
            with open(CONFIG["QUEUE_FILE"], "r", encoding="utf-8") as fh:
                saved = json.load(fh)
            if not isinstance(saved, list):
                return
        except Exception:
            return

        for rec in saved:
            jid = rec.get("id") or uuid.uuid4().hex[:8]
            jdir = rec.get("job_dir") or os.path.join(CONFIG["WORK_DIR"], f"job_{jid}")
            st = rec.get("status", "complete")
            src_uri = rec.get("source_uri") or ""
            torrent_path = rec.get("torrent_path") or ""
            has_torrent_file = bool(torrent_path and os.path.isfile(torrent_path))
            cat = rec.get("category") or "Default"
            tags = list(rec.get("tags") or [])

            if st == "complete":
                # Completed transfers from prior sessions live in Library/History, not the live Workstation session queue.
                continue
            elif st in ("resolving", "downloading", "queued", "paused") and (src_uri or has_torrent_file):
                os.makedirs(jdir, exist_ok=True)
                opts = {"dir": jdir, "bt-tracker": self.trackers_csv}
                if rec.get("sequential"):
                    opts["bt-prioritize-piece"] = "head=5M,tail=5M"
                if rec.get("dl_limit") and rec["dl_limit"] != "0":
                    opts["max-download-limit"] = rec["dl_limit"]
                if rec.get("ul_limit") and rec["ul_limit"] != "0":
                    opts["max-upload-limit"] = rec["ul_limit"]
                if st == "paused":
                    opts["pause"] = "true"
                try:
                    if src_uri:
                        gid = self.engine.rpc("aria2.addUri", [[src_uri], opts])
                    else:
                        with open(torrent_path, "rb") as _tf:
                            b64 = base64.b64encode(_tf.read()).decode("ascii")
                        gid = self.engine.rpc("aria2.addTorrent", [b64, [], opts])
                except Exception:
                    continue
                self.jobs[jid] = {
                    "id": jid,
                    "gid": gid,
                    "source_uri": src_uri,
                    "torrent_path": torrent_path,
                    "dedupe_key": rec.get("dedupe_key") or f"restored:{jid}",
                    "job_dir": jdir,
                    "name": rec.get("name") or "Restored Torrent",
                    "category": cat,
                    "tags": tags,
                    "status": "paused" if st == "paused" else "resolving",
                    "done_bytes": 0,
                    "total_bytes": 0,
                    "pct": 0.0,
                    "dl_speed": 0,
                    "ul_speed": 0,
                    "dl_limit": rec.get("dl_limit", "0"),
                    "ul_limit": rec.get("ul_limit", "0"),
                    "sequential": bool(rec.get("sequential", False)),
                    "peers": 0,
                    "seeders": 0,
                    "ratio": 0.0,
                    "eta": None,
                    "indeterminate": st != "paused",
                    "disk_checked": False,
                    "files": [],
                    "zip_path": None,
                    "zip_just_ready": False,
                    "drive_path": None,
                    "note": "Resuming from saved session...",
                    "note_level": "info",
                    "io_cancel": threading.Event(),
                    "created_at": rec.get("created_at", time.time()),
                }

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
            if "first_last_piece" in patch:
                s["first_last_piece"] = bool(patch["first_last_piece"])
            if "auto_drive" in patch:
                s["auto_drive"] = bool(patch["auto_drive"]) if IN_COLAB else False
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
                raw_mp = str(patch["max_peers"] if patch["max_peers"] is not None else "auto").strip().lower()
                s["max_peers"] = "auto" if (not raw_mp or raw_mp == "auto") else max(10, min(500, int(raw_mp)))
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
            if "theme" in patch and patch["theme"] in ("dark", "light", "system"):
                s["theme"] = patch["theme"]

            # Every remaining known setting is validated against its default's type and persisted.
            handled = {
                "download_dir", "max_parallel", "dl_limit", "ul_limit", "alt_dl_limit", "alt_ul_limit",
                "alt_speed_enabled", "sequential", "first_last_piece", "auto_drive", "seed_ratio", "seed_time",
                "bt_port", "max_peers", "enable_dht", "enable_pex", "enable_lpd", "require_crypto", "proxy_url",
                "net_interface", "categories", "rss_feeds", "rss_poll_minutes", "theme",
            }
            choices = {
                "file_allocation": ("none", "prealloc", "trunc", "falloc"),
                "time_format": ("12h", "24h"),
                "card_detail_level": ("minimal", "balanced", "detailed"),
                "save_device_zip_mode": ("multi_only", "always_zip", "never_zip"),
                "zip_compression_level": ("store", "fast", "balanced", "max"),
                "show_save_to_device_btn": ("auto", "always", "never"),
                "default_sort": ("added_desc", "added_asc", "name", "size", "progress"),
                "ui_font": ("serif", "sans", "system", "app"),
                "engine_backend": ("libtorrent", "aria2", "auto"),
            }
            ranges = {
                "disk_cache_mb": (16, 256), "max_connections_per_server": (1, 16), "split_count": (1, 64),
                "bt_max_open_files": (16, 2048), "piece_retry_wait": (0, 60), "max_tries": (0, 30),
                "connect_timeout": (3, 120), "tracker_timeout": (3, 120), "lan_port": (1024, 65535),
                "search_rate_limit": (0, 100000), "api_rate_limit": (0, 1000000), "min_seeders_default": (0, 100000),
            }
            for key, val in patch.items():
                if key in handled or key not in DEFAULT_SETTINGS:
                    continue
                dv = DEFAULT_SETTINGS[key]
                try:
                    if key in choices:
                        nv = str(val)
                        if nv not in choices[key]:
                            return {"ok": False, "error": f"Invalid value for {key}."}
                    elif key in ranges:
                        lo, hi = ranges[key]
                        nv = max(lo, min(hi, int(val)))
                    elif key in ("min_split_size", "bt_request_peer_speed_limit", "alt_schedule_start", "alt_schedule_end"):
                        nv = str(val).strip().upper() if key != "alt_schedule_start" and key != "alt_schedule_end" else str(val).strip()
                        if key.startswith("alt_schedule"):
                            if not re.fullmatch(r"\d{1,2}:\d{2}", nv):
                                return {"ok": False, "error": "Use HH:MM for schedule times."}
                        elif key == "min_split_size":
                            if not re.fullmatch(r"\d{1,4}M", nv) or not 1 <= int(nv[:-1]) <= 1024:
                                return {"ok": False, "error": "Minimum split size must be between 1M and 1024M."}
                        elif key == "bt_request_peer_speed_limit" and nv.lower() == "auto":
                            nv = "auto"
                        elif not re.fullmatch(r"\d+[KM]", nv):
                            return {"ok": False, "error": f"Invalid size for {key}: use auto, 200K, 15M, 50M."}
                    elif key == "user_agent":
                        nv = re.sub(r"[\r\n]+", " ", str(val)).strip()[:120] or dv
                    elif isinstance(dv, bool):
                        nv = bool(val)
                    elif isinstance(dv, int):
                        nv = int(val)
                    elif isinstance(dv, float):
                        nv = float(val)
                    elif isinstance(dv, str):
                        nv = str(val if val is not None else "")
                    elif isinstance(dv, list):
                        if not isinstance(val, list):
                            continue
                        nv = val
                    else:
                        continue
                except (TypeError, ValueError):
                    return {"ok": False, "error": f"Invalid value for {key}."}
                if nv != s.get(key):
                    s[key] = nv
                    if key in ENGINE_RESTART_KEYS or key in SERVER_RESTART_KEYS:
                        restart_needed = True

            self.settings = s
            self.speed_limit = s["dl_limit"]
            self.ul_limit = s["ul_limit"]
            self.alt_speed_enabled = s["alt_speed_enabled"]
            self.sequential = s["sequential"]
            self.auto_drive = bool(s["auto_drive"]) if IN_COLAB else False
            save_settings(s)

        # Apply live aria2 global options
        is_android = bool(os.environ.get("ANDROID_ROOT") or os.environ.get("ANDROID_DATA") or os.environ.get("KYOKO_ARIA2_BIN"))
        default_mp = "90" if is_android else "160"
        default_psl = "1M" if is_android else "2M"
        mp_val = self.settings.get("max_peers", "auto")
        psl_val = str(self.settings.get("bt_request_peer_speed_limit", "auto") or "auto").strip()
        self._auto_peer_tier = None
        if str(mp_val).lower() == "auto":
            mp_str = default_mp
        else:
            try:
                mp_str = str(max(10, min(140 if is_android else 350, int(mp_val))))
            except (TypeError, ValueError):
                mp_str = default_mp
        global_opts = {
            "max-concurrent-downloads": str(self.max_parallel),
            "bt-max-peers": mp_str,
            "bt-request-peer-speed-limit": default_psl if psl_val.lower() == "auto" else psl_val.upper(),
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
        if not IN_COLAB:
            return {"ok": False, "error": "Google Drive integration is only available in Google Colab.", "synced": 0}
        enabled = bool(enabled)
        res = self.update_settings({"auto_drive": enabled})
        synced = 0
        if enabled and is_drive_mounted():
            synced = self.sync_all_unsynced()["started"]
        res["synced"] = synced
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

    def reset_settings(self):
        fresh = reset_settings_to_defaults()
        res = self.update_settings(fresh)
        self._log("info", "Reset settings to defaults")
        return res
