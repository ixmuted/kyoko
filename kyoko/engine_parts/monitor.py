# kyoko/engine_parts/monitor_drive.py — MonitorDriveMixin for ParallelTorrentManager.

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
    parse_batch_text_inputs, canonical_uri_key, normalize_btih_hex, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from kyoko.engine_parts.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words, _plain_query,
)


class MonitorMixin:
    def _monitor_loop(self):
        wake_ev = getattr(self, "_wake_event", None)
        if wake_ev is None:
            wake_ev = threading.Event()
            self._wake_event = wake_ev
        is_android = bool(os.environ.get("ANDROID_ROOT") or os.environ.get("ANDROID_DATA") or os.environ.get("KYOKO_ARIA2_BIN"))
        active_interval = 1.25 if is_android else CONFIG["MONITOR_INTERVAL_SEC"]

        while not self.stop_event.is_set():
            wake_ev.clear()
            agg_dl = 0
            agg_ul = 0
            with self.lock:
                tracked = [
                    (jid, j["gid"])
                    for j, jid in ((self.jobs[k], k) for k in self.jobs)
                    if j.get("gid") and j["status"] in ("resolving", "downloading", "queued", "paused")
                ]
                has_active_work = any(
                    j["status"] in ("resolving", "downloading", "queued")
                    for j in self.jobs.values()
                )

            if self.settings.get("alt_schedule_enabled"):
                self._check_bandwidth_schedule()

            if not tracked:
                # Zero active/paused transfers: check RSS occasionally and sleep efficiently (zero RPC wakeups!)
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
                        from kyoko.engine_parts.torrent_meta import extract_magnet_trackers
                        extra_tr = extract_magnet_trackers(src_uri)
                        base_tr = [t.strip() for t in (getattr(self, "trackers_csv", "") or "").split(",") if t.strip()]
                        merged_tr = ",".join(list(dict.fromkeys(extra_tr + base_tr))[:32])
                        if merged_tr:
                            self.engine.rpc("aria2.changeOption", [new_gid, {"bt-tracker": merged_tr}])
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

                if status == "active":
                    agg_dl += dl_spd
                    agg_ul += ul_spd

                trigger_complete = False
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

                    job["done_bytes"] = done_b
                    job["total_bytes"] = total_b
                    job["dl_speed"] = dl_spd if status == "active" else 0
                    job["ul_speed"] = ul_spd if status == "active" else 0
                    job["peers"] = peers
                    job["seeders"] = seeders
                    job["ratio"] = round(ul_b / done_b, 2) if done_b > 0 else 0.0
                    job["pct"] = (done_b / total_b * 100.0) if total_b > 0 else 0.0
                    job["eta"] = (
                        ((total_b - done_b) / dl_spd)
                        if (status == "active" and dl_spd > 0 and total_b > done_b)
                        else None
                    )

                    if status == "active":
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
                        job["status"] = "paused"
                        job["indeterminate"] = False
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
                        trigger_complete = True

                if error_snap is not None:
                    self._record_history(error_snap, "error")
                if trigger_complete:
                    self._on_job_download_complete(jid)

            with self.lock:
                for j in self.jobs.values():
                    if j["status"] in ("syncing_drive", "packaging"):
                        agg_dl += j["dl_speed"]
                self.speed_history.append(agg_dl)
                self.ul_history.append(agg_ul)
                if agg_dl > self.peak_agg_speed:
                    self.peak_agg_speed = agg_dl
                has_active_dl = any(j["status"] in ("downloading", "resolving") for j in self.jobs.values())
            if has_active_dl:
                self._auto_tune_peers()

            # Periodic RSS feed polling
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
        from kyoko.engine_parts.helpers import compute_auto_peer_opts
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
        self._persist_queue(force=True)
        if should_auto_drive:
            self.start_drive_sync(job_id)

    def snapshot(self):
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
                if st in ("resolving", "downloading", "syncing_drive", "packaging"):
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
                    "note": j["note"],
                    "note_level": j["note_level"],
                })

            session_bytes = sum(j["done_bytes"] for j in self.jobs.values())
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
                "storage_used": self._compute_storage_used(),
                "history_count": len(self.history),
                "drive_mounted": drive_ok,
                "drive_free": dr_free,
                "agg_dl": agg_dl,
                "agg_ul": agg_ul,
                "peak_dl": self.peak_agg_speed,
                "session_bytes": session_bytes,
                "active_cnt": active_cnt,
                "queued_cnt": queued_cnt,
                "done_cnt": done_cnt,
                "unsynced_cnt": unsynced_cnt,
                "sparkline": list(self.speed_history),
                "ul_sparkline": list(self.ul_history),
                "jobs": jobs_out,
            }

    def _compute_storage_used(self):
        now = time.time()
        if (now - self._last_storage_scan) < 60.0:
            return self._storage_used
        self._last_storage_scan = now
        from kyoko.engine_parts.helpers import scan_directory_size
        with self.lock:
            has_jobs = bool(self.jobs)
        total = scan_directory_size(CONFIG["WORK_DIR"], has_jobs)
        self._storage_used = total
        return total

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
        from kyoko.engine_parts.helpers import extract_job_info_hash
        return extract_job_info_hash(j)

    def _canonical_magnet(self, j):
        from kyoko.engine_parts.helpers import canonical_job_magnet
        return canonical_job_magnet(j)
