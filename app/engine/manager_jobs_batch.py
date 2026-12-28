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
import time
import uuid
import shutil
import base64
import hashlib
import threading

from app.core.security import validate_safe_external_url
from app.core.config import (
    CONFIG,
    parse_batch_text_inputs,
    has_real_payload_files,
    load_history,
)
from app.engine.helpers import extract_magnet_trackers
from app.engine.helpers import (
    check_proxy_kill_switch,
    collect_history_dedupe_map,
    curated_trackers_csv,
    upgrade_magnet_metadata_async,
)

class JobsBatchMixin:
    def _wake_monitor(self):
        ev = getattr(self, "_wake_event", None)
        if ev is not None:
            ev.set()

    def _curated_trackers(self, extra=None, limit=32):
        return curated_trackers_csv(self.trackers_csv, extra=extra, limit=limit)

    def _upgrade_magnet_metadata_async(self, job_id, uri, opts):
        return upgrade_magnet_metadata_async(self, job_id, uri, opts)

    def add_batch(self, raw_text="", uploaded_files=None, auto_drive=None, category="Default", tags=None, start_paused=False, allow_local_paths=False):
        """Queue magnets, info hashes, URLs, or .torrent files with smart deduplication."""
        ks_err = check_proxy_kill_switch(self.settings)
        if ks_err:
            return ks_err
        from app.core.guards import MAX_ACTIVE_JOBS, MAX_BATCH_FILES, MAX_TEXTAREA_CHARS, MAX_TORRENT_FILE_BYTES
        uploaded_files = uploaded_files or []
        if len(str(raw_text or "")) > MAX_TEXTAREA_CHARS * 4:
            return {"ok": False, "error": "Input batch is too large."}
        if len(uploaded_files) > MAX_BATCH_FILES:
            return {"ok": False, "error": f"Too many files in one batch (max {MAX_BATCH_FILES})."}
        with self.lock:
            if len(self.jobs) >= MAX_ACTIVE_JOBS:
                return {"ok": False, "error": f"Active queue limit reached ({MAX_ACTIVE_JOBS} transfers). Remove finished items first."}
        parsed_text, invalid_tokens = parse_batch_text_inputs(raw_text, allow_local_paths=bool(allow_local_paths))

        items = list(parsed_text)
        seen_batch = {it[3] for it in items}
        for uf in uploaded_files:
            try:
                raw_b64 = uf.get("b64") or uf.get("content_b64") or ""
                if "," in raw_b64:
                    raw_b64 = raw_b64.split(",", 1)[1]
                if len(raw_b64) > (MAX_TORRENT_FILE_BYTES * 4 // 3) + 64:
                    invalid_tokens.append(uf.get("name", "oversized.torrent"))
                    continue
                raw_bytes = base64.b64decode(raw_b64)
                if len(raw_bytes) > MAX_TORRENT_FILE_BYTES:
                    invalid_tokens.append(uf.get("name", "oversized.torrent"))
                    continue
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

        dedupe_on = bool(self.settings.get("dedupe_downloads", True))
        with self.lock:
            existing_keys = {}
            stale_completed = []
            for jid_ex, j in self.jobs.items():
                dk = j.get("dedupe_key")
                if not dk or j["status"] == "error":
                    continue
                if j["status"] in ("complete", "seeding") and not has_real_payload_files(j.get("job_dir")):
                    stale_completed.append(jid_ex)
                    continue
                existing_keys[dk] = j.get("name") or dk
            for sj in stale_completed:
                self.jobs.pop(sj, None)
            seq_mode = self.sequential or bool(self.settings.get("first_last_piece"))

        hist_dedupe_map = collect_history_dedupe_map(load_history() or []) if dedupe_on else {}

        low_bat, bat_pct, min_bat = self._low_battery_state()
        webrtc_paused = str(self.settings.get("torrent_engine_mode") or "auto").strip().lower() == "webtorrent"
        bat_paused = bool(low_bat and not start_paused and not webrtc_paused)
        eff_paused = bool(start_paused or bat_paused or webrtc_paused)

        added = 0
        duplicates = []
        errors = []

        for kind, payload, label, dkey in items:
            if dedupe_on and dkey in hist_dedupe_map:
                ex_name, ex_path = hist_dedupe_map[dkey]
                duplicates.append(f"{ex_name} (already on disk)")
                continue
            if dkey in existing_keys:
                duplicates.append(f"{label} (already in queue)")
                continue

            job_id = uuid.uuid4().hex[:8]
            job_dir = _make_torrent_job_dir(CONFIG["WORK_DIR"], label, job_id)
            os.makedirs(job_dir, exist_ok=True)
            extra_tr = extract_magnet_trackers(payload) if (kind == "uri" and payload.lower().startswith("magnet:?")) else []
            opts = {"dir": job_dir, "bt-tracker": self._curated_trackers(extra=extra_tr)}
            _dl_ul = self._effective_download_ul_limit()
            if _dl_ul and _dl_ul != "0":
                opts["max-upload-limit"] = _dl_ul
            if seq_mode:
                opts["bt-prioritize-piece"] = "head=5M,tail=5M"
            if eff_paused:
                opts["pause"] = "true"

            torrent_path = ""
            try:
                if kind == "uri":
                    src_uri = payload
                    if str(payload).lower().startswith(("http://", "https://")):
                        ok_u, clean_u, err_u = validate_safe_external_url(payload)
                        if not ok_u:
                            raise ValueError(err_u or "Blocked external URL (SSRF protection).")
                        payload = clean_u
                    gid = self.engine.rpc("aria2.addUri", [[payload], opts])
                else:
                    tdir = CONFIG.get("TORRENTS_DIR") or os.path.join(CONFIG["STATE_DIR"], "engine", "torrents")
                    os.makedirs(tdir, exist_ok=True)
                    torrent_path = os.path.join(tdir, f"job_{job_id}.torrent")
                    with open(torrent_path, "wb") as _tf: _tf.write(payload)
                    b64 = base64.b64encode(payload).decode("ascii")
                    gid = self.engine.rpc("aria2.addTorrent", [b64, [], opts])
                    src_uri = ""
            except Exception as e:
                if torrent_path and os.path.isfile(torrent_path):
                    try: os.remove(torrent_path)
                    except OSError: pass
                shutil.rmtree(job_dir, ignore_errors=True)
                errors.append(f"{label}: {e}")
                continue

            job = {
                "id": job_id,
                "gid": gid,
                "source_uri": src_uri,
                "torrent_path": torrent_path,
                "dedupe_key": dkey,
                "job_dir": job_dir,
                "name": label,
                "category": clean_cat,
                "tags": list(clean_tags),
                "status": "paused" if eff_paused else "resolving",
                "paused_by_battery": bat_paused,
                "battery_override": False,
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
                "indeterminate": not eff_paused,
                "disk_checked": False,
                "files": [],
                "zip_path": None,
                "zip_just_ready": False,
                "drive_path": None,
                "note": (
                    "Waiting: WebRTC mode is enabled — switch to Normal or Auto engine to start."
                    if webrtc_paused
                    else (
                        f"Queued (paused): low battery ({bat_pct}% <= {min_bat}%)"
                        if bat_paused
                        else ("Paused on add." if start_paused else "Connecting to DHT and trackers...")
                    )
                ),
                "note_level": "warn" if eff_paused else "info",
                "io_cancel": threading.Event(),
                "created_at": time.time(),
            }
            with self.lock:
                self.jobs[job_id] = job
                existing_keys[dkey] = label
            self._record_history(job, "added")
            if kind == "uri" and not eff_paused and payload.lower().startswith("magnet:?"):
                pool = getattr(self, "io_pool", None)
                if pool is not None:
                    try:
                        pool.submit(self._upgrade_magnet_metadata_async, job_id, payload, dict(opts))
                    except Exception:
                        pass
            added += 1

        if added:
            self._persist_queue(force=True)
            self._wake_monitor()

        warn_parts = []
        if added and webrtc_paused:
            warn_parts.append("Queued in Waiting (WebRTC mode is enabled) — switch to Normal or Auto engine to start.")
        if added and bat_paused:
            warn_parts.append(f"Queued paused (low battery {bat_pct}% <= {min_bat}%) — will start when charged.")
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
            "queued_paused_low_battery": bool(added and bat_paused),
            "queued_paused_webrtc": bool(added and webrtc_paused),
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

    def bulk_action(self, sub_action, job_ids, category=None, delete_files=True, force_battery=False, force_malware=False):
        ids = [str(i) for i in (job_ids or []) if i]
        if not ids:
            return {"ok": False, "error": "No transfers selected."}
        if sub_action == "resume":
            if str(self.settings.get("torrent_engine_mode") or "auto").strip().lower() == "webtorrent":
                return {"ok": False, "webrtc_blocked": True, "error": "WebRTC mode is enabled — switch to Normal or Auto engine mode to resume local transfers."}
            if not force_malware:
                with self.lock:
                    _mw_jobs = [self.jobs[i] for i in ids if i in self.jobs and self.jobs[i].get("malware_detected")]
                if _mw_jobs:
                    _mw_reason = _mw_jobs[0].get("malware_reason") or "Suspicious or executable file detected"
                    return {
                        "ok": False,
                        "needs_malware_confirm": True,
                        "malware_reason": f"{len(_mw_jobs)} selected transfer(s) flagged: {_mw_reason}",
                        "error": f"Malware detected on {len(_mw_jobs)} selected transfer(s) — confirm to resume anyway.",
                    }
            low_bat, pct, min_bat = self._low_battery_state()
            if low_bat and not force_battery:
                return {
                    "ok": False,
                    "needs_battery_confirm": True,
                    "battery_percent": pct,
                    "min_battery_percent": min_bat,
                    "error": f"Low battery ({pct}% <= {min_bat}%) — confirm to start anyway.",
                }
        done = 0
        for jid in ids:
            if sub_action == "pause":
                if self.pause_job(jid).get("ok"): done += 1
            elif sub_action == "resume":
                if self.resume_job(jid, force_battery=force_battery, force_malware=force_malware).get("ok"): done += 1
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
            if job["status"] == "paused":
                job["paused_by_battery"] = False
                job["battery_override"] = False
                return {"ok": True}
            if job["status"] in ("complete", "error"): return {"ok": False, "error": "Transfer cannot be paused."}
            gid = job.get("gid")
        try:
            if gid:
                try: self.engine.rpc("aria2.forcePause", [gid])
                except Exception as e:
                    low_err = str(e).lower()
                    if "cannot be paused" not in low_err and "not found" not in low_err and "invalid torrent handle" not in low_err: raise
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id].update(
                        status="paused",
                        user_paused=True,
                        paused_by_battery=False,
                        battery_override=False,
                        dl_speed=0,
                        ul_speed=0,
                        indeterminate=False,
                    )
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def resume_job(self, job_id, force_battery=False, force_malware=False):
        if str(self.settings.get("torrent_engine_mode") or "auto").strip().lower() == "webtorrent":
            return {"ok": False, "webrtc_blocked": True, "error": "WebRTC mode is enabled — switch to Normal or Auto engine mode to resume local transfers."}
        with self.lock:
            _mw_j = self.jobs.get(job_id)
            if _mw_j and _mw_j.get("malware_detected") and not force_malware:
                _mw_reason = _mw_j.get("malware_reason") or "Suspicious or executable file detected"
                return {
                    "ok": False,
                    "needs_malware_confirm": True,
                    "malware_reason": _mw_reason,
                    "job_name": _mw_j.get("name") or job_id,
                    "error": f"Malware detected ({_mw_reason}) — confirm to resume anyway.",
                }
        low_bat, pct, min_bat = self._low_battery_state()
        if low_bat and not force_battery:
            return {
                "ok": False,
                "needs_battery_confirm": True,
                "battery_percent": pct,
                "min_battery_percent": min_bat,
                "error": f"Low battery ({pct}% <= {min_bat}%) — confirm to start anyway.",
            }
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
            _eff_ul = self._effective_download_ul_limit(job)
            if _eff_ul and _eff_ul != "0":
                opts["max-upload-limit"] = _eff_ul
            if seq_mode: opts["bt-prioritize-piece"] = "head=5M,tail=5M"
            new_gid = self.engine.rpc("aria2.addUri", [[src_uri], opts])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id].update(
                        gid=new_gid,
                        status="resolving",
                        user_paused=False,
                        paused_by_battery=False,
                        battery_override=bool(low_bat),
                        error="",
                        indeterminate=True,
                    )

        def _unpause(g):
            self.engine.rpc("aria2.unpause", [g])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id].update(
                        status="downloading",
                        user_paused=False,
                        paused_by_battery=False,
                        battery_override=bool(low_bat),
                        error="",
                    )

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
            self._wake_monitor()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def pause_all(self):
        try:
            self.engine.rpc("aria2.forcePauseAll")
            with self.lock:
                for j in self.jobs.values():
                    if j.get("status") in ("resolving", "downloading", "queued", "seeding"):
                        j.update(
                            status="paused",
                            user_paused=True,
                            paused_by_battery=False,
                            battery_override=False,
                            dl_speed=0,
                            ul_speed=0,
                            indeterminate=False,
                        )
            self._persist_queue(force=True)
            self._wake_monitor()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def resume_all(self, force_battery=False, force_malware=False):
        if str(self.settings.get("torrent_engine_mode") or "auto").strip().lower() == "webtorrent":
            return {"ok": False, "webrtc_blocked": True, "error": "WebRTC mode is enabled — switch to Normal or Auto engine mode to resume local transfers."}
        if not force_malware:
            with self.lock:
                _mw_jobs = [j for j in self.jobs.values() if j.get("status") == "paused" and j.get("malware_detected")]
            if _mw_jobs:
                _mw_reason = _mw_jobs[0].get("malware_reason") or "Suspicious or executable file detected"
                return {
                    "ok": False,
                    "needs_malware_confirm": True,
                    "malware_reason": f"{len(_mw_jobs)} paused transfer(s) flagged: {_mw_reason}",
                    "error": f"Malware detected on {len(_mw_jobs)} transfer(s) — confirm to resume anyway.",
                }
        low_bat, pct, min_bat = self._low_battery_state()
        if low_bat and not force_battery:
            return {
                "ok": False,
                "needs_battery_confirm": True,
                "battery_percent": pct,
                "min_battery_percent": min_bat,
                "error": f"Low battery ({pct}% <= {min_bat}%) — confirm to start anyway.",
            }
        try:
            self.engine.rpc("aria2.unpauseAll")
            with self.lock:
                for j in self.jobs.values():
                    if j.get("status") == "paused":
                        j["status"] = "downloading"
                        j["user_paused"] = False
                        j["paused_by_battery"] = False
                        if low_bat:
                            j["battery_override"] = True
            self._persist_queue(force=True)
            self._wake_monitor()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def remove_job(self, job_id, delete_files=False):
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

        tp = job.get("torrent_path") or ""
        if tp and os.path.isfile(tp) and not os.path.islink(tp):
            try:
                os.remove(tp)
            except OSError:
                pass
        if delete_files:
            zp = job.get("zip_path") or ""
            if zp and os.path.isfile(zp) and not os.path.islink(zp):
                try:
                    os.remove(zp)
                except OSError:
                    pass
            jdir = job.get("job_dir") or ""
            owns_dir = job.get("owns_job_dir", None)
            is_seed = str(job.get("dedupe_key") or "").startswith("seed:")
            if jdir and not is_seed and owns_dir is not False:
                try:
                    real_j = os.path.realpath(jdir)
                    real_w = os.path.realpath(CONFIG["WORK_DIR"])
                    if (
                        real_j != real_w
                        and os.path.commonpath([real_w, real_j]) == real_w
                        and not os.path.islink(jdir)
                    ):
                        shutil.rmtree(real_j, ignore_errors=True)
                except (OSError, ValueError):
                    pass
            self._last_storage_scan = 0.0
        prev_st = job.get("status")
        if prev_st not in ("complete", "error"):
            self._record_history(job, "removed")
        self._persist_queue(force=True)
        self._wake_monitor()
        return {"ok": True}

    def clear_finished(self, delete_files=False):
        with self.lock:
            targets = [
                jid for jid, j in self.jobs.items()
                if j["status"] in ("complete", "error")
            ]
        for jid in targets:
            self.remove_job(jid, delete_files=bool(delete_files))
        return {"ok": True, "removed": len(targets)}

