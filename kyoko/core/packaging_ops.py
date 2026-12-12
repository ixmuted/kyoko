"""Storage calculation, ZIP packaging, Google Drive sync, and SHA-512 safety scanning."""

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


class PackagingOpsMixin:
    """Storage calculation, ZIP packaging, Google Drive sync, and SHA-512 safety scanning."""

    def _compute_storage_used(self):
        now = time.time()
        if (now - self._last_storage_scan) < 12.0:
            return self._storage_used
        self._last_storage_scan = now
        total = 0
        try:
            root = CONFIG["WORK_DIR"]
            if os.path.isdir(root):
                for dp, _, fns in os.walk(root):
                    for fn in fns:
                        try:
                            total += os.path.getsize(os.path.join(dp, fn))
                        except Exception:
                            pass
        except Exception:
            pass
        self._storage_used = total
        return total

    def start_drive_sync(self, job_id, selected_path=None):
        if not IN_COLAB:
            return {"ok": False, "error": "Google Drive integration is available in Google Colab."}
        if not is_drive_mounted():
            return {"ok": False, "error": "Google Drive is not connected."}

        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job["files"]:
                return {"ok": False, "error": "No completed files found."}
            if job["status"] in ("syncing_drive", "packaging"):
                return {"ok": False, "error": "Item is already being processed."}

            if selected_path and selected_path != "__ALL__":
                target_files = [f for f in job["files"] if f["full"] == selected_path]
                if not target_files:
                    return {"ok": False, "error": "Selected file not found."}
            else:
                target_files = list(job["files"])

            job["status"] = "syncing_drive"
            job["pct"] = 0.0
            job["dl_speed"] = 0
            job["io_cancel"].clear()
            job["note"] = f"Uploading {len(target_files)} file(s) to {CONFIG['DRIVE_SUBDIR']}..."
            job["note_level"] = "info"

        self.io_pool.submit(self._drive_sync_worker, job_id, target_files)
        return {"ok": True}

    def _drive_sync_worker(self, job_id, files_list):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            t_name = job["name"]
            cancel_ev = job["io_cancel"]

        total_bytes = sum(f["size"] for f in files_list)
        drive_root = os.path.join(CONFIG["DRIVE_MOUNT"], CONFIG["DRIVE_SUBDIR"])

        try:
            os.makedirs(drive_root, exist_ok=True)
            dr_free = get_free_space(drive_root)
            if dr_free and total_bytes > dr_free - (50 * 1024 * 1024):
                raise RuntimeError(f"Insufficient Drive storage ({fmt_bytes(total_bytes)} required, {fmt_bytes(dr_free)} available).")

            is_single = len(files_list) == 1
            safe_root = sanitize_filename(t_name)
            target_base = drive_root if is_single else os.path.join(drive_root, safe_root)
            os.makedirs(target_base, exist_ok=True)

            copied = 0
            t0 = time.time()
            last_upd = 0.0
            final_dest = target_base

            for f in files_list:
                if is_single:
                    dst_path = os.path.join(drive_root, sanitize_filename(os.path.basename(f["full"])))
                    final_dest = dst_path
                else:
                    parts = [sanitize_filename(p) for p in f["rel"].split(os.sep)]
                    dst_path = os.path.join(target_base, *parts)
                    os.makedirs(os.path.dirname(dst_path), exist_ok=True)

                with open(f["full"], "rb") as src, open(dst_path, "wb") as dst:
                    while True:
                        if cancel_ev.is_set():
                            raise InterruptedError("Drive upload cancelled.")
                        buf = src.read(CONFIG["COPY_CHUNK_BYTES"])
                        if not buf:
                            break
                        dst.write(buf)
                        copied += len(buf)
                        now = time.time()
                        if now - last_upd >= 0.25 or copied == total_bytes:
                            spd = copied / max(now - t0, 0.01)
                            eta = (total_bytes - copied) / spd if spd > 0 else 0
                            with self.lock:
                                if job_id in self.jobs:
                                    j = self.jobs[job_id]
                                    j["done_bytes"] = copied
                                    j["total_bytes"] = total_bytes
                                    j["pct"] = (copied / total_bytes * 100.0) if total_bytes else 100.0
                                    j["dl_speed"] = int(spd)
                                    j["eta"] = eta
                            last_upd = now

            rel_drive = final_dest.replace(CONFIG["DRIVE_MOUNT"] + "/", "")
            with self.lock:
                if job_id in self.jobs:
                    j = self.jobs[job_id]
                    j["status"] = "complete"
                    j["pct"] = 100.0
                    j["done_bytes"] = sum(x["size"] for x in j["files"])
                    j["total_bytes"] = j["done_bytes"]
                    j["dl_speed"] = 0
                    j["eta"] = 0
                    j["drive_path"] = rel_drive
                    j["note"] = f"Uploaded to Drive: {rel_drive}"
                    j["note_level"] = "ok"
            self._persist_queue(force=True)
        except Exception as e:
            with self.lock:
                if job_id in self.jobs:
                    j = self.jobs[job_id]
                    j["status"] = "complete"
                    j["pct"] = 100.0
                    j["dl_speed"] = 0
                    j["note"] = f"Drive upload failed: {e}"
                    j["note_level"] = "err"

    def prepare_zip(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job["files"]:
                return {"ok": False, "error": "No files available to archive."}
            if job.get("zip_path") and os.path.exists(job["zip_path"]):
                return {"ok": True, "ready": True, "path": job["zip_path"]}
            if job["status"] in ("syncing_drive", "packaging"):
                return {"ok": False, "error": "Archive is already being prepared."}

            total_bytes = sum(f["size"] for f in job["files"])
            vm_free = get_free_space(CONFIG["WORK_DIR"])
            if total_bytes > vm_free - CONFIG["DISK_RESERVE_BYTES"]:
                return {
                    "ok": False,
                    "error": f"Insufficient storage for ZIP ({fmt_bytes(total_bytes)} required, {fmt_bytes(vm_free)} available).",
                }

            job["status"] = "packaging"
            job["pct"] = 0.0
            job["dl_speed"] = 0
            job["zip_just_ready"] = False
            job["io_cancel"].clear()
            job["note"] = "Creating uncompressed Zip64 archive..."
            job["note_level"] = "info"

        self.io_pool.submit(self._zip_worker, job_id)
        return {"ok": True, "ready": False}

    def _zip_worker(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            files_list = list(job["files"])
            t_name = job["name"]
            cancel_ev = job["io_cancel"]

        total_bytes = sum(f["size"] for f in files_list)
        zip_path = os.path.join(CONFIG["WORK_DIR"], f"{sanitize_filename(t_name)}_{job_id}.zip")

        try:
            written = 0
            t0 = time.time()
            last_upd = 0.0
            with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_STORED, allowZip64=True) as zf:
                for f in files_list:
                    zinfo = zipfile.ZipInfo(f["rel"])
                    zinfo.compress_type = zipfile.ZIP_STORED
                    with open(f["full"], "rb") as src, zf.open(zinfo, mode="w", force_zip64=True) as dst:
                        while True:
                            if cancel_ev.is_set():
                                raise InterruptedError("Archiving cancelled.")
                            buf = src.read(CONFIG["COPY_CHUNK_BYTES"])
                            if not buf:
                                break
                            dst.write(buf)
                            written += len(buf)
                            now = time.time()
                            if now - last_upd >= 0.25 or written == total_bytes:
                                spd = written / max(now - t0, 0.01)
                                with self.lock:
                                    if job_id in self.jobs:
                                        j = self.jobs[job_id]
                                        j["done_bytes"] = written
                                        j["total_bytes"] = total_bytes
                                        j["pct"] = (written / total_bytes * 100.0) if total_bytes else 100.0
                                        j["dl_speed"] = int(spd)
                                last_upd = now

            with self.lock:
                if job_id in self.jobs:
                    j = self.jobs[job_id]
                    j["status"] = "complete"
                    j["pct"] = 100.0
                    j["done_bytes"] = total_bytes
                    j["dl_speed"] = 0
                    j["zip_path"] = zip_path
                    j["zip_just_ready"] = True
                    j["note"] = "ZIP archive ready — starting download."
                    j["note_level"] = "ok"
        except Exception as e:
            if os.path.exists(zip_path):
                try:
                    os.remove(zip_path)
                except OSError:
                    pass
            with self.lock:
                if job_id in self.jobs:
                    j = self.jobs[job_id]
                    j["status"] = "complete"
                    j["pct"] = 100.0
                    j["dl_speed"] = 0
                    j["note"] = f"Archive error: {e}"
                    j["note_level"] = "err"

    def consume_zip_ready(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("zip_just_ready"):
                return None
            job["zip_just_ready"] = False
            return job.get("zip_path")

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

