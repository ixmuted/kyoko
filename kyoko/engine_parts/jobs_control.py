# kyoko/engine_parts/jobs_control.py — JobsControlMixin for ParallelTorrentManager.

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


class JobsControlMixin:
    def force_start_job(self, job_id):
        """Force-start a queued or paused torrent, bypassing max_parallel."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            gid = job.get("gid")
            job["force_started"] = True
        if gid:
            try:
                self.engine.rpc("aria2.unpause", [gid])
                self.engine.rpc("aria2.changePosition", [gid, 0, "POS_SET"])
            except Exception as e:
                return {"ok": False, "error": str(e)}
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["status"] = "downloading"
                    self.jobs[job_id]["note"] = "Force started"
            self._log("info", f"Force started {self.jobs[job_id]['name']}")
            self._persist_queue(force=True)
            return {"ok": True}
        return {"ok": False, "error": "No active engine handle to force start."}

    def rename_job(self, job_id, new_name):
        from kyoko.guards import sanitize_display_name
        clean = sanitize_display_name(new_name)
        if not clean:
            return {"ok": False, "error": "Name cannot be empty."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            old = job["name"]
            job["name"] = clean
            job["custom_name"] = True
        self._log("info", f"Renamed '{old}' -> '{clean[:80]}'")
        self._persist_queue(force=True)
        return {"ok": True, "name": clean}

    def toggle_job_sequential(self, job_id, enabled=None):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            val = (not bool(job.get("sequential"))) if enabled is None else bool(enabled)
            job["sequential"] = val
            gid = job.get("gid")
        if gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {"bt-prioritize-piece": "head=2M,tail=2M" if val else ""}])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True, "sequential": val}

    def set_job_share_limits(self, job_id, seed_ratio=0.0, seed_time=0):
        try:
            ratio = max(0.0, float(seed_ratio or 0.0))
            stime = max(0, int(seed_time or 0))
        except Exception:
            return {"ok": False, "error": "Invalid share limit values."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            job["seed_ratio"] = ratio
            job["seed_time"] = stime
            gid = job.get("gid")
        if gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {
                    "seed-ratio": f"{ratio:.2f}",
                    "seed-time": str(stime),
                }])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True, "seed_ratio": ratio, "seed_time": stime}

    def recheck_job(self, job_id):
        """Re-verify local downloaded files against torrent piece hashes."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            src = job.get("source_uri") or ""
            jdir = job.get("job_dir") or ""
            old_gid = job.get("gid")
            if not src:
                return {"ok": False, "error": "Cannot recheck without original magnet/URI."}
        if old_gid:
            try:
                self.engine.rpc("aria2.forceRemove", [old_gid])
                self.engine.rpc("aria2.removeDownloadResult", [old_gid])
            except Exception:
                pass
        try:
            opts = {
                "dir": jdir,
                "check-integrity": "true",
                "continue": "true",
                "bt-tracker": self.trackers_csv,
            }
            new_gid = self.engine.rpc("aria2.addUri", [[src], opts])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["gid"] = new_gid
                    self.jobs[job_id]["status"] = "downloading"
                    self.jobs[job_id]["note"] = "Verifying piece integrity..."
                    self.jobs[job_id]["note_level"] = "info"
            self._log("info", f"Started integrity recheck for {job['name']}")
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def move_job_location(self, job_id, new_dir):
        target = os.path.abspath(os.path.expanduser(str(new_dir or "").strip()))
        if not target:
            return {"ok": False, "error": "Destination directory is required."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            if job["status"] not in ("complete", "paused", "error"):
                return {"ok": False, "error": "Pause or wait for completion before moving files."}
            old_dir = job.get("job_dir") or ""
            if not old_dir or not os.path.isdir(old_dir):
                return {"ok": False, "error": "Source directory does not exist on disk."}
        try:
            os.makedirs(target, exist_ok=True)
            dest_job_dir = os.path.join(target, os.path.basename(old_dir.rstrip(os.sep)))
            if os.path.abspath(dest_job_dir) == os.path.abspath(old_dir):
                return {"ok": True, "job_dir": old_dir}
            shutil.move(old_dir, dest_job_dir)
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["job_dir"] = dest_job_dir
                    self.jobs[job_id]["files"] = list_job_files(dest_job_dir)
            self._log("info", f"Moved {job['name']} to {dest_job_dir}")
            self._persist_queue(force=True)
            return {"ok": True, "job_dir": dest_job_dir}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def set_job_limits(self, job_id, dl_limit="0", ul_limit="0"):
        dl = str(dl_limit or "0").strip().upper()
        ul = str(ul_limit or "0").strip().upper()
        if not re.fullmatch(r"(0|\d+[KM])", dl) or not re.fullmatch(r"(0|\d+[KM])", ul):
            return {"ok": False, "error": "Use 0, 512K, 2M, 10M, etc."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            gid = job.get("gid")
            job["dl_limit"] = dl
            job["ul_limit"] = ul
        if gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {
                    "max-download-limit": dl,
                    "max-upload-limit": ul,
                }])
            except Exception as e:
                return {"ok": False, "error": str(e)}
        self._persist_queue(force=True)
        return {"ok": True, "dl_limit": dl, "ul_limit": ul}

    def set_job_meta(self, job_id, category=None, tags=None, sequential=None):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            gid = job.get("gid")
            if category is not None:
                c = str(category).strip() or "Default"
                job["category"] = c
                if c not in self.settings["categories"]:
                    self.settings["categories"].append(c)
                    save_settings(self.settings)
            if tags is not None:
                if isinstance(tags, str):
                    tags = [t.strip() for t in tags.split(",") if t.strip()]
                job["tags"] = list(dict.fromkeys(str(t).strip() for t in tags if str(t).strip()))
            if sequential is not None:
                job["sequential"] = bool(sequential)
        if sequential is not None and gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {
                    "bt-prioritize-piece": "head=5M,tail=5M" if sequential else "",
                }])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True}

    def add_trackers(self, job_id, trackers_text):
        if isinstance(trackers_text, (list, tuple)):
            trackers_text = "\n".join(str(x) for x in trackers_text)
        new_tr = [
            ln.strip()
            for ln in re.split(r"[\r\n,\s]+", trackers_text or "")
            if ln.strip().startswith(("udp://", "http://", "https://", "wss://"))
        ]
        if not new_tr:
            return {"ok": False, "error": "No valid tracker URLs provided."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("gid"):
                return {"ok": False, "error": "Active torrent required."}
            gid = job["gid"]
        merged = ",".join(dict.fromkeys(self.trackers + new_tr))
        try:
            self.engine.rpc("aria2.changeOption", [gid, {"bt-tracker": merged}])
            return {"ok": True, "added": len(new_tr)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def move_job(self, job_id, direction):
        with self.lock:
            keys = list(self.jobs.keys())
            if job_id not in keys:
                return {"ok": False}
            idx = keys.index(job_id)
            gid = self.jobs[job_id].get("gid")
            if direction == "up" and idx > 0:
                keys[idx - 1], keys[idx] = keys[idx], keys[idx - 1]
                self.jobs = OrderedDict((k, self.jobs[k]) for k in keys)
                delta = -1
            elif direction == "down" and idx < len(keys) - 1:
                keys[idx + 1], keys[idx] = keys[idx], keys[idx + 1]
                self.jobs = OrderedDict((k, self.jobs[k]) for k in keys)
                delta = 1
            else:
                return {"ok": True}
        if gid:
            try:
                self.engine.rpc("aria2.changePosition", [gid, delta, "POS_CUR"])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True}

    def force_reannounce_job(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("gid"):
                return {"ok": False, "error": "No active transfer handle."}
            gid = job["gid"]
        if hasattr(self.engine, "force_reannounce"):
            ok = bool(self.engine.force_reannounce(gid))
            if ok:
                self._log("info", f"Force reannounce sent for {job.get('name', job_id)}")
            return {"ok": ok, "error": None if ok else "Could not reannounce."}
        return {"ok": False, "error": "Force reannounce requires libtorrent engine."}

    def toggle_super_seeding(self, job_id, enabled=None):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("gid"):
                return {"ok": False, "error": "No active transfer handle."}
            gid = job["gid"]
            nxt = (not bool(job.get("super_seeding"))) if enabled is None else bool(enabled)
        if hasattr(self.engine, "set_super_seeding"):
            ok = bool(self.engine.set_super_seeding(gid, nxt))
            if ok:
                with self.lock:
                    if job_id in self.jobs:
                        self.jobs[job_id]["super_seeding"] = nxt
                self._log("info", f"Super-seeding {'ON' if nxt else 'OFF'} for {job.get('name', job_id)}")
            return {"ok": ok, "super_seeding": nxt, "error": None if ok else "Could not update super-seeding."}
        return {"ok": False, "error": "Super-seeding requires libtorrent engine."}

    def get_engine_stats(self):
        if hasattr(self.engine, "get_session_stats"):
            return {"ok": True, "stats": self.engine.get_session_stats()}
        return {"ok": True, "stats": {"engine": getattr(self.engine, "name", "aria2"), "handles": len(self.jobs)}}
