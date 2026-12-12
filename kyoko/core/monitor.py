"""Queue persistence, restoration, background telemetry monitor loop, and state snapshots."""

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


class MonitorMixin:
    """Queue persistence, restoration, background telemetry monitor loop, and state snapshots."""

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
            cat = rec.get("category") or "Default"
            tags = list(rec.get("tags") or [])

            if st == "complete" and os.path.isdir(jdir):
                files_list = list_job_files(jdir)
                if not files_list:
                    continue
                total_b = sum(f["size"] for f in files_list)
                self.jobs[jid] = {
                    "id": jid,
                    "gid": None,
                    "source_uri": src_uri,
                    "dedupe_key": rec.get("dedupe_key") or f"restored:{jid}",
                    "job_dir": jdir,
                    "name": rec.get("name") or os.path.basename(files_list[0]["rel"]),
                    "category": self._auto_category_for(label, cat),
                    "tags": tags,
                    "status": "complete",
                    "done_bytes": total_b,
                    "total_bytes": total_b,
                    "pct": 100.0,
                    "dl_speed": 0,
                    "ul_speed": 0,
                    "dl_limit": rec.get("dl_limit", "0"),
                    "ul_limit": rec.get("ul_limit", "0"),
                    "sequential": bool(rec.get("sequential", False)),
                    "peers": 0,
                    "seeders": 0,
                    "ratio": 0.0,
                    "eta": 0,
                    "indeterminate": False,
                    "disk_checked": True,
                    "files": files_list,
                    "zip_path": rec.get("zip_path") if (rec.get("zip_path") and os.path.isfile(rec.get("zip_path"))) else None,
                    "zip_just_ready": False,
                    "drive_path": rec.get("drive_path"),
                    "note": f"Restored from session ({fmt_bytes(total_b)})",
                    "note_level": "ok",
                    "io_cancel": threading.Event(),
                    "created_at": rec.get("created_at", time.time()),
                }
            elif st in ("resolving", "downloading", "queued", "paused") and src_uri:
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
                    gid = self.engine.rpc("aria2.addUri", [[src_uri], opts])
                except Exception:
                    continue
                self.jobs[jid] = {
                    "id": jid,
                    "gid": gid,
                    "source_uri": src_uri,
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

    def _monitor_loop(self):
        while not self.stop_event.is_set():
            agg_dl = 0
            agg_ul = 0
            with self.lock:
                tracked = [
                    (jid, j["gid"])
                    for jid, j in self.jobs.items()
                    if j.get("gid") and j["status"] in ("resolving", "downloading", "queued", "paused")
                ]

            self._check_bandwidth_schedule()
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
                with self.lock:
                    job = self.jobs.get(jid)
                    if not job:
                        continue

                    if bt_info.get("name") and not job.get("custom_name"):
                        job["name"] = bt_info["name"]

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
                    elif status == "complete":
                        trigger_complete = True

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

            # Periodic RSS feed polling
            poll_sec = max(60, int(self.settings.get("rss_poll_minutes", 15)) * 60)
            if self.settings.get("rss_feeds") and (time.time() - self._last_rss_poll) >= poll_sec:
                self._last_rss_poll = time.time()
                self.io_pool.submit(self.poll_rss_feeds)

            self._persist_queue(force=False)
            time.sleep(CONFIG["MONITOR_INTERVAL_SEC"])

    def _on_job_download_complete(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            job_dir = job["job_dir"]

        files_list = list_job_files(job_dir)
        total_b = sum(f["size"] for f in files_list)
        should_auto_drive = False

        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            if not files_list:
                job["status"] = "error"
                job["indeterminate"] = False
                job["note"] = "Completed without output files."
                job["note_level"] = "err"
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

