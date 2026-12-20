# kyoko/engine_parts/batch_helpers.py — Smart dedupe, kill-switch, curated trackers, and async magnet cache helpers.

import os
import time
import base64
import socket
import urllib.parse

from kyoko.config import CONFIG, canonical_uri_key, has_real_payload_files, normalize_btih_hex
from kyoko.engine_parts.torrent_meta import resolve_magnet_torrent_bytes


def curated_trackers_csv(trackers_csv, extra=None, limit=32):
    base = [t.strip() for t in (trackers_csv or "").split(",") if t.strip()]
    if not base:
        base = list(CONFIG.get("FALLBACK_TRACKERS") or [])
    merged = list(dict.fromkeys(list(extra or []) + base))
    return ",".join(merged[:limit])


def check_proxy_kill_switch(settings):
    if not (settings.get("privacy_mask_ip") and settings.get("privacy_kill_switch")):
        return None
    proxy_val = str(settings.get("tor_socks5_proxy") or "").strip()
    if not proxy_val:
        return {"ok": False, "added": 0, "error": "Proxy Kill-Switch active: configure a VPN/Tor SOCKS5 proxy URL in Settings before starting transfers."}
    try:
        p_parsed = urllib.parse.urlparse(proxy_val if "://" in proxy_val else "socks5://" + proxy_val)
        p_host = p_parsed.hostname or ""
        p_port = p_parsed.port or 9050
        if not p_host:
            return {"ok": False, "added": 0, "error": "Proxy Kill-Switch active: invalid proxy hostname."}
        with socket.create_connection((p_host, p_port), timeout=1.5):
            pass
        return None
    except Exception:
        return {"ok": False, "added": 0, "error": f"Proxy Kill-Switch blocked transfer: proxy {proxy_val} is unreachable."}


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
        time.sleep(2.0)
        with mgr.lock:
            job = mgr.jobs.get(job_id)
            if not job or job.get("status") != "resolving" or int(job.get("total_bytes") or 0) > 0:
                return
            cur_gid = job.get("gid")
        meta_bytes = resolve_magnet_torrent_bytes(uri, timeout=1.5)
        if not meta_bytes:
            return
        with mgr.lock:
            job = mgr.jobs.get(job_id)
            if not job or job.get("status") != "resolving" or int(job.get("total_bytes") or 0) > 0:
                return
            if job.get("gid") != cur_gid:
                return
        b64 = base64.b64encode(meta_bytes).decode("ascii")
        new_gid = mgr.engine.rpc("aria2.addTorrent", [b64, [], opts])
        with mgr.lock:
            job = mgr.jobs.get(job_id)
            if job and job.get("gid") == cur_gid:
                job["gid"] = new_gid
                job["disk_checked"] = False
        try:
            mgr.engine.rpc("aria2.forceRemove", [cur_gid])
            mgr.engine.rpc("aria2.removeDownloadResult", [cur_gid])
        except Exception:
            pass
        mgr._wake_monitor()
    except Exception:
        pass
