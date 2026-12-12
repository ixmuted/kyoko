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
    "theme": "dark",
}

CONFIG = {
    "APP_NAME": "KYOKO",
    "WORK_DIR": DEFAULT_WORK_DIR,
    "STATE_DIR": STATE_DIR,
    "SETTINGS_FILE": os.path.join(STATE_DIR, "settings.json"),
    "QUEUE_FILE": os.path.join(STATE_DIR, "queue.json"),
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
        "https://cdn.jsdelivr.net/gh/ngosang/trackerslist@master/trackers_best.txt",
        "https://raw.githubusercontent.com/XIU2/TrackersListCollection/master/best.txt",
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
