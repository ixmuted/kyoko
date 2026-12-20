# kyoko/config.py — Formatting, network, tracker, URI parsing, and runtime helpers.
# Persistent defaults & JSON state helpers live in kyoko/config_defaults.py.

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

from kyoko.config_defaults import (  # noqa: F401
    IN_COLAB, display, HTML, JSON, colab_output, colab_drive,
    DEFAULT_WORK_DIR, STATE_DIR, DEFAULT_SETTINGS, CONFIG, configure_paths,
    DEFAULT_SHORTCUTS, COLAB_UNSUPPORTED_SETTINGS,
    load_settings, save_settings, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
    load_history, save_history, reset_settings_to_defaults,
)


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


def fetch_live_trackers(max_trackers=40):
    """Fetch fresh public BitTorrent trackers with deduplicated built-in fallback (capped for speed & battery)."""
    trackers = []
    for url in CONFIG["TRACKER_SOURCES"]:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "KYOKO-Engine"})
            with urllib.request.urlopen(req, timeout=3) as resp:
                for line in resp.read().decode("utf-8", errors="ignore").splitlines():
                    t = line.strip()
                    if t.startswith(("udp://", "http://", "https://", "wss://")):
                        trackers.append(t)
                        if len(trackers) >= max_trackers:
                            break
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
            if len(merged) >= max_trackers:
                break
    return merged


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


def parse_batch_text_inputs(raw_text):
    """
    Parse one or multiple magnet URIs, raw info hashes (40-char hex,
    32-char Base32, 64-char BTv2), local .torrent paths, or .torrent HTTP(S) URLs.
    Returns (valid_entries, invalid_tokens) where each valid entry is
    (kind, payload, label, dedupe_key).
    """
    raw_chunks = re.split(r"[\r\n]+|,(?=\s*(?:magnet:|https?://|[A-Fa-f0-9]{40}\b|[A-Za-z2-7]{32}\b|[A-Fa-f0-9]{64}\b))", raw_text or "")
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
            label = os.path.basename(tok.split("?")[0]) or "Remote Torrent"
            entry = ("uri", tok, label[:80], canonical_uri_key(tok))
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


def ensure_rich_installed(silent=False):
    """Check for `rich` for the terminal dashboard without noisy PEP 668 errors."""
    try:
        import rich  # noqa: F401
        return True
    except ImportError:
        pass
    in_venv = (
        getattr(sys, "base_prefix", sys.prefix) != sys.prefix
        or bool(os.environ.get("VIRTUAL_ENV") or os.environ.get("CONDA_PREFIX"))
    )
    if in_venv and not is_externally_managed():
        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "rich"],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            import rich  # noqa: F401
            return True
        except Exception:
            pass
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
    try:
        import libtorrent  # noqa: F401
        return True
    except Exception:
        pass
    if getattr(sys, "frozen", False) or os.environ.get("ANDROID_ROOT") or os.environ.get("ANDROID_DATA") or os.environ.get("KYOKO_ARIA2_BIN"):
        return False

    def log(msg):
        if log_fn:
            log_fn(msg)
        else:
            print(f"[KYOKO] {msg}")

    log("libtorrent not found — installing automatically (falls back to aria2c if unavailable)...")
    pip_cmd = [sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "libtorrent"]
    cmds = [pip_cmd]
    if is_externally_managed():
        cmds.append(pip_cmd + ["--break-system-packages"])
    if platform.system().lower() == "linux" and shutil.which("apt-get"):
        is_root = hasattr(os, "geteuid") and os.geteuid() == 0
        sudo = "" if is_root else ("sudo -n " if shutil.which("sudo") else "")
        cmds.append(["bash", "-c", f"{sudo}apt-get update -qq && {sudo}apt-get install -y -qq python3-libtorrent"])

    for cmd in cmds:
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
            import importlib
            importlib.invalidate_caches()
            import libtorrent  # noqa: F401
            log("libtorrent installed successfully.")
            return True
        except Exception:
            continue
    return False


def list_network_interfaces():
    """Return a sorted list of active OS network interface names (e.g., eth0, wlan0, tun0, wg0)."""
    try:
        names = [name for _, name in socket.if_nameindex() if name and name != "lo"]
        return sorted(set(names))
    except Exception:
        return []
