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
    parse_batch_text_inputs, canonical_uri_key, normalize_btih_hex, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from app.engine.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words, _plain_query,
)


class SnapshotStorageMixin:
    def snapshot(self, force_storage=False):
        drive_ok = is_drive_mounted()
        vm_free = get_free_space(CONFIG["WORK_DIR"])
        dr_free = get_free_space(os.path.join(CONFIG["DRIVE_MOUNT"], "MyDrive")) if drive_ok else 0

        with self.lock:
            jobs_out = []
            agg_dl = 0
            agg_ul = 0
            active_cnt = 0
            queued_cnt = 0
            done_cnt = 0
            unsynced_cnt = 0

            for j in self.jobs.values():
                st = j["status"]
                is_pub_seed = bool(str(j.get("dedupe_key") or "").startswith("seed:") and str(j.get("category") or "") == "Uploads")
                if st in ("resolving", "downloading", "syncing_drive", "packaging", "seeding"):
                    if not is_pub_seed:
                        active_cnt += 1
                    agg_dl += j["dl_speed"]
                    agg_ul += j["ul_speed"]
                elif st == "queued":
                    if not is_pub_seed:
                        queued_cnt += 1
                elif st == "complete":
                    done_cnt += 1
                    if j["files"] and not j.get("drive_path"):
                        unsynced_cnt += 1

                jobs_out.append({
                    "id": j["id"],
                    "name": j["name"],
                    "category": j.get("category", "Default"),
                    "is_published_seed": is_pub_seed,
                    "tags": list(j.get("tags") or []),
                    "status": st,
                    "done_bytes": j["done_bytes"],
                    "total_bytes": j["total_bytes"],
                    "pct": round(j["pct"], 1),
                    "dl_speed": j["dl_speed"],
                    "ul_speed": j["ul_speed"],
                    "dl_limit": j.get("dl_limit", "0"),
                    "ul_limit": j.get("ul_limit", "0"),
                    "sequential": bool(j.get("sequential", False)),
                    "peers": j["peers"],
                    "seeders": j["seeders"],
                    "ratio": j.get("ratio", 0.0),
                    "eta": j["eta"],
                    "indeterminate": j["indeterminate"],
                    "files": j["files"],
                    "job_dir": j.get("job_dir") or "",
                    "source_uri": j.get("source_uri") or "",
                    "info_hash": self._extract_info_hash(j),
                    "magnet": self._canonical_magnet(j),
                    "zip_path": j["zip_path"],
                    "zip_just_ready": j["zip_just_ready"],
                    "drive_path": j["drive_path"],
                    "super_seeding": bool(j.get("super_seeding", False)),
                    "seed_started_at": j.get("seed_started_at"),
                    "malware_detected": bool(j.get("malware_detected", False)),
                    "malware_reason": str(j.get("malware_reason") or ""),
                    "ul_bytes": int(j.get("ul_bytes", 0)),
                    "is_checking": bool(j.get("is_checking", False)),
                    "note": j["note"],
                    "note_level": j["note_level"],
                })

            session_dl_bytes = int(getattr(self, "session_dl_bytes", 0))
            session_ul_bytes = int(getattr(self, "session_ul_bytes", 0))
            return {
                "in_colab": IN_COLAB,
                "work_dir": CONFIG["WORK_DIR"],
                "tracker_count": len(self.trackers),
                "max_parallel": self.max_parallel,
                "speed_limit": self.speed_limit,
                "ul_limit": self.ul_limit,
                "alt_speed_enabled": self.alt_speed_enabled,
                "sequential": self.sequential,
                "auto_drive": self.auto_drive,
                "categories": list(self.settings.get("categories") or ["Default"]),
                "network_interfaces": list_network_interfaces(),
                "log_count": len(self.logs),
                "settings": dict(self.settings),
                "vm_free": vm_free,
                "storage_used": self._compute_storage_used(force=force_storage),
                "storage_limit_bytes": __import__("app.engine.helpers", fromlist=["parse_size_limit_bytes"]).parse_size_limit_bytes(self.settings.get("max_storage_limit", "0")),
                "daily_data_used": int(getattr(self, "_daily_usage_bytes", 0)),
                "daily_data_limit_bytes": __import__("app.engine.helpers", fromlist=["parse_size_limit_bytes"]).parse_size_limit_bytes(self.settings.get("daily_data_limit", "0")),
                "battery_status": dict(getattr(self, "_battery_status", None) or {"has_battery": False, "percent": None, "charging": True, "on_battery": False}),
                "low_battery_paused": bool(getattr(self, "_low_battery_paused", False)),
                "history_count": len(self.history),
                "drive_mounted": drive_ok,
                "drive_free": dr_free,
                "agg_dl": agg_dl,
                "agg_ul": agg_ul,
                "peak_dl": self.peak_agg_speed,
                "session_bytes": session_dl_bytes,
                "session_dl_bytes": session_dl_bytes,
                "session_ul_bytes": session_ul_bytes,
                "active_cnt": active_cnt,
                "queued_cnt": queued_cnt,
                "done_cnt": done_cnt,
                "unsynced_cnt": unsynced_cnt,
                "sparkline": list(self.speed_history),
                "ul_sparkline": list(self.ul_history),
                "jobs": jobs_out,
            }

    def _compute_storage_used(self, force=False):
        now = time.time()
        in_progress_statuses = ("resolving", "downloading", "queued", "paused")
        with self.lock:
            active_jobs = []
            completed_job_paths = []
            active_dir_reals = set()
            for j in self.jobs.values():
                if str(j.get("dedupe_key") or "").startswith("seed:"):
                    continue
                st = str(j.get("status") or "").lower()
                jdir = j.get("job_dir") or ""
                if st in in_progress_statuses:
                    active_jobs.append((j["id"], st, int(j.get("done_bytes") or 0), jdir))
                    if jdir:
                        try:
                            active_dir_reals.add(os.path.realpath(str(jdir)))
                        except Exception:
                            pass
                else:
                    if jdir:
                        completed_job_paths.append(jdir)
                    for f in (j.get("files") or []):
                        if isinstance(f, dict):
                            fp = f.get("full") or f.get("path")
                            if fp:
                                completed_job_paths.append(fp)
            hist_paths = [
                h.get("save_path")
                for h in self.history
                if isinstance(h, dict) and h.get("save_path") and str(h.get("status") or "").lower() != "uploaded"
            ]

        need_scan = force or self._last_storage_scan <= 0 or (now - self._last_storage_scan) >= 60.0
        if need_scan:
            self._last_storage_scan = now
            work_dir = os.path.abspath(CONFIG["WORK_DIR"])
            work_real = os.path.realpath(work_dir)
            seen_dirs = set(active_dir_reals)
            seen_files = set()
            completed_total = 0

            def _walk_real_size(root_path):
                subtotal = 0
                try:
                    for root_d, dirnames, files in os.walk(root_path, followlinks=False):
                        dirnames[:] = [
                            d for d in dirnames
                            if d != ".kyoko" and not os.path.islink(os.path.join(root_d, d))
                        ]
                        for fn in files:
                            low = fn.lower()
                            if low.endswith((".aria2", ".tmp")) or low in ("dht.dat", "dht6.dat", "aria2.log", "aria2.session"):
                                continue
                            fp = os.path.join(root_d, fn)
                            if os.path.islink(fp):
                                continue
                            try:
                                st_f = os.lstat(fp)
                                key = (st_f.st_dev, st_f.st_ino)
                                if key in seen_files:
                                    continue
                                seen_files.add(key)
                                subtotal += int(st_f.st_size)
                            except OSError:
                                continue
                except OSError:
                    pass
                return subtotal

            for raw in completed_job_paths + hist_paths:
                if not raw:
                    continue
                if os.path.islink(str(raw)):
                    continue
                try:
                    real = os.path.realpath(str(raw))
                except Exception:
                    continue
                if real == work_real or not os.path.exists(real):
                    continue
                if os.path.isdir(real):
                    if any(real == d or real.startswith(d + os.sep) for d in seen_dirs):
                        continue
                    seen_dirs.add(real)
                    completed_total += _walk_real_size(real)
                elif os.path.isfile(real):
                    if any(real.startswith(d + os.sep) for d in seen_dirs):
                        continue
                    try:
                        st_f = os.lstat(real)
                        key = (st_f.st_dev, st_f.st_ino)
                        if key in seen_files:
                            continue
                        seen_files.add(key)
                        completed_total += int(st_f.st_size)
                    except OSError:
                        pass

            active_caps = {}
            for jid, _st, _done_b, jdir in active_jobs:
                cap = 0
                if jdir and os.path.isdir(jdir) and not os.path.islink(jdir):
                    try:
                        for root_d, dirnames, files in os.walk(jdir, followlinks=False):
                            dirnames[:] = [
                                d for d in dirnames
                                if d != ".kyoko" and not os.path.islink(os.path.join(root_d, d))
                            ]
                            for fn in files:
                                low = fn.lower()
                                if low.endswith((".aria2", ".tmp")) or low in ("dht.dat", "dht6.dat", "aria2.log", "aria2.session"):
                                    continue
                                fp = os.path.join(root_d, fn)
                                if os.path.islink(fp):
                                    continue
                                try:
                                    cap += int(os.lstat(fp).st_size)
                                except OSError:
                                    pass
                    except OSError:
                        pass
                active_caps[jid] = cap

            self._completed_storage_used = completed_total
            self._active_storage_caps = active_caps

        active_total = 0
        caps = getattr(self, "_active_storage_caps", None) or {}
        for jid, st, done_b, _jdir in active_jobs:
            if done_b <= 0:
                continue
            if st == "paused" and jid in caps:
                active_total += min(done_b, caps[jid])
            else:
                active_total += done_b

        self._storage_used = int(getattr(self, "_completed_storage_used", 0) or 0) + active_total
        return self._storage_used

    def _auto_category_for(self, name, requested_cat):
        if requested_cat and requested_cat != "Default":
            return requested_cat
        low = str(name or "").lower()
        for rule in (self.settings.get("auto_cat_rules") or []):
            exts = [e.strip().lower().lstrip(".") for e in str(rule.get("ext") or "").split(",") if e.strip()]
            cat = str(rule.get("category") or "").strip()
            if not cat:
                continue
            for ext in exts:
                if low.endswith("." + ext) or f".{ext}" in low or (len(ext) >= 3 and ext in low):
                    return cat
        return requested_cat or "Default"

    @staticmethod
    def _extract_info_hash(j):
        from app.engine.helpers import extract_job_info_hash
        return extract_job_info_hash(j)

    def _canonical_magnet(self, j):
        from app.engine.helpers import canonical_job_magnet
        return canonical_job_magnet(j)

