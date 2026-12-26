import base64
import hashlib
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor, as_completed

from app.core.config import (
    CONFIG,
    IN_COLAB,
    canonical_uri_key,
    fmt_bytes,
    get_free_space,
    has_real_payload_files,
    is_drive_mounted,
    list_job_files,
    load_uploads,
    normalize_btih_hex,
    sanitize_filename,
)
from app.core.guards import is_valid_magnet_or_hash, is_within_dir
from app.core.security import validate_safe_external_url

ENGINE_RESTART_KEYS = {
    "disk_cache_mb", "file_allocation", "max_connections_per_server", "split_count", "min_split_size",
    "bt_max_open_files", "bt_request_peer_speed_limit", "piece_retry_wait", "max_tries", "connect_timeout",
    "tracker_timeout", "user_agent", "optimize_concurrent_downloads", "save_metadata", "check_integrity",
    "allow_overwrite", "reuse_uri", "enable_dht6", "engine_backend", "enable_upnp", "enable_natpmp",
    "announce_to_all_trackers", "net_interface", "proxy_url", "tor_socks5_proxy",
}
SERVER_RESTART_KEYS = {"lan_enabled", "lan_tls", "lan_port"}

_MAX_REGEX_LEN = 200
_MAX_DECOMPRESSED_TORRENT_BYTES = 8 * 1024 * 1024
_MAX_RAW_TORRENT_FETCH_BYTES = 2 * 1024 * 1024
_MAX_BDECODE_DEPTH = 64
_BENCODE_INT_RE = re.compile(rb"^(0|-?[1-9][0-9]*)$")
_SIZE_LIMIT_RE = re.compile(r"^(0|[1-9]\d*[MGT])$")
_BTIH_HEX_RE = re.compile(r"xt=urn:btih:([0-9a-fA-F]{40})", re.I)
_BTIH_B32_RE = re.compile(r"xt=urn:btih:([A-Z2-7]{32})", re.I)
_UA = {"User-Agent": "KYOKO/2.0", "Accept-Encoding": "gzip"}


def bounded_gzip_decompress(raw, max_bytes=_MAX_DECOMPRESSED_TORRENT_BYTES):
    """Decompress gzip payload strictly bounded to max_bytes to prevent zip bombs."""
    decomp = zlib.decompressobj(16 + zlib.MAX_WBITS)
    out = decomp.decompress(raw, max_bytes + 1)
    if len(out) > max_bytes or decomp.unconsumed_tail:
        raise ValueError("Compressed payload exceeded size limit.")
    out += decomp.flush(max_bytes + 1 - len(out))
    if len(out) > max_bytes:
        raise ValueError("Compressed payload exceeded size limit.")
    return out


def redact_proxy_url(url):
    """Return proxy URL with userinfo password redacted for logs/API snapshots."""
    s = str(url or "").strip()
    if not s:
        return ""
    try:
        has_scheme = "://" in s
        p = urllib.parse.urlparse(s if has_scheme else f"http://{s}")
        if not p.username and not p.password:
            return s
        host = p.hostname or ""
        if ":" in host and not host.startswith("["):
            host = f"[{host}]"
        port = f":{p.port}" if p.port else ""
        user = urllib.parse.quote(urllib.parse.unquote(p.username or ""), safe="")
        auth = f"{user}:***@" if user else "***@"
        netloc = f"{auth}{host}{port}"
        rebuilt = urllib.parse.urlunparse((p.scheme, netloc, p.path, p.params, p.query, p.fragment))
        return rebuilt if has_scheme else rebuilt.split("://", 1)[1]
    except Exception:
        return "***"


def _regex_or_words(query, use_regex=False):
    """Search matcher: defaults to literal/token match; compiles bounded regex only when use_regex=True."""
    q = str(query or "").strip()
    if not q:
        return lambda text: True
    rx = None
    if use_regex and len(q) <= _MAX_REGEX_LEN:
        try:
            rx = re.compile(q, re.IGNORECASE)
        except re.error:
            rx = None
    q_low = q.lower()
    toks = [t for t in re.split(r"[\s._\-/]+", q_low) if t]

    def _m(text):
        t = str(text or "")
        if rx is not None:
            return bool(rx.search(t))
        low = t.lower()
        if q_low in low:
            return True
        return bool(toks) and all(k in low for k in toks)

    return _m


def _plain_query(q):
    """Strip regex metacharacters so remote indexes get a plain keyword query."""
    return re.sub(r"\s+", " ", re.sub(r"[\\^$.*+?()\[\]{}|]", " ", str(q or ""))).strip() or str(q or "")


def _is_path_in_state_sub(path, subdirs=("created", "created_torrents", "torrents")):
    """Verify path is strictly inside one of the trusted STATE_DIR subdirectories and not a symlink."""
    if not path or os.path.islink(path):
        return False
    state_root = os.path.realpath(CONFIG["STATE_DIR"])
    real_p = os.path.realpath(path)
    for sub in subdirs:
        base = os.path.realpath(os.path.join(state_root, sub))
        try:
            if os.path.commonpath([base, real_p]) == base and real_p != base:
                return True
        except ValueError:
            continue
    return False


def _is_safe_seed_dir(path):
    """Verify seed directory is within WORK_DIR or UPLOADS_DIR and not inside STATE_DIR secrets."""
    if not path or os.path.islink(path):
        return False
    real_p = os.path.realpath(path)
    work_real = os.path.realpath(CONFIG["WORK_DIR"])
    up_real = os.path.realpath(CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads"))
    state_real = os.path.realpath(CONFIG["STATE_DIR"])
    in_work = is_within_dir(real_p, work_real)
    in_up = is_within_dir(real_p, up_real)
    if not (in_work or in_up):
        return False
    if is_within_dir(real_p, state_real) and not in_up:
        return False
    return True


def seed_created_torrent(mgr, torrent_path, src_path, rec, seed_minutes=0):
    """Add a freshly created .torrent directly to the engine in seed mode from its source folder."""
    import uuid
    ks_err = check_proxy_kill_switch(mgr.settings)
    if ks_err:
        return False
    if not torrent_path or not os.path.isfile(torrent_path) or os.path.islink(torrent_path):
        return False
    if not _is_path_in_state_sub(torrent_path):
        return False
    seed_dir = os.path.dirname(os.path.abspath(src_path))
    if not os.path.isdir(seed_dir) or not _is_safe_seed_dir(seed_dir):
        return False
    with open(torrent_path, "rb") as fh:
        raw_tor = fh.read(_MAX_RAW_TORRENT_FETCH_BYTES * 8)
    b64 = base64.b64encode(raw_tor).decode("ascii")
    bt_csv = mgr.trackers_csv or ",".join(CONFIG.get("FALLBACK_TRACKERS") or [])
    opts = {
        "dir": seed_dir,
        "bt-seed-unverified": "true",
        "seed-ratio": "0.0",
        "seed-time": str(max(0, int(seed_minutes or 0))),
        "max-upload-limit": "0",
        "bt-tracker": bt_csv,
    }
    gid = mgr.engine.rpc("aria2.addTorrent", [b64, [], opts])
    job_id = uuid.uuid4().hex[:8]
    sz = int(rec.get("size") or 0)
    now_ts = time.time()
    job = {
        "id": job_id,
        "gid": gid,
        "source_uri": rec.get("magnet", ""),
        "info_hash": str(rec.get("info_hash") or "").strip().lower(),
        "dedupe_key": f"seed:{rec.get('info_hash') or job_id}",
        "manual_seed_override": True,
        "seed_started_at": now_ts,
        "job_dir": seed_dir,
        "owns_job_dir": False,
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
    now = time.time()
    active_keys = set()
    with mgr.lock:
        for j in mgr.jobs.values():
            st = str(j.get("status") or "").lower()
            dk = str(j.get("dedupe_key") or "").strip().lower()
            if dk.startswith("seed:") and st in ("seeding", "active", "queued"):
                active_keys.add(dk)
    for it in items:
        ih = str(it.get("info_hash") or "").strip().lower()
        until = float(it.get("seed_until") or 0)
        is_on = bool(ih and f"seed:{ih}" in active_keys)
        if until and until <= now:
            is_on = False
            until = 0.0
        it["seeding"] = is_on
        it["seed_until"] = until
    return items


def toggle_upload_seed(mgr, upload_id, enable=None, hours=None):
    """Start (using Settings seed_time or explicit hours) or stop seeding a published upload record."""
    from app.core.config import save_uploads
    uid = str(upload_id or "").strip()
    if not uid:
        return {"ok": False, "error": "Missing upload_id"}
    with mgr.lock:
        ups = load_uploads()
        rec = next((u for u in ups if str(u.get("id")) == uid), None)
    if not rec:
        return {"ok": False, "error": "Upload record not found"}
    ih = str(rec.get("info_hash") or "").strip().lower()
    dk = f"seed:{ih}" if ih else ""
    active_jid, active_gid = None, None
    with mgr.lock:
        for jid, j in mgr.jobs.items():
            if dk and str(j.get("dedupe_key") or "").strip().lower() == dk:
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
        with mgr.lock:
            ups = load_uploads()
            for u in ups:
                if str(u.get("id")) == uid:
                    u["seeding"] = False
                    u["seed_until"] = 0
            save_uploads(ups)
        return {"ok": True, "seeding": False, "seed_until": 0}
    ks_err = check_proxy_kill_switch(mgr.settings)
    if ks_err:
        return ks_err
    if hours is not None:
        seed_mins = max(0, min(525600, int(float(hours) * 60)))
    else:
        seed_mins = max(0, min(525600, int(mgr.settings.get("seed_time", 360) or 0)))
    ok = bool(seed_created_torrent(mgr, rec.get("torrent_path", ""), rec.get("source_path", ""), rec, seed_minutes=seed_mins))
    if not ok:
        return {"ok": False, "error": "Could not start seeding (file missing?)"}
    until = (time.time() + seed_mins * 60) if seed_mins > 0 else 0
    with mgr.lock:
        ups = load_uploads()
        for u in ups:
            if str(u.get("id")) == uid:
                u["seeding"] = True
                u["seed_until"] = until
        save_uploads(ups)
    return {"ok": True, "seeding": True, "seed_until": until, "minutes": seed_mins, "hours": round(seed_mins / 60.0, 2) if seed_mins else 0}


def toggle_history_seed(mgr, entry_id, enable=None):
    """Start (using Settings seed_time) or stop seeding a downloaded/published history entry."""
    import uuid
    eid = str(entry_id or "").strip()
    if not eid:
        return {"ok": False, "error": "Missing entry_id"}
    with mgr.lock:
        rec = next((h for h in mgr.history if str(h.get("id")) == eid), None)
    if not rec:
        return {"ok": False, "error": "History entry not found"}
    ih = str(rec.get("info_hash") or "").strip().lower()
    if not ih:
        src_u = str(rec.get("magnet") or rec.get("source_uri") or "")
        m = re.search(r"btih:([0-9a-fA-F]{40}|[A-Za-z2-7]{32})", src_u, re.I)
        if m:
            ih = normalize_btih_hex(m.group(1))
    dk = f"seed:{ih}" if ih else ""
    active_jid, active_gid, active_is_seed_job, active_seeding = None, None, False, False
    with mgr.lock:
        for jid, j in mgr.jobs.items():
            j_dk = str(j.get("dedupe_key") or "").lower()
            j_ih = str(j.get("info_hash") or "").strip().lower()
            if (dk and j_dk == dk) or (ih and j_ih == ih):
                active_jid, active_gid = jid, j.get("gid")
                active_is_seed_job = j_dk.startswith("seed:")
                active_seeding = str(j.get("status") or "").lower() == "seeding"
                break
    want = (not active_seeding) if enable is None else bool(enable)
    if not want:
        if active_gid:
            try:
                mgr.engine.rpc("aria2.forceRemove" if active_is_seed_job else "aria2.forcePause", [active_gid])
            except Exception:
                pass
        if active_jid:
            with mgr.lock:
                if active_is_seed_job:
                    mgr.jobs.pop(active_jid, None)
                elif active_jid in mgr.jobs:
                    mgr.jobs[active_jid]["manual_seed_override"] = False
                    mgr.jobs[active_jid]["ul_speed"] = 0
                    mgr.jobs[active_jid]["status"] = "complete"
                    mgr.jobs[active_jid]["note"] = "Seeding stopped."
            mgr._persist_queue(force=True)
        return {"ok": True, "seeding": False}

    ks_err = check_proxy_kill_switch(mgr.settings)
    if ks_err:
        return ks_err

    spath_chk = str(rec.get("save_path") or "").strip()
    if not spath_chk or os.path.islink(spath_chk) or not _is_safe_seed_dir(spath_chk if os.path.isdir(spath_chk) else os.path.dirname(os.path.abspath(spath_chk))):
        return {"ok": False, "error": "Save path is outside permitted folders."}
    files_ok = bool(
        os.path.isfile(spath_chk) or (os.path.isdir(spath_chk) and has_real_payload_files(spath_chk))
    )
    if not files_ok:
        return {"ok": False, "error": "Files were moved or deleted. Use Add again to re-download."}
    seed_mins = max(0, min(525600, int(mgr.settings.get("seed_time", 360) or 0)))
    seed_ratio = str(mgr.settings.get("seed_ratio", 0.0) or 0.0)
    if active_jid and active_gid and not active_is_seed_job:
        try:
            with mgr.lock:
                j_cur = mgr.jobs.get(active_jid) or {}
                if j_cur.get("malware_detected"):
                    return {"ok": False, "error": "Blocked: malware was detected in this transfer."}
                _ul_job = str(j_cur.get("ul_limit") or "0")
            mgr.engine.rpc("aria2.changeOption", [active_gid, {"seed-time": str(seed_mins), "seed-ratio": seed_ratio, "max-upload-limit": _ul_job}])
            mgr.engine.rpc("aria2.unpause", [active_gid])
            with mgr.lock:
                if active_jid in mgr.jobs:
                    mgr.jobs[active_jid]["manual_seed_override"] = True
                    mgr.jobs[active_jid]["seed_started_at"] = time.time()
                    mgr.jobs[active_jid]["status"] = "seeding"
                    mgr.jobs[active_jid]["note"] = (f"Seeding ({int(seed_mins // 60)}h timer)." if seed_mins >= 60 else "Seeding to peers.")
            mgr._persist_queue(force=True)
            return {"ok": True, "seeding": True, "minutes": seed_mins}
        except Exception:
            pass
    tpath = str(rec.get("torrent_path") or "").strip()
    spath = spath_chk
    if (not tpath or not os.path.isfile(tpath) or not _is_path_in_state_sub(tpath)) and ih and re.fullmatch(r"[0-9a-f]{40}", ih):
        for _sub in ("created", "created_torrents", "torrents"):
            _cand = os.path.join(CONFIG["STATE_DIR"], _sub, f"{ih}.torrent")
            if os.path.isfile(_cand) and _is_path_in_state_sub(_cand):
                tpath = _cand
                break
    if tpath and os.path.isfile(tpath) and _is_path_in_state_sub(tpath) and spath and os.path.exists(spath):
        ok = bool(seed_created_torrent(mgr, tpath, spath, rec, seed_minutes=seed_mins))
        if ok:
            return {"ok": True, "seeding": True, "minutes": seed_mins}
    if str(rec.get("status") or "").lower() == "uploaded" or str(rec.get("category") or "").lower() == "uploads":
        return {"ok": False, "error": "Original .torrent file was deleted — re-publish the file from Upload to seed again."}
    src = str(rec.get("magnet") or rec.get("source") or "").strip()
    if src.lower().startswith(("http://", "https://")):
        ok_u, clean_u, err_u = validate_safe_external_url(src)
        if not ok_u:
            return {"ok": False, "error": err_u or "Blocked seed source URL."}
        src = clean_u
    elif not is_valid_magnet_or_hash(src):
        return {"ok": False, "error": "Invalid magnet or infohash for seeding."}
    seed_dir = spath if (spath and os.path.isdir(spath)) else (os.path.dirname(os.path.abspath(spath)) if spath else "")
    if not src or not seed_dir or not os.path.isdir(seed_dir) or not _is_safe_seed_dir(seed_dir):
        return {"ok": False, "error": "Files not found on disk — cannot start seeding."}
    bt_csv = mgr.trackers_csv or ",".join(CONFIG.get("FALLBACK_TRACKERS") or [])
    opts = {
        "dir": seed_dir,
        "bt-seed-unverified": "true",
        "seed-ratio": seed_ratio,
        "seed-time": str(seed_mins),
        "max-upload-limit": "0",
        "bt-tracker": bt_csv,
    }
    try:
        gid = mgr.engine.rpc("aria2.addUri", [[src], opts])
    except Exception as exc:
        return {"ok": False, "error": f"Could not start seeding: {exc}"}
    job_id = uuid.uuid4().hex[:8]
    sz = int(rec.get("size") or 0)
    with mgr.lock:
        mgr.jobs[job_id] = {
            "id": job_id,
            "gid": gid,
            "source_uri": src,
            "info_hash": ih,
            "dedupe_key": f"seed:{ih or job_id}",
            "manual_seed_override": True,
            "seed_started_at": time.time(),
            "job_dir": seed_dir,
            "owns_job_dir": False,
            "name": rec.get("name") or "Seeding transfer",
            "category": rec.get("category") or "Default",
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
            "note": (f"Seeding ({int(seed_mins // 60)}h timer)." if seed_mins >= 60 else "Seeding to peers."),
            "note_level": "ok",
            "io_cancel": threading.Event(),
            "created_at": time.time(),
        }
    mgr._persist_queue(force=True)
    return {"ok": True, "seeding": True, "minutes": seed_mins}


def toggle_job_seed(mgr, job_id, enable=None):
    """Start (using Settings seed_time, default 6h) or stop seeding a Workstation transfer."""
    from app.core.config import save_uploads
    jid = str(job_id or "").strip()
    if not jid:
        return {"ok": False, "error": "Missing job_id"}
    with mgr.lock:
        job = mgr.jobs.get(jid)
        if not job:
            return {"ok": False, "error": "Transfer not found"}
        gid = job.get("gid")
        cur_status = str(job.get("status") or "").lower()
        is_seed_job = str(job.get("dedupe_key") or "").startswith("seed:")
        ih = str(job.get("info_hash") or "").strip().lower()
        mw_flag = bool(job.get("malware_detected"))
    if cur_status not in ("complete", "seeding"):
        return {"ok": False, "error": "Only completed transfers can be seeded."}
    want = (cur_status != "seeding") if enable is None else bool(enable)
    if not want:
        if gid:
            try:
                mgr.engine.rpc("aria2.forceRemove" if is_seed_job else "aria2.forcePause", [gid])
            except Exception:
                pass
        with mgr.lock:
            if is_seed_job:
                mgr.jobs.pop(jid, None)
            elif jid in mgr.jobs:
                mgr.jobs[jid]["manual_seed_override"] = False
                mgr.jobs[jid]["ul_speed"] = 0
                mgr.jobs[jid]["status"] = "complete"
                mgr.jobs[jid]["note"] = "Seeding stopped."
                mgr.jobs[jid]["note_level"] = "ok"
        if is_seed_job and ih:
            try:
                with mgr.lock:
                    ups = load_uploads()
                    changed = False
                    for u in ups:
                        if str(u.get("info_hash") or "").strip().lower() == ih:
                            u["seeding"] = False
                            u["seed_until"] = 0
                            changed = True
                    if changed:
                        save_uploads(ups)
            except Exception:
                pass
        mgr._persist_queue(force=True)
        return {"ok": True, "seeding": False}

    if mw_flag:
        return {"ok": False, "error": "Blocked: malware was detected in this transfer."}
    ks_err = check_proxy_kill_switch(mgr.settings)
    if ks_err:
        return ks_err

    seed_mins = max(0, min(525600, int(mgr.settings.get("seed_time", 360) or 0)))
    seed_ratio = str(mgr.settings.get("seed_ratio", 0.0) or 0.0)
    if not gid:
        return {"ok": False, "error": "Engine handle unavailable — try Start seeding from Library."}
    try:
        with mgr.lock:
            _ul_job = str((mgr.jobs.get(jid) or {}).get("ul_limit") or "0")
        mgr.engine.rpc("aria2.changeOption", [gid, {"seed-time": str(seed_mins), "seed-ratio": seed_ratio, "max-upload-limit": _ul_job}])
        mgr.engine.rpc("aria2.unpause", [gid])
    except Exception as exc:
        return {"ok": False, "error": f"Could not start seeding: {exc}"}
    with mgr.lock:
        if jid in mgr.jobs:
            mgr.jobs[jid]["manual_seed_override"] = True
            mgr.jobs[jid]["seed_started_at"] = time.time()
            mgr.jobs[jid]["status"] = "seeding"
            mgr.jobs[jid]["note"] = (f"Seeding ({int(seed_mins // 60)}h timer)." if seed_mins >= 60 else ("Seeding (unlimited)." if seed_mins == 0 else f"Seeding ({seed_mins}m timer)."))
            mgr.jobs[jid]["note_level"] = "ok"
    mgr._persist_queue(force=True)
    return {"ok": True, "seeding": True, "minutes": seed_mins, "hours": round(seed_mins / 60.0, 2) if seed_mins else 0}


def compute_auto_peer_opts(settings, speed_history, last_tier=None):
    """Compute (tier, rpc_opts) for adaptive peer scaling, or (None, None) if unchanged."""
    auto_mp = str(settings.get("max_peers", "auto") or "auto").strip().lower() == "auto"
    auto_psl = str(settings.get("bt_request_peer_speed_limit", "auto") or "auto").strip().lower() == "auto"
    if not (auto_mp or auto_psl):
        return None, None
    recent = list(speed_history)[-8:]
    if len(recent) < 4:
        return None, None
    avg_mb = (sum(recent) / len(recent)) / 1048576.0
    peak_mb = max(recent) / 1048576.0
    eff_mb = max(avg_mb, peak_mb * 0.75)
    if eff_mb >= 20.0:
        tier, peers, thresh = "ultra", 240, "8M"
    elif eff_mb >= 8.0:
        tier, peers, thresh = "fast", 200, "4M"
    elif eff_mb >= 2.0:
        tier, peers, thresh = "med", 160, "2M"
    elif eff_mb >= 0.5:
        tier, peers, thresh = "mod", 130, "1500K"
    else:
        if len(recent) < 6 or peak_mb >= 0.5:
            return None, None
        tier, peers, thresh = "low", 100, "1M"
    if tier == last_tier:
        return None, None
    opts = {}
    if auto_mp:
        opts["bt-max-peers"] = str(peers)
    if auto_psl:
        opts["bt-request-peer-speed-limit"] = thresh
    return tier, opts


def scan_directory_size(root, has_jobs):
    """Fast recursive byte total under root via os.scandir."""
    if not os.path.isdir(root):
        return 0
    if not has_jobs:
        try:
            with os.scandir(root) as it:
                if next(it, None) is None:
                    return 0
        except OSError:
            pass

    def _scan(p):
        acc = 0
        try:
            with os.scandir(p) as it:
                for entry in it:
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            acc += _scan(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            acc += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        pass
        except OSError:
            pass
        return acc

    return _scan(root)


def extract_job_info_hash(j):
    ih = str(j.get("info_hash") or "").strip()
    if ih:
        return normalize_btih_hex(ih) or ih.lower()
    src = str(j.get("source_uri") or "")
    m = re.search(r"urn:btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})", src, re.IGNORECASE)
    if m:
        return normalize_btih_hex(m.group(1)) or m.group(1).lower()
    m2 = re.search(r"urn:btmh:1220([a-fA-F0-9]{64})", src, re.IGNORECASE)
    if m2:
        return m2.group(1).lower()
    return ""


def canonical_job_magnet(j):
    src = str(j.get("source_uri") or "").strip()
    if src.lower().startswith("magnet:?"):
        return src
    ih = extract_job_info_hash(j)
    if ih:
        dn = urllib.parse.quote(str(j.get("name") or "Torrent"))
        return f"magnet:?xt=urn:btih:{ih}&dn={dn}"
    return src


def curated_trackers_csv(trackers_csv, extra=None, limit=32, https_only=False):
    from app.core.guards import filter_tracker_urls
    base = [t.strip() for t in (trackers_csv or "").split(",") if t.strip()]
    if not base:
        base = list(CONFIG.get("FALLBACK_TRACKERS") or [])
    merged = filter_tracker_urls(list(extra or []) + base, limit=limit * 2)
    if https_only:
        merged = [u for u in merged if u.lower().startswith("https://")]
    return ",".join(merged[:limit])


def normalize_size_limit(raw, label="Size limit"):
    """Validate a quota/storage/data limit string: '0' (unlimited) or positive M/G/T (e.g. 500M, 10G, 1T)."""
    s = str(raw if raw is not None else "0").strip().upper()
    if s in ("", "0", "OFF", "NONE", "UNLIMITED", "NO LIMIT"):
        return "0"
    if not _SIZE_LIMIT_RE.match(s):
        raise ValueError(f"Invalid {label}: use 0 (unlimited) or a positive size like 500M, 10G, or 1T.")
    val = int(s[:-1])
    unit = s[-1]
    mult = {"M": 1024 ** 2, "G": 1024 ** 3, "T": 1024 ** 4}[unit]
    total = val * mult
    if total < 10 * 1024 ** 2:
        raise ValueError(f"Invalid {label}: minimum limit is 10M (or 0 for unlimited).")
    if total > 100 * (1024 ** 4):
        raise ValueError(f"Invalid {label}: maximum supported limit is 100T.")
    return s


def parse_size_limit_bytes(raw):
    """Parse a validated size limit string into bytes (0 = unlimited)."""
    s = str(raw if raw is not None else "0").strip().upper()
    if not s or s == "0":
        return 0
    if not _SIZE_LIMIT_RE.match(s):
        return 0
    mult = {"M": 1024 ** 2, "G": 1024 ** 3, "T": 1024 ** 4}[s[-1]]
    return int(s[:-1]) * mult


def effective_proxy_url(settings):
    """Resolve the active proxy URL, unifying proxy_url and tor_socks5_proxy."""
    if not isinstance(settings, dict):
        return ""
    px = re.sub(r"[\x00\r\n]+", "", str(settings.get("proxy_url") or "")).strip()
    if px:
        return px if "://" in px else f"http://{px}"
    if settings.get("privacy_mask_ip") or settings.get("anonymous_mode"):
        tor = re.sub(r"[\x00\r\n]+", "", str(settings.get("tor_socks5_proxy") or "")).strip()
        if tor:
            return tor if "://" in tor else ("socks5://" + tor)
    return ""


def _probe_proxy_handshake(scheme, host, port, has_auth=False, timeout=1.5):
    """Perform a minimal protocol handshake against a SOCKS or HTTP proxy."""
    with socket.create_connection((host, port), timeout=timeout) as sock:
        sock.settimeout(timeout)
        if scheme.startswith("socks5"):
            greeting = b"\x05\x02\x00\x02" if has_auth else b"\x05\x01\x00"
            sock.sendall(greeting)
            resp = sock.recv(2)
            if len(resp) < 2 or resp[0] != 0x05 or resp[1] not in ((0x00, 0x02) if has_auth else (0x00,)):
                raise OSError("SOCKS5 handshake rejected")
            return True
        if scheme.startswith("socks4"):
            # Probe with invalid port 0 so proxy rejects immediately without outbound connect.
            sock.sendall(b"\x04\x01\x00\x00\x00\x00\x00\x01\x00")
            resp = sock.recv(8)
            if len(resp) < 2 or resp[0] != 0x00:
                raise OSError("SOCKS4 handshake rejected")
            return True
        if scheme in ("http", "https"):
            sock.sendall(b"OPTIONS * HTTP/1.0\r\nHost: proxy\r\n\r\n")
            resp = sock.recv(16)
            if not resp.startswith(b"HTTP/"):
                raise OSError("HTTP proxy did not return HTTP status")
            return True
        raise OSError(f"Unsupported proxy scheme: {scheme}")


def check_proxy_kill_switch(settings):
    if not ((settings.get("privacy_mask_ip") or settings.get("anonymous_mode")) and settings.get("privacy_kill_switch")):
        return None
    proxy_val = effective_proxy_url(settings)
    if not proxy_val:
        return {"ok": False, "added": 0, "error": "Proxy Kill-Switch active: configure a Proxy or Tor SOCKS5 URL in Settings before starting transfers."}
    safe_label = redact_proxy_url(proxy_val)
    try:
        p_parsed = urllib.parse.urlparse(proxy_val if "://" in proxy_val else "socks5://" + proxy_val)
        scheme = (p_parsed.scheme or "socks5").lower()
        p_host = p_parsed.hostname or ""
        p_port = p_parsed.port or (9050 if scheme.startswith("socks") else 8080)
        if not p_host:
            return {"ok": False, "added": 0, "error": "Proxy Kill-Switch active: invalid proxy hostname."}
        _probe_proxy_handshake(scheme, p_host, p_port, has_auth=bool(p_parsed.username), timeout=1.5)
        return None
    except Exception:
        return {"ok": False, "added": 0, "error": f"Proxy Kill-Switch blocked transfer: proxy {safe_label} is unreachable."}


def get_system_battery_status():
    """Return cross-platform laptop/UPS battery status without mandatory third-party deps."""
    try:
        import psutil
        batt = psutil.sensors_battery()
        if batt is not None and batt.percent is not None:
            pct = max(0, min(100, int(round(float(batt.percent)))))
            plugged = bool(batt.power_plugged) if batt.power_plugged is not None else True
            return {"has_battery": True, "percent": pct, "charging": plugged, "on_battery": not plugged}
    except Exception:
        pass

    if os.name == "nt":
        try:
            import ctypes

            class _SystemPowerStatus(ctypes.Structure):
                _fields_ = [
                    ("ACLineStatus", ctypes.c_ubyte),
                    ("BatteryFlag", ctypes.c_ubyte),
                    ("BatteryLifePercent", ctypes.c_ubyte),
                    ("SystemStatusFlag", ctypes.c_ubyte),
                    ("BatteryLifeTime", ctypes.c_ulong),
                    ("BatteryFullLifeTime", ctypes.c_ulong),
                ]

            st = _SystemPowerStatus()
            if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(st)):
                # BatteryFlag bit 128 (0x80) explicitly means 'No system battery'; 255 means unknown status.
                # Do not treat BatteryLifePercent == 255 alone as 'no battery' (some laptops with charge-limit drivers report 255 briefly).
                no_batt = (st.BatteryFlag != 255 and (st.BatteryFlag & 128) != 0) or (st.BatteryFlag == 255 and st.BatteryLifePercent == 255)
                if not no_batt:
                    pct = None if st.BatteryLifePercent == 255 else max(0, min(100, int(st.BatteryLifePercent)))
                    charging = (st.ACLineStatus == 1) or ((st.BatteryFlag & 8) != 0)
                    return {"has_battery": True, "percent": pct, "charging": charging, "on_battery": not charging}
        except Exception:
            pass
        return {"has_battery": False, "percent": None, "charging": True, "on_battery": False}

    if sys.platform.startswith("linux"):
        try:
            ps_root = "/sys/class/power_supply"
            if os.path.isdir(ps_root):
                for entry in sorted(os.listdir(ps_root)):
                    bdir = os.path.join(ps_root, entry)
                    if not os.path.isdir(bdir):
                        continue
                    # Skip peripheral batteries (Bluetooth mice/keyboards/styluses) whose scope is 'Device'
                    scope_path = os.path.join(bdir, "scope")
                    if os.path.isfile(scope_path):
                        with open(scope_path, "r", encoding="utf-8", errors="ignore") as f:
                            if f.read().strip().lower() == "device":
                                continue
                    is_batt = entry.upper().startswith(("BAT", "CMB")) or entry.lower().startswith(("sbs-", "macsmc-battery", "qcom-battmgr"))
                    type_path = os.path.join(bdir, "type")
                    if not is_batt and os.path.isfile(type_path):
                        with open(type_path, "r", encoding="utf-8", errors="ignore") as f:
                            is_batt = f.read().strip().lower() == "battery"
                    if not is_batt:
                        continue
                    cap_path = os.path.join(bdir, "capacity")
                    pct = None
                    if os.path.isfile(cap_path):
                        try:
                            with open(cap_path, "r", encoding="utf-8", errors="ignore") as f:
                                pct = max(0, min(100, int(f.read().strip())))
                        except Exception:
                            pct = None
                    status_str = ""
                    st_path = os.path.join(bdir, "status")
                    if os.path.isfile(st_path):
                        with open(st_path, "r", encoding="utf-8", errors="ignore") as f:
                            status_str = f.read().strip().lower()
                    charging = status_str != "discharging"
                    return {"has_battery": True, "percent": pct, "charging": charging, "on_battery": not charging}
        except Exception:
            pass
        return {"has_battery": False, "percent": None, "charging": True, "on_battery": False}

    if sys.platform == "darwin":
        try:
            out = subprocess.check_output(["pmset", "-g", "batt"], timeout=1.5, text=True, stderr=subprocess.DEVNULL)
            m = re.search(r"(\d{1,3})%", out)
            if m:
                pct = max(0, min(100, int(m.group(1))))
                on_batt = "Battery Power" in out or "discharging" in out.lower()
                return {"has_battery": True, "percent": pct, "charging": not on_batt, "on_battery": on_batt}
        except Exception:
            pass

    return {"has_battery": False, "percent": None, "charging": True, "on_battery": False}


def collect_history_dedupe_map(history_entries):
    out = {}
    for _he in (history_entries or []):
        if _he.get("status") not in ("complete", "seeding"):
            continue
        _hpath = _he.get("save_path") or ""
        if not has_real_payload_files(_hpath):
            continue
        _hmag = _he.get("magnet") or _he.get("source_uri") or ""
        _hih = normalize_btih_hex(_he.get("info_hash") or "")
        _hkey = canonical_uri_key(_hmag) if _hmag else (f"btih:{_hih}" if _hih else "")
        if _hkey:
            out[_hkey] = (_he.get("name") or os.path.basename(_hpath), _hpath)
        if _hih:
            out[f"btih:{_hih}"] = (_he.get("name") or os.path.basename(_hpath), _hpath)
    return out


def upgrade_magnet_metadata_async(mgr, job_id, uri, opts):
    """If magnet stays stuck resolving without peers, upgrade via verified HTTPS torrent cache."""
    try:
        if (
            mgr.settings.get("anonymous_mode")
            or mgr.settings.get("privacy_mask_ip")
            or mgr.settings.get("privacy_kill_switch")
        ):
            return
        for wait_s, req_timeout in ((2.0, 2.5), (6.0, 4.0)):
            time.sleep(wait_s)
            with mgr.lock:
                job = mgr.jobs.get(job_id)
                if not job or job.get("status") != "resolving" or int(job.get("total_bytes") or 0) > 0:
                    return
                cur_gid = job.get("gid")
            meta_bytes = resolve_magnet_torrent_bytes(uri, timeout=req_timeout, settings=mgr.settings)
            if meta_bytes:
                break
        else:
            return
        with mgr.lock:
            job = mgr.jobs.get(job_id)
            if not job or job.get("status") != "resolving" or int(job.get("total_bytes") or 0) > 0:
                return
            if job.get("gid") != cur_gid:
                return
        b64 = base64.b64encode(meta_bytes).decode("ascii")
        new_gid = mgr.engine.rpc("aria2.addTorrent", [b64, [], opts])
        discard_new = False
        with mgr.lock:
            job = mgr.jobs.get(job_id)
            if not job or job.get("status") != "resolving" or job.get("gid") != cur_gid:
                discard_new = True
            else:
                job["gid"] = new_gid
                job["disk_checked"] = False
        if discard_new:
            try:
                mgr.engine.rpc("aria2.forceRemove", [new_gid])
                mgr.engine.rpc("aria2.removeDownloadResult", [new_gid])
            except Exception:
                pass
            return
        try:
            mgr.engine.rpc("aria2.forceRemove", [cur_gid])
            mgr.engine.rpc("aria2.removeDownloadResult", [cur_gid])
        except Exception:
            pass
        mgr._wake_monitor()
    except Exception:
        pass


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
