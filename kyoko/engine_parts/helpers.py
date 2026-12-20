# kyoko/engine_parts/helpers.py — Shared engine constants and query matchers.

import re

# Settings baked into the aria2c command line / HTTP listener at launch.
ENGINE_RESTART_KEYS = {
    "disk_cache_mb", "file_allocation", "max_connections_per_server", "split_count", "min_split_size",
    "bt_max_open_files", "bt_request_peer_speed_limit", "piece_retry_wait", "max_tries", "connect_timeout",
    "tracker_timeout", "user_agent", "optimize_concurrent_downloads", "save_metadata", "check_integrity",
    "allow_overwrite", "reuse_uri", "enable_dht6",
}
SERVER_RESTART_KEYS = {"lan_enabled", "lan_port"}


def _regex_or_words(query):
    """Always-on search matcher: valid regex matches as regex, otherwise (or additionally) every word must appear."""
    q = str(query or "").strip()
    if not q:
        return lambda text: True
    try:
        rx = re.compile(q, re.IGNORECASE)
    except re.error:
        rx = None
    toks = [t for t in re.split(r"[\s._\-/]+", q.lower()) if t]

    def _m(text):
        t = str(text or "")
        if rx is not None and rx.search(t):
            return True
        low = t.lower()
        return all(k in low for k in toks)
    return _m


def _plain_query(q):
    """Strip regex metacharacters so remote indexes get a plain keyword query."""
    return re.sub(r"\s+", " ", re.sub(r"[\\^$.*+?()\[\]{}|]", " ", str(q or ""))).strip() or str(q or "")



def seed_created_torrent(mgr, torrent_path, src_path, rec, seed_minutes=0):
    """Add a freshly created .torrent directly to aria2c in seed mode from its source folder."""
    import base64, os, threading, time, uuid
    from kyoko.config import CONFIG
    if not torrent_path or not os.path.isfile(torrent_path):
        return False
    seed_dir = os.path.dirname(os.path.abspath(src_path))
    if not os.path.isdir(seed_dir):
        return False
    with open(torrent_path, "rb") as fh:
        b64 = base64.b64encode(fh.read()).decode("ascii")
    bt_csv = mgr.trackers_csv or ",".join(CONFIG.get("FALLBACK_TRACKERS") or [])
    opts = {
        "dir": seed_dir,
        "bt-seed-unverified": "true",
        "seed-ratio": "0.0",
        "seed-time": str(max(0, int(seed_minutes or 0))),
        "bt-tracker": bt_csv,
    }
    gid = mgr.engine.rpc("aria2.addTorrent", [b64, [], opts])
    job_id = uuid.uuid4().hex[:8]
    sz = int(rec.get("size") or 0)
    job = {
        "id": job_id,
        "gid": gid,
        "source_uri": rec.get("magnet", ""),
        "dedupe_key": f"seed:{rec.get('info_hash') or job_id}",
        "job_dir": seed_dir,
        "name": rec.get("name") or os.path.basename(src_path),
        "category": "Uploads",
        "tags": ["Seed"],
        "status": "seeding",
        "done_bytes": sz,
        "total_bytes": sz,
        "pct": 100.0,
        "dl_speed": 0,
        "ul_speed": 0,
        "dl_limit": "0",
        "ul_limit": "0",
        "sequential": False,
        "peers": 0,
        "seeders": 1,
        "ratio": 0.0,
        "eta": None,
        "indeterminate": False,
        "disk_checked": True,
        "files": [],
        "zip_path": None,
        "zip_just_ready": False,
        "drive_path": None,
        "note": (f"Seeding ({int(seed_minutes // 60)}h timer)." if seed_minutes and seed_minutes >= 60 else "Seeding to peers."),
        "note_level": "ok",
        "io_cancel": threading.Event(),
        "created_at": time.time(),
    }
    with mgr.lock:
        mgr.jobs[job_id] = job
    mgr._persist_queue(force=True)
    return True


def annotate_upload_seeding(mgr, items):
    """Attach live seeding bool and seed_until timestamp to upload records."""
    import time
    now = time.time()
    active_keys = set()
    with mgr.lock:
        for j in mgr.jobs.values():
            st = str(j.get("status") or "").lower()
            dk = str(j.get("dedupe_key") or "")
            if dk.startswith("seed:") and st in ("seeding", "complete", "active", "queued"):
                active_keys.add(dk)
    for it in items:
        ih = str(it.get("info_hash") or "").strip()
        until = float(it.get("seed_until") or 0)
        is_on = bool(ih and f"seed:{ih}" in active_keys)
        if until and until <= now:
            is_on = False
            until = 0.0
        it["seeding"] = is_on
        it["seed_until"] = until
    return items


def toggle_upload_seed(mgr, upload_id, enable=None, hours=6):
    """Start (for `hours`, default 6h) or stop seeding a published upload record."""
    import time
    from kyoko.config import load_uploads, save_uploads
    uid = str(upload_id or "").strip()
    if not uid:
        return {"ok": False, "error": "Missing upload_id"}
    ups = load_uploads()
    rec = next((u for u in ups if str(u.get("id")) == uid), None)
    if not rec:
        return {"ok": False, "error": "Upload record not found"}
    ih = str(rec.get("info_hash") or "").strip()
    dk = f"seed:{ih}" if ih else ""
    active_jid, active_gid = None, None
    with mgr.lock:
        for jid, j in mgr.jobs.items():
            if dk and j.get("dedupe_key") == dk:
                active_jid, active_gid = jid, j.get("gid")
                break
    want = (not bool(active_jid)) if enable is None else bool(enable)
    if not want:
        if active_gid:
            try:
                mgr.engine.rpc("aria2.forceRemove", [active_gid])
            except Exception:
                pass
        if active_jid:
            with mgr.lock:
                mgr.jobs.pop(active_jid, None)
            mgr._persist_queue(force=True)
        rec["seeding"] = False
        rec["seed_until"] = 0
        save_uploads(ups)
        return {"ok": True, "seeding": False, "seed_until": 0}
    hrs = max(0.5, min(24.0, float(hours or 6)))
    ok = bool(seed_created_torrent(mgr, rec.get("torrent_path", ""), rec.get("source_path", ""), rec, seed_minutes=int(hrs * 60)))
    if not ok:
        return {"ok": False, "error": "Could not start seeding (file missing?)"}
    until = time.time() + hrs * 3600
    rec["seeding"] = True
    rec["seed_until"] = until
    save_uploads(ups)
    return {"ok": True, "seeding": True, "seed_until": until, "hours": hrs}
