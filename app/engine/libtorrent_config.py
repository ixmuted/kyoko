import os
import re
import time
import uuid
import base64
import tempfile
import threading
import urllib.parse

from app.core.config import CONFIG

try:
    import libtorrent as _lt
except Exception:
    _lt = None

DHT_BOOTSTRAP_NODES = (
    "dht.libtorrent.org:25401,"
    "router.bittorrent.com:6881,"
    "router.utorrent.com:6881,"
    "dht.transmissionbt.com:6881,"
    "dht.aelitis.com:6881"
)

_SAFE_KEY_RE = re.compile(r"^[A-Za-z0-9_-]{4,64}$")

_BOGON_IPV4_RANGES = (
    ("0.0.0.0", "0.255.255.255"),
    ("10.0.0.0", "10.255.255.255"),
    ("100.64.0.0", "100.127.255.255"),
    ("127.0.0.0", "127.255.255.255"),
    ("169.254.0.0", "169.254.255.255"),
    ("172.16.0.0", "172.31.255.255"),
    ("192.0.0.0", "192.0.0.255"),
    ("192.0.2.0", "192.0.2.255"),
    ("192.168.0.0", "192.168.255.255"),
    ("198.18.0.0", "198.19.255.255"),
    ("198.51.100.0", "198.51.100.255"),
    ("203.0.113.0", "203.0.113.255"),
    ("224.0.0.0", "255.255.255.255"),
)

_BOGON_IPV6_RANGES = (
    ("::", "::1"),
    ("fc00::", "fdff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
    ("fe80::", "febf:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
    ("ff00::", "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
)


def _atomic_write_private(path, data):
    parent = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(parent, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".kyoko_lt_", dir=parent)
    try:
        try:
            os.chmod(tmp, 0o600)
        except OSError:
            pass
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        os.replace(tmp, path)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _sanitize_resume_key(raw):
    s = str(raw or "").strip().lower()
    return s if _SAFE_KEY_RE.match(s) else ""


def _parse_proxy_settings(proxy_url, lt_mod=None, anon=False):
    """Parse proxy URL into libtorrent settings_pack patch. Rejects https:// proxies."""
    proxy = str(proxy_url or "").strip()
    patch = {}
    if not proxy:
        if lt_mod is not None and hasattr(lt_mod, "proxy_type_t"):
            patch["proxy_type"] = lt_mod.proxy_type_t.none
        patch["proxy_hostname"] = ""
        patch["proxy_port"] = 0
        patch["proxy_username"] = ""
        patch["proxy_password"] = ""
        if not anon:
            patch["force_proxy"] = False
            patch["proxy_peer_connections"] = False
            patch["proxy_tracker_connections"] = False
            patch["proxy_hostnames"] = False
        return patch, False

    p = urllib.parse.urlparse(proxy if "://" in proxy else f"socks5://{proxy}")
    sch = (p.scheme or "").lower()
    if sch == "https":
        raise ValueError("https:// proxy URLs are not supported by libtorrent (use http:// or socks5://).")
    if sch == "socks4a":
        raise ValueError("socks4a:// is not supported by libtorrent without local DNS leaks (use socks5h:// instead).")
    if not p.hostname:
        raise ValueError("Invalid proxy URL: missing hostname.")
    if sch not in ("socks5", "socks5h", "socks4", "http"):
        raise ValueError(f"Unsupported proxy scheme: {sch}")

    patch["proxy_hostname"] = p.hostname
    patch["proxy_port"] = p.port or (9050 if sch.startswith("socks") else 8080)
    patch["proxy_username"] = urllib.parse.unquote(p.username) if p.username else ""
    patch["proxy_password"] = urllib.parse.unquote(p.password) if p.password else ""
    if lt_mod is not None and hasattr(lt_mod, "proxy_type_t"):
        has_auth = bool(p.username)
        if sch.startswith("socks5"):
            patch["proxy_type"] = lt_mod.proxy_type_t.socks5_pw if has_auth else lt_mod.proxy_type_t.socks5
        elif sch.startswith("socks4"):
            patch["proxy_type"] = lt_mod.proxy_type_t.socks4
        elif sch == "http":
            patch["proxy_type"] = lt_mod.proxy_type_t.http_pw if has_auth else lt_mod.proxy_type_t.http
    # Force all peer/tracker/DNS traffic through the proxy and disable leak vectors.
    patch["force_proxy"] = True
    patch["proxy_hostnames"] = True
    patch["proxy_peer_connections"] = True
    patch["proxy_tracker_connections"] = True
    patch["enable_upnp"] = False
    patch["enable_natpmp"] = False
    patch["enable_lsd"] = False
    patch["enable_dht"] = False
    patch["enable_incoming_utp"] = False
    patch["enable_outgoing_utp"] = False
    patch["enable_incoming_tcp"] = False
    return patch, True


class LibtorrentFeaturesMixin:
    """Force recheck/reannounce, super-seeding, sequential, trackers, magnet export, and session stats."""

    def force_recheck(self, gid):
        with self._lock:
            h = self._handles.get(gid)
        if h is not None and hasattr(h, "force_recheck"):
            h.force_recheck()
            return True
        return False

    def force_reannounce(self, gid, seconds=0, tracker_index=-1):
        with self._lock:
            h = self._handles.get(gid)
        if h is not None and hasattr(h, "force_reannounce"):
            h.force_reannounce(seconds, tracker_index)
            return True
        return False

    def set_super_seeding(self, gid, enabled=True):
        with self._lock:
            h = self._handles.get(gid)
        if h is not None and hasattr(h, "super_seeding"):
            h.super_seeding(bool(enabled))
            return True
        return False

    def set_sequential(self, gid, enabled=True):
        with self._lock:
            h = self._handles.get(gid)
        if h is not None and hasattr(h, "set_sequential_download"):
            h.set_sequential_download(bool(enabled))
            return True
        return False

    def set_file_priorities(self, gid, priorities):
        with self._lock:
            h = self._handles.get(gid)
        if h is not None and hasattr(h, "prioritize_files"):
            h.prioritize_files(list(priorities))
            return True
        return False

    def get_trackers(self, gid):
        with self._lock:
            h = self._handles.get(gid)
        if h is None or not hasattr(h, "trackers"):
            return []
        try:
            return list(h.trackers() or [])
        except Exception:
            return []

    def add_trackers(self, gid, urls):
        with self._lock:
            h = self._handles.get(gid)
        if h is None or not hasattr(h, "add_tracker"):
            return 0
        added = 0
        for idx, url in enumerate(urls or []):
            u = str(url or "").strip()
            if not u:
                continue
            try:
                h.add_tracker({"url": u, "tier": idx})
                added += 1
            except Exception:
                pass
        return added

    def export_magnet(self, gid):
        with self._lock:
            h = self._handles.get(gid)
        if h is None or self._lt is None:
            return ""
        if hasattr(self._lt, "make_magnet_uri"):
            try:
                return str(self._lt.make_magnet_uri(h))
            except Exception:
                pass
        try:
            ih = str(h.info_hash()).lower()
            return f"magnet:?xt=urn:btih:{ih}" if ih else ""
        except Exception:
            return ""

    def save_all_resume_data(self):
        saved = 0
        with self._lock:
            items = list(self._handles.items())
        for gid, h in items:
            self._save_resume(gid, h)
            saved += 1
        self._save_session_state()
        return saved

    def get_session_stats(self):
        with self._lock:
            count = len(self._handles)
            fb_active = self._http_fallback is not None
        stats = {"engine": "libtorrent", "handles": count, "http_fallback_active": fb_active}
        if self.session is not None and hasattr(self.session, "status"):
            try:
                ss = self.session.status()
                stats["dht_nodes"] = int(getattr(ss, "dht_nodes", 0) or 0)
                stats["download_rate"] = int(getattr(ss, "download_rate", 0) or 0)
                stats["upload_rate"] = int(getattr(ss, "upload_rate", 0) or 0)
                stats["num_peers"] = int(getattr(ss, "num_peers", 0) or 0)
                stats["has_incoming_connections"] = bool(getattr(ss, "has_incoming_connections", False))
            except Exception:
                pass
        return stats

    def _fastresume_key(self, gid, handle=None, info_hash=""):
        ih = _sanitize_resume_key(info_hash)
        if not ih and handle is not None:
            try:
                ih = _sanitize_resume_key(handle.info_hash())
            except Exception:
                ih = ""
        return ih or _sanitize_resume_key(gid)

    def _load_resume_into_params(self, params, info_hash):
        ih = _sanitize_resume_key(info_hash)
        if not ih or not self._resume_dir:
            return params
        rp = self._resume_path(ih)
        if not rp or not os.path.isfile(rp) or os.path.islink(rp):
            return params
        try:
            with open(rp, "rb") as fh:
                raw = fh.read(4 * 1024 * 1024)
            if not raw:
                return params
            if hasattr(self._lt, "read_resume_data"):
                rp_obj = self._lt.read_resume_data(raw)
                sp = params["save_path"] if isinstance(params, dict) else getattr(params, "save_path", "")
                if sp:
                    if isinstance(rp_obj, dict):
                        rp_obj["save_path"] = sp
                    else:
                        rp_obj.save_path = sp
                return rp_obj
            if isinstance(params, dict):
                params["resume_data"] = raw
            elif hasattr(params, "resume_data"):
                params.resume_data = raw
        except Exception:
            pass
        return params


def is_libtorrent_available():
    global _lt
    if _lt is None:
        try:
            import libtorrent as _loaded_lt
            _lt = _loaded_lt
        except Exception:
            pass
    return _lt is not None


def _parse_speed_bytes(val):
    s = str(val or "0").strip().upper()
    if not s or s == "0":
        return 0
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([KMG])?", s)
    if not m:
        return 0
    from app.core.guards import MAX_LIBTORRENT_RATE_BPS
    num = float(m.group(1))
    mult = {"K": 1024, "M": 1024 * 1024, "G": 1024 * 1024 * 1024}.get(m.group(2) or "", 1)
    bps = int(num * mult)
    if bps <= 0:
        return 0
    return min(bps, MAX_LIBTORRENT_RATE_BPS)


def _btih_from_handle(h):
    try:
        ih = h.info_hash() if hasattr(h, "info_hash") else None
        return str(ih).lower() if ih else ""
    except Exception:
        return ""


def _state_to_aria2(st):
    states = getattr(st, "state", None)
    if getattr(st, "paused", False):
        return "paused"
    if _lt is not None:
        try:
            tf = getattr(_lt, "torrent_flags", None)
            pf = getattr(tf, "paused", None) if tf is not None else None
            st_flags = getattr(st, "flags", None)
            if pf is not None and st_flags is not None and (int(st_flags) & int(pf)):
                return "paused"
        except Exception:
            pass
    err = getattr(st, "error", "")
    if err:
        return "error"
    if _lt is not None:
        ts = getattr(_lt, "torrent_status", None)
        if ts is not None:
            if states in (getattr(ts, "seeding", -1), getattr(ts, "finished", -1)):
                return "complete"
            if states in (getattr(ts, "queued_for_checking", -1),):
                return "waiting"
    if getattr(st, "is_finished", False) or getattr(st, "is_seeding", False):
        return "complete"
    return "active"


def build_speed_settings_pack(cfg):
    """Build a high-speed libtorrent settings dict modeled on arvidn/libtorrent defaults."""
    bt_port = max(1024, min(65535, int(cfg.get("bt_port", 6881) or 6881)))
    max_par = max(1, min(16, int(cfg.get("max_parallel", 4) or 4)))
    raw_mp = str(cfg.get("max_peers", "auto") or "auto").strip().lower()
    per_torrent = 200 if raw_mp == "auto" else max(10, min(500, int(raw_mp)))
    global_conns = max(300, min(1200, per_torrent * max(2, min(4, max_par))))
    cache_mb = max(16, min(512, int(cfg.get("disk_cache_mb", 64) or 64)))
    dl_lim = _parse_speed_bytes(cfg.get("alt_dl_limit") if cfg.get("alt_speed_enabled") else cfg.get("dl_limit"))
    ul_lim = _parse_speed_bytes(cfg.get("alt_ul_limit") if cfg.get("alt_speed_enabled") else cfg.get("ul_limit"))
    anon = bool(cfg.get("anonymous_mode", False)) or bool(cfg.get("privacy_mask_ip", False))
    enable_dht = bool(cfg.get("enable_dht", True)) and not (anon and bool(cfg.get("disable_dht_anon", True)))
    enable_dht6 = bool(cfg.get("enable_dht6", True)) and not anon
    enable_lpd = bool(cfg.get("enable_lpd", True)) and not (anon and bool(cfg.get("disable_lpd_pex_anon", True)))
    enable_upnp = bool(cfg.get("enable_upnp", True)) and not anon
    enable_natpmp = bool(cfg.get("enable_natpmp", True)) and not anon
    enable_utp = bool(cfg.get("enable_utp", True)) and not anon and not bool(cfg.get("privacy_kill_switch", False))
    announce_all = bool(cfg.get("announce_to_all_trackers", True))
    req_crypto = bool(cfg.get("require_crypto", False)) or anon
    net_iface = str(cfg.get("net_interface") or "").strip()

    if net_iface:
        listen_ifaces = f"{net_iface}:{bt_port}"
    elif anon or not enable_dht6:
        listen_ifaces = f"0.0.0.0:{bt_port}"
    else:
        listen_ifaces = f"0.0.0.0:{bt_port},[::]:{bt_port}"

    pack = {
        "listen_interfaces": listen_ifaces,
        "connections_limit": global_conns,
        "connection_speed": 200,
        "peer_connect_timeout": 15,
        "request_queue_time": 10,
        "mixed_mode_algorithm": 0,
        "choking_algorithm": 0,
        "max_peerlist_size": 4000,
        "active_downloads": max_par,
        "active_seeds": max(4, max_par),
        "active_limit": max(50, max_par * 10),
        "dont_count_slow_torrents": True,
        "close_redundant_connections": True,
        "smooth_connects": False,
        "strict_end_game_mode": False,
        "use_dht_as_fallback": False,
        "enable_dht": enable_dht,
        "dht_bootstrap_nodes": DHT_BOOTSTRAP_NODES if enable_dht else "",
        "enable_lsd": enable_lpd,
        "enable_upnp": enable_upnp,
        "enable_natpmp": enable_natpmp,
        "enable_incoming_utp": enable_utp,
        "enable_outgoing_utp": enable_utp,
        "enable_incoming_tcp": True,
        "enable_outgoing_tcp": True,
        "announce_to_all_trackers": announce_all,
        "announce_to_all_tiers": announce_all,
        "request_timeout": 30,
        "peer_timeout": 90,
        "min_announce_interval": 60,
        "max_queued_disk_bytes": cache_mb * 1024 * 1024,
        "aio_threads": 16,
        "checking_mem_usage": 256,
        "file_pool_size": max(40, int(cfg.get("bt_max_open_files", 256) or 256)),
        "send_buffer_watermark": 5 * 1024 * 1024,
        "send_buffer_low_watermark": 1 * 1024 * 1024,
        "send_buffer_watermark_factor": 150,
        "max_out_request_queue": 5000,
        "max_allowed_in_request_queue": 5000,
        "download_rate_limit": dl_lim,
        "upload_rate_limit": ul_lim,
        "allow_multiple_connections_per_ip": True,
        "rate_limit_ip_overhead": False,
        "rate_limit_utp": False,
        "ignore_limits_on_local_network": False,
    }
    if req_crypto and _lt is not None and hasattr(_lt, "enc_policy"):
        pack["out_enc_policy"] = _lt.enc_policy.forced
        pack["in_enc_policy"] = _lt.enc_policy.forced
    if anon:
        pack["anonymous_mode"] = True
        pack["force_proxy"] = True
        pack["proxy_hostnames"] = True
        pack["proxy_peer_connections"] = True
        pack["proxy_tracker_connections"] = True
        pack["enable_incoming_utp"] = False
        pack["enable_outgoing_utp"] = False
        pack["enable_incoming_tcp"] = False
    if bool(cfg.get("strip_peer_agent", True)):
        pack["user_agent"] = "lt/2.0"

    from app.engine.helpers import effective_proxy_url
    proxy = effective_proxy_url(cfg)
    if proxy:
        proxy_patch, _ = _parse_proxy_settings(proxy, lt_mod=_lt, anon=anon)
        pack.update(proxy_patch)
        if net_iface == "":
            pack["listen_interfaces"] = f"127.0.0.1:{bt_port}"
        pack["dht_bootstrap_nodes"] = ""
    return pack


