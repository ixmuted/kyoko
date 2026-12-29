import os
import re
import math
import json
import time
import uuid
import shutil
import base64
import hashlib
import zipfile
import threading
import subprocess
import urllib.parse
import urllib.request
import http.client
import urllib.error
import xml.etree.ElementTree as ET
from collections import deque, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from pathlib import Path
from app.core.security import (
    scan_path_security, create_safe_zip, get_crypto,
    encrypt_e2ee_vault, decrypt_e2ee_vault,
    validate_safe_external_url, open_safe_external_url, panic_wipe_traces,
)
from app.core.config import (
    DEFAULT_SETTINGS, DEFAULT_SHORTCUTS, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
    IN_COLAB, CONFIG, colab_drive, fmt_bytes, sanitize_filename,
    get_free_space, is_drive_mounted, find_free_port,
    parse_batch_text_inputs, canonical_uri_key, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from app.core.guards import (
    MAX_BATCH_FILES,
    MAX_CUSTOM_SEARCH_URLS,
    MAX_TORRENT_FILE_BYTES,
    MAX_UPLOAD_BYTES,
    atomic_write_json,
    filter_tracker_urls,
    filter_web_seeds,
    has_symlink_component,
    is_safe_http_url,
    is_within_dir,
    sanitize_display_name,
    strip_control_chars,
)
from app.engine.helpers import (
    ENGINE_RESTART_KEYS,
    SERVER_RESTART_KEYS,
    _regex_or_words,
    _plain_query,
    effective_proxy_url,
    redact_proxy_url,
)

_MAX_RSS_SEEN = 2000
_MAX_RSS_FEEDS = 100
_SECRET_FILENAMES = frozenset({"auth_token", "settings.json", ".kyoko_aes256.key", "rsa_2048_private.pem", "rsa_2048_public.pem"})
_SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx")

_WIN_RESERVED_NAMES = frozenset({
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
})


def _chmod_private(path):
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _is_blocked_system_dir(path):
    """Return True if canonical path points inside a protected OS/credential directory."""
    if not path:
        return True
    real = os.path.realpath(os.path.abspath(os.path.expanduser(str(path))))
    if os.name == "nt":
        low = real.lower()
        sys_root = os.path.realpath(os.environ.get("SystemRoot") or r"C:\Windows").lower()
        pf = os.path.realpath(os.environ.get("ProgramFiles") or r"C:\Program Files").lower()
        pf86 = os.path.realpath(os.environ.get("ProgramFiles(x86)") or r"C:\Program Files (x86)").lower()
        pdata = os.path.realpath(os.environ.get("ProgramData") or r"C:\ProgramData").lower()
        for base in (sys_root, pf, pf86, pdata):
            if low == base or low.startswith(base + os.sep):
                return True
        return False
    home_ssh = os.path.realpath(os.path.join(os.path.expanduser("~"), ".ssh"))
    blocked = ("/proc", "/sys", "/dev", "/etc", "/root", "/boot", home_ssh)
    for b in blocked:
        try:
            if os.path.commonpath([b, real]) == b:
                return True
        except ValueError:
            continue
    return False


def _is_unsafe_clear_dir(real_dir, state_real=""):
    """Reject filesystem roots, home dir, OS system dirs, or anything overlapping STATE_DIR."""
    if not real_dir:
        return True
    if real_dir == os.path.dirname(real_dir):
        return True
    try:
        home_real = os.path.realpath(str(Path.home()))
        if real_dir == home_real:
            return True
    except Exception:
        pass
    if state_real:
        try:
            if os.path.commonpath([real_dir, state_real]) in (real_dir, state_real):
                return True
        except ValueError:
            pass
    if _is_blocked_system_dir(real_dir):
        return True
    return False


def _is_strict_child(path, parent_dir):
    """Return True iff realpath(path) is strictly inside realpath(parent_dir)."""
    if not path or not parent_dir:
        return False
    try:
        real_parent = os.path.realpath(os.path.abspath(str(parent_dir)))
        real_path = os.path.realpath(os.path.abspath(str(path)))
        return real_path != real_parent and os.path.commonpath([real_parent, real_path]) == real_parent
    except Exception:
        return False


def _is_safe_torrent_store_path(path):
    """Return True only if path is a non-symlink file strictly inside trusted STATE_DIR torrent stores."""
    if not path or os.path.islink(path):
        return False
    state_real = os.path.realpath(CONFIG["STATE_DIR"])
    candidates = [
        CONFIG.get("CREATED_DIR"),
        CONFIG.get("TORRENTS_DIR"),
        os.path.join(state_real, "created"),
        os.path.join(state_real, "created_torrents"),
        os.path.join(state_real, "torrents"),
    ]
    for c in candidates:
        if not c:
            continue
        base = os.path.realpath(c)
        if _is_strict_child(path, base):
            return True
    return False


def _is_state_secret_or_dotfile(path, root_dirs=None):
    """Return True if path resolves inside STATE_DIR, is a secret file, or contains hidden dot-segments."""
    if not path:
        return True
    real_p = os.path.realpath(path)
    state_real = os.path.realpath(CONFIG["STATE_DIR"])
    if is_within_dir(real_p, state_real):
        return True
    base = os.path.basename(real_p).lower()
    if base in _SECRET_FILENAMES or base.endswith(_SECRET_SUFFIXES):
        return True
    for r in (root_dirs or ()):
        if not r:
            continue
        rr = os.path.realpath(r)
        if is_within_dir(real_p, rr):
            try:
                rel = os.path.relpath(real_p, rr)
                if rel != "." and any(part.startswith(".") for part in rel.split(os.sep)):
                    return True
            except ValueError:
                pass
    return False


def _validate_category_name(raw):
    cs = str(raw if raw is not None else "").strip()
    if not cs:
        return "Default", None
    if len(cs) > 32 or "/" in cs or "\\" in cs or ".." in cs or any(ord(ch) < 32 for ch in cs):
        return "", "Category names cannot contain slashes, '..' or control characters (max 32 chars)."
    return cs, None


def _redact_settings_for_view(settings):
    out = dict(settings or {})
    if out.get("proxy_url"):
        out["proxy_url"] = redact_proxy_url(out["proxy_url"])
    if out.get("tor_socks5_proxy"):
        out["tor_socks5_proxy"] = redact_proxy_url(out["tor_socks5_proxy"])
    for skey in ("virustotal_api_key", "malwarebazaar_api_key"):
        if out.get(skey):
            out[skey] = "********"
    return out


def _sanitize_imported_records(records, is_upload=False):
    """Strip unsafe or traversal paths from imported history/upload records."""
    clean = []
    state_real = os.path.realpath(CONFIG["STATE_DIR"])
    for item in (records or []):
        if not isinstance(item, dict):
            continue
        rec = dict(item)
        tp = rec.get("torrent_path")
        if tp and not _is_safe_torrent_store_path(str(tp)):
            rec["torrent_path"] = ""
        for pkey in ("save_path", "source_path"):
            pv = rec.get(pkey)
            if not pv:
                continue
            ps = str(pv)
            if os.path.islink(ps):
                rec[pkey] = ""
                continue
            real_pv = os.path.realpath(ps)
            up_real = os.path.realpath(CONFIG.get("UPLOADS_DIR") or os.path.join(state_real, "uploads"))
            if (is_within_dir(real_pv, state_real) and not is_within_dir(real_pv, up_real)) or _is_blocked_system_dir(real_pv):
                rec[pkey] = ""
        clean.append(rec)
    return clean


def _parse_batch_inputs_safe(raw_text, allow_local_paths=False):
    """Delegate to parse_batch_text_inputs while rejecting local filesystem .torrent paths for API callers."""
    if not raw_text:
        return [], []
    if allow_local_paths:
        return parse_batch_text_inputs(raw_text)
    # Filter out any local file paths before calling parse_batch_text_inputs so files are never read off disk.
    raw_chunks = re.split(
        r"[\r\n]+|,(?=\s*(?:magnet:|https?://|[A-Fa-f0-9]{40}\b|[A-Za-z2-7]{32}\b|[A-Fa-f0-9]{64}\b))",
        raw_text or "",
    )
    allowed_tokens = []
    blocked = []
    for chunk in raw_chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
        if chunk.lower().startswith(("magnet:?", "http://", "https://")):
            allowed_tokens.append(chunk)
        else:
            for sub in re.split(r"[\s,]+", chunk):
                sub = sub.strip().strip('"').strip("'")
                if not sub:
                    continue
                if (
                    re.fullmatch(r"[A-Fa-f0-9]{40}", sub)
                    or re.fullmatch(r"[A-Za-z2-7]{32}", sub)
                    or re.fullmatch(r"[A-Fa-f0-9]{64}", sub)
                ):
                    allowed_tokens.append(sub)
                else:
                    blocked.append(sub[:48])
    valid, invalid = parse_batch_text_inputs("\n".join(allowed_tokens)) if allowed_tokens else ([], [])
    return valid, blocked + invalid


def _make_torrent_job_dir(base_dir, label, job_id):
    """Create a human-readable, collision-safe folder name for a torrent download."""
    os.makedirs(base_dir, exist_ok=True)
    raw = str(label or "").strip()
    if raw.lower().startswith("magnet:?"):
        raw = ""
    cleaned = re.sub(r'[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069<>:"/\\|?*]+', " ", raw)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    if len(cleaned) > 96:
        cleaned = cleaned[:96].rstrip(" .")
    if not cleaned or cleaned.upper() in _WIN_RESERVED_NAMES or cleaned in (".", ".."):
        cleaned = f"Torrent_{job_id}"
    candidate = os.path.join(base_dir, cleaned)
    if not os.path.exists(candidate):
        return candidate
    for idx in range(2, 1000):
        alt = os.path.join(base_dir, f"{cleaned} ({idx})")
        if not os.path.exists(alt):
            return alt
    return os.path.join(base_dir, f"{cleaned}_{job_id}")


def _harden_downloaded_files(job_dir):
    """Neutralize downloaded files so they cannot auto-execute on the host OS."""
    if not job_dir or not os.path.isdir(job_dir):
        return
    base_real = os.path.realpath(job_dir)
    for root, dirs, files in os.walk(base_real, followlinks=False):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root, d))]
        for fn in files:
            fp = os.path.join(root, fn)
            if os.path.islink(fp):
                continue
            try:
                if os.name == "nt":
                    ads = fp + ":Zone.Identifier"
                    with open(ads, "w", encoding="ascii", errors="ignore") as zf:
                        zf.write("[ZoneTransfer]\r\nZoneId=3\r\n")
                else:
                    mode = os.stat(fp, follow_symlinks=False).st_mode
                    safe_mode = mode & ~0o111
                    if safe_mode != mode:
                        os.chmod(fp, safe_mode)
            except OSError:
                pass


