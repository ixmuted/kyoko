"""Torrent parsing, details inspection, and Drive/ZIP helpers (split from app/engine/helpers.py)."""
from app.engine.helpers import *
from app.engine.helpers import (
    _BENCODE_INT_RE, _BTIH_B32_RE, _BTIH_HEX_RE, _MAX_BDECODE_DEPTH,
    _MAX_DECOMPRESSED_TORRENT_BYTES, _MAX_RAW_TORRENT_FETCH_BYTES, _UA,
    _is_path_in_state_sub, _is_safe_seed_dir,
)


def open_folder_target(mgr, path=None, job_id=None):
    """Safely reveal a downloaded file/folder strictly within WORK_DIR or configured download_dir."""
    target = str(path or "").strip()
    if not target and job_id:
        with mgr.lock:
            j = mgr.jobs.get(job_id)
            if j:
                target = j.get("save_path") or j.get("job_dir") or j.get("save_dir") or ""
            else:
                h = next((x for x in (mgr.history or []) if str(x.get("id")) == str(job_id)), None)
                if h:
                    target = h.get("save_path") or ""
    dl_cfg = ""
    try:
        dl_cfg = str((mgr.settings or {}).get("download_dir") or "").strip()
    except Exception:
        dl_cfg = ""
    if not target:
        target = dl_cfg or CONFIG["WORK_DIR"]
    expanded = os.path.expanduser(target)
    if os.path.islink(expanded):
        return {"ok": False, "error": "Symlinks are not permitted."}
    real_t = os.path.realpath(expanded)
    work_root = os.path.realpath(CONFIG["WORK_DIR"])
    allowed_roots = [work_root]
    if dl_cfg:
        dl_real = os.path.realpath(os.path.expanduser(dl_cfg))
        if dl_real not in allowed_roots:
            allowed_roots.append(dl_real)
    matched_root = next((r for r in allowed_roots if is_within_dir(real_t, r)), None)
    state_root = os.path.realpath(CONFIG["STATE_DIR"])
    if not matched_root:
        return {"ok": False, "error": "Path outside download workspace."}
    if is_within_dir(real_t, state_root):
        return {"ok": False, "error": "Access to app state directory is blocked."}
    try:
        rel = os.path.relpath(real_t, matched_root)
        if rel != "." and any(part.startswith(".") for part in rel.split(os.sep)):
            return {"ok": False, "error": "Hidden files and folders are blocked."}
    except ValueError:
        return {"ok": False, "error": "Path outside download workspace."}
    folder = real_t if os.path.isdir(real_t) else os.path.dirname(real_t)
    while folder and not os.path.isdir(folder) and is_within_dir(folder, matched_root) and folder != matched_root:
        folder = os.path.dirname(folder)
    if not is_within_dir(folder, matched_root) or not os.path.isdir(folder):
        folder = matched_root if os.path.isdir(matched_root) else work_root
    opened = False
    if os.path.isdir(folder):
        try:
            if sys.platform.startswith("linux") and shutil.which("xdg-open"):
                subprocess.Popen(["xdg-open", folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                opened = True
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "--", folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                opened = True
            elif os.name == "nt":
                os.startfile(folder)
                opened = True
        except Exception:
            opened = False
    dl_url = ""
    if os.path.isfile(real_t) and is_within_dir(real_t, matched_root):
        b64p = base64.urlsafe_b64encode(real_t.encode("utf-8")).decode("ascii").rstrip("=")
        dl_url = f"/download?p={b64p}"
    return {"ok": True, "path": real_t, "folder": folder, "exists": os.path.exists(real_t), "opened": opened, "download_url": dl_url}


def fetch_history_details(mgr, entry_id):
    eid = str(entry_id or "").strip()
    if not eid:
        return {"ok": False, "error": "Missing entry_id"}
    with mgr.lock:
        entry = next((dict(h) for h in mgr.history if str(h.get("id")) == eid), None)
        live_job = dict(mgr.jobs[eid]) if eid in mgr.jobs else None
    if not entry:
        return {"ok": False, "error": "Library entry not found."}
    save_path = str(entry.get("save_path") or (live_job or {}).get("job_dir") or "").strip()
    files = []
    if save_path and os.path.isdir(save_path):
        for idx, f in enumerate(list_job_files(save_path), 1):
            sz = int(f.get("size") or 0)
            files.append({"index": idx, "rel": f["rel"], "full": f["full"], "size": sz, "size_h": fmt_bytes(sz)})
    files_exist = bool(files) or (bool(save_path) and has_real_payload_files(save_path))
    magnet = str(entry.get("magnet") or entry.get("source_uri") or "").strip()
    trackers = []
    piece_length = 0
    comment = ""
    try:
        if magnet:
            for tr in extract_magnet_trackers(magnet):
                if tr not in trackers:
                    trackers.append(tr)
        if save_path and os.path.isdir(save_path):
            for fn in os.listdir(save_path):
                if fn.lower().endswith(".torrent"):
                    meta = parse_torrent_summary(os.path.join(save_path, fn))
                    piece_length = int(meta.get("piece_length") or 0)
                    comment = str(meta.get("comment") or "")
                    for tr in meta.get("trackers") or []:
                        if tr not in trackers:
                            trackers.append(tr)
                    if not files and meta.get("files"):
                        for idx, mf in enumerate(meta["files"], 1):
                            sz = int(mf.get("size") or 0)
                            files.append({"index": idx, "rel": mf["rel"], "full": "", "size": sz, "size_h": fmt_bytes(sz)})
                    break
    except Exception:
        pass
    ih = str(entry.get("info_hash") or "").strip().lower()
    return {
        "ok": True,
        "entry": entry,
        "files": files,
        "trackers": trackers,
        "piece_length": piece_length,
        "comment": comment,
        "files_exist": files_exist,
        "can_restore": bool(magnet or entry.get("source_uri") or ih),
        "live": {
            "status": live_job.get("status", ""),
            "dl_speed": live_job.get("dl_speed", 0),
            "ul_speed": live_job.get("ul_speed", 0),
            "peers": live_job.get("peers", 0),
            "progress": live_job.get("progress", 0.0),
        } if live_job else None,
    }


def fetch_upload_details(mgr, upload_id):
    uid = str(upload_id or "").strip()
    if not uid:
        return {"ok": False, "error": "Missing upload_id"}
    items = load_uploads()
    u = next((dict(x) for x in items if str(x.get("id")) == uid), None)
    if not u:
        return {"ok": False, "error": "Published torrent not found."}
    tp = str(u.get("torrent_path") or "").strip()
    sp = str(u.get("source_path") or "").strip()
    files = []
    trackers = []
    piece_length = 0
    comment = ""
    created_by = ""
    try:
        if tp and os.path.isfile(tp):
            meta = parse_torrent_summary(tp)
            piece_length = int(meta.get("piece_length") or 0)
            comment = str(meta.get("comment") or "")
            created_by = str(meta.get("created_by") or "")
            for tr in meta.get("trackers") or []:
                if tr not in trackers:
                    trackers.append(tr)
            for idx, mf in enumerate(meta.get("files") or [], 1):
                sz = int(mf.get("size") or 0)
                full_p = sp if len(meta.get("files") or []) == 1 and os.path.isfile(sp) else os.path.join(sp, mf["rel"]) if sp else ""
                files.append({"index": idx, "rel": mf["rel"], "full": full_p, "size": sz, "size_h": fmt_bytes(sz)})
        for tr in extract_magnet_trackers(u.get("magnet") or ""):
            if tr not in trackers:
                trackers.append(tr)
    except Exception:
        pass
    if not files and sp and os.path.exists(sp):
        if os.path.isdir(sp):
            for idx, f in enumerate(list_job_files(sp), 1):
                sz = int(f.get("size") or 0)
                files.append({"index": idx, "rel": f["rel"], "full": f["full"], "size": sz, "size_h": fmt_bytes(sz)})
        elif os.path.isfile(sp):
            sz = os.path.getsize(sp)
            files.append({"index": 1, "rel": os.path.basename(sp), "full": sp, "size": sz, "size_h": fmt_bytes(sz)})
    live = None
    jid = str(u.get("job_id") or "").strip()
    if jid:
        with mgr.lock:
            j = mgr.jobs.get(jid)
            if j:
                live = {
                    "id": jid,
                    "status": j.get("status", ""),
                    "ul_speed": j.get("ul_speed", 0),
                    "peers": j.get("peers", 0),
                    "seeders": j.get("seeders", 0),
                    "seed_ratio": j.get("seed_ratio", 0.0),
                }
    return {
        "ok": True,
        "upload": u,
        "files": files,
        "trackers": trackers,
        "piece_length": piece_length,
        "comment": comment,
        "created_by": created_by,
        "torrent_exists": bool(tp and os.path.isfile(tp)),
        "source_exists": bool(sp and os.path.exists(sp)),
        "live": live,
    }


def extract_magnet_infohash(uri):
    """Return uppercase 40-char hex BTIH infohash from a magnet URI, or ''."""
    s = str(uri or "").strip()
    if not s.lower().startswith("magnet:?"):
        return ""
    m = _BTIH_HEX_RE.search(s)
    if m:
        return m.group(1).upper()
    m32 = _BTIH_B32_RE.search(s)
    if m32:
        try:
            return base64.b32decode(m32.group(1).upper()).hex().upper()
        except Exception:
            return ""
    return ""


def extract_magnet_trackers(uri):
    """Extract tracker URLs embedded in a magnet URI's tr= query parameters."""
    s = str(uri or "").strip()
    if not s.lower().startswith("magnet:?"):
        return []
    try:
        qs = urllib.parse.parse_qs(s.split("?", 1)[1], keep_blank_values=False)
        out = []
        for tr in qs.get("tr", []):
            tr = str(tr or "").strip()
            if tr and tr not in out:
                out.append(tr)
        return out
    except Exception:
        return []


def _bdecode_at(buf, idx, depth=0):
    """Strict safe bencode decoder with depth cap, canonical ints, sorted unique dict keys, and top-level info span."""
    if depth > _MAX_BDECODE_DEPTH:
        raise ValueError("Bencode nesting depth exceeded")
    n = len(buf)
    if idx >= n:
        raise ValueError("EOF")
    c = buf[idx:idx + 1]
    if c == b"i":
        end = buf.index(b"e", idx + 1)
        raw_num = buf[idx + 1:end]
        if not _BENCODE_INT_RE.match(raw_num):
            raise ValueError("Non-canonical bencode integer")
        return int(raw_num), end + 1, None
    if c == b"l":
        out = []
        p = idx + 1
        while True:
            if p >= n:
                raise ValueError("Unterminated list")
            if buf[p:p + 1] == b"e":
                return out, p + 1, None
            v, p, _ = _bdecode_at(buf, p, depth + 1)
            out.append(v)
    if c == b"d":
        out = {}
        p = idx + 1
        info_span = None
        prev_key = None
        while True:
            if p >= n:
                raise ValueError("Unterminated dict")
            if buf[p:p + 1] == b"e":
                return out, p + 1, info_span
            k, p, _ = _bdecode_at(buf, p, depth + 1)
            if not isinstance(k, bytes):
                raise ValueError("Dict key must be bytes")
            if prev_key is not None and k <= prev_key:
                raise ValueError("Dict keys must be strictly sorted and unique")
            prev_key = k
            v_start = p
            v, p, _ = _bdecode_at(buf, p, depth + 1)
            if depth == 0 and k == b"info":
                info_span = (v_start, p)
            out[k] = v
    if b"0" <= c <= b"9":
        colon = buf.index(b":", idx)
        raw_len = buf[idx:colon]
        if raw_len != b"0" and raw_len.startswith(b"0"):
            raise ValueError("Non-canonical string length")
        ln = int(raw_len)
        if ln < 0 or colon + 1 + ln > n:
            raise ValueError("Bad string length")
        start = colon + 1
        return buf[start:start + ln], start + ln, None
    raise ValueError("Invalid bencode token")


def verify_torrent_infohash(raw_bytes, expected_hex):
    """Return True if raw_bytes is a valid bencoded torrent whose info dict SHA-1 matches expected_hex."""
    if not raw_bytes or len(raw_bytes) < 32 or not raw_bytes.startswith(b"d"):
        return False
    try:
        parsed, end_idx, info_span = _bdecode_at(raw_bytes, 0, depth=0)
        if end_idx != len(raw_bytes):
            return False
        if not isinstance(parsed, dict) or not info_span:
            return False
        s, e = info_span
        digest = hashlib.sha1(raw_bytes[s:e]).hexdigest().upper()
        return digest == str(expected_hex or "").strip().upper()
    except Exception:
        return False


def parse_torrent_summary(torrent_path):
    """Read file list, piece length, and trackers from a local .torrent file safely."""
    try:
        with open(torrent_path, "rb") as fh:
            raw = fh.read(4 * 1024 * 1024)
        parsed, _, _ = _bdecode_at(raw, 0, depth=0)
        if not isinstance(parsed, dict):
            return {}
        info = parsed.get(b"info") or {}
        piece_length = int(info.get(b"piece length") or 0)
        files = []
        if isinstance(info.get(b"files"), list):
            for idx, f in enumerate(info[b"files"], 1):
                parts = [p.decode("utf-8", errors="replace") for p in (f.get(b"path") or [])]
                rel = "/".join(parts) or f"file_{idx}"
                files.append({"index": idx, "rel": rel, "size": int(f.get(b"length") or 0)})
        elif b"length" in info:
            nm = (info.get(b"name") or b"file").decode("utf-8", errors="replace")
            files.append({"index": 1, "rel": nm, "size": int(info.get(b"length") or 0)})
        trackers = []
        ann = parsed.get(b"announce")
        if isinstance(ann, bytes):
            trackers.append(ann.decode("utf-8", errors="replace"))
        for tier in (parsed.get(b"announce-list") or []):
            if isinstance(tier, list):
                for tr in tier:
                    if isinstance(tr, bytes):
                        u = tr.decode("utf-8", errors="replace")
                        if u not in trackers:
                            trackers.append(u)
        return {
            "piece_length": piece_length,
            "files": files,
            "trackers": trackers,
            "comment": (parsed.get(b"comment") or b"").decode("utf-8", errors="replace"),
        }
    except Exception:
        return {}


def _fetch_one(url, expected_hex, timeout):
    from app.engine.search import _urlopen_proxied
    req = urllib.request.Request(url, headers=_UA)
    with _urlopen_proxied(req, timeout=timeout) as resp:
        raw = resp.read(_MAX_RAW_TORRENT_FETCH_BYTES + 1)
        if len(raw) > _MAX_RAW_TORRENT_FETCH_BYTES:
            return None
        if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
            try:
                raw = bounded_gzip_decompress(raw, max_bytes=_MAX_DECOMPRESSED_TORRENT_BYTES)
            except Exception:
                return None
    if verify_torrent_infohash(raw, expected_hex):
        return raw
    return None


def resolve_magnet_torrent_bytes(uri, timeout=1.2, settings=None):
    """Try fast parallel HTTPS metadata cache lookup with SHA-1 infohash verification."""
    cfg = settings or {}
    if cfg.get("anonymous_mode") or cfg.get("privacy_mask_ip") or cfg.get("privacy_kill_switch"):
        return None
    ih = extract_magnet_infohash(uri)
    if not ih:
        return None
    urls = [
        f"https://itorrents.org/torrent/{ih}.torrent",
        f"https://torrage.info/torrent.php?h={ih}",
        f"https://btcache.me/torrent/{ih}",
    ]
    pool = ThreadPoolExecutor(max_workers=len(urls))
    try:
        futs = [pool.submit(_fetch_one, u, ih, timeout) for u in urls]
        for fut in as_completed(futs, timeout=timeout + 0.3):
            try:
                data = fut.result()
                if data:
                    return data
            except Exception:
                pass
    except Exception:
        pass
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return None


class DriveZipMixin:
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
                target_files = [f for f in job["files"] if (f.get("full") or f.get("path")) == selected_path]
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

        safe_files = [f for f in files_list if f.get("full") and not os.path.islink(f["full"])]
        total_bytes = sum(f["size"] for f in safe_files)
        drive_root = os.path.join(CONFIG["DRIVE_MOUNT"], CONFIG["DRIVE_SUBDIR"])

        try:
            os.makedirs(drive_root, exist_ok=True)
            dr_free = get_free_space(drive_root)
            if dr_free and total_bytes > dr_free - (50 * 1024 * 1024):
                raise RuntimeError(f"Insufficient Drive storage ({fmt_bytes(total_bytes)} required, {fmt_bytes(dr_free)} available).")

            is_single = len(safe_files) == 1
            safe_root = sanitize_filename(t_name)
            target_base = drive_root if is_single else os.path.join(drive_root, safe_root)
            os.makedirs(target_base, exist_ok=True)

            copied = 0
            t0 = time.time()
            last_upd = 0.0
            final_dest = target_base

            for f in safe_files:
                src_fp = f["full"]
                if os.path.islink(src_fp) or not os.path.isfile(src_fp):
                    continue
                if is_single:
                    dst_path = os.path.join(drive_root, sanitize_filename(os.path.basename(src_fp)))
                    final_dest = dst_path
                else:
                    parts = [sanitize_filename(p) for p in f["rel"].split(os.sep) if p not in ("", ".", "..")]
                    dst_path = os.path.join(target_base, *parts)
                    os.makedirs(os.path.dirname(dst_path), exist_ok=True)

                with open(src_fp, "rb") as src, open(dst_path, "wb") as dst:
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

    def sync_all_unsynced(self):
        if not IN_COLAB:
            return {"ok": False, "started": 0, "error": "Google Drive integration is only available in Google Colab."}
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

        safe_files = [f for f in files_list if f.get("full") and not os.path.islink(f["full"])]
        total_bytes = sum(f["size"] for f in safe_files)
        zip_path = os.path.join(CONFIG["WORK_DIR"], f"{sanitize_filename(t_name)}_{job_id}.zip")

        try:
            written = 0
            t0 = time.time()
            last_upd = 0.0
            with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_STORED, allowZip64=True) as zf:
                for f in safe_files:
                    src_fp = f["full"]
                    if os.path.islink(src_fp) or not os.path.isfile(src_fp):
                        continue
                    rel_clean = "/".join(p for p in str(f.get("rel") or os.path.basename(src_fp)).replace("\\", "/").split("/") if p not in ("", ".", "..")) or os.path.basename(src_fp)
                    zinfo = zipfile.ZipInfo(rel_clean)
                    zinfo.compress_type = zipfile.ZIP_STORED
                    with open(src_fp, "rb") as src, zf.open(zinfo, mode="w", force_zip64=True) as dst:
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
