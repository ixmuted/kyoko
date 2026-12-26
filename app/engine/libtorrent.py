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
    if not p.hostname:
        raise ValueError("Invalid proxy URL: missing hostname.")
    if sch not in ("socks5", "socks5h", "socks4", "socks4a", "http"):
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
        "connection_speed": 100,
        "peer_connect_timeout": 15,
        "request_queue_time": 3,
        "mixed_mode_algorithm": 0,
        "choking_algorithm": 0,
        "max_peerlist_size": 4000,
        "active_downloads": max_par,
        "active_seeds": max(4, max_par),
        "active_limit": max(50, max_par * 10),
        "dont_count_slow_torrents": True,
        "close_redundant_connections": True,
        "smooth_connects": True,
        "strict_end_game_mode": True,
        "enable_dht": enable_dht,
        "dht_bootstrap_nodes": DHT_BOOTSTRAP_NODES if enable_dht else "",
        "enable_lsd": enable_lpd,
        "enable_upnp": enable_upnp,
        "enable_natpmp": enable_natpmp,
        "enable_incoming_utp": True,
        "enable_outgoing_utp": True,
        "enable_incoming_tcp": True,
        "enable_outgoing_tcp": True,
        "announce_to_all_trackers": announce_all,
        "announce_to_all_tiers": announce_all,
        "request_timeout": 30,
        "peer_timeout": 90,
        "min_announce_interval": 60,
        "max_queued_disk_bytes": cache_mb * 1024 * 1024,
        "aio_threads": 12,
        "checking_mem_usage": 256,
        "file_pool_size": max(40, int(cfg.get("bt_max_open_files", 256) or 256)),
        "send_buffer_watermark": 2 * 1024 * 1024,
        "send_buffer_low_watermark": 512 * 1024,
        "send_buffer_watermark_factor": 150,
        "max_out_request_queue": 1500,
        "max_allowed_in_request_queue": 2000,
        "download_rate_limit": dl_lim,
        "upload_rate_limit": ul_lim,
        "allow_multiple_connections_per_ip": False,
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
        pack["enable_incoming_tcp"] = False
    if bool(cfg.get("strip_peer_agent", True)):
        pack["user_agent"] = "lt/2.0"

    from app.engine.helpers import effective_proxy_url
    proxy = effective_proxy_url(cfg)
    if proxy:
        proxy_patch, _ = _parse_proxy_settings(proxy, lt_mod=_lt, anon=anon)
        pack.update(proxy_patch)
        if net_iface == "" and not enable_dht6:
            pack["listen_interfaces"] = f"0.0.0.0:{bt_port}"
        pack["dht_bootstrap_nodes"] = ""
    return pack


class LibtorrentEngine(LibtorrentFeaturesMixin):
    """Drop-in replacement for Aria2Engine backed by libtorrent with fastresume & speed tuning."""

    name = "libtorrent"

    def __init__(self, lt_module=None):
        self._lt = lt_module if lt_module is not None else _lt
        self.session = None
        self._handles = {}
        self._meta_opts = {}
        self._lock = threading.RLock()
        self._settings = {}
        self._resume_dir = ""
        self._state_path = ""
        self._http_fallback = None
        self._http_gids = set()
        self._pex_enabled = True
        self.auto_recheck_missing = True
        self._missing_recheck_gids = set()
        self._last_missing_scan_ts = {}
        self._last_recheck_ts = {}
        self._last_resume_save_ts = {}

    def start(self, settings=None, max_parallel=None, speed_limit=None, log_fn=None):
        if self._lt is None:
            raise RuntimeError("python-libtorrent is not installed.")
        cfg = dict(settings or {})
        if max_parallel is not None:
            cfg["max_parallel"] = int(max_parallel)
        if speed_limit is not None:
            cfg["dl_limit"] = str(speed_limit)
        self._settings = cfg
        self.auto_recheck_missing = bool(cfg.get("auto_recheck_missing", True))

        anon = bool(cfg.get("anonymous_mode", False)) or bool(cfg.get("privacy_mask_ip", False))
        self._pex_enabled = bool(cfg.get("enable_pex", True)) and not (anon and bool(cfg.get("disable_lpd_pex_anon", True)))

        state_dir = CONFIG["STATE_DIR"]
        os.makedirs(state_dir, exist_ok=True)
        self._resume_dir = os.path.join(state_dir, "fastresume")
        os.makedirs(self._resume_dir, exist_ok=True)
        self._state_path = os.path.join(state_dir, "lt_session.state")

        pack = build_speed_settings_pack(cfg)
        if hasattr(self._lt, "default_settings"):
            try:
                supported = self._lt.default_settings()
                if isinstance(supported, dict):
                    pack = {k: v for k, v in pack.items() if k in supported}
            except Exception:
                pass
        self.session = self._lt.session(pack)
        if self._pex_enabled and hasattr(self.session, "add_extension"):
            try:
                self.session.add_extension("ut_pex")
            except Exception:
                pass
        if hasattr(self.session, "add_extension"):
            try:
                self.session.add_extension("ut_metadata")
            except Exception:
                pass
        if bool(cfg.get("ip_blocklist_enabled", False)) and hasattr(self._lt, "ip_filter"):
            try:
                ipf = self._lt.ip_filter()
                for lo, hi in _BOGON_IPV4_RANGES:
                    ipf.add_rule(lo, hi, 1)
                for lo, hi in _BOGON_IPV6_RANGES:
                    try:
                        ipf.add_rule(lo, hi, 1)
                    except Exception:
                        pass
                self.session.set_ip_filter(ipf)
            except Exception:
                pass
        self._load_session_state()
        if log_fn:
            try:
                log_fn(f"libtorrent {getattr(self._lt, '__version__', '')} initialized (connections={pack['connections_limit']}, UPnP={pack['enable_upnp']})")
            except Exception:
                pass

    def _load_session_state(self):
        if not self.session or not self._state_path or not os.path.isfile(self._state_path) or os.path.islink(self._state_path):
            return
        try:
            with open(self._state_path, "rb") as fh:
                raw = fh.read(4 * 1024 * 1024)
            if raw and hasattr(self._lt, "bdecode") and hasattr(self.session, "load_state"):
                self.session.load_state(self._lt.bdecode(raw))
        except Exception:
            pass

    def _save_session_state(self):
        if not self.session or not self._state_path:
            return
        try:
            if hasattr(self.session, "save_state") and hasattr(self._lt, "bencode"):
                raw = self._lt.bencode(self.session.save_state())
                _atomic_write_private(self._state_path, raw)
        except Exception:
            pass

    def _resume_path(self, key):
        clean = _sanitize_resume_key(key)
        if not clean or not self._resume_dir:
            return ""
        base_real = os.path.realpath(self._resume_dir)
        cand = os.path.join(base_real, f"{clean}.fastresume")
        if os.path.commonpath([base_real, os.path.realpath(cand)]) != base_real:
            return ""
        return cand

    def _save_resume(self, gid, handle):
        if not self._resume_dir or handle is None:
            return
        try:
            if hasattr(handle, "is_valid") and not handle.is_valid():
                return
            if hasattr(handle, "need_save_resume_data") and not handle.need_save_resume_data():
                return
            if hasattr(handle, "write_resume_data_buf"):
                raw = handle.write_resume_data_buf()
            elif hasattr(self._lt, "write_resume_data_buf") and hasattr(handle, "status"):
                raw = self._lt.write_resume_data_buf(handle.status())
            else:
                return
            if raw:
                for key in {gid, self._fastresume_key(gid, handle)}:
                    rp = self._resume_path(key)
                    if rp:
                        _atomic_write_private(rp, raw)
        except Exception:
            pass

    def stop(self):
        with self._lock:
            for gid, h in list(self._handles.items()):
                self._save_resume(gid, h)
            self._save_session_state()
            self._handles.clear()
            self._meta_opts.clear()
            fb = self._http_fallback
            self._http_fallback = None
            self._http_gids.clear()
        if fb is not None:
            try:
                fb.stop()
            except Exception:
                pass
        self.session = None

    def _ensure_http_fallback(self):
        with self._lock:
            if self._http_fallback is None:
                from app.engine.aria2 import Aria2Engine
                fb = Aria2Engine()
                fb.start(settings=self._settings)
                self._http_fallback = fb
            return self._http_fallback

    def _apply_opts_to_handle(self, handle, opts):
        if not opts or handle is None:
            return
        tr_csv = opts.get("bt-tracker") or ""
        if tr_csv and hasattr(handle, "add_tracker"):
            for tier, url in enumerate(
                t.strip() for t in tr_csv.split(",")
                if t.strip() and not t.strip().lower().startswith(("ws://", "wss://"))
            ):
                try:
                    handle.add_tracker({"url": url, "tier": tier})
                except Exception:
                    try:
                        handle.add_tracker(url)
                    except Exception:
                        pass
        if "max-download-limit" in opts and hasattr(handle, "set_download_limit"):
            _dl_lim = _parse_speed_bytes(opts["max-download-limit"])
            handle.set_download_limit(_dl_lim if _dl_lim > 0 else -1)
        if "max-upload-limit" in opts and hasattr(handle, "set_upload_limit"):
            _ul_lim = _parse_speed_bytes(opts["max-upload-limit"])
            handle.set_upload_limit(_ul_lim if _ul_lim > 0 else -1)
        if "bt-prioritize-piece" in opts and hasattr(handle, "set_sequential_download"):
            handle.set_sequential_download(bool(opts["bt-prioritize-piece"]))
        if "select-file" in opts and hasattr(handle, "prioritize_files"):
            sel = {int(x) for x in str(opts["select-file"]).split(",") if x.strip().isdigit()}
            try:
                ti = handle.torrent_file() if hasattr(handle, "torrent_file") else None
                nf = ti.num_files() if ti else 0
                if nf > 0:
                    handle.prioritize_files([4 if (i + 1) in sel else 0 for i in range(nf)])
            except Exception:
                pass
        if not getattr(self, "_pex_enabled", True):
            try:
                tf = getattr(self._lt, "torrent_flags", None)
                dpex = getattr(tf, "disable_pex", None) if tf is not None else None
                if dpex is not None and hasattr(handle, "set_flags"):
                    handle.set_flags(dpex)
            except Exception:
                pass
        if str(opts.get("pause", "")).lower() == "true":
            self._pause_handle(handle)

    @staticmethod
    def _handle_is_valid(handle):
        if handle is None:
            return False
        if hasattr(handle, "is_valid"):
            try:
                return bool(handle.is_valid())
            except Exception:
                return False
        return True

    @staticmethod
    def _is_invalid_handle_err(exc):
        low = str(exc or "").lower()
        return "invalid torrent handle" in low or "libtorrent:20" in low

    def _pause_handle(self, handle):
        """Pause a libtorrent handle strictly so auto_managed cannot resume it into seeding."""
        if not self._handle_is_valid(handle):
            return False
        try:
            tf = getattr(self._lt, "torrent_flags", None)
            am = getattr(tf, "auto_managed", None) if tf is not None else None
            if am is not None and hasattr(handle, "unset_flags"):
                handle.unset_flags(am)
            elif hasattr(handle, "auto_managed"):
                handle.auto_managed(False)
        except Exception as e:
            if self._is_invalid_handle_err(e):
                return False
        if hasattr(handle, "pause"):
            try:
                handle.pause()
            except Exception as e:
                if self._is_invalid_handle_err(e):
                    return False
                raise
        return True

    def _new_gid(self):
        return f"lt_{uuid.uuid4().hex[:12]}"

    def _apply_pex_flag_to_params(self, params):
        if getattr(self, "_pex_enabled", True):
            return
        tf = getattr(self._lt, "torrent_flags", None)
        dpex = getattr(tf, "disable_pex", None) if tf is not None else None
        if dpex is None:
            return
        try:
            if isinstance(params, dict):
                params["flags"] = int(params.get("flags", 0)) | int(dpex)
            elif hasattr(params, "flags"):
                params.flags = params.flags | dpex
        except Exception:
            pass

    def _add_magnet(self, uri, opts):
        save_path = opts.get("dir") or CONFIG["WORK_DIR"]
        os.makedirs(save_path, exist_ok=True)
        params = self._lt.parse_magnet_uri(uri) if hasattr(self._lt, "parse_magnet_uri") else {"url": uri}
        if isinstance(params, dict):
            params["save_path"] = save_path
        else:
            params.save_path = save_path
        tr_csv = str((opts or {}).get("bt-tracker") or "")
        extra_tr = [t.strip() for t in tr_csv.split(",") if t.strip() and not t.strip().lower().startswith(("ws://", "wss://"))]
        if extra_tr:
            if isinstance(params, dict):
                cur_tr = list(params.get("trackers") or [])
                params["trackers"] = list(dict.fromkeys(cur_tr + extra_tr))
            elif hasattr(params, "trackers"):
                cur_tr = list(params.trackers or [])
                params.trackers = list(dict.fromkeys(cur_tr + extra_tr))
        self._apply_pex_flag_to_params(params)
        m_ih = re.search(r"btih:([a-fA-F0-9]{40})", uri)
        if m_ih:
            params = self._load_resume_into_params(params, m_ih.group(1))
        handle = self.session.add_torrent(params)
        gid = self._new_gid()
        self._apply_opts_to_handle(handle, opts)
        if str((opts or {}).get("pause", "")).lower() != "true":
            try:
                if hasattr(handle, "force_reannounce"):
                    handle.force_reannounce()
                if hasattr(handle, "force_dht_announce"):
                    handle.force_dht_announce()
            except Exception:
                pass
        with self._lock:
            self._handles[gid] = handle
            self._meta_opts[gid] = dict(opts)
        return gid

    def _add_torrent_bytes(self, raw_bytes, opts):
        save_path = opts.get("dir") or CONFIG["WORK_DIR"]
        os.makedirs(save_path, exist_ok=True)
        ti = self._lt.torrent_info(self._lt.bdecode(raw_bytes))
        params = {"ti": ti, "save_path": save_path}
        self._apply_pex_flag_to_params(params)
        t_ih = str(ti.info_hash()).lower() if hasattr(ti, "info_hash") else ""
        if t_ih:
            params = self._load_resume_into_params(params, t_ih)
        handle = self.session.add_torrent(params)
        gid = self._new_gid()
        self._apply_opts_to_handle(handle, opts)
        with self._lock:
            self._handles[gid] = handle
            self._meta_opts[gid] = dict(opts)
        return gid

    def _is_checking_state(self, st):
        states = getattr(st, "state", None)
        ts = getattr(self._lt, "torrent_status", None)
        if ts is not None:
            chk_states = (
                getattr(ts, "checking_files", -99),
                getattr(ts, "checking_resume_data", -99),
            )
            if states in chk_states:
                return True
        name = str(states or "").lower()
        return "checking" in name

    def _check_missing_files_and_recheck(self, gid, handle, files, is_checking, force=False):
        if not getattr(self, "auto_recheck_missing", True):
            return False
        if is_checking or not files or not hasattr(handle, "force_recheck"):
            return False
        now = time.time()
        if not force and (now - self._last_missing_scan_ts.get(gid, 0.0) < 5.0):
            return False
        self._last_missing_scan_ts[gid] = now
        missing = False
        for f in files:
            if str(f.get("selected", "true")).lower() != "true":
                continue
            try:
                comp = int(f.get("completedLength") or 0)
                length = int(f.get("length") or 0)
            except (TypeError, ValueError):
                continue
            if comp <= 0:
                continue
            fpath = f.get("path") or ""
            if not fpath:
                continue
            if not os.path.exists(fpath):
                missing = True
                break
            try:
                if length > 0 and os.path.getsize(fpath) == 0:
                    missing = True
                    break
            except OSError:
                missing = True
                break
        if missing and (force or (now - self._last_recheck_ts.get(gid, 0.0) >= 10.0)):
            self._last_recheck_ts[gid] = now
            try:
                if hasattr(handle, "clear_error"):
                    try:
                        handle.clear_error()
                    except Exception:
                        pass
                handle.force_recheck()
                self._missing_recheck_gids.add(gid)
                return True
            except Exception:
                return False
        return False

    def _tell_status(self, gid):
        with self._lock:
            handle = self._handles.get(gid)
            opts = self._meta_opts.get(gid, {})
        if not self._handle_is_valid(handle):
            with self._lock:
                self._handles.pop(gid, None)
            raise RuntimeError(f"GID {gid} is not found")
        try:
            st = handle.status()
        except Exception as e:
            if self._is_invalid_handle_err(e):
                with self._lock:
                    self._handles.pop(gid, None)
                raise RuntimeError(f"GID {gid} is not found") from e
            raise
        status = _state_to_aria2(st)
        is_checking = self._is_checking_state(st)
        has_meta = bool(getattr(st, "has_metadata", False))
        if not has_meta and hasattr(handle, "torrent_file"):
            try:
                has_meta = handle.torrent_file() is not None
            except Exception:
                has_meta = False
        total = int(getattr(st, "total_wanted", 0) or getattr(st, "total", 0) or 0)
        done = int(getattr(st, "total_wanted_done", 0) or getattr(st, "total_done", 0) or 0)
        save_dir = getattr(st, "save_path", "") or opts.get("dir") or CONFIG["WORK_DIR"]
        name = getattr(st, "name", "") or ""
        bt = {"info": {"name": name or _btih_from_handle(handle)}} if (name or has_meta) else {}
        if hasattr(handle, "trackers"):
            try:
                bt["announceList"] = [[t["url"]] for t in (handle.trackers() or []) if isinstance(t, dict) and t.get("url")]
            except Exception:
                pass
        files = self._get_files(gid)
        missing_detected = False
        if is_checking:
            missing_detected = gid in self._missing_recheck_gids
        else:
            if has_meta and done > 0:
                missing_detected = self._check_missing_files_and_recheck(gid, handle, files, is_checking)
                if missing_detected:
                    is_checking = True
            if not is_checking:
                self._missing_recheck_gids.discard(gid)
        now = time.time()
        if has_meta and not is_checking and (now - self._last_resume_save_ts.get(gid, 0.0) >= 30.0):
            self._last_resume_save_ts[gid] = now
            self._save_resume(gid, handle)
        return {
            "gid": gid,
            "status": status,
            "is_checking": is_checking,
            "missing_files_detected": missing_detected,
            "has_metadata": has_meta,
            "totalLength": str(total),
            "completedLength": str(done),
            "uploadLength": str(int(getattr(st, "all_time_upload", 0) or 0)),
            "sessionDownloadLength": str(int(getattr(st, "total_download", 0) or 0)),
            "sessionUploadLength": str(int(getattr(st, "total_upload", 0) or 0)),
            "downloadSpeed": str(int(getattr(st, "download_rate", 0) or 0)),
            "uploadSpeed": str(int(getattr(st, "upload_rate", 0) or 0)),
            "connections": str(int(getattr(st, "num_peers", 0) or 0)),
            "numSeeders": str(int(getattr(st, "num_seeds", 0) or 0)),
            "dir": save_dir,
            "infoHash": _btih_from_handle(handle),
            "errorMessage": str(getattr(st, "error", "") or ""),
            "bittorrent": bt,
            "files": files,
        }

    def _get_files(self, gid):
        with self._lock:
            handle = self._handles.get(gid)
            opts = self._meta_opts.get(gid, {})
        if handle is None:
            return []
        try:
            ti = handle.torrent_file() if hasattr(handle, "torrent_file") else None
            if ti is None:
                return []
            fs = ti.files()
            prog = handle.file_progress() if hasattr(handle, "file_progress") else []
            prios = handle.get_file_priorities() if hasattr(handle, "get_file_priorities") else []
            base = opts.get("dir") or CONFIG["WORK_DIR"]
            out = []
            for i in range(fs.num_files()):
                rel = fs.file_path(i)
                sz = int(fs.file_size(i))
                done = int(prog[i]) if i < len(prog) else 0
                sel = (prios[i] > 0) if i < len(prios) else True
                out.append({
                    "index": str(i + 1),
                    "path": os.path.join(base, rel),
                    "length": str(sz),
                    "completedLength": str(done),
                    "selected": "true" if sel else "false",
                })
            return out
        except Exception:
            return []

    def _get_peers(self, gid):
        with self._lock:
            handle = self._handles.get(gid)
        if handle is None or not hasattr(handle, "get_peer_info"):
            return []
        out = []
        try:
            for pi in handle.get_peer_info() or []:
                ip_port = getattr(pi, "ip", ("", 0))
                ip = ip_port[0] if isinstance(ip_port, (tuple, list)) and ip_port else str(ip_port)
                port = ip_port[1] if isinstance(ip_port, (tuple, list)) and len(ip_port) > 1 else ""
                out.append({
                    "ip": str(ip),
                    "port": str(port),
                    "downloadSpeed": str(int(getattr(pi, "down_speed", 0) or 0)),
                    "uploadSpeed": str(int(getattr(pi, "up_speed", 0) or 0)),
                    "seeder": "true" if (getattr(pi, "progress", 0.0) or 0.0) >= 1.0 else "false",
                })
        except Exception:
            pass
        return out

    def rpc(self, method, params=None):
        params = list(params or [])
        if method == "aria2.getVersion":
            return {"version": f"libtorrent/{getattr(self._lt, '__version__', '2.x')}", "enabledFeatures": ["BitTorrent", "DHT", "LSD", "UPnP", "NAT-PMP", "uTP"]}
        if method == "aria2.addUri":
            uris = params[0] if params else []
            opts = params[1] if len(params) > 1 else {}
            uri = str(uris[0] if uris else "")
            if uri.lower().startswith("magnet:?"):
                return self._add_magnet(uri, opts)
            fb = self._ensure_http_fallback()
            gid = fb.rpc(method, params)
            with self._lock:
                self._http_gids.add(gid)
            return gid
        if method == "aria2.addTorrent":
            raw = base64.b64decode(params[0])
            opts = params[2] if len(params) > 2 else {}
            return self._add_torrent_bytes(raw, opts)
        if params and isinstance(params[0], str):
            with self._lock:
                is_http = params[0] in self._http_gids
                fb = self._http_fallback
            if is_http and fb is not None:
                res = fb.rpc(method, params)
                if method in ("aria2.forceRemove", "aria2.removeDownloadResult"):
                    with self._lock:
                        self._http_gids.discard(params[0])
                return res
        if method == "aria2.tellStatus":
            return self._tell_status(params[0])
        if method == "aria2.getFiles":
            return self._get_files(params[0])
        if method == "aria2.getPeers":
            return self._get_peers(params[0])
        if method == "aria2.changeOption":
            gid, opts = params[0], (params[1] if len(params) > 1 else {})
            with self._lock:
                h = self._handles.get(gid)
                if gid in self._meta_opts:
                    self._meta_opts[gid].update(opts)
            self._apply_opts_to_handle(h, opts)
            return "OK"
        if method == "aria2.changeGlobalOption":
            opts = params[0] if params else {}
            patch = {}
            if "max-overall-download-limit" in opts:
                patch["download_rate_limit"] = _parse_speed_bytes(opts["max-overall-download-limit"])
            if "max-overall-upload-limit" in opts:
                patch["upload_rate_limit"] = _parse_speed_bytes(opts["max-overall-upload-limit"])
            if "download_rate_limit" in patch or "upload_rate_limit" in patch:
                patch["rate_limit_ip_overhead"] = False
                patch["rate_limit_utp"] = False
                patch["mixed_mode_algorithm"] = 0
                patch["choking_algorithm"] = 0
            if "max-concurrent-downloads" in opts:
                patch["active_downloads"] = max(1, min(16, int(opts["max-concurrent-downloads"] or 4)))
            if "all-proxy" in opts:
                anon = bool(self._settings.get("anonymous_mode", False)) or bool(self._settings.get("privacy_mask_ip", False))
                proxy_patch, _ = _parse_proxy_settings(opts.get("all-proxy"), lt_mod=self._lt, anon=anon)
                patch.update(proxy_patch)
            if patch and self.session and hasattr(self.session, "apply_settings"):
                self.session.apply_settings(patch)
            with self._lock:
                fb = self._http_fallback
            if fb is not None:
                try:
                    fb.rpc("aria2.changeGlobalOption", [opts])
                except Exception:
                    pass
            return "OK"
        if method == "aria2.forcePause":
            with self._lock:
                h = self._handles.get(params[0])
            if h:
                if self._pause_handle(h):
                    self._save_resume(params[0], h)
                else:
                    with self._lock:
                        self._handles.pop(params[0], None)
            return params[0]
        if method == "aria2.forcePauseAll":
            with self._lock:
                handles = list(self._handles.items())
                fb = self._http_fallback
            stale = []
            for gid_k, h in handles:
                if not self._pause_handle(h):
                    stale.append(gid_k)
            if stale:
                with self._lock:
                    for gid_k in stale:
                        self._handles.pop(gid_k, None)
            if self.session and hasattr(self.session, "pause"):
                self.session.pause()
            if fb is not None:
                try:
                    fb.rpc("aria2.forcePauseAll")
                except Exception:
                    pass
            return "OK"
        if method == "aria2.unpause":
            with self._lock:
                h = self._handles.get(params[0])
            if not self._handle_is_valid(h):
                with self._lock:
                    self._handles.pop(params[0], None)
                raise RuntimeError(f"GID {params[0]} is not found")
            if hasattr(h, "resume"):
                try:
                    h.resume()
                    self._check_missing_files_and_recheck(
                        params[0], h, self._get_files(params[0]), False, force=True
                    )
                except Exception as e:
                    if self._is_invalid_handle_err(e):
                        with self._lock:
                            self._handles.pop(params[0], None)
                        raise RuntimeError(f"GID {params[0]} is not found") from e
                    raise
            return params[0]
        if method == "aria2.unpauseAll":
            with self._lock:
                fb = self._http_fallback
            if self.session and hasattr(self.session, "resume"):
                self.session.resume()
            if fb is not None:
                try:
                    fb.rpc("aria2.unpauseAll")
                except Exception:
                    pass
            return "OK"
        if method in ("aria2.forceRemove", "aria2.removeDownloadResult"):
            gid = params[0]
            with self._lock:
                h = self._handles.pop(gid, None)
                self._meta_opts.pop(gid, None)
                ih = _btih_from_handle(h) if self._handle_is_valid(h) else ""
                shared = False
                if ih:
                    for other_h in self._handles.values():
                        if self._handle_is_valid(other_h) and _btih_from_handle(other_h) == ih:
                            shared = True
                            break
            if not shared and self._handle_is_valid(h) and self.session and hasattr(self.session, "remove_torrent"):
                try:
                    self.session.remove_torrent(h)
                except Exception:
                    pass
            if not shared:
                for key in (gid, ih):
                    if not key:
                        continue
                    rp = self._resume_path(key)
                    if rp and os.path.isfile(rp):
                        try:
                            os.remove(rp)
                        except OSError:
                            pass
            return gid
        if method == "aria2.changePosition":
            return 0
        raise NotImplementedError(f"Unsupported RPC method: {method}")

    def multicall(self, calls):
        out = []
        for method, params in (calls or []):
            try:
                out.append([self.rpc(method, params)])
            except Exception as e:
                out.append({"faultString": str(e)})
        return out
