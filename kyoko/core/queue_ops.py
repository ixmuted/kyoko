"""Transfer queue manipulation: add, pause, resume, remove, recheck, files, trackers, and bulk actions."""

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


class QueueOpsMixin:
    """Transfer queue manipulation: add, pause, resume, remove, recheck, files, trackers, and bulk actions."""

    def add_batch(self, raw_text="", uploaded_files=None, auto_drive=None, category="Default", tags=None, start_paused=None):
        if start_paused is None:
            start_paused = bool(self.settings.get("start_paused", False))
        else:
            start_paused = bool(start_paused)
        if self.settings.get("privacy_mask_ip") and self.settings.get("privacy_kill_switch"):
            proxy_val = str(self.settings.get("tor_socks5_proxy") or "").strip()
            if not proxy_val:
                return {"ok": False, "added": 0, "error": "Proxy Kill-Switch active: configure a VPN/Tor SOCKS5 proxy URL in Settings before starting transfers."}
            try:
                import socket as _sock
                p_parsed = urllib.parse.urlparse(proxy_val if "://" in proxy_val else "socks5://" + proxy_val)
                p_host = p_parsed.hostname or ""
                p_port = p_parsed.port or 9050
                if not p_host:
                    return {"ok": False, "added": 0, "error": "Proxy Kill-Switch active: invalid proxy hostname."}
                with _sock.create_connection((p_host, p_port), timeout=1.5):
                    pass
            except Exception:
                return {"ok": False, "added": 0, "error": f"Proxy Kill-Switch blocked transfer: proxy {proxy_val} is unreachable."}
        """Queue magnets, info hashes, URLs, or .torrent files with deduplication."""
        uploaded_files = uploaded_files or []
        parsed_text, invalid_tokens = parse_batch_text_inputs(raw_text)

        items = list(parsed_text)
        seen_batch = {it[3] for it in items}
        for uf in uploaded_files:
            try:
                raw_b64 = uf.get("b64", "")
                if "," in raw_b64:
                    raw_b64 = raw_b64.split(",", 1)[1]
                raw_bytes = base64.b64decode(raw_b64)
                key = f"file:{hashlib.sha256(raw_bytes).hexdigest()}"
                if key not in seen_batch:
                    seen_batch.add(key)
                    items.append(("torrent_bytes", raw_bytes, uf.get("name", "uploaded.torrent"), key))
            except Exception:
                invalid_tokens.append(uf.get("name", "invalid.torrent"))

        if not items:
            err = "Provide at least one magnet URI, info hash, .torrent URL, or .torrent file."
            if invalid_tokens:
                err = f"Unrecognized input: {', '.join(invalid_tokens[:3])}"
            return {"ok": False, "error": err}

        if auto_drive is not None:
            with self.lock:
                self.auto_drive = bool(auto_drive)

        clean_cat = str(category or "Default").strip() or "Default"
        clean_tags = [str(t).strip() for t in (tags or []) if str(t).strip()]

        with self.lock:
            existing_keys = {
                j.get("dedupe_key")
                for j in self.jobs.values()
                if j.get("dedupe_key") and j["status"] != "error"
            }
            seq_mode = self.sequential or bool(self.settings.get("first_last_piece"))

        hist_dedupe_map = {}
        if self.settings.get("dedupe_downloads", True):
            for _he in (load_history() or []):
                _hmag = _he.get("magnet") or ""
                _hkey = canonical_uri_key(_hmag) if _hmag else ""
                _hpath = _he.get("save_path") or ""
                if _hkey and _hpath and os.path.exists(_hpath):
                    hist_dedupe_map[_hkey] = (_he.get("name") or os.path.basename(_hpath), _hpath)

        added = 0
        duplicates = []
        errors = []

        for kind, payload, label, dkey in items:
            if dkey in hist_dedupe_map and self.settings.get("dedupe_downloads", True):
                ex_name, ex_path = hist_dedupe_map[dkey]
                duplicates.append(f"{ex_name} (already on disk: {ex_path})")
                continue
            if dkey in existing_keys:
                duplicates.append(label)
                continue

            job_id = uuid.uuid4().hex[:8]
            job_dir = os.path.join(CONFIG["WORK_DIR"], f"job_{job_id}")
            os.makedirs(job_dir, exist_ok=True)
            opts = {"dir": job_dir, "bt-tracker": self.trackers_csv}
            if seq_mode:
                opts["bt-prioritize-piece"] = "head=5M,tail=5M"
            if start_paused:
                opts["pause"] = "true"

            try:
                if kind == "uri":
                    gid = self.engine.rpc("aria2.addUri", [[payload], opts])
                    src_uri = payload
                else:
                    b64 = base64.b64encode(payload).decode("ascii")
                    gid = self.engine.rpc("aria2.addTorrent", [b64, [], opts])
                    src_uri = ""
            except Exception as e:
                shutil.rmtree(job_dir, ignore_errors=True)
                errors.append(f"{label}: {e}")
                continue

            job = {
                "id": job_id,
                "gid": gid,
                "source_uri": src_uri,
                "dedupe_key": dkey,
                "job_dir": job_dir,
                "name": label,
                "category": clean_cat,
                "tags": list(clean_tags),
                "status": "paused" if start_paused else "resolving",
                "done_bytes": 0,
                "total_bytes": 0,
                "pct": 0.0,
                "dl_speed": 0,
                "ul_speed": 0,
                "dl_limit": "0",
                "ul_limit": "0",
                "sequential": seq_mode,
                "peers": 0,
                "seeders": 0,
                "ratio": 0.0,
                "eta": None,
                "indeterminate": not start_paused,
                "disk_checked": False,
                "files": [],
                "zip_path": None,
                "zip_just_ready": False,
                "drive_path": None,
                "note": "Paused on add." if start_paused else "Connecting to DHT and trackers...",
                "note_level": "warn" if start_paused else "info",
                "io_cancel": threading.Event(),
                "created_at": time.time(),
            }
            with self.lock:
                self.jobs[job_id] = job
                existing_keys.add(dkey)
            added += 1

        if added:
            self._persist_queue(force=True)

        warn_parts = []
        if duplicates:
            warn_parts.append(f"Skipped {len(duplicates)} duplicate(s)")
        if invalid_tokens:
            warn_parts.append(f"Skipped invalid input: {', '.join(invalid_tokens[:2])}")
        if errors:
            warn_parts.append("; ".join(errors[:2]))

        return {
            "ok": added > 0,
            "added": added,
            "duplicates": len(duplicates),
            "warning": " | ".join(warn_parts) if warn_parts else None,
            "error": None if added > 0 else (" | ".join(warn_parts) or "Could not queue torrent."),
        }

    def get_job_details(self, job_id):
        """Return live aria2 file list (for selective picking), connected peers, and trackers."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            gid = job.get("gid")
            base_info = {
                "id": job["id"],
                "name": job["name"],
                "status": job["status"],
                "category": job.get("category", "Default"),
                "tags": list(job.get("tags") or []),
                "dl_limit": job.get("dl_limit", "0"),
                "ul_limit": job.get("ul_limit", "0"),
                "sequential": bool(job.get("sequential", False)),
                "source_uri": job.get("source_uri") or "",
                "job_dir": job.get("job_dir") or "",
            }

        files_out = []
        peers_out = []
        trackers_out = []

        if gid:
            try:
                afiles = self.engine.rpc("aria2.getFiles", [gid]) or []
                for f in afiles:
                    length = int(f.get("length", 0))
                    done = int(f.get("completedLength", 0))
                    full_p = f.get("path", "")
                    rel = os.path.relpath(full_p, base_info["job_dir"]) if (full_p and base_info["job_dir"]) else os.path.basename(full_p)
                    files_out.append({
                        "index": int(f.get("index", 1)),
                        "rel": rel,
                        "full": full_p,
                        "size": length,
                        "done": done,
                        "pct": round((done / length * 100.0), 1) if length > 0 else 0.0,
                        "selected": str(f.get("selected", "true")).lower() == "true",
                    })
            except Exception:
                pass

            try:
                apeers = self.engine.rpc("aria2.getPeers", [gid]) or []
                for p in apeers[:60]:
                    peers_out.append({
                        "ip": p.get("ip", ""),
                        "port": p.get("port", ""),
                        "dl_speed": int(p.get("downloadSpeed", 0)),
                        "ul_speed": int(p.get("uploadSpeed", 0)),
                        "seeder": str(p.get("seeder", "false")).lower() == "true",
                    })
            except Exception:
                pass

            try:
                st = self.engine.rpc("aria2.tellStatus", [gid]) or {}
                bt = st.get("bittorrent") or {}
                for tier in bt.get("announceList") or []:
                    for tr in tier:
                        if tr not in trackers_out:
                            trackers_out.append(tr)
            except Exception:
                pass

        if not files_out:
            with self.lock:
                job = self.jobs.get(job_id)
                if job and job.get("files"):
                    for idx, f in enumerate(job["files"], 1):
                        files_out.append({
                            "index": idx,
                            "rel": f["rel"],
                            "full": f["full"],
                            "size": f["size"],
                            "done": f["size"],
                            "pct": 100.0,
                            "selected": True,
                        })

        pieces_map = []
        num_pieces = 0
        piece_length = 0
        source_uri = ""
        with self.lock:
            jref = self.jobs.get(job_id)
            if jref:
                source_uri = jref.get("source_uri") or ""
                base_info["seed_ratio"] = jref.get("seed_ratio", 0.0)
                base_info["seed_time"] = jref.get("seed_time", 0)
                base_info["job_dir"] = jref.get("job_dir", "")
                base_info["source_uri"] = source_uri
        if gid:
            try:
                st_p = self.engine.rpc("aria2.tellStatus", [gid, ["bitfield", "numPieces", "pieceLength"]]) or {}
                bf = st_p.get("bitfield") or ""
                num_pieces = int(st_p.get("numPieces", 0) or 0)
                piece_length = int(st_p.get("pieceLength", 0) or 0)
                if bf and num_pieces > 0:
                    bits = []
                    for ch in bf:
                        v = int(ch, 16)
                        bits.extend([(v >> 3) & 1, (v >> 2) & 1, (v >> 1) & 1, v & 1])
                    bits = bits[:num_pieces]
                    buckets = min(120, num_pieces)
                    for bi in range(buckets):
                        s = int(bi * num_pieces / buckets)
                        e = max(s + 1, int((bi + 1) * num_pieces / buckets))
                        seg = bits[s:e]
                        pieces_map.append(round(sum(seg) / len(seg), 2) if seg else 0.0)
            except Exception:
                pass
        elif base_info.get("status") == "complete":
            pieces_map = [1.0] * 60

        return {
            "ok": True,
            "job": base_info,
            "files": files_out,
            "peers": peers_out,
            "trackers": trackers_out,
            "pieces": pieces_map,
            "num_pieces": num_pieces,
            "piece_length": piece_length,
        }

    def select_files(self, job_id, indices):
        """Select specific 1-based file indices to download inside a torrent."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("gid"):
                return {"ok": False, "error": "Active torrent required for file selection."}
            gid = job["gid"]

        clean = sorted({int(i) for i in (indices or []) if int(i) >= 1})
        if not clean:
            return {"ok": False, "error": "Select at least one file."}
        spec = ",".join(str(i) for i in clean)
        try:
            self.engine.rpc("aria2.changeOption", [gid, {"select-file": spec}])
            return {"ok": True, "selected": clean}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def open_in_folder(self, path=None, job_id=None):
        """Safely reveal a downloaded file/folder in the OS file manager and return verified path info."""
        target = str(path or "").strip()
        if not target and job_id:
            with self.lock:
                j = self.jobs.get(job_id)
                if j:
                    target = j.get("save_path") or j.get("save_dir") or ""
        if not target:
            target = CONFIG["WORK_DIR"]
        real_t = os.path.realpath(os.path.expanduser(target))
        work_root = os.path.realpath(CONFIG["WORK_DIR"])
        home_root = os.path.realpath(os.path.expanduser("~"))
        if not (real_t.startswith(work_root) or real_t.startswith(home_root)):
            return {"ok": False, "error": "Path outside permitted directories."}
        folder = real_t if os.path.isdir(real_t) else os.path.dirname(real_t)
        opened = False
        if os.path.isdir(folder):
            try:
                if sys.platform.startswith("linux") and shutil.which("xdg-open"):
                    subprocess.Popen(["xdg-open", folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    opened = True
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    opened = True
                elif os.name == "nt":
                    os.startfile(folder)  # type: ignore
                    opened = True
            except Exception:
                opened = False
        dl_url = ""
        if os.path.isfile(real_t):
            b64p = base64.urlsafe_b64encode(real_t.encode("utf-8")).decode("ascii").rstrip("=")
            dl_url = f"/download?p={b64p}"
        return {"ok": True, "path": real_t, "folder": folder, "exists": os.path.exists(real_t), "opened": opened, "download_url": dl_url}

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

    def bulk_action(self, sub_action, job_ids, category=None, delete_files=True):
        ids = [str(i) for i in (job_ids or []) if i]
        if not ids:
            return {"ok": False, "error": "No transfers selected."}
        done = 0
        for jid in ids:
            if sub_action == "pause":
                if self.pause_job(jid).get("ok"): done += 1
            elif sub_action == "resume":
                if self.resume_job(jid).get("ok"): done += 1
            elif sub_action == "remove":
                if self.remove_job(jid, delete_files=delete_files).get("ok"): done += 1
            elif sub_action == "category" and category:
                if self.set_job_meta(jid, category=category).get("ok"): done += 1
        self._log("info", f"Bulk {sub_action} applied to {done} transfer(s)")
        return {"ok": True, "count": done}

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
        clean = str(new_name or "").strip()
        if not clean:
            return {"ok": False, "error": "Name cannot be empty."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            old = job["name"]
            job["name"] = clean[:180]
            job["custom_name"] = True
        self._log("info", f"Renamed '{old}' -> '{clean[:80]}'")
        self._persist_queue(force=True)
        return {"ok": True, "name": clean[:180]}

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

    def pause_job(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or job["status"] not in ("resolving", "downloading", "queued"):
                return {"ok": False}
            gid = job["gid"]
        try:
            self.engine.rpc("aria2.forcePause", [gid])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["status"] = "paused"
                    self.jobs[job_id]["dl_speed"] = 0
                    self.jobs[job_id]["ul_speed"] = 0
                    self.jobs[job_id]["indeterminate"] = False
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def resume_job(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or job["status"] != "paused":
                return {"ok": False}
            gid = job["gid"]
        try:
            self.engine.rpc("aria2.unpause", [gid])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["status"] = "downloading"
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def pause_all(self):
        try:
            self.engine.rpc("aria2.forcePauseAll")
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def resume_all(self):
        try:
            self.engine.rpc("aria2.unpauseAll")
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def remove_job(self, job_id, delete_files=True):
        with self.lock:
            job = self.jobs.pop(job_id, None)
        if not job:
            return {"ok": False}

        job["io_cancel"].set()
        gid = job.get("gid")
        if gid:
            for m in ("aria2.forceRemove", "aria2.removeDownloadResult"):
                try:
                    self.engine.rpc(m, [gid])
                except Exception:
                    pass

        if delete_files:
            if job.get("zip_path") and os.path.exists(job["zip_path"]):
                try:
                    os.remove(job["zip_path"])
                except OSError:
                    pass
            if job.get("job_dir"):
                shutil.rmtree(job["job_dir"], ignore_errors=True)
        self._persist_queue(force=True)
        return {"ok": True}

    def clear_finished(self):
        with self.lock:
            targets = [
                jid for jid, j in self.jobs.items()
                if j["status"] in ("complete", "error")
            ]
        for jid in targets:
            self.remove_job(jid)
        return {"ok": True, "removed": len(targets)}

    def sync_all_unsynced(self):
        if not is_drive_mounted():
            return {"ok": False, "started": 0, "error": "Google Drive is not connected."}
        with self.lock:
            targets = [
                jid for jid, j in self.jobs.items()
                if j["status"] == "complete" and j["files"] and not j.get("drive_path")
            ]
        started = 0
        for jid in targets:
            if self.start_drive_sync(jid).get("ok"):
                started += 1
        return {"ok": True, "started": started}

