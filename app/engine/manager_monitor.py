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


from app.engine.manager_snapshot import SnapshotStorageMixin

class MonitorMixin(SnapshotStorageMixin):
    def _daily_usage_path(self):
        return CONFIG.get("DAILY_USAGE_FILE") or os.path.join(CONFIG["STATE_DIR"], "data", "usage", "daily_usage.json")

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
                    os.makedirs(os.path.dirname(self._daily_usage_path()), mode=0o700, exist_ok=True)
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
        flagged_files: list[str] = []
        disk_detected = False
        if not detected and done_bytes > 0 and job_dir and os.path.exists(job_dir) and (now - last_scan >= 6.0):
            with self.lock:
                if jid in self.jobs:
                    self.jobs[jid]["_last_mw_scan"] = now
            res = scan_path_security(
                job_dir,
                blocked_exts=blocked,
                magic_scan=bool(self.settings.get("malware_magic_scan", True)),
                strict=strict_shield,
                include_hash=False,
                level=prot_level,
                settings=self.settings,
                allow_native_av=bool(self.settings.get("native_av_scan", True)),
                remediate_av=True,
            )
            if res.get("ok") and res.get("risk") == "high":
                detected = True
                disk_detected = True
                findings = res.get("findings") or []
                reason = findings[0].get("reason") if findings else "High-risk malware indicator"
                flagged_files = [f.get("file") for f in findings if isinstance(f, dict) and f.get("file")]
        if detected:
            try:
                self.engine.rpc("aria2.forcePause", [gid])
            except Exception:
                pass
            q_ok = False
            q_dir = ""
            if disk_detected and job_dir and os.path.exists(job_dir):
                try:
                    from app.core.deep_scan import quarantine_threat_files
                    qres = quarantine_threat_files(
                        job_dir,
                        state_dir=CONFIG.get("STATE_DIR"),
                        flagged_files=flagged_files,
                        reason=reason,
                    )
                    q_ok = bool(qres.get("ok"))
                    q_dir = str(qres.get("quarantine_dir") or "")
                except Exception:
                    pass
            with self.lock:
                j = self.jobs.get(jid)
                if j:
                    j["malware_detected"] = True
                    j["malware_reason"] = reason
                    if q_ok:
                        j["quarantined"] = True
                        j["quarantine_dir"] = q_dir
                    j["status"] = "paused"
                    j["user_paused"] = True
                    j["dl_speed"] = 0
                    j["ul_speed"] = 0
                    j["note"] = f"Malware quarantined: {reason}" if q_ok else f"Malware detected: {reason}"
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
                    if not is_checking_now and job.get("show_verify_status"):
                        job["show_verify_status"] = False
                        if str(job.get("note") or "").startswith(("Verifying existing files", "Verifying piece integrity", "Missing file(s) detected")):
                            job["note"] = ""
                    show_verify = bool(job.get("show_verify_status"))
                    job["is_checking"] = bool(is_checking_now and show_verify)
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

                    if job.get("user_paused") and status != "error":
                        job["status"] = "paused"
                        job["dl_speed"] = 0
                        job["ul_speed"] = 0
                        job["eta"] = None
                        job["indeterminate"] = False
                        if status == "active":
                            pause_completed_seed = True
                    elif is_seeding_now:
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
                        job["indeterminate"] = False
                        if show_verify:
                            job["status"] = "downloading"
                            job["note"] = (
                                f"Missing file(s) detected — rechecking & re-downloading ({job['pct']:.0f}%)..."
                                if missing_files_now
                                else f"Verifying existing files on disk ({job['pct']:.0f}%)..."
                            )
                            job["note_level"] = "warn" if missing_files_now else "info"
                        else:
                            if prev_status == "complete" or job.get("completed_at"):
                                job["status"] = "seeding" if is_seed_job else "complete"
                            elif is_seed_job:
                                job["status"] = "seeding"
                            else:
                                job["status"] = "downloading"
                            if str(job.get("note") or "").startswith(("Verifying existing files", "Verifying piece integrity")):
                                job["note"] = ""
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
        clear_on_complete = (not is_seed_job) and bool(self.settings.get("clear_workstation_on_complete"))
        prot_level = str(self.settings.get("security_protection_level", "normal") or "normal").lower()

        def _finish_post_actions():
            if not (should_auto_drive or clear_on_complete):
                return
            with self.lock:
                jj_act = self.jobs.get(job_id)
                if not jj_act or jj_act.get("malware_detected"):
                    return
            if should_auto_drive:
                self.start_drive_sync(job_id)
            elif clear_on_complete:
                self.remove_job(job_id, delete_files=False)

        if prot_level != "off" and self.settings.get("malware_guard", True) and job_dir and os.path.isdir(job_dir):
            def _post_complete_scan():
                try:
                    with self.lock:
                        jj_chk = self.jobs.get(job_id)
                        if not jj_chk or jj_chk.get("malware_detected"):
                            return
                    from app.core.security import scan_path_security
                    from app.core.deep_scan import quarantine_threat_files
                    res = scan_path_security(
                        job_dir,
                        blocked_exts=self.settings.get("blocked_extensions", ""),
                        magic_scan=bool(self.settings.get("malware_magic_scan", True)),
                        strict=(prot_level == "strict"),
                        include_hash=True,
                        level=prot_level,
                        settings=self.settings,
                        allow_native_av=bool(self.settings.get("native_av_scan", True)),
                        allow_online_hash=bool(self.settings.get("online_hash_reputation", False)),
                        remediate_av=True,
                    )
                    if res.get("ok") and res.get("risk") == "high":
                        findings = res.get("findings") or []
                        reason = findings[0].get("reason") if findings else "High-risk threat detected by safety scan"
                        flagged_files = [f.get("file") for f in findings if isinstance(f, dict) and f.get("file")]
                        g_pause = None
                        with self.lock:
                            jj = self.jobs.get(job_id)
                            if not jj:
                                return
                            g_pause = jj.get("gid")
                        if g_pause:
                            try:
                                self.engine.rpc("aria2.forcePause", [g_pause])
                            except Exception:
                                pass
                        qres = quarantine_threat_files(
                            job_dir,
                            state_dir=CONFIG.get("STATE_DIR"),
                            flagged_files=flagged_files,
                            reason=reason,
                        )
                        q_ok = bool(qres.get("ok"))
                        with self.lock:
                            jj = self.jobs.get(job_id)
                            if not jj:
                                return
                            jj["malware_detected"] = True
                            jj["malware_reason"] = reason
                            if q_ok:
                                jj["quarantined"] = True
                                jj["quarantine_dir"] = str(qres.get("quarantine_dir") or "")
                            if jj.get("status") in ("downloading", "resolving", "seeding"):
                                jj["status"] = "paused"
                            jj["user_paused"] = True
                            jj["dl_speed"] = 0
                            jj["ul_speed"] = 0
                            jj["note"] = f"Malware quarantined: {reason}" if q_ok else f"Malware detected: {reason}"
                            jj["note_level"] = "err"
                        self._persist_queue(force=True)
                        self._log("err", f"Safety scan flagged completed download: {reason}")
                except Exception:
                    pass
                finally:
                    _finish_post_actions()

            if should_auto_drive or clear_on_complete:
                _post_complete_scan()
            else:
                threading.Thread(target=_post_complete_scan, name=f"kyoko-scan-end-{str(job_id)[:8]}", daemon=True).start()
        else:
            _finish_post_actions()

