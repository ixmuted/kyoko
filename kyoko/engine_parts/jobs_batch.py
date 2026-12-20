# kyoko/engine_parts/jobs_batch.py — JobsBatchMixin for ParallelTorrentManager.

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
from kyoko.engine_parts.torrent_meta import extract_magnet_trackers, resolve_magnet_torrent_bytes


class JobsBatchMixin:
    def add_batch(self, raw_text="", uploaded_files=None, auto_drive=None, category="Default", tags=None, start_paused=False):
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
                raw_b64 = uf.get("b64") or uf.get("content_b64") or ""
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
            bt_csv = self.trackers_csv or ",".join(CONFIG.get("FALLBACK_TRACKERS") or [])
            opts = {"dir": job_dir, "bt-tracker": bt_csv}
            if seq_mode:
                opts["bt-prioritize-piece"] = "head=5M,tail=5M"
            if start_paused:
                opts["pause"] = "true"

            try:
                if kind == "uri":
                    src_uri = payload
                    meta_bytes = resolve_magnet_torrent_bytes(payload) if payload.lower().startswith("magnet:?") else None
                    if meta_bytes:
                        extra_tr = extract_magnet_trackers(payload)
                        if extra_tr:
                            merged_tr = list(dict.fromkeys(extra_tr + [x for x in bt_csv.split(",") if x]))
                            opts["bt-tracker"] = ",".join(merged_tr)
                        gid = self.engine.rpc("aria2.addTorrent", [base64.b64encode(meta_bytes).decode("ascii"), [], opts])
                    else:
                        gid = self.engine.rpc("aria2.addUri", [[payload], opts])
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
            self._record_history(job, "added")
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

    def pause_job(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job: return {"ok": False, "error": "Transfer not found."}
            if job["status"] == "paused": return {"ok": True}
            if job["status"] in ("complete", "error"): return {"ok": False, "error": "Transfer cannot be paused."}
            gid = job.get("gid")
        try:
            if gid:
                try: self.engine.rpc("aria2.forcePause", [gid])
                except Exception as e:
                    if "cannot be paused" not in str(e).lower() and "not found" not in str(e).lower(): raise
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id].update(status="paused", dl_speed=0, ul_speed=0, indeterminate=False)
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def resume_job(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job: return {"ok": False, "error": "Transfer not found."}
            if job["status"] in ("downloading", "resolving"): return {"ok": True}
            if job["status"] not in ("paused", "error"): return {"ok": False, "error": "Transfer cannot be resumed."}
            prev_status, gid = job["status"], job.get("gid")
            src_uri, job_dir = job.get("source_uri") or "", job.get("job_dir") or CONFIG["WORK_DIR"]
            seq_mode = self.sequential or bool(self.settings.get("first_last_piece"))

        def _readd_uri():
            os.makedirs(job_dir, exist_ok=True)
            opts = {"dir": job_dir, "bt-tracker": self.trackers_csv or ",".join(CONFIG.get("FALLBACK_TRACKERS") or [])}
            if seq_mode: opts["bt-prioritize-piece"] = "head=5M,tail=5M"
            new_gid = self.engine.rpc("aria2.addUri", [[src_uri], opts])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id].update(gid=new_gid, status="resolving", error="", indeterminate=True)

        def _unpause(g):
            self.engine.rpc("aria2.unpause", [g])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id].update(status="downloading", error="")

        try:
            if prev_status == "paused" and gid:
                try: _unpause(gid)
                except Exception:
                    if src_uri: _readd_uri()
                    else: raise
            elif src_uri:
                _readd_uri()
            elif gid:
                _unpause(gid)
            else:
                return {"ok": False, "error": "No source URI available to resume."}
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def pause_all(self):
        try:
            self.engine.rpc("aria2.forcePauseAll")
            with self.lock:
                for j in self.jobs.values():
                    if j.get("status") in ("resolving", "downloading", "queued", "seeding"):
                        j.update(status="paused", dl_speed=0, ul_speed=0, indeterminate=False)
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def resume_all(self):
        try:
            self.engine.rpc("aria2.unpauseAll")
            with self.lock:
                for j in self.jobs.values():
                    if j.get("status") == "paused": j["status"] = "downloading"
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
        prev_st = job.get("status")
        if prev_st not in ("complete", "error"):
            self._record_history(job, "removed")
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

