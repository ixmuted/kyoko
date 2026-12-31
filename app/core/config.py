import os
import re
import sys
import json
import time
import shutil
import socket
import hashlib
import platform
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

try:
    import google.colab
    from IPython.display import display, HTML, JSON
    from google.colab import output as colab_output
    from google.colab import drive as colab_drive
    IN_COLAB = True
except Exception:
    IN_COLAB = False
    display = HTML = JSON = colab_output = colab_drive = None

DEFAULT_WORK_DIR = (
    os.environ.get("KYOKO_WORK_DIR")
    or ("/content/kyoko_workspace" if IN_COLAB else str(Path.home() / "Downloads" / "Kyoko Downloads"))
)
STATE_DIR = (
    os.environ.get("KYOKO_STATE_DIR")
    or ("/content/.kyoko" if IN_COLAB else str(Path.home() / ".kyoko"))
)

DEFAULT_SETTINGS = {
    "download_dir": DEFAULT_WORK_DIR,
    "max_parallel": 4,
    "dl_limit": "0",
    "ul_limit": "0",
    "dl_ul_limit": "64K",
    "max_storage_limit": "0",
    "daily_data_limit": "0",
    "min_battery_percent": 0,
    "battery_saver_on_battery": False,
    "alt_speed_enabled": False,
    "alt_dl_limit": "2M",
    "alt_ul_limit": "512K",
    "alt_schedule_enabled": False,
    "alt_schedule_start": "09:00",
    "alt_schedule_end": "23:00",
    "disk_cache_mb": 64,
    "sequential": False,
    "start_paused": False,
    "first_last_piece": False,
    "auto_recheck_missing": True,
    "auto_drive": False,
    "keep_running_in_background": True,
    "seed_ratio": 0.0,
    "seed_time": 360,
    "seed_downloads": False,
    "bt_port": 6881,
    "max_peers": "auto",
    "enable_dht": True,
    "enable_pex": True,
    "engine_backend": "libtorrent",
    "enable_upnp": True,
    "enable_natpmp": True,
    "enable_utp": True,
    "announce_to_all_trackers": True,
    "enable_lpd": True,
    "require_crypto": False,
    "proxy_url": "",
    "net_interface": "",
    "categories": ["Default"],
    "rss_feeds": [],
    "rss_poll_minutes": 15,
    "custom_search_urls": [],
    "auto_cat_rules": [
        {"ext": "mkv,mp4,avi,mov,webm", "category": "Videos"},
        {"ext": "iso,dmg,exe,msi,deb,rpm,AppImage", "category": "Software"},
        {"ext": "flac,mp3,wav,ogg,m4a", "category": "Music"},
    ],
    "notify_on_complete": True,
    "notify_on_error": True,
    "notify_on_upload": True,
    "notify_sound": False,
    "notify_custom_sound_name": "",
    "notify_custom_sound_b64": "",
    "notify_browser_desktop": False,
    "notify_toasts": True,
    "notify_badge": False,
    "auto_update_check": True,
    "auto_update_install": False,
    "developer_mode": False,
    "default_sort": "added_desc",
    "theme": "system",
    "ui_font": "editorial",
    "time_format": "12h",
    "ext_landing_page": "/",
    "regex_search_default": False,
    "auto_search_as_you_type": False,
    "clear_workstation_on_complete": False,
    "min_seeders_default": 0,
    "lan_enabled": False,
    "lan_tls": False,
    "lan_allowed_ips": "",
    "lan_port": 6888,
    "strict_origin_guard": True,
    "csp_strict": True,
    "safe_search": False,
    "security_protection_level": "normal",
    "malware_guard": True,
    "blocked_extensions": ".exe,.bat,.cmd,.scr,.vbs,.ps1,.msi,.com,.pif",
    "search_rate_limit": 1000,
    "api_rate_limit": 5000,
    "rsa_sign_responses": True,
    "malware_magic_scan": True,
    "deep_content_scan": True,
    "native_av_scan": True,
    "online_hash_reputation": False,
    "virustotal_api_key": "",
    "malwarebazaar_api_key": "",
    "auto_sha512_verify": True,
    "privacy_mask_ip": False,
    "anonymous_mode": False,
    "tor_socks5_proxy": "",
    "strip_peer_agent": True,
    "webtorrent_enabled": False,
    "torrent_engine_mode": "auto",
    "search_source_default": "all",
    "privacy_kill_switch": False,
    "disable_lpd_pex_anon": True,
    "disable_dht_anon": True,
    "doh_enabled": False,
    "allow_lan_indexers": False,
    "allow_loopback_indexers": False,
    "ephemeral_mode": False,
    "card_detail_level": "balanced",
    "show_saved_path_on_cards": False,
    "save_device_zip_mode": "multi_only",
    "zip_compression_level": "store",
    "auto_cleanup_temp_zips": True,
    "dedupe_downloads": True,
    "show_save_to_device_btn": "auto",
    "e2ee_backup_enabled": True,
    "security_audit_enabled": True,
    "ip_blocklist_enabled": False,
    "https_trackers_only": False,
    "enable_dht6": True,
    "file_allocation": "trunc",
    "max_connections_per_server": 16,
    "split_count": 16,
    "min_split_size": "1M",
    "piece_retry_wait": 2,
    "max_tries": 8,
    "connect_timeout": 15,
    "tracker_timeout": 15,
    "bt_request_peer_speed_limit": "auto",
    "bt_max_open_files": 256,
    "bt_metadata_timeout": 90,
    "auto_refresh_trackers": True,
    "peer_exchange_interval": 60,
    "optimize_concurrent_downloads": True,
    "save_metadata": True,
    "check_integrity": False,
    "allow_overwrite": True,
    "reuse_uri": True,
    "user_agent": "KYOKO/2.0",
}

def _build_state_paths(state_dir):
    """Return the organized subfolder layout under STATE_DIR."""
    s = state_dir
    return {
        "STATE_DIR": s,
        # Root (everyday user-facing config)
        "SETTINGS_FILE": os.path.join(s, "settings.json"),
        "SHORTCUTS_FILE": os.path.join(s, "shortcuts.json"),
        # Data & library records
        "QUEUE_FILE": os.path.join(s, "data", "queue.json"),
        "HISTORY_FILE": os.path.join(s, "data", "history.json"),
        "UPLOADS_FILE": os.path.join(s, "data", "uploads.json"),
        "DAILY_USAGE_FILE": os.path.join(s, "data", "usage", "daily_usage.json"),
        "SEARCH_HISTORY_FILE": os.path.join(s, "data", "search", "search_history.json"),
        # Engine internals
        "SESSION_FILE": os.path.join(s, "engine", "sessions", "aria2.session"),
        "LT_SESSION_FILE": os.path.join(s, "engine", "sessions", "lt_session.state"),
        "DHT_FILE": os.path.join(s, "engine", "sessions", "dht.dat"),
        "DHT6_FILE": os.path.join(s, "engine", "sessions", "dht6.dat"),
        "FASTRESUME_DIR": os.path.join(s, "engine", "fastresume"),
        "TORRENTS_DIR": os.path.join(s, "engine", "torrents"),
        "CREATED_DIR": os.path.join(s, "engine", "created"),
        # Security keys & audit log
        "AUTH_TOKEN_FILE": os.path.join(s, "security", "keys", "auth_token"),
        "RSA_PRIVATE_FILE": os.path.join(s, "security", "keys", "rsa_2048_private.pem"),
        "RSA_PUBLIC_FILE": os.path.join(s, "security", "keys", "rsa_2048_public.pem"),
        "AES_KEY_FILE": os.path.join(s, "security", "keys", ".kyoko_aes256.key"),
        "SECURITY_LOG_FILE": os.path.join(s, "security", "logs", "security.log"),
        # Runtime logs
        "ARIA2_LOG_FILE": os.path.join(s, "logs", "aria2.log"),
        # Temporary caches & staged uploads
        "TMP_ZIPS_DIR": os.path.join(s, "cache", "tmp_zips"),
        "UPLOADS_DIR": os.path.join(s, "cache", "uploads"),
    }


_LEGACY_STATE_MAP = (
    ("queue.json", ("data", "queue.json")),
    ("history.json", ("data", "history.json")),
    ("uploads.json", ("data", "uploads.json")),
    ("daily_usage.json", ("data", "usage", "daily_usage.json")),
    ("search_history.json", ("data", "search", "search_history.json")),
    ("aria2.session", ("engine", "sessions", "aria2.session")),
    ("lt_session.state", ("engine", "sessions", "lt_session.state")),
    ("dht.dat", ("engine", "sessions", "dht.dat")),
    ("dht6.dat", ("engine", "sessions", "dht6.dat")),
    ("fastresume", ("engine", "fastresume")),
    ("torrents", ("engine", "torrents")),
    ("created", ("engine", "created")),
    ("auth_token", ("security", "keys", "auth_token")),
    ("rsa_2048_private.pem", ("security", "keys", "rsa_2048_private.pem")),
    ("rsa_2048_public.pem", ("security", "keys", "rsa_2048_public.pem")),
    (".kyoko_aes256.key", ("security", "keys", ".kyoko_aes256.key")),
    ("security.log", ("security", "logs", "security.log")),
    ("aria2.log", ("logs", "aria2.log")),
    ("tmp_zips", ("cache", "tmp_zips")),
    ("uploads", ("cache", "uploads")),
)


def migrate_legacy_state_layout(state_dir=None):
    """Safely move legacy flat files in STATE_DIR into the v1.3 organized subfolders."""
    import shutil as _shutil

    sdir = state_dir or CONFIG["STATE_DIR"]
    if not sdir or not os.path.isdir(sdir):
        return
    for old_name, new_parts in _LEGACY_STATE_MAP:
        old_path = os.path.join(sdir, old_name)
        new_path = os.path.join(sdir, *new_parts)
        if not os.path.exists(old_path) or os.path.exists(new_path):
            continue
        try:
            parent = os.path.dirname(new_path)
            os.makedirs(parent, mode=0o700, exist_ok=True)
            _shutil.move(old_path, new_path)
        except OSError:
            pass


CONFIG = {
    "APP_NAME": "KYOKO",
    "WORK_DIR": DEFAULT_WORK_DIR,
    **_build_state_paths(STATE_DIR),
    "DRIVE_MOUNT": "/content/drive",
    "DRIVE_SUBDIR": "MyDrive/KYOKO",
    "DEFAULT_PORT": 6888,
    "DEFAULT_PARALLEL": 4,
    "MAX_IO_WORKERS": 3,
    "FAT32_LIMIT_BYTES": int(4 * 1024 ** 3) - 1,
    "DISK_RESERVE_BYTES": int(512 * 1024 ** 2),
    "COPY_CHUNK_BYTES": 8 * 1024 * 1024,
    "HTTP_CHUNK_BYTES": 1 * 1024 * 1024,
    "STALL_TIMEOUT_SEC": 300,
    "MONITOR_INTERVAL_SEC": 1.0,
    "TRACKER_SOURCES": [
        "https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_best.txt",
        "https://cdn.jsdelivr.net/gh/ngosang/trackerslist@master/trackers_best.txt",
        "https://cf.trackerslist.com/best.txt",
        "https://raw.githubusercontent.com/XIU2/TrackersListCollection/master/best.txt",
        "https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_best_ip.txt",
        "https://newtrackon.com/api/stable",
    ],
    "FALLBACK_TRACKERS": [
        "udp://tracker.opentrackr.org:1337/announce",
        "udp://open.stealth.si:80/announce",
        "udp://tracker.torrent.eu.org:451/announce",
        "udp://open.demonii.com:1337/announce",
        "udp://open.tracker.cl:1337/announce",
        "udp://exodus.desync.com:6969/announce",
        "udp://tracker.qu.ax:6969/announce",
        "udp://tracker-udp.gbitt.info:80/announce",
        "udp://tracker.theoks.net:6969/announce",
        "udp://tracker.corpscorp.online:80/announce",
        "udp://tracker.startwork.cv:1337/announce",
        "udp://tracker.bittor.pw:1337/announce",
        "udp://tracker.dler.org:6969/announce",
        "udp://explodie.org:6969/announce",
        "udp://tracker.t-rb.org:6969/announce",
        "udp://tracker.ixuexi.click:6969/announce",
        "udp://tracker.edkj.club:6969/announce",
        "udp://tracker.tiny-vps.com:6969/announce",
        "udp://tracker.fnix.net:6969/announce",
        "udp://retracker01-msk-virt.corbina.net:80/announce",
        "udp://public.popcorn-tracker.org:6969/announce",
        "http://tracker.opentrackr.org:1337/announce",
        "http://tracker2.dler.org:80/announce",
        "http://tracker.dler.com:6969/announce",
        "http://bt1.archive.org:6969/announce",
        "http://bt2.archive.org:6969/announce",
        "https://tracker.aburaya.live:443/announce",
        "https://track3r.site:443/announce",
        "https://tracker.tamersunion.org:443/announce",
        "https://1.tracker.eu.org:443/announce",
        "https://tracker.bt4g.com:443/announce",
        "wss://tracker.openwebtorrent.com",
        "wss://tracker.btorrent.xyz",
        "wss://tracker.webtorrent.dev",
    ],
}

_SENSITIVE_SETTINGS_KEYS = (
    "proxy_url",
    "tor_socks5_proxy",
    "notify_webhook_url",
    "jackett_api_key",
    "rss_auth_header",
    "virustotal_api_key",
    "malwarebazaar_api_key",
)

def _ensure_state_dir():
    sdir = CONFIG["STATE_DIR"]
    os.makedirs(sdir, mode=0o700, exist_ok=True)
    try:
        os.chmod(sdir, 0o700)
    except OSError:
        pass
    migrate_legacy_state_layout(sdir)
    for sub in (
        "data",
        os.path.join("data", "usage"),
        os.path.join("data", "search"),
        "engine",
        os.path.join("engine", "sessions"),
        os.path.join("engine", "fastresume"),
        os.path.join("engine", "torrents"),
        os.path.join("engine", "created"),
        "security",
        os.path.join("security", "keys"),
        os.path.join("security", "logs"),
        "logs",
        "cache",
        os.path.join("cache", "tmp_zips"),
        os.path.join("cache", "uploads"),
    ):
        try:
            os.makedirs(os.path.join(sdir, sub), mode=0o700, exist_ok=True)
        except OSError:
            pass

def _load_state_json(path, context, expected_type):
    """Load an AES-256-GCM encrypted (or legacy plaintext) JSON state file safely."""
    try:
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as fh:
                raw = json.load(fh)
            from app.core.security import decrypt_json_at_rest
            data = decrypt_json_at_rest(raw, context)
            if isinstance(data, expected_type):
                return data
    except Exception:
        pass
    return None


def _save_state_json(path, context, data):
    """Persist user state atomically (0600) wrapped in AES-256-GCM authenticated encryption."""
    from app.core.guards import atomic_write_json
    from app.core.security import encrypt_json_at_rest
    _ensure_state_dir()
    atomic_write_json(path, encrypt_json_at_rest(data, context), mode=0o600)


def load_settings():
    """Load persisted KYOKO settings (AES-256-GCM at rest) merged over defaults."""
    merged = dict(DEFAULT_SETTINGS)
    saved = _load_state_json(CONFIG["SETTINGS_FILE"], "settings.json", dict)
    if isinstance(saved, dict):
        try:
            from app.core.security import decrypt_secret_at_rest
            for k in _SENSITIVE_SETTINGS_KEYS:
                if isinstance(saved.get(k), str) and saved[k].startswith("aes256gcm:"):
                    saved[k] = decrypt_secret_at_rest(saved[k])
        except Exception:
            pass
        merged.update(saved)
    if not merged.get("download_dir"):
        merged["download_dir"] = DEFAULT_WORK_DIR
    CONFIG["WORK_DIR"] = os.path.abspath(os.path.expanduser(merged["download_dir"]))
    try:
        os.makedirs(CONFIG["WORK_DIR"], exist_ok=True)
    except OSError:
        pass
    return merged


def save_settings(settings):
    """Persist KYOKO settings atomically (0600) encrypted at rest with AES-256-GCM."""
    to_write = dict(settings)
    has_crypto = False
    try:
        import cryptography  # noqa: F401
        has_crypto = True
    except ImportError:
        has_crypto = False
    has_sensitive = any(isinstance(to_write.get(k), str) and to_write.get(k).strip() for k in _SENSITIVE_SETTINGS_KEYS)
    if has_sensitive:
        if has_crypto:
            from app.core.security import encrypt_secret_at_rest
            for k in _SENSITIVE_SETTINGS_KEYS:
                val = to_write.get(k)
                if isinstance(val, str) and val.strip():
                    to_write[k] = encrypt_secret_at_rest(val)
        else:
            print("[KYOKO][SECURITY] cryptography unavailable; sensitive settings stored without AES-256-GCM encryption.", file=sys.stderr)
    _save_state_json(CONFIG["SETTINGS_FILE"], "settings.json", to_write)


DEFAULT_SHORTCUTS = {
    "focus_search": "/",
    "command_palette": "ctrl+k",
    "open_torrent_search": "ctrl+shift+f",
    "add_torrent": "n",
    "toggle_alt_speed": "a",
    "toggle_theme": "t",
    "select_all": "ctrl+a",
    "go_home": "g h",
    "go_hub": "g d",
    "go_upload": "g u",
    "go_history": "g y",
    "go_settings": "g s",
    "go_help": "g ?",
    "close_modal": "escape",
}


def load_shortcuts():
    """Load persisted custom keyboard shortcuts merged over defaults."""
    merged = dict(DEFAULT_SHORTCUTS)
    saved = _load_state_json(CONFIG["SHORTCUTS_FILE"], "shortcuts.json", dict)
    if isinstance(saved, dict):
        for k, v in saved.items():
            if k in merged and isinstance(v, str) and v.strip():
                merged[k] = v.strip().lower()
    return merged


def save_shortcuts(shortcuts):
    """Persist custom keyboard shortcuts atomically (AES-256-GCM) to disk."""
    clean = dict(DEFAULT_SHORTCUTS)
    if isinstance(shortcuts, dict):
        for k, v in shortcuts.items():
            if k in clean and isinstance(v, str) and v.strip():
                clean[k] = v.strip().lower()
    _save_state_json(CONFIG["SHORTCUTS_FILE"], "shortcuts.json", clean)
    return clean


def load_search_history():
    """Load persistent search history buckets from disk (AES-256-GCM)."""
    data = _load_state_json(CONFIG["SEARCH_HISTORY_FILE"], "search_history.json", dict)
    return data if isinstance(data, dict) else {}


def save_search_history(data):
    """Persist search history buckets atomically (AES-256-GCM) to disk."""
    _save_state_json(CONFIG["SEARCH_HISTORY_FILE"], "search_history.json", data if isinstance(data, dict) else {})


def load_uploads():
    """Load persisted created/uploaded torrent records from disk (AES-256-GCM)."""
    data = _load_state_json(CONFIG["UPLOADS_FILE"], "uploads.json", list)
    return data if isinstance(data, list) else []


def save_uploads(items):
    """Persist created/uploaded torrent records atomically (AES-256-GCM) to disk."""
    _save_state_json(CONFIG["UPLOADS_FILE"], "uploads.json", items if isinstance(items, list) else [])


COLAB_UNSUPPORTED_SETTINGS = frozenset({
    "lan_enabled", "lan_allowed_ips", "lan_port", "bt_port",
    "enable_lpd", "net_interface", "notify_browser_desktop",
    "enable_dht6",
})


MAX_HISTORY_ENTRIES = 100_000
MAX_BOOKMARKS_ENTRIES = 100_000
MAX_UPLOADS_ENTRIES = 100_000


def count_history_and_bookmarks(entries):
    """Return (non_bookmarked_count, bookmarked_count) for a history list."""
    hist_cnt = 0
    bm_cnt = 0
    for it in entries or ():
        if isinstance(it, dict) and str(it.get("status") or "").lower() == "bookmarked":
            bm_cnt += 1
        else:
            hist_cnt += 1
    return hist_cnt, bm_cnt


def load_history():
    """Load persistent transfer history entries (newest first, AES-256-GCM)."""
    data = _load_state_json(CONFIG["HISTORY_FILE"], "history.json", list)
    return data if isinstance(data, list) else []


def save_history(entries):
    """Persist transfer history atomically (AES-256-GCM, without dropping entries)."""
    try:
        _save_state_json(CONFIG["HISTORY_FILE"], "history.json", list(entries))
    except Exception:
        pass

def reset_settings_to_defaults():
    """Reset persisted settings.json back to DEFAULT_SETTINGS."""
    fresh = dict(DEFAULT_SETTINGS)
    fresh["download_dir"] = CONFIG["WORK_DIR"]
    save_settings(fresh)
    return fresh

def configure_paths(work_dir=None, state_dir=None):
    """Update runtime workspace and state paths (used by Android / custom hosts)."""
    if work_dir:
        w = os.path.abspath(os.path.expanduser(str(work_dir)))
        CONFIG["WORK_DIR"] = w
        DEFAULT_SETTINGS["download_dir"] = w
    if state_dir:
        s = os.path.abspath(os.path.expanduser(str(state_dir)))
        CONFIG.update(_build_state_paths(s))
        migrate_legacy_state_layout(s)

import os
import re
import sys
import json
import time
import shutil
import socket
import hashlib
import platform
import sysconfig
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

def fmt_bytes(n):
    """Format a byte count into human-readable units."""
    n = max(0.0, float(n or 0))
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1024.0 or unit == "TB":
            return f"{n:.2f} {unit}" if unit in ("GB", "TB") else f"{n:.1f} {unit}"
        n /= 1024.0
    return "0 B"

def fmt_eta(sec):
    """Format seconds into compact human-readable duration."""
    if sec is None or sec < 0 or sec > 604800:
        return "--"
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    if h > 0:
        return f"{h}h {m:02d}m"
    if m > 0:
        return f"{m}m {s:02d}s"
    return f"{s}s"

def sanitize_filename(name):
    """Strip unsafe filesystem characters and bound path segment length."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", str(name or "")).strip(". ")
    return cleaned[:140] or f"kyoko_{int(time.time())}"

def get_free_space(path):
    """Return available bytes on the filesystem containing path."""
    try:
        target = path if os.path.exists(path) else os.path.dirname(path) or os.getcwd()
        while target and not os.path.exists(target):
            parent = os.path.dirname(target)
            if parent == target:
                break
            target = parent
        return shutil.disk_usage(target or ".").free
    except OSError:
        return 0

def is_drive_mounted():
    """Detect whether Google Drive is currently mounted in Colab."""
    if not IN_COLAB:
        return False
    return os.path.ismount(CONFIG["DRIVE_MOUNT"]) or os.path.isdir(
        os.path.join(CONFIG["DRIVE_MOUNT"], "MyDrive")
    )

def find_free_port(preferred=None):
    """Allocate preferred port if available, otherwise an open localhost TCP port."""
    if preferred:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", int(preferred)))
                return int(preferred)
        except OSError:
            pass
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

def fetch_live_trackers(max_trackers=40, settings=None):
    """Fetch fresh public BitTorrent trackers via SSRF-safe fetcher with deduplicated fallback."""
    from app.core.guards import filter_tracker_urls
    if isinstance(settings, dict):
        if settings.get("privacy_kill_switch"):
            return []
        if settings.get("auto_refresh_trackers") is False:
            return filter_tracker_urls(CONFIG["FALLBACK_TRACKERS"], limit=max_trackers)
    proxy = ""
    if isinstance(settings, dict):
        proxy = str(settings.get("tor_socks5_proxy") or settings.get("proxy_url") or "").strip()

    from app.core.security import open_safe_external_url
    max_body = 512 * 1024
    trackers = []
    for url in CONFIG["TRACKER_SOURCES"]:
        try:
            with open_safe_external_url(url, headers={"User-Agent": "KYOKO-Engine"}, timeout=3, proxy=proxy or None) as resp:
                raw = resp.read(max_body)
                for line in raw.decode("utf-8", errors="ignore").splitlines():
                    t = line.strip()
                    if t.startswith(("udp://", "http://", "https://", "wss://")):
                        trackers.append(t)
                        if len(trackers) >= max_trackers:
                            break
            if len(trackers) >= 15:
                break
        except Exception:
            continue

    return filter_tracker_urls(trackers + CONFIG["FALLBACK_TRACKERS"], limit=max_trackers)

def normalize_btih_hex(raw_hash):
    """Normalize 40-char hex or 32-char Base32 BTIH infohash into 40-char lowercase hex."""
    s = (raw_hash or "").strip()
    if re.fullmatch(r"[0-9a-fA-F]{40}", s):
        return s.lower()
    if re.fullmatch(r"[A-Za-z2-7]{32}", s):
        try:
            import base64 as _b64
            return _b64.b32decode(s.upper()).hex().lower()
        except Exception:
            return s.lower()
    return s.lower()

def canonical_uri_key(uri):
    """Compute a stable deduplication key for a magnet URI or torrent URL."""
    s = (uri or "").strip()
    low = s.lower()
    if low.startswith("magnet:?"):
        m = re.search(r"xt=urn:btih:([a-z0-9]{32,40})", low)
        if m:
            return f"btih:{normalize_btih_hex(m.group(1))}"
        m2 = re.search(r"xt=urn:btmh:1220([a-f0-9]{64})", low)
        if m2:
            return f"btmh:{m2.group(1)}"
    return f"uri:{hashlib.sha256(s.encode('utf-8', errors='ignore')).hexdigest()}"

def has_real_payload_files(path):
    """Return True only if path points to at least one real non-empty downloaded payload file."""
    if not path or not os.path.exists(path):
        return False
    ignore_ext = (".aria2", ".part", ".tmp")
    ignore_names = {"dht.dat", "dht6.dat", "aria2.log", "aria2.session"}
    try:
        if os.path.isfile(path):
            bn = os.path.basename(path).lower()
            return bn not in ignore_names and not bn.endswith(ignore_ext) and os.path.getsize(path) > 0
        if os.path.isdir(path):
            for _root, _dirs, files in os.walk(path):
                for fn in files:
                    low = fn.lower()
                    if low in ignore_names or low.endswith(ignore_ext):
                        continue
                    fp = os.path.join(_root, fn)
                    try:
                        if os.path.isfile(fp) and os.path.getsize(fp) > 0:
                            return True
                    except OSError:
                        continue
            return False
    except OSError:
        return False
    return False

def parse_batch_text_inputs(raw_text, allow_local_paths=True):
    """
    Parse one or multiple magnet URIs, raw info hashes (40-char hex,
    32-char Base32, 64-char BTv2), local .torrent paths (when allow_local_paths=True),
    or .torrent HTTP(S) URLs.
    Returns (valid_entries, invalid_tokens) where each valid entry is
    (kind, payload, label, dedupe_key).
    """
    from app.core.guards import MAX_TORRENT_FILE_BYTES, is_safe_http_url

    raw_chunks = re.split(r"[\r\n]+|,(?=\s*(?:magnet:|https?://|urn:btih:|urn:btmh:|[A-Fa-f0-9]{40}\b|[A-Za-z2-7]{32}\b|[A-Fa-f0-9]{64}\b))", raw_text or "", flags=re.I)
    tokens = []
    for chunk in raw_chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
        if chunk.lower().startswith(("magnet:?", "http://", "https://")):
            tokens.append(chunk.strip('"').strip("'").rstrip(","))
        else:
            for sub in re.split(r"[\s,]+", chunk):
                sub = sub.strip().strip('"').strip("'")
                if sub:
                    tokens.append(sub)
    valid = []
    invalid = []
    seen_batch = set()

    for tok in tokens:
        low = tok.lower()
        entry = None
        if low.startswith("magnet:?"):
            dn_match = re.search(r"[?&]dn=([^&]+)", tok)
            label = urllib.parse.unquote(dn_match.group(1)).replace("+", " ") if dn_match else "Magnet Link"
            entry = ("uri", tok, label[:80], canonical_uri_key(tok))
        elif low.startswith(("http://", "https://")):
            if not is_safe_http_url(tok, block_private=True):
                invalid.append(tok[:48])
                continue
            label = os.path.basename(tok.split("?")[0]) or "Remote Torrent"
            entry = ("uri", tok, label[:80], canonical_uri_key(tok))
        elif low.startswith("urn:btih:") and re.fullmatch(r"[A-Fa-f0-9]{40}", tok[9:]):
            ih = tok[9:]
            uri = f"magnet:?xt=urn:btih:{ih.upper()}"
            entry = ("uri", uri, f"InfoHash {ih[:10].upper()}...", f"btih:{ih.lower()}")
        elif low.startswith("urn:btih:") and re.fullmatch(r"[A-Za-z2-7]{32}", tok[9:]):
            b32 = tok[9:]
            hex_ih = normalize_btih_hex(b32)
            uri = f"magnet:?xt=urn:btih:{hex_ih.upper()}"
            entry = ("uri", uri, f"Base32 {b32[:10].upper()}...", f"btih:{hex_ih}")
        elif low.startswith("urn:btmh:1220") and re.fullmatch(r"[A-Fa-f0-9]{64}", tok[13:]):
            ih2 = tok[13:]
            uri = f"magnet:?xt=urn:btmh:1220{ih2.lower()}"
            entry = ("uri", uri, f"BTv2 {ih2[:10].lower()}...", f"btmh:{ih2.lower()}")
        elif re.fullmatch(r"[A-Fa-f0-9]{40}", tok):
            uri = f"magnet:?xt=urn:btih:{tok.upper()}"
            entry = ("uri", uri, f"InfoHash {tok[:10].upper()}...", f"btih:{tok.lower()}")
        elif re.fullmatch(r"[A-Za-z2-7]{32}", tok):
            hex_ih = normalize_btih_hex(tok)
            uri = f"magnet:?xt=urn:btih:{hex_ih.upper()}"
            entry = ("uri", uri, f"Base32 {tok[:10].upper()}...", f"btih:{hex_ih}")
        elif re.fullmatch(r"[A-Fa-f0-9]{64}", tok):
            uri = f"magnet:?xt=urn:btmh:1220{tok.lower()}"
            entry = ("uri", uri, f"BTv2 {tok[:10].lower()}...", f"btmh:{tok.lower()}")
        elif allow_local_paths and low.endswith(".torrent") and os.path.isfile(tok) and not os.path.islink(tok):
            try:
                if os.path.getsize(tok) > MAX_TORRENT_FILE_BYTES:
                    invalid.append(tok[:48])
                    continue
                with open(tok, "rb") as tf:
                    raw_bytes = tf.read(MAX_TORRENT_FILE_BYTES + 1)
                if len(raw_bytes) > MAX_TORRENT_FILE_BYTES:
                    invalid.append(tok[:48])
                    continue
                key = f"file:{hashlib.sha256(raw_bytes).hexdigest()}"
                entry = ("torrent_bytes", raw_bytes, os.path.basename(tok)[:80], key)
            except OSError:
                invalid.append(tok[:48])
                continue
        else:
            invalid.append(tok[:48])
            continue

        if entry[3] not in seen_batch:
            seen_batch.add(entry[3])
            valid.append(entry)

    return valid, invalid

def list_job_files(job_dir):
    """Recursively list completed payload files inside a job directory."""
    found = []
    if not job_dir or not os.path.isdir(job_dir):
        return found
    for root, _, filenames in os.walk(job_dir):
        for fn in filenames:
            if fn.endswith(".aria2"):
                continue
            full = os.path.join(root, fn)
            if os.path.isfile(full):
                rel = os.path.relpath(full, job_dir)
                try:
                    sz = os.path.getsize(full)
                except OSError:
                    sz = 0
                found.append({"rel": rel, "full": full, "size": sz})
    found.sort(key=lambda x: x["size"], reverse=True)
    return found

def is_externally_managed():
    """Return True if the active Python environment is PEP 668 externally managed."""
    try:
        stdlib = sysconfig.get_path("stdlib")
        return bool(stdlib and os.path.exists(os.path.join(stdlib, "EXTERNALLY-MANAGED")))
    except Exception:
        return False

def bootstrap_local_venv(venv_dir=".venv", requirements_path="requirements.txt"):
    """Create a local virtualenv and install optional dependencies safely without PEP 668 errors."""
    import venv

    venv_path = os.path.abspath(venv_dir)
    if not os.path.isdir(venv_path):
        venv.create(venv_path, with_pip=True)
    pip_bin = os.path.join(venv_path, "Scripts" if os.name == "nt" else "bin", "pip")
    if os.path.isfile(requirements_path):
        cmd = [pip_bin, "install", "--quiet", "--disable-pip-version-check", "-r", requirements_path]
    else:
        cmd = [pip_bin, "install", "--quiet", "--disable-pip-version-check", "rich"]
    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"[KYOKO] Optional dependencies installed in {venv_path}. Run with `{venv_dir}/bin/python kyoko.py`.")
        return True
    except Exception:
        print("[KYOKO] Could not install optional TUI packages into .venv. You can still run `python3 kyoko.py --web`.")
        return False

def _refresh_import_paths():
    """Ensure newly installed user-site or system packages are importable in-process."""
    import importlib
    import site
    try:
        user_site = site.getusersitepackages()
        if user_site and os.path.isdir(user_site) and user_site not in sys.path:
            site.addsitedir(user_site)
    except Exception:
        pass
    importlib.invalidate_caches()


def _deps_skip_cache(update_key=None):
    cache_dir = CONFIG.get("CACHE_DIR") or os.path.join(CONFIG.get("STATE_DIR", os.path.expanduser("~/.kyoko")), "cache")
    path = os.path.join(cache_dir, "deps_skip.json")
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
            if not isinstance(data, dict):
                data = {}
    except Exception:
        data = {}
    if update_key:
        data[update_key] = True
        try:
            os.makedirs(cache_dir, exist_ok=True)
            with open(path, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
        except Exception:
            pass
    return data


def ensure_package_installed(import_name, pip_spec=None, apt_package=None, silent=False, log_fn=None, timeout=90):
    """Auto-install a Python package safely across venvs, PEP 668 systems, and Debian/Ubuntu."""
    import importlib
    import importlib.util
    _refresh_import_paths()
    try:
        importlib.import_module(import_name)
        return True
    except Exception:
        pass
    if getattr(sys, "frozen", False) or os.environ.get("KYOKO_SKIP_AUTO_INSTALL") == "1":
        return False

    cache_key = f"{sys.executable}::{import_name}"
    if _deps_skip_cache().get(cache_key):
        return False

    def log(msg):
        if silent:
            return
        if log_fn:
            log_fn(msg)
        else:
            print(f"[KYOKO] {msg}")

    spec = pip_spec or import_name
    cmds = []
    if importlib.util.find_spec("pip") is not None:
        base_pip = [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check"]
        in_venv = (
            getattr(sys, "base_prefix", sys.prefix) != sys.prefix
            or bool(os.environ.get("VIRTUAL_ENV") or os.environ.get("CONDA_PREFIX"))
        )
        if in_venv or not is_externally_managed():
            cmds.append(base_pip + [spec])
        if is_externally_managed():
            cmds.append(base_pip + ["--break-system-packages", spec])
            cmds.append(base_pip + ["--user", "--break-system-packages", spec])
        else:
            cmds.append(base_pip + ["--user", spec])

    if apt_package and platform.system().lower() == "linux" and shutil.which("apt-get"):
        is_root = hasattr(os, "geteuid") and os.geteuid() == 0
        sudo = "" if is_root else ("sudo -n " if shutil.which("sudo") else "")
        cmds.append(["bash", "-c", f"{sudo}apt-get update -qq && {sudo}apt-get install -y -qq {apt_package}"])

    if not cmds:
        _deps_skip_cache(cache_key)
        return False

    log(f"{import_name} not found — installing automatically...")
    for cmd in cmds:
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=timeout)
            _refresh_import_paths()
            importlib.import_module(import_name)
            log(f"{import_name} installed successfully.")
            return True
        except Exception:
            continue
    _deps_skip_cache(cache_key)
    return False


def ensure_requirements_installed(include_rich=True, silent=False, log_fn=None):
    """Ensure all missing Python requirements are installed automatically on first run."""
    if getattr(sys, "frozen", False) or os.environ.get("KYOKO_SKIP_AUTO_INSTALL") == "1":
        return {}
    results = {}
    results["libtorrent"] = ensure_libtorrent_installed(log_fn=log_fn if not silent else (lambda _m: None))
    if include_rich:
        results["rich"] = ensure_rich_installed(silent=silent)
    # Also scan requirements.txt for any additional packages
    req_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "requirements.txt")
    if os.path.isfile(req_path):
        import re
        handled = {"libtorrent", "rich"}
        import_aliases = {"pysocks": "socks", "pyyaml": "yaml", "pillow": "PIL"}
        apt_aliases = {
            "cryptography": "python3-cryptography",
            "pysocks": "python3-socks",
            "defusedxml": "python3-defusedxml",
        }
        try:
            with open(req_path, "r", encoding="utf-8") as fh:
                for raw in fh:
                    line = raw.split("#", 1)[0].strip()
                    if not line or line.startswith("-"):
                        continue
                    m = re.match(r"^([A-Za-z0-9_.-]+)", line)
                    if not m:
                        continue
                    name = m.group(1).lower()
                    if name in handled:
                        continue
                    mod = import_aliases.get(name, name.replace("-", "_"))
                    results[name] = ensure_package_installed(
                        mod,
                        pip_spec=line,
                        apt_package=apt_aliases.get(name),
                        silent=silent,
                        log_fn=log_fn,
                    )
        except Exception:
            pass
    return results


def ensure_rich_installed(silent=False):
    """Ensure `rich` is installed for the terminal dashboard, including on PEP 668 systems."""
    if ensure_package_installed("rich", pip_spec="rich>=15.0.0", apt_package="python3-rich", silent=silent):
        return True
    if not silent:
        print(
            "[KYOKO] Optional `rich` TUI not installed (using clean CLI). "
            "Install via `sudo apt install -y python3-rich` or `python3 -m venv .venv`."
        )
    return False

def resolve_aria2_binary():
    """Return executable path for aria2c, honoring KYOKO_ARIA2_BIN (e.g. bundled Android libaria2c.so)."""
    env_bin = str(os.environ.get("KYOKO_ARIA2_BIN") or "").strip()
    if env_bin and os.path.isfile(env_bin) and os.access(env_bin, os.X_OK):
        return env_bin
    return shutil.which("aria2c")

def ensure_aria2_installed(log_fn=None):
    """Ensure aria2c is installed across Colab, Linux, macOS, Termux, Android, and Windows."""
    if resolve_aria2_binary():
        return True

    def log(msg):
        if log_fn:
            log_fn(msg)
        else:
            print(f"[KYOKO] {msg}")

    system = platform.system().lower()
    log("aria2c not found — installing automatically (this may take ~15s)...")

    candidates = []
    if system == "linux":
        is_root = hasattr(os, "geteuid") and os.geteuid() == 0
        sudo = [] if is_root else (["sudo", "-n"] if shutil.which("sudo") else [])
        if shutil.which("pkg") and "com.termux" in os.environ.get("PREFIX", ""):
            candidates.append(["pkg", "install", "-y", "aria2"])
        elif shutil.which("apt-get"):
            candidates.append(["bash", "-c", f"{'sudo -n ' if sudo else ''}apt-get update -qq && {'sudo -n ' if sudo else ''}apt-get install -y -qq aria2"])
        elif shutil.which("dnf"):
            candidates.append(sudo + ["dnf", "install", "-y", "-q", "aria2"])
        elif shutil.which("pacman"):
            candidates.append(sudo + ["pacman", "-S", "--noconfirm", "aria2"])
        elif shutil.which("apk"):
            candidates.append(sudo + ["apk", "add", "--no-cache", "aria2"])
    elif system == "darwin":
        if shutil.which("brew"):
            candidates.append(["brew", "install", "aria2"])
    elif system == "windows":
        if shutil.which("winget"):
            candidates.append(["winget", "install", "--id", "aria2.aria2", "-e", "--silent", "--accept-package-agreements", "--accept-source-agreements"])
        elif shutil.which("choco"):
            candidates.append(["choco", "install", "aria2", "-y"])

    for cmd in candidates:
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if shutil.which("aria2c"):
                log("aria2c installed successfully.")
                return True
        except Exception:
            continue

    raise RuntimeError(
        "Could not auto-install aria2c. Install it manually (e.g., `apt install aria2`, "
        "`brew install aria2`, or `winget install aria2.aria2`) and re-run KYOKO."
    )

def ensure_libtorrent_installed(log_fn=None):
    """Auto-install python-libtorrent on Web/Colab/Desktop; returns True if importable, else False."""
    return ensure_package_installed(
        "libtorrent",
        pip_spec="libtorrent>=2.1.3",
        apt_package="python3-libtorrent",
        silent=False,
        log_fn=log_fn,
        timeout=90,
    )

def list_network_interfaces():
    """Return a sorted list of active OS network interface names (e.g., eth0, wlan0, tun0, wg0)."""
    try:
        names = [name for _, name in socket.if_nameindex() if name and name != "lo"]
        return sorted(set(names))
    except Exception:
        return []
