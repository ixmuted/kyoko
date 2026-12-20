# kyoko/engine_parts/details_helpers.py — Detailed history/upload inspection and OS folder helpers.

import os
import sys
import shutil
import base64
import subprocess

from kyoko.config import CONFIG, fmt_bytes, has_real_payload_files, list_job_files, load_uploads


def open_folder_target(mgr, path=None, job_id=None):
    """Safely reveal a downloaded file/folder in the OS file manager and return verified path info."""
    target = str(path or "").strip()
    if not target and job_id:
        with mgr.lock:
            j = mgr.jobs.get(job_id)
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
        from kyoko.engine_parts.torrent_meta import extract_magnet_trackers, parse_torrent_summary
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
        from kyoko.engine_parts.torrent_meta import extract_magnet_trackers, parse_torrent_summary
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
