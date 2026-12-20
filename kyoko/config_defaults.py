# KYOKO — Configuration, Persistent Settings & Environment Helpers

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

# ==============================================================================
# 0. ENVIRONMENT DETECTION (GOOGLE COLAB VS. LOCAL TERMINAL)
# ==============================================================================
try:
    import google.colab  # type: ignore
    from IPython.display import display, HTML, JSON  # type: ignore
    from google.colab import output as colab_output  # type: ignore
    from google.colab import drive as colab_drive  # type: ignore
    IN_COLAB = True
except Exception:
    IN_COLAB = False
    display = HTML = JSON = colab_output = colab_drive = None


# ==============================================================================
# 1. PATHS & PERSISTENT SETTINGS
# ==============================================================================
DEFAULT_WORK_DIR = (
    os.environ.get("KYOKO_WORK_DIR")
    or ("/content/kyoko_workspace" if IN_COLAB else str(Path.home() / "Downloads" / "KYOKO"))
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
    "auto_drive": False,
    "keep_running_in_background": True,
    "seed_ratio": 0.0,
    "seed_time": 0,
    "bt_port": 6881,
    "max_peers": "auto",
    "enable_dht": True,
    "enable_pex": True,
    "enable_lpd": True,
    "require_crypto": False,
    "proxy_url": "",
    "net_interface": "",
    "categories": ["Default"],
    "rss_feeds": [],
    "rss_poll_minutes": 15,
    "custom_search_urls": [],
    "auto_cat_rules": [
        {"ext": "mkv,mp4,avi,mov,webm", "category": "Movies"},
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
    "ui_font": "serif",
    # Display & UX preferences
    "time_format": "12h",
    "ext_landing_page": "/",
    "regex_search_default": False,
    "min_seeders_default": 0,
    # 10-Tier Security & Local/LAN Access Controls
    "lan_enabled": False,
    "lan_allowed_ips": "",
    "lan_port": 6888,
    "strict_origin_guard": True,
    "csp_strict": True,
    "malware_guard": True,
    "blocked_extensions": ".exe,.bat,.cmd,.scr,.vbs,.ps1,.msi,.com,.pif",
    "search_rate_limit": 1000,
    "api_rate_limit": 5000,
    "rsa_sign_responses": True,
    "malware_magic_scan": True,
    "auto_sha512_verify": True,
    # Privacy, IP Masking & WebTorrent (all OFF by default)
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
    # Speed & Seeder Optimization (30+ Advanced Settings)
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

CONFIG = {
    "APP_NAME": "KYOKO",
    "WORK_DIR": DEFAULT_WORK_DIR,
    "STATE_DIR": STATE_DIR,
    "SETTINGS_FILE": os.path.join(STATE_DIR, "settings.json"),
    "QUEUE_FILE": os.path.join(STATE_DIR, "queue.json"),
    "HISTORY_FILE": os.path.join(STATE_DIR, "history.json"),
    "SECURITY_LOG_FILE": os.path.join(STATE_DIR, "security.log"),
    "AUTH_TOKEN_FILE": os.path.join(STATE_DIR, "auth_token"),
    "RSA_PRIVATE_FILE": os.path.join(STATE_DIR, "rsa_2048_private.pem"),
    "RSA_PUBLIC_FILE": os.path.join(STATE_DIR, "rsa_2048_public.pem"),
    "SHORTCUTS_FILE": os.path.join(STATE_DIR, "shortcuts.json"),
    "SEARCH_HISTORY_FILE": os.path.join(STATE_DIR, "search_history.json"),
    "TMP_ZIPS_DIR": os.path.join(STATE_DIR, "tmp_zips"),
    "UPLOADS_FILE": os.path.join(STATE_DIR, "uploads.json"),
    "UPLOADS_DIR": os.path.join(STATE_DIR, "uploads"),
    "SESSION_FILE": os.path.join(STATE_DIR, "aria2.session"),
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
    "MONITOR_INTERVAL_SEC": 0.7,
    "TRACKER_SOURCES": [
        "https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_best.txt",
        "https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_all.txt",
        "https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_all_udp.txt",
        "https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_all_https.txt",
        "https://cdn.jsdelivr.net/gh/ngosang/trackerslist@master/trackers_best.txt",
        "https://cf.trackerslist.com/best.txt",
        "https://cf.trackerslist.com/all.txt",
        "https://raw.githubusercontent.com/XIU2/TrackersListCollection/master/best.txt",
        "https://cdn.jsdelivr.net/gh/XIU2/TrackersListCollection/all.txt",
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
        "http://tracker.opentrackr.org:1337/announce",
        "http://tracker2.dler.org:80/announce",
        "http://tracker.dler.com:6969/announce",
        "http://bt1.archive.org:6969/announce",
        "http://bt2.archive.org:6969/announce",
        "https://tracker.aburaya.live:443/announce",
        "https://track3r.site:443/announce",
        "https://tracker.tamersunion.org:443/announce",
        "https://1.tracker.eu.org:443/announce",
    ],
}


def load_settings():
    """Load persisted KYOKO settings merged over defaults."""
    merged = dict(DEFAULT_SETTINGS)
    try:
        if os.path.isfile(CONFIG["SETTINGS_FILE"]):
            with open(CONFIG["SETTINGS_FILE"], "r", encoding="utf-8") as fh:
                saved = json.load(fh)
            if isinstance(saved, dict):
                merged.update(saved)
    except Exception:
        pass
    if not merged.get("download_dir"):
        merged["download_dir"] = DEFAULT_WORK_DIR
    CONFIG["WORK_DIR"] = os.path.abspath(os.path.expanduser(merged["download_dir"]))
    return merged


def save_settings(settings):
    """Persist KYOKO settings atomically to disk."""
    os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
    tmp = CONFIG["SETTINGS_FILE"] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(settings, fh, indent=2)
    os.replace(tmp, CONFIG["SETTINGS_FILE"])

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
    try:
        if os.path.isfile(CONFIG["SHORTCUTS_FILE"]):
            with open(CONFIG["SHORTCUTS_FILE"], "r", encoding="utf-8") as fh:
                saved = json.load(fh)
            if isinstance(saved, dict):
                for k, v in saved.items():
                    if k in merged and isinstance(v, str) and v.strip():
                        merged[k] = v.strip().lower()
    except Exception:
        pass
    return merged


def save_shortcuts(shortcuts):
    """Persist custom keyboard shortcuts atomically to disk."""
    os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
    clean = dict(DEFAULT_SHORTCUTS)
    if isinstance(shortcuts, dict):
        for k, v in shortcuts.items():
            if k in clean and isinstance(v, str) and v.strip():
                clean[k] = v.strip().lower()
    tmp = CONFIG["SHORTCUTS_FILE"] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(clean, fh, indent=2)
    os.replace(tmp, CONFIG["SHORTCUTS_FILE"])
    return clean


def load_search_history():
    """Load persistent search history buckets from disk."""
    try:
        if os.path.isfile(CONFIG["SEARCH_HISTORY_FILE"]):
            with open(CONFIG["SEARCH_HISTORY_FILE"], "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict):
                return data
    except Exception:
        pass
    return {}


def save_search_history(data):
    """Persist search history buckets atomically to disk."""
    os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
    tmp = CONFIG["SEARCH_HISTORY_FILE"] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data if isinstance(data, dict) else {}, fh, indent=2)
    os.replace(tmp, CONFIG["SEARCH_HISTORY_FILE"])


def load_uploads():
    """Load persisted created/uploaded torrent records from disk."""
    try:
        if os.path.isfile(CONFIG["UPLOADS_FILE"]):
            with open(CONFIG["UPLOADS_FILE"], "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, list):
                return data
    except Exception:
        pass
    return []


def save_uploads(items):
    """Persist created/uploaded torrent records atomically to disk."""
    os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
    tmp = CONFIG["UPLOADS_FILE"] + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(items if isinstance(items, list) else [], fh, indent=2)
    os.replace(tmp, CONFIG["UPLOADS_FILE"])


COLAB_UNSUPPORTED_SETTINGS = frozenset({
    "lan_enabled", "lan_allowed_ips", "lan_port", "bt_port",
    "enable_lpd", "net_interface", "notify_browser_desktop",
    "enable_dht6",
})

def load_history():
    """Load persistent transfer history entries (newest first)."""
    try:
        if os.path.isfile(CONFIG["HISTORY_FILE"]):
            with open(CONFIG["HISTORY_FILE"], "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, list):
                return data
    except Exception:
        pass
    return []


def save_history(entries):
    """Persist transfer history atomically (capped at 500 entries)."""
    try:
        os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
        tmp = CONFIG["HISTORY_FILE"] + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(list(entries)[:500], fh, indent=2)
        os.replace(tmp, CONFIG["HISTORY_FILE"])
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
        CONFIG["STATE_DIR"] = s
        CONFIG["SETTINGS_FILE"] = os.path.join(s, "settings.json")
        CONFIG["QUEUE_FILE"] = os.path.join(s, "queue.json")
        CONFIG["HISTORY_FILE"] = os.path.join(s, "history.json")
        CONFIG["SECURITY_LOG_FILE"] = os.path.join(s, "security.log")
        CONFIG["AUTH_TOKEN_FILE"] = os.path.join(s, "auth_token")
        CONFIG["RSA_PRIVATE_FILE"] = os.path.join(s, "rsa_2048_private.pem")
        CONFIG["RSA_PUBLIC_FILE"] = os.path.join(s, "rsa_2048_public.pem")
        CONFIG["SHORTCUTS_FILE"] = os.path.join(s, "shortcuts.json")
        CONFIG["SEARCH_HISTORY_FILE"] = os.path.join(s, "search_history.json")
        CONFIG["TMP_ZIPS_DIR"] = os.path.join(s, "tmp_zips")
        CONFIG["UPLOADS_FILE"] = os.path.join(s, "uploads.json")
        CONFIG["UPLOADS_DIR"] = os.path.join(s, "uploads")
        CONFIG["SESSION_FILE"] = os.path.join(s, "aria2.session")
