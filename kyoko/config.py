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
    "/content/kyoko_workspace"
    if IN_COLAB
    else str(Path.home() / "Downloads" / "KYOKO")
)
STATE_DIR = (
    "/content/.kyoko"
    if IN_COLAB
    else str(Path.home() / ".kyoko")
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
    "seed_ratio": 0.0,
    "seed_time": 0,
    "bt_port": 6881,
    "max_peers": 200,
    "enable_dht": True,
    "enable_pex": True,
    "enable_lpd": True,
    "require_crypto": False,
    "proxy_url": "",
    "net_interface": "",
    "categories": ["Default", "Movies", "TV", "Anime", "Software", "Games", "Music"],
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
    "notify_browser_desktop": False,
    "notify_toasts": True,
    "developer_mode": False,
    "default_sort": "added_desc",
    "theme": "dark",
    # Display & UX preferences
    "time_format": "12h",
    "ext_landing_page": "/",
    "regex_search_default": True,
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
    "file_allocation": "falloc",
    "max_connections_per_server": 16,
    "split_count": 16,
    "min_split_size": "1M",
    "piece_retry_wait": 2,
    "max_tries": 8,
    "connect_timeout": 15,
    "tracker_timeout": 15,
    "bt_request_peer_speed_limit": "200K",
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
        "https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_all_udp.txt",
        "https://cdn.jsdelivr.net/gh/ngosang/trackerslist@master/trackers_best.txt",
        "https://raw.githubusercontent.com/XIU2/TrackersListCollection/master/best.txt",
        "https://newtrackon.com/api/stable",
    ],
    "FALLBACK_TRACKERS": [
        "udp://tracker.opentrackr.org:1337/announce",
        "udp://open.stealth.si:80/announce",
        "udp://tracker.torrent.eu.org:451/announce",
        "udp://exodus.desync.com:6969/announce",
        "udp://tracker.openbittorrent.com:6969/announce",
        "udp://open.demonii.com:1337/announce",
        "http://tracker.opentrackr.org:1337/announce",
        "https://tracker.tamersunion.org:443/announce",
        "udp://tracker.dler.org:6969/announce",
        "udp://opentracker.io:6969/announce",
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


# ==============================================================================
# 2. UTILITY & FORMATTING HELPERS
# ==============================================================================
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


def fetch_live_trackers():
    """Fetch fresh public BitTorrent trackers with deduplicated built-in fallback."""
    trackers = []
    for url in CONFIG["TRACKER_SOURCES"]:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "KYOKO-Engine"})
            with urllib.request.urlopen(req, timeout=4) as resp:
                for line in resp.read().decode("utf-8", errors="ignore").splitlines():
                    t = line.strip()
                    if t.startswith(("udp://", "http://", "https://", "wss://")):
                        trackers.append(t)
            if len(trackers) >= 15:
                break
        except Exception:
            continue

    seen = set()
    merged = []
    for t in trackers + CONFIG["FALLBACK_TRACKERS"]:
        if t not in seen:
            seen.add(t)
            merged.append(t)
    return merged


def canonical_uri_key(uri):
    """Compute a stable deduplication key for a magnet URI or torrent URL."""
    s = (uri or "").strip()
    low = s.lower()
    if low.startswith("magnet:?"):
        m = re.search(r"xt=urn:btih:([a-z0-9]{32,40})", low)
        if m:
            return f"btih:{m.group(1)}"
        m2 = re.search(r"xt=urn:btmh:1220([a-f0-9]{64})", low)
        if m2:
            return f"btmh:{m2.group(1)}"
    return f"uri:{hashlib.sha256(s.encode('utf-8', errors='ignore')).hexdigest()}"


def parse_batch_text_inputs(raw_text):
    """
    Parse one or multiple magnet URIs, raw info hashes (40-char hex,
    32-char Base32, 64-char BTv2), local .torrent paths, or .torrent HTTP(S) URLs.
    Returns (valid_entries, invalid_tokens) where each valid entry is
    (kind, payload, label, dedupe_key).
    """
    tokens = [tok.strip().strip('"').strip("'") for tok in re.split(r"[\r\n\s]+", raw_text or "") if tok.strip()]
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
            label = os.path.basename(tok.split("?")[0]) or "Remote Torrent"
            entry = ("uri", tok, label[:80], canonical_uri_key(tok))
        elif re.fullmatch(r"[A-Fa-f0-9]{40}", tok):
            uri = f"magnet:?xt=urn:btih:{tok.upper()}"
            entry = ("uri", uri, f"InfoHash {tok[:10].upper()}...", f"btih:{tok.lower()}")
        elif re.fullmatch(r"[A-Za-z2-7]{32}", tok):
            uri = f"magnet:?xt=urn:btih:{tok.upper()}"
            entry = ("uri", uri, f"Base32 {tok[:10].upper()}...", f"btih:{tok.lower()}")
        elif re.fullmatch(r"[A-Fa-f0-9]{64}", tok):
            uri = f"magnet:?xt=urn:btmh:1220{tok.lower()}"
            entry = ("uri", uri, f"BTv2 {tok[:10].lower()}...", f"btmh:{tok.lower()}")
        elif low.endswith(".torrent") and os.path.isfile(tok):
            try:
                raw_bytes = Path(tok).read_bytes()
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


# ==============================================================================
# 3. AUTOMATIC PACKAGE & DEPENDENCY INSTALLER (TERMINAL & COLAB)
# ==============================================================================
def ensure_rich_installed(silent=False):
    """Auto-install `rich` for the terminal dashboard when running outside Colab."""
    try:
        import rich  # noqa: F401
        return True
    except ImportError:
        if not silent:
            print("[KYOKO] Installing 'rich' for Terminal UI...")
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "rich"],
                check=True,
                stdout=subprocess.DEVNULL if silent else None,
                stderr=subprocess.DEVNULL if silent else None,
            )
            return True
        except Exception:
            return False


def ensure_aria2_installed(log_fn=None):
    """Ensure aria2c is installed across Colab, Linux, macOS, Termux, and Windows."""
    if shutil.which("aria2c"):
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
        sudo = [] if is_root else (["sudo"] if shutil.which("sudo") else [])
        if shutil.which("pkg") and "com.termux" in os.environ.get("PREFIX", ""):
            candidates.append(["pkg", "install", "-y", "aria2"])
        elif shutil.which("apt-get"):
            candidates.append(["bash", "-c", f"{'sudo ' if sudo else ''}apt-get update -qq && {'sudo ' if sudo else ''}apt-get install -y -qq aria2"])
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


def list_network_interfaces():
    """Return a sorted list of active OS network interface names (e.g., eth0, wlan0, tun0, wg0)."""
    try:
        names = [name for _, name in socket.if_nameindex() if name and name != "lo"]
        return sorted(set(names))
    except Exception:
        return []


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
