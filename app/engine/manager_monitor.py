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

class MonitorMixin:
    def _daily_usage_path(self):
        return os.path.join(CONFIG["STATE_DIR"], "daily_usage.json")

    def _ensure_daily_usage(self):
        today = time.strftime("%Y-%m-%d")
        if getattr(self, "_daily_usage_date", None) == today:
            return
        self._daily_usage_date = today
        self._daily_usage_bytes = 0
        self._last_daily_save = 0.0
        try:
            with open(self._daily_usage_path(), "r", encoding="utf-8") as fh:
                d = json.load(fh)
            if isinstance(d, dict) and d.get("date") == today:
                self._daily_usage_bytes = max(0, int(d.get("bytes") or 0))
        except Exception:
            pass

    def _record_daily_bytes(self, delta_bytes):
        self._ensure_daily_usage()
        if delta_bytes > 0:
            self._daily_usage_bytes = int(getattr(self, "_daily_usage_bytes", 0)) + int(delta_bytes)
            now = time.time()
            if now - getattr(self, "_last_daily_save", 0.0) >= 15.0:
                self._last_daily_save = now
                try:
                    os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
                    with open(self._daily_usage_path(), "w", encoding="utf-8") as fh:
                        json.dump({"date": self._daily_usage_date, "bytes": self._daily_usage_bytes}, fh)
                except Exception:
                    pass

    def _pause_all_active_for_guard(self, reason, level="warn", battery=False):
        with self.lock:
            targets = [
                (jid, j.get("gid"))
                for jid, j in self.jobs.items()
                if j.get("gid")
                and j.get("status") in ("resolving", "downloading", "queued")
                and not (battery and j.get("battery_override"))
            ]
        for jid, gid in targets:
            try:
                self.engine.rpc("aria2.forcePause", [gid])
            except Exception:
                pass
            with self.lock:
                j = self.jobs.get(jid)
                if j:
                    j["status"] = "paused"
                    if battery:
                        j["paused_by_battery"] = True
                    j["dl_speed"] = 0
                    j["ul_speed"] = 0
                    j["note"] = reason
                    j["note_level"] = level
        if targets:
            self._log(level, reason)

    def _enforce_runtime_guards(self):
        from app.engine.helpers import check_proxy_kill_switch, parse_size_limit_bytes
        now = time.time()
        # 1. Live Proxy Kill-Switch check every 5s
        if (self.settings.get("privacy_mask_ip") or self.settings.get("anonymous_mode")) and self.settings.get("privacy_kill_switch"):
            if now - getattr(self, "_last_ks_check", 0.0) >= 5.0:
                self._last_ks_check = now
                ks_err = check_proxy_kill_switch(self.settings)
                if ks_err:
                    self._pause_all_active_for_guard(ks_err.get("error") or "Proxy Kill-Switch triggered", "err")
                    return
        # 2. Daily data limit check
        daily_lim = parse_size_limit_bytes(self.settings.get("daily_data_limit", "0"))
        self._ensure_daily_usage()
        if daily_lim > 0 and getattr(self, "_daily_usage_bytes", 0) >= daily_lim:
            self._pause_all_active_for_guard(
                f"Daily data limit reached ({self.settings.get('daily_data_limit')}) — transfers paused.",
                "warn",
            )
            return
        # 3. Maximum storage limit check (every 10s)
        stor_lim = parse_size_limit_bytes(self.settings.get("max_storage_limit", "0"))
        if stor_lim > 0 and now - getattr(self, "_last_stor_guard_check", 0.0) >= 10.0:
            self._last_stor_guard_check = now
            used = self._compute_storage_used(force=True)
            if used >= stor_lim:
                self._pause_all_active_for_guard(
                    f"Maximum storage limit reached ({self.settings.get('max_storage_limit')}) — transfers paused.",
                    "warn",
                )
        # 4. Laptop / UPS battery optimization & low-battery auto-pause (every 10s)
        if now - getattr(self, "_last_battery_check", 0.0) >= 10.0:
            self._last_battery_check = now
            self._check_battery_power_guard()

    def _low_battery_state(self):
        from app.engine.helpers import get_system_battery_status
        st = get_system_battery_status()
        self._battery_status = st
        min_bat = int(self.settings.get("min_battery_percent", 0) or 0)
        has_bat = bool(st.get("has_battery"))
        pct = st.get("percent")
        charging = bool(st.get("charging", True))
        low = bool(has_bat and (not charging) and min_bat > 0 and pct is not None and pct <= min_bat)
        return low, pct, min_bat

    def _check_battery_power_guard(self, force=False):
        low_bat, pct, min_bat = self._low_battery_state()
        st = getattr(self, "_battery_status", {}) or {}
        has_bat = bool(st.get("has_battery"))
        on_battery = bool(st.get("on_battery", False))

        if low_bat:
            self._low_battery_paused = True
            self._pause_all_active_for_guard(
                f"Low battery ({pct}% <= {min_bat}%) — transfers paused to save power.",
                "warn",
                battery=True,
            )
            return True

        was_bat_paused = bool(getattr(self, "_low_battery_paused", False))
        self._low_battery_paused = False
        to_resume = []
        with self.lock:
            for jid, j in self.jobs.items():
                j["battery_override"] = False
                if j.get("paused_by_battery") and j.get("status") == "paused" and not j.get("malware_detected"):
                    to_resume.append((jid, j.get("gid")))
        if was_bat_paused or to_resume:
            from app.engine.helpers import check_proxy_kill_switch
            if check_proxy_kill_switch(self.settings):
                if to_resume:
                    self._log("warn", "Battery recovered, but Proxy Kill-Switch keeps transfers paused.")
            elif to_resume:
                resumed_n = 0
                for jid, gid in to_resume:
                    try:
                        if gid:
                            self.engine.rpc("aria2.unpause", [gid])
                        with self.lock:
                            j = self.jobs.get(jid)
                            if j:
                                j["status"] = "downloading"
                                j["paused_by_battery"] = False
                                if str(j.get("note") or "").startswith(("Low battery", "Queued (paused): low battery")):
                                    j["note"] = "Resumed after charging."
                                    j["note_level"] = "info"
                        resumed_n += 1
                    except Exception:
                        pass
                if resumed_n:
                    self._log("info", f"Battery recovered ({pct}%) — resumed {resumed_n} queued transfer(s).")
                    self._persist_queue(force=True)
                    self._wake_monitor()

        want_throttle = bool(self.settings.get("battery_saver_on_battery")) and has_bat and on_battery
        was_throttled = bool(getattr(self, "_battery_saver_throttled", False))
        if want_throttle and not was_throttled:
            self._battery_saver_throttled = True
            try:
                dl_cap = str(self.settings.get("alt_dl_limit") or "2M").strip() or "2M"
                ul_cap = str(self.settings.get("alt_ul_limit") or "512K").strip() or "512K"
                self.engine.rpc("aria2.changeGlobalOption", [{
                    "max-overall-download-limit": dl_cap,
                    "max-overall-upload-limit": ul_cap,
                }])
                self._log("info", f"Power optimization active on battery ({pct}%): limits set to {dl_cap} / {ul_cap}.")
            except Exception:
                pass
        elif (not want_throttle) and was_throttled:
            self._battery_saver_throttled = False
            try:
                if not self.alt_speed_enabled:
                    self.engine.rpc("aria2.changeGlobalOption", [{
                        "max-overall-download-limit": str(self.settings.get("dl_limit") or "0"),
                        "max-overall-upload-limit": str(self.settings.get("ul_limit") or "0"),
                    }])
                    self._log("info", "Power optimization cleared (AC power restored).")
            except Exception:
                pass
        return False

    def _check_job_malware(self, jid, gid, files_list, job_dir, done_bytes):
        prot_level = str(self.settings.get("security_protection_level", "normal") or "normal").lower()
        if prot_level == "off" or not self.settings.get("malware_guard", True):
            return False
        strict_shield = (prot_level == "strict")
        with self.lock:
            j = self.jobs.get(jid)
            if not j or j.get("malware_detected"):
                return bool(j and j.get("malware_detected"))
            last_scan = float(j.get("_last_mw_scan") or 0.0)
            scanned_names = bool(j.get("_mw_names_scanned"))
        now = time.time()
        from app.core.security import scan_filenames_security, scan_path_security
        blocked = self.settings.get("blocked_extensions")
        detected = False
        reason = ""
        if files_list and not scanned_names:
            fnames = [f.get("rel") or f.get("name") or f.get("path") or "" for f in files_list if isinstance(f, dict)]
            res = scan_filenames_security(fnames, blocked_exts=blocked, strict=strict_shield)
            with self.lock:
                if jid in self.jobs:
                    self.jobs[jid]["_mw_names_scanned"] = True
            if res.get("malware_detected"):
                detected = True
                reason = res.get("reason") or "Suspicious executable detected"
        if not detected and done_bytes > 0 and job_dir and os.path.exists(job_dir) and (now - last_scan >= 6.0):
            with self.lock:
                if jid in self.jobs:
                    self.jobs[jid]["_last_mw_scan"] = now
            res = scan_path_security(job_dir, blocked_exts=blocked, magic_scan=bool(self.settings.get("malware_magic_scan", True)), strict=strict_shield, include_hash=False)
            if res.get("ok") and res.get("risk") == "high":
                detected = True
                findings = res.get("findings") or []
                reason = findings[0].get("reason") if findings else "High-risk malware indicator"
        if detected:
            try:
                self.engine.rpc("aria2.forcePause", [gid])
            except Exception:
                pass
            with self.lock:
                j = self.jobs.get(jid)
                if j:
                    j["malware_detected"] = True
                    j["malware_reason"] = reason
                    j["status"] = "paused"
                    j["dl_speed"] = 0
                    j["ul_speed"] = 0
                    j["note"] = f"Malware detected: {reason}"
                    j["note_level"] = "err"
            self._log("err", f"Malware detected — paused transfer: {reason}")
            return True
        return False

    def _monitor_loop(self):
        wake_ev = getattr(self, "_wake_event", None)
        if wake_ev is None:
            wake_ev = threading.Event()
            self._wake_event = wake_ev
        active_interval = CONFIG["MONITOR_INTERVAL_SEC"]

        while not self.stop_event.is_set():
            wake_ev.clear()
            agg_dl = 0
            agg_ul = 0
            with self.lock:
                tracked = [
                    (jid, j["gid"])
                    for j, jid in ((self.jobs[k], k) for k in self.jobs)
                    if j.get("gid") and j["status"] in ("resolving", "downloading", "queued", "paused", "seeding")
                ]
                has_active_work = any(
                    j["status"] in ("resolving", "downloading", "queued", "seeding")
                    for j in self.jobs.values()
                )

            if self.settings.get("alt_schedule_enabled"):
                self._check_bandwidth_schedule()
            if has_active_work:
                self._enforce_runtime_guards()


            if not tracked:
                if self.settings.get("rss_feeds"):
                    poll_sec = max(60, int(self.settings.get("rss_poll_minutes", 15)) * 60)
                    if (time.time() - self._last_rss_poll) >= poll_sec:
                        self._last_rss_poll = time.time()
                        self.io_pool.submit(self.poll_rss_feeds)
                wake_ev.wait(timeout=15.0)
                continue

            batch_statuses = {}
            if len(tracked) > 1 and hasattr(self.engine, "multicall"):
                try:
                    results = self.engine.multicall([("aria2.tellStatus", [gid]) for _, gid in tracked])
                    for (jid, _), res in zip(tracked, results):
                        if isinstance(res, dict):
                            batch_statuses[jid] = res
                except Exception:
                    batch_statuses = {}

            for jid, gid in tracked:
                if jid in batch_statuses:
                    st = batch_statuses[jid]
                else:
                    try:
                        st = self.engine.rpc("aria2.tellStatus", [gid])
                    except Exception:
                        continue

                if not isinstance(st, dict):
                    continue

                followed = st.get("followedBy")
                if followed:
                    new_gid = followed[0]
                    try:
                        self.engine.rpc("aria2.removeDownloadResult", [gid])
                    except Exception:
                        pass
                    try:
                        with self.lock:
                            src_uri = (self.jobs.get(jid) or {}).get("source_uri") or ""
                        from app.engine.helpers import extract_magnet_trackers
                        extra_tr = extract_magnet_trackers(src_uri)
                        base_tr = [t.strip() for t in (getattr(self, "trackers_csv", "") or "").split(",") if t.strip()]
                        merged_tr = ",".join(list(dict.fromkeys(extra_tr + base_tr))[:32])
                        _follow_opts = {}
                        if merged_tr:
                            _follow_opts["bt-tracker"] = merged_tr
                        with self.lock:
                            _f_job = self.jobs.get(jid)
                        _f_ul = self._effective_download_ul_limit(_f_job)
                        if _f_ul and _f_ul != "0":
                            _follow_opts["max-upload-limit"] = _f_ul
                        if _follow_opts:
                            self.engine.rpc("aria2.changeOption", [new_gid, _follow_opts])
                    except Exception:
                        pass
                    with self.lock:
                        if jid in self.jobs:
                            self.jobs[jid]["gid"] = new_gid
                            self.jobs[jid]["disk_checked"] = False
                    continue

                status = st.get("status")
                bt_info = st.get("bittorrent", {}).get("info", {})
                done_b = int(st.get("completedLength", 0))
                total_b = int(st.get("totalLength", 0))
                ul_b = int(st.get("uploadLength", 0))
                dl_spd = int(st.get("downloadSpeed", 0))
                ul_spd = int(st.get("uploadSpeed", 0))
                peers = int(st.get("connections", 0))
                seeders = int(st.get("numSeeders", 0))

                is_metadata = (total_b == 0) or (
                    st.get("bittorrent") is not None and not bt_info
                )

                if status in ("active", "complete"):
                    if status == "active":
                        agg_dl += dl_spd
                    agg_ul += ul_spd

                trigger_complete = False
                pause_completed_seed = False
                auto_stop_seed = False
                auto_stop_seed_remove = False
                auto_stop_seed_ih = ""
                error_snap = None
                disk_failed = False
                with self.lock:
                    job = self.jobs.get(jid)
                    if not job:
                        continue
                    prev_status = job.get("status")

                    if bt_info.get("name") and not job.get("custom_name"):
                        job["name"] = bt_info["name"]
                    ih = str(st.get("infoHash") or "").strip().lower()
                    if ih:
                        job["info_hash"] = ih

                    if not is_metadata and not job["disk_checked"] and total_b > 0:
                        job["disk_checked"] = True
                        free_b = get_free_space(CONFIG["WORK_DIR"])
                        if total_b > free_b - CONFIG["DISK_RESERVE_BYTES"]:
                            job["status"] = "error"
                            job["indeterminate"] = False
                            job["dl_speed"] = 0
                            job["note"] = (
                                f"Insufficient storage ({fmt_bytes(total_b)} required, "
                                f"{fmt_bytes(free_b)} available)."
                            )
                            job["note_level"] = "err"
                            try:
                                self.engine.rpc("aria2.forceRemove", [gid])
                            except Exception:
                                pass
                            shutil.rmtree(job["job_dir"], ignore_errors=True)
                            disk_failed = True
                            if prev_status != "error":
                                error_snap = dict(job)
                if disk_failed:
                    if error_snap is not None:
                        self._record_history(error_snap, "error")
                    continue
                if status == "active" and not is_metadata:
                    crit_floor = max(64 * 1024 * 1024, CONFIG["DISK_RESERVE_BYTES"] // 4)
                    live_free = get_free_space(CONFIG["WORK_DIR"])
                    if live_free > 0 and live_free < crit_floor:
                        try:
                            self.engine.rpc("aria2.forcePause", [gid])
                        except Exception:
                            pass
                        with self.lock:
                            job = self.jobs.get(jid)
                            if job:
                                job["status"] = "paused"
                                job["dl_speed"] = 0
                                job["note"] = f"Paused: critically low storage ({fmt_bytes(live_free)} free). Free up space to resume."
                                job["note_level"] = "warn"
                        continue
                with self.lock:
                    job = self.jobs.get(jid)
                    if not job:
                        continue

                    is_seed_job = str(job.get("dedupe_key") or "").startswith("seed:") or bool(job.get("manual_seed_override"))
                    is_seeding_now = is_seed_job and (status == "complete" or (status == "active" and total_b > 0 and done_b >= total_b))

                    is_checking_now = bool(st.get("is_checking"))
                    job["is_checking"] = is_checking_now
                    job["done_bytes"] = done_b if (done_b > 0 or not is_seeding_now) else job.get("done_bytes", 0)
                    job["total_bytes"] = total_b if (total_b > 0 or not is_seeding_now) else job.get("total_bytes", 0)
                    job["ul_bytes"] = ul_b
                    job["dl_speed"] = dl_spd if (status == "active" and not is_seeding_now) else 0
                    job["ul_speed"] = ul_spd if (status == "active" or is_seeding_now) else 0
                    job["peers"] = peers
                    job["seeders"] = seeders
                    denom = job["done_bytes"] or done_b
                    job["ratio"] = round(ul_b / denom, 2) if denom > 0 else 0.0
                    job["pct"] = 100.0 if is_seeding_now else ((done_b / total_b * 100.0) if total_b > 0 else 0.0)
                    job["eta"] = (
                        ((total_b - done_b) / dl_spd)
                        if (status == "active" and not is_seeding_now and dl_spd > 0 and total_b > done_b)
                        else None
                    )

                    # Track true per-session downloaded & uploaded bytes across downloading + seeding/publishing
                    sess_ul_raw = st.get("sessionUploadLength")
                    cur_sess_ul = int(sess_ul_raw) if sess_ul_raw is not None else ul_b
                    prev_sess_ul = job.get("_last_sess_ul")
                    if prev_sess_ul is None:
                        delta_ul = cur_sess_ul if cur_sess_ul > 0 else 0
                    elif cur_sess_ul >= prev_sess_ul:
                        delta_ul = cur_sess_ul - prev_sess_ul
                    else:
                        delta_ul = cur_sess_ul
                    job["_last_sess_ul"] = cur_sess_ul
                    if delta_ul > 0:
                        self.session_ul_bytes = int(getattr(self, "session_ul_bytes", 0)) + delta_ul

                    sess_dl_raw = st.get("sessionDownloadLength")
                    if sess_dl_raw is not None:
                        cur_sess_dl = int(sess_dl_raw)
                        prev_sess_dl = job.get("_last_sess_dl")
                        if prev_sess_dl is None:
                            delta_dl = cur_sess_dl if cur_sess_dl > 0 else 0
                        elif cur_sess_dl >= prev_sess_dl:
                            delta_dl = cur_sess_dl - prev_sess_dl
                        else:
                            delta_dl = cur_sess_dl
                        job["_last_sess_dl"] = cur_sess_dl
                        if delta_dl > 0:
                            self.session_dl_bytes = int(getattr(self, "session_dl_bytes", 0)) + delta_dl
                    else:
                        prev_done_b = job.get("_last_done_b")
                        if prev_done_b is not None and not is_checking_now and done_b > prev_done_b:
                            self.session_dl_bytes = int(getattr(self, "session_dl_bytes", 0)) + (done_b - prev_done_b)
                        job["_last_done_b"] = done_b
                    missing_files_now = bool(st.get("missing_files_detected"))
                    if missing_files_now and not job.get("_missing_logged"):
                        job["_missing_logged"] = True
                        self._log("warn", f"Missing file(s) detected for {job.get('name', jid)} — rechecking and re-downloading missing parts.")
                    if not is_checking_now and job.get("_missing_logged"):
                        job["_missing_logged"] = False
                    if is_checking_now:
                        job["dl_speed"] = 0
                        job["eta"] = None

                    if is_seeding_now:
                        job["status"] = "seeding"
                        job["indeterminate"] = False
                        seed_start = float(job.get("seed_started_at") or job.get("created_at") or time.time())
                        job["seed_started_at"] = seed_start
                        job_ratio = job.get("seed_ratio")
                        job_time = job.get("seed_time")
                        seed_ratio_lim = float(job_ratio if (job_ratio is not None and float(job_ratio or 0.0) > 0.0) else (self.settings.get("seed_ratio", 0.0) or 0.0))
                        seed_time_lim = int(job_time if (job_time is not None and int(job_time or 0) > 0) else (self.settings.get("seed_time", 360) or 0))
                        ratio_hit = seed_ratio_lim > 0.0 and job["ratio"] >= seed_ratio_lim
                        time_hit = seed_time_lim > 0 and (time.time() - seed_start) >= (seed_time_lim * 60)
                        if ratio_hit or time_hit:
                            auto_stop_seed = True
                            auto_stop_seed_remove = str(job.get("dedupe_key") or "").startswith("seed:")
                            auto_stop_seed_ih = str(job.get("info_hash") or "").strip().lower()
                            job["manual_seed_override"] = False
                            job["ul_speed"] = 0
                            job["status"] = "complete"
                            job["completed_at"] = time.time()
                            job["note"] = "Seeding limit reached."
                            job["note_level"] = "ok"
                        else:
                            if seed_time_lim > 0:
                                rem_m = max(1, int(((seed_time_lim * 60) - (time.time() - seed_start)) // 60))
                                job["note"] = f"Seeding ({rem_m // 60}h {rem_m % 60}m left)." if rem_m >= 60 else f"Seeding ({rem_m}m left)."
                            else:
                                job["note"] = "Seeding to peers."
                            job["note_level"] = "ok"
                    elif is_checking_now:
                        job["status"] = "downloading"
                        job["indeterminate"] = False
                        job["note"] = (
                            f"Missing file(s) detected — rechecking & re-downloading ({job['pct']:.0f}%)..."
                            if missing_files_now
                            else f"Verifying existing files on disk ({job['pct']:.0f}%)..."
                        )
                        job["note_level"] = "warn" if missing_files_now else "info"
                    elif status == "active":
                        job["status"] = "resolving" if is_metadata else "downloading"
                        job["indeterminate"] = is_metadata
                        if is_metadata:
                            job["note"] = "Resolving metadata via DHT and trackers..."
                            job["note_level"] = "info"
                        else:
                            job["note"] = ""
                    elif status == "waiting":
                        job["status"] = "queued"
                        job["indeterminate"] = False
                        job["note"] = f"Queued (slot limit: {self.max_parallel})."
                        job["note_level"] = "info"
                    elif status == "paused":
                        if prev_status == "complete" and not is_seed_job:
                            job["status"] = "complete"
                            job["ul_speed"] = 0
                        else:
                            job["status"] = "paused"
                            job["indeterminate"] = False
                            if not job.get("paused_by_battery"):
                                job["note"] = "Paused."
                                job["note_level"] = "warn"
                    elif status == "error":
                        err_msg = st.get("errorMessage") or f"Code {st.get('errorCode', '?')}"
                        job["status"] = "error"
                        job["indeterminate"] = False
                        job["note"] = f"Transfer failed: {err_msg}"
                        job["note_level"] = "err"
                        if prev_status != "error":
                            error_snap = dict(job)
                    elif status == "complete":
                        if missing_files_now:
                            job["status"] = "downloading"
                        elif prev_status != "complete":
                            trigger_complete = True
                        else:
                            pause_completed_seed = True

                if error_snap is not None:
                    self._record_history(error_snap, "error")
                if auto_stop_seed:
                    try:
                        self.engine.rpc("aria2.forceRemove" if auto_stop_seed_remove else "aria2.forcePause", [gid])
                    except Exception:
                        pass
                    if auto_stop_seed_remove:
                        with self.lock:
                            self.jobs.pop(jid, None)
                        if auto_stop_seed_ih:
                            try:
                                from app.core.config import load_uploads, save_uploads
                                ups = load_uploads()
                                chg = False
                                for u in ups:
                                    if str(u.get("info_hash") or "").strip().lower() == auto_stop_seed_ih:
                                        u["seeding"] = False
                                        u["seed_until"] = 0
                                        chg = True
                                if chg:
                                    save_uploads(ups)
                            except Exception:
                                pass
                    self._persist_queue(force=True)
                elif pause_completed_seed:
                    try:
                        self.engine.rpc("aria2.forcePause", [gid])
                    except Exception:
                        pass
                if trigger_complete:
                    self._on_job_download_complete(jid)

            with self.lock:
                for j in self.jobs.values():
                    if j["status"] in ("syncing_drive", "packaging"):
                        agg_dl += j["dl_speed"]
                self.speed_history.append(agg_dl)
                self.ul_history.append(agg_ul)
                if agg_dl > 0 or agg_ul > 0:
                    self._record_daily_bytes(int((agg_dl + agg_ul) * active_interval))
                mw_candidates = [
                    (jid, j.get("gid"), list(j.get("files") or []), j.get("job_dir") or "", int(j.get("done_bytes") or 0))
                    for jid, j in self.jobs.items()
                    if j.get("gid") and j.get("status") in ("resolving", "downloading") and not j.get("malware_detected")
                ]
                if agg_dl > self.peak_agg_speed:
                    self.peak_agg_speed = agg_dl
            for _mjid, _mgid, _mfiles, _mdir, _mdone in mw_candidates:
                self._check_job_malware(_mjid, _mgid, _mfiles, _mdir, _mdone)
            with self.lock:
                has_active_dl = any(j["status"] in ("downloading", "resolving") for j in self.jobs.values())
            if has_active_dl:
                self._auto_tune_peers()

            poll_sec = max(60, int(self.settings.get("rss_poll_minutes", 15)) * 60)
            if self.settings.get("rss_feeds") and (time.time() - self._last_rss_poll) >= poll_sec:
                self._last_rss_poll = time.time()
                self.io_pool.submit(self.poll_rss_feeds)

            self._persist_queue(force=False)
            wake_ev.wait(timeout=active_interval if has_active_work else 5.0)

    def _auto_tune_peers(self):
        """Dynamically scale bt-max-peers and bt-request-peer-speed-limit when set to 'auto'."""
        now = time.monotonic()
        if now - getattr(self, "_last_peer_tune_at", 0.0) < 8.0:
            return
        self._last_peer_tune_at = now
        from app.engine.helpers import compute_auto_peer_opts
        tier, opts = compute_auto_peer_opts(self.settings, self.speed_history, getattr(self, "_auto_peer_tier", None))
        if opts:
            try:
                self.engine.rpc("aria2.changeGlobalOption", [opts])
                self._auto_peer_tier = tier
            except Exception:
                pass

    def _on_job_download_complete(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            job_dir = job["job_dir"]
            gid = job.get("gid")
            is_seed_job = str(job.get("dedupe_key") or "").startswith("seed:") or bool(job.get("manual_seed_override"))
        if gid and not is_seed_job:
            try:
                self.engine.rpc("aria2.forcePause", [gid])
            except Exception:
                pass

        if str(self.settings.get("security_protection_level", "normal") or "normal").lower() != "off":
            _harden_downloaded_files(job_dir)
        files_list = list_job_files(job_dir)
        total_b = sum(f["size"] for f in files_list)
        should_auto_drive = False

        err_snap = None
        done_snap = None
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            if not files_list:
                job["status"] = "error"
                job["indeterminate"] = False
                job["note"] = "Completed without output files."
                job["note_level"] = "err"
                err_snap = dict(job)
        if err_snap is not None:
            self._record_history(err_snap, "error")
            self._persist_queue(force=True)
            return
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return

            job["files"] = files_list
            job["done_bytes"] = total_b
            job["total_bytes"] = total_b
            job["pct"] = 100.0
            job["dl_speed"] = 0
            job["ul_speed"] = 0
            job["eta"] = 0
            job["indeterminate"] = False
            job["status"] = "complete"
            job["completed_at"] = time.time()

            over_fat32 = any(f["size"] > CONFIG["FAT32_LIMIT_BYTES"] for f in files_list)
            fat_hint = " (Files over 4 GB require exFAT/NTFS.)" if over_fat32 else ""

            if IN_COLAB and self.auto_drive and is_drive_mounted():
                should_auto_drive = True
            elif IN_COLAB and self.auto_drive and not is_drive_mounted():
                job["note"] = f"Completed ({fmt_bytes(total_b)}) — connect Drive to auto-sync, or save to device.{fat_hint}"
                job["note_level"] = "warn"
            elif IN_COLAB:
                job["note"] = f"Completed ({fmt_bytes(total_b)}) — ready to save to device or upload to Drive.{fat_hint}"
                job["note_level"] = "ok"
            else:
                job["note"] = f"Saved to {job_dir} ({fmt_bytes(total_b)})"
                job["note_level"] = "ok"

            done_snap = dict(job)

        if done_snap is not None:
            self._record_history(done_snap, "complete")
        self._last_storage_scan = 0.0
        self._persist_queue(force=True)
        if should_auto_drive:
            self.start_drive_sync(job_id)
        elif (not is_seed_job) and bool(self.settings.get("clear_workstation_on_complete")):
            self.remove_job(job_id, delete_files=False)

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
                if st in ("resolving", "downloading", "syncing_drive", "packaging", "seeding"):
                    active_cnt += 1
                    agg_dl += j["dl_speed"]
                    agg_ul += j["ul_speed"]
                elif st == "queued":
                    queued_cnt += 1
                elif st == "complete":
                    done_cnt += 1
                    if j["files"] and not j.get("drive_path"):
                        unsynced_cnt += 1

                jobs_out.append({
                    "id": j["id"],
                    "name": j["name"],
                    "category": j.get("category", "Default"),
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

