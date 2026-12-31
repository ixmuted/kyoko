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
    "allow_overwrite", "reuse_uri", "enable_dht6", "engine_backend", "enable_upnp", "enable_natpmp", "enable_utp",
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


_FUZZY_SEP_RE = re.compile(r"[\s._\-/\\:+()\[\]{},|]+")
_FUZZY_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def _fuzzy_norm(text):
    """Lowercase and strip diacritics for accent- and case-insensitive matching."""
    import unicodedata
    s = unicodedata.normalize("NFKD", str(text or ""))
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn").lower()


def _osa_distance(a, b, max_dist):
    """Bounded Optimal String Alignment (Damerau-Levenshtein) distance with early exit."""
    la, lb = len(a), len(b)
    if abs(la - lb) > max_dist:
        return max_dist + 1
    if a == b:
        return 0
    if la == 0:
        return lb
    if lb == 0:
        return la
    prev2 = None
    prev = list(range(lb + 1))
    for i in range(1, la + 1):
        curr = [i] + [0] * lb
        ai = a[i - 1]
        row_min = i
        for j in range(1, lb + 1):
            cost = 0 if ai == b[j - 1] else 1
            val = min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + cost)
            if i > 1 and j > 1 and ai == b[j - 2] and a[i - 2] == b[j - 1]:
                t_val = prev2[j - 2] + 1
                if t_val < val:
                    val = t_val
            curr[j] = val
            if val < row_min:
                row_min = val
        if row_min > max_dist:
            return max_dist + 1
        prev2, prev = prev, curr
    return prev[lb]


def _max_typos_for(token_len):
    if token_len <= 2:
        return 0
    if token_len <= 4:
        return 1
    if token_len <= 8:
        return 2
    return min(3, token_len // 3)


def _bigram_dice(a, b):
    if len(a) < 2 or len(b) < 2:
        return 0.0
    ba = {}
    for i in range(len(a) - 1):
        g = a[i:i + 2]
        ba[g] = ba.get(g, 0) + 1
    inter = 0
    for i in range(len(b) - 1):
        g = b[i:i + 2]
        c = ba.get(g, 0)
        if c > 0:
            inter += 1
            ba[g] = c - 1
    return (2.0 * inter) / (len(a) - 1 + len(b) - 1)


def _token_fuzzy_score(qt, target_tokens, target_low):
    """Return 0..100 score for how well a single query token matches target text/tokens."""
    if not qt:
        return 100
    best = 0
    for tt in target_tokens:
        if tt == qt:
            return 100
        if tt.startswith(qt):
            best = max(best, 92)
            continue
        if qt in tt:
            best = max(best, 84)
            continue
        # Prefix-window comparison handles extra trailing letters (e.g. "Window" -> "Windo")
        if len(qt) >= 3 and len(tt) >= 3:
            budget = _max_typos_for(max(len(qt), min(len(tt), len(qt))))
            if budget > 0:
                d = _osa_distance(qt, tt, budget)
                if d <= budget:
                    best = max(best, max(45, 80 - d * 14))
                    continue
                if len(tt) > len(qt):
                    pref = tt[:len(qt) + budget]
                    dp = _osa_distance(qt, pref, budget)
                    if dp <= budget:
                        best = max(best, max(42, 76 - dp * 14))
                        continue
                    pref_eq = tt[:len(qt)]
                    de = _osa_distance(qt, pref_eq, budget)
                    if de <= budget:
                        best = max(best, max(44, 78 - de * 14))
                        continue
                elif len(qt) > len(tt) and len(qt) - len(tt) <= budget:
                    # Query slightly longer than target token (e.g. "Window" vs "Windo")
                    d2 = _osa_distance(qt, tt, budget)
                    if d2 <= budget:
                        best = max(best, max(45, 80 - d2 * 14))
                        continue
                if len(qt) >= 4 and len(tt) >= 4:
                    dice = _bigram_dice(qt, tt)
                    if dice >= 0.58:
                        best = max(best, int(35 + dice * 35))
    if best == 0 and qt in target_low:
        return 80
    return best


def fuzzy_score(query, text):
    """Score how well query matches text (0 = no match, higher = better match).

    Handles exact/substring matches, separator-agnostic compact matches, multi-token
    out-of-order matches, and typo-tolerant Damerau-Levenshtein + prefix-window matching
    (e.g. 'Window' matches 'Windo', 'Wnidow' matches 'Window').
    """
    q_norm = _fuzzy_norm(query).strip()
    if not q_norm:
        return 1000
    t_norm = _fuzzy_norm(text)
    if not t_norm:
        return 0
    if q_norm == t_norm:
        return 1000
    idx = t_norm.find(q_norm)
    if idx >= 0:
        return 940 if idx == 0 else max(860, 920 - min(idx, 60))

    q_compact = _FUZZY_ALNUM_RE.sub("", q_norm)
    t_compact = _FUZZY_ALNUM_RE.sub("", t_norm)
    if q_compact and len(q_compact) >= 2 and q_compact in t_compact:
        return 840

    q_toks = [tok for tok in _FUZZY_SEP_RE.split(q_norm) if tok]
    if not q_toks:
        return 1000
    t_toks = [tok for tok in _FUZZY_SEP_RE.split(t_norm) if tok]

    total = 0
    matched = 0
    for qt in q_toks:
        sc = _token_fuzzy_score(qt, t_toks, t_norm)
        if sc > 0:
            matched += 1
            total += sc
    if matched == len(q_toks):
        return max(100, int(total / len(q_toks) * 7.5))

    # Multi-token partial tolerance: allow 1 missed minor token when >= 3 query tokens and >= 75% match
    if len(q_toks) >= 3 and matched >= len(q_toks) - 1 and (matched / len(q_toks)) >= 0.75:
        return max(60, int((total / len(q_toks)) * 5.0))

    # Compact whole-query typo check (e.g. "win11" vs "win 11" or "windo" vs "window")
    if q_compact and t_compact and len(q_compact) >= 3:
        budget = _max_typos_for(len(q_compact))
        if budget > 0:
            if len(t_compact) <= len(q_compact) + budget:
                d = _osa_distance(q_compact, t_compact, budget)
                if d <= budget:
                    return max(80, 420 - d * 90)
            else:
                pref = t_compact[:len(q_compact)]
                dp = _osa_distance(q_compact, pref, budget)
                if dp <= budget:
                    return max(70, 380 - dp * 90)
    return 0


def _regex_or_words(query, use_regex=False):
    """Search matcher: typo-tolerant fuzzy match by default; bounded regex when use_regex=True."""
    q = str(query or "").strip()
    if not q:
        return lambda text: True
    rx = None
    if use_regex and len(q) <= _MAX_REGEX_LEN:
        try:
            rx = re.compile(q, re.IGNORECASE)
        except re.error:
            rx = None

    def _m(text):
        t = str(text or "")
        if rx is not None:
            return bool(rx.search(t))
        return fuzzy_score(q, t) > 0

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
    bases = [os.path.realpath(os.path.join(state_root, sub)) for sub in subdirs]
    for k in ("CREATED_DIR", "TORRENTS_DIR"):
        if CONFIG.get(k):
            bases.append(os.path.realpath(CONFIG[k]))
    for base in bases:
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
    ih_low = str(rec.get("info_hash") or "").strip().lower()
    dedupe_key = f"seed:{ih_low}" if ih_low else ""
    stale_gids = []
    if dedupe_key:
        with mgr.lock:
            for existing_id, existing in list(mgr.jobs.items()):
                ex_dk = str(existing.get("dedupe_key") or "").strip().lower()
                if ex_dk != dedupe_key:
                    continue
                ex_st = str(existing.get("status") or "").lower()
                if ex_st in ("seeding", "active", "queued"):
                    existing["name"] = rec.get("name") or existing.get("name") or os.path.basename(src_path)
                    existing["seed_started_at"] = time.time()
                    existing["note"] = (f"Seeding ({int(seed_minutes // 60)}h timer)." if seed_minutes and seed_minutes >= 60 else "Seeding to peers.")
                    existing["note_level"] = "ok"
                    mgr._persist_queue(force=True)
                    return True
                if existing.get("gid"):
                    stale_gids.append(existing["gid"])
                mgr.jobs.pop(existing_id, None)
        for sgid in stale_gids:
            try:
                mgr.engine.rpc("aria2.forceRemove", [sgid])
            except Exception:
                pass
    with open(torrent_path, "rb") as fh:
        raw_tor = fh.read(_MAX_RAW_TORRENT_FETCH_BYTES * 8)
    b64 = base64.b64encode(raw_tor).decode("ascii")
    bt_csv = mgr.trackers_csv or ",".join(CONFIG.get("FALLBACK_TRACKERS") or [])
    opts = {
        "dir": seed_dir,
        "bt-seed-unverified": "true",
        "kyoko-seed-src": os.path.abspath(src_path),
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
        _search_dirs = [
            CONFIG.get("CREATED_DIR"),
            CONFIG.get("TORRENTS_DIR"),
            os.path.join(CONFIG["STATE_DIR"], "created"),
            os.path.join(CONFIG["STATE_DIR"], "created_torrents"),
            os.path.join(CONFIG["STATE_DIR"], "torrents"),
        ]
        for _d in _search_dirs:
            if not _d:
                continue
            _cand = os.path.join(_d, f"{ih}.torrent")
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


_SIZE_LIMIT_HUMAN_RE = re.compile(r"^([1-9]\d*)\s*(MB|GB|TB|M|G|T)$")
_SPEED_LIMIT_HUMAN_RE = re.compile(r"^([1-9]\d*)\s*(KB/S|MB/S|GB/S|KB|MB|GB|K|M|G)$")


def normalize_speed_limit(raw, label="Speed limit"):
    """Validate a speed limit string: '0' (unlimited) or positive KB/s, MB/s, GB/s up to 10 GB/s."""
    from app.core.guards import MAX_SPEED_BPS
    s = str(raw if raw is not None else "0").strip().upper()
    if s in ("", "0", "OFF", "NONE", "UNLIMITED", "NO LIMIT"):
        return "0"
    m = _SPEED_LIMIT_HUMAN_RE.match(s)
    if not m:
        raise ValueError(f"Invalid {label}: use 0 (Off) or a speed like 64 KB/s, 2 MB/s, or 10 GB/s.")
    num, unit = m.group(1), m.group(2)[0]
    mult = {"K": 1024, "M": 1024 ** 2, "G": 1024 ** 3}[unit]
    if int(num) * mult > MAX_SPEED_BPS:
        raise ValueError(f"{label} cannot exceed 10 GB/s.")
    return f"{num}{unit}"


def normalize_size_limit(raw, label="Size limit"):
    """Validate a quota/storage/data limit string: '0' (unlimited) or positive MB/GB/TB (e.g. 500 MB, 10 GB, 1 TB, 10G)."""
    s = str(raw if raw is not None else "0").strip().upper()
    if s in ("", "0", "OFF", "NONE", "UNLIMITED", "NO LIMIT"):
        return "0"
    m = _SIZE_LIMIT_HUMAN_RE.match(s)
    if not m:
        raise ValueError(f"Invalid {label}: use 0 (Off) or a positive size like 500 MB, 10 GB, or 1 TB.")
    val = int(m.group(1))
    unit = m.group(2)[0]
    mult = {"M": 1024 ** 2, "G": 1024 ** 3, "T": 1024 ** 4}[unit]
    total = val * mult
    if total < 10 * 1024 ** 2:
        raise ValueError(f"Invalid {label}: minimum limit is 10 MB (or 0 for Off).")
    if total > 100 * (1024 ** 4):
        raise ValueError(f"Invalid {label}: maximum supported limit is 100 TB.")
    return f"{val}{unit}"


def parse_size_limit_bytes(raw):
    """Parse a validated size limit string into bytes (0 = unlimited)."""
    s = str(raw if raw is not None else "0").strip().upper()
    if not s or s == "0":
        return 0
    m = _SIZE_LIMIT_HUMAN_RE.match(s)
    if not m:
        return 0
    mult = {"M": 1024 ** 2, "G": 1024 ** 3, "T": 1024 ** 4}[m.group(2)[0]]
    return int(m.group(1)) * mult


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


from app.engine.helpers_torrent import (  # noqa: E402, F401
    DriveZipMixin,
    _bdecode_at,
    _fetch_one,
    extract_magnet_infohash,
    extract_magnet_trackers,
    fetch_history_details,
    fetch_upload_details,
    open_folder_target,
    parse_torrent_summary,
    resolve_magnet_torrent_bytes,
    verify_torrent_infohash,
)
