# kyoko/guards.py — Centralized security guards, input validators, and crash-safe I/O helpers.

import hashlib
import ipaddress
import json
import os
import re
import shutil
import tempfile
import time
import urllib.parse

MAX_JSON_BYTES = 32 * 1024 * 1024          # 32 MiB max JSON API body
MAX_UPLOAD_BYTES = 2 * 1024 * 1024 * 1024  # 2 GiB max single streamed file / batch
MAX_BATCH_FILES = 200                      # Max files per upload batch
UPLOAD_CHUNK_BYTES = 256 * 1024            # 256 KiB streaming chunk size
DISK_HEADROOM_BYTES = 64 * 1024 * 1024     # 64 MiB free-space reserve
STAGING_TTL_SECONDS = 6 * 3600             # Auto-clean abandoned upload staging after 6h
MAX_JSON_DEPTH = 20
MAX_JSON_NODES = 5000
MAX_TRACKERS = 64
MAX_WEB_SEEDS = 16
MAX_MAGNET_LEN = 16384
MAX_SEARCH_LEN = 200
MAX_FILENAME_LEN = 180
MAX_CUSTOM_SEARCH_URLS = 100
MAX_HISTORY_ITEMS = 50000
MAX_TORRENT_FILE_BYTES = 64 * 1024 * 1024
MAX_TEXTAREA_CHARS = 65536
MAX_BATCH_IDS = 500
MAX_PAGE_NUM = 100000

_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_CRLF_RE = re.compile(r"[\r\n]+")
_BATCH_RE = re.compile(r"^[a-zA-Z0-9_-]{6,64}$")
_HEX40_RE = re.compile(r"^[0-9a-fA-F]{40}$")
_B32_RE = re.compile(r"^[A-Za-z2-7]{32}$")
_WIN_RESERVED = frozenset({
    "CON", "PRN", "AUX", "NUL",
    "COM1", "COM2", "COM3", "COM4", "COM5", "COM6", "COM7", "COM8", "COM9",
    "LPT1", "LPT2", "LPT3", "LPT4", "LPT5", "LPT6", "LPT7", "LPT8", "LPT9",
})
_TRACKER_SCHEMES = frozenset({"http", "https", "udp", "ws", "wss"})
_WEB_SEED_SCHEMES = frozenset({"http", "https"})
_VALID_PIECE_LENGTHS = frozenset(1 << n for n in range(14, 27))  # 16 KiB .. 64 MiB


def strip_control_chars(value, max_len=0):
    """Strip NUL and non-printable control chars and optionally cap length."""
    s = _CTRL_RE.sub("", str(value or ""))
    return s[:max_len] if max_len and len(s) > max_len else s


def safe_header_value(value, max_len=512):
    """Prevent HTTP response splitting / CRLF header injection."""
    s = _CRLF_RE.sub(" ", strip_control_chars(value))
    return s[:max_len].strip()


def clamp_int(value, lo, hi, default):
    """Parse an integer and clamp it strictly within [lo, hi]."""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))


def parse_content_length(raw_header, max_bytes):
    """Validate Content-Length header; returns (ok, length, err_code, err_msg)."""
    if raw_header is None or str(raw_header).strip() == "":
        return True, 0, 200, ""
    try:
        clen = int(str(raw_header).strip())
    except ValueError:
        return False, 0, 400, "Invalid Content-Length header."
    if clen < 0:
        return False, 0, 400, "Negative Content-Length header."
    if clen > max_bytes:
        return False, clen, 413, "Payload too large."
    return True, clen, 200, ""


def is_valid_host(host_header, lan_enabled=False, ip_checker=None):
    """DNS-rebinding guard: reject unexpected Host headers."""
    raw = str(host_header or "").strip().lower()
    if not raw:
        return True
    # Strip IPv6 brackets or :port
    if raw.startswith("["):
        end = raw.find("]")
        if end < 0:
            return False
        host = raw[1:end]
    else:
        host = raw.split(":", 1)[0]
    if host in ("127.0.0.1", "localhost", "::1"):
        return True
    if not lan_enabled:
        return False
    if ip_checker:
        try:
            return bool(ip_checker(host))
        except Exception:
            return False
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except ValueError:
        return False


def check_json_depth(obj, max_depth=MAX_JSON_DEPTH, max_nodes=MAX_JSON_NODES):
    """Guard against deeply nested or oversized JSON AST DoS attacks."""
    stack = [(obj, 0)]
    nodes = 0
    while stack:
        cur, depth = stack.pop()
        if depth > max_depth:
            return False
        nodes += 1
        if nodes > max_nodes:
            return False
        if isinstance(cur, dict):
            for v in cur.values():
                if isinstance(v, (dict, list)):
                    stack.append((v, depth + 1))
        elif isinstance(cur, list):
            for v in cur:
                if isinstance(v, (dict, list)):
                    stack.append((v, depth + 1))
    return True


def sanitize_batch_id(raw):
    """Validate an upload batch identifier against strict alphanumeric whitelist."""
    s = str(raw or "").strip()
    return s if _BATCH_RE.match(s) else ""


def sanitize_upload_name(raw, fallback="file.bin"):
    """Sanitize a filename against traversal, NULs, hidden files, and Windows reserved names."""
    s = strip_control_chars(urllib.parse.unquote(str(raw or ""))).replace("\\", "/")
    s = os.path.basename(s).strip(" .")
    s = re.sub(r'[<>:"/\\|?*]+', "_", s)
    s = re.sub(r"\s+", " ", s).strip(" .")
    if not s or s in (".", ".."):
        return fallback
    stem, ext = os.path.splitext(s)
    if stem.upper() in _WIN_RESERVED:
        stem = "_" + stem
    if len(stem) + len(ext) > MAX_FILENAME_LEN:
        stem = stem[: max(1, MAX_FILENAME_LEN - len(ext))]
    return (stem + ext) or fallback


def is_within_dir(path, base_dir):
    """Canonical path-containment guard (blocks ../ and symlink escapes)."""
    try:
        real_base = os.path.realpath(os.path.abspath(str(base_dir)))
        real_path = os.path.realpath(os.path.abspath(str(path)))
        return os.path.commonpath([real_base, real_path]) == real_base
    except Exception:
        return False


def has_symlink_component(path, stop_at):
    """Return True if any path segment between stop_at and path is a symlink."""
    cur = os.path.abspath(str(path))
    stop = os.path.abspath(str(stop_at))
    while True:
        if os.path.islink(cur):
            return True
        if cur == stop or os.path.dirname(cur) == cur:
            break
        cur = os.path.dirname(cur)
    return False


def has_disk_headroom(target_dir, needed_bytes, reserve_bytes=DISK_HEADROOM_BYTES):
    """Verify sufficient free disk space before writing a large upload."""
    try:
        os.makedirs(target_dir, exist_ok=True)
        usage = shutil.disk_usage(target_dir)
        return usage.free >= max(0, int(needed_bytes)) + int(reserve_bytes)
    except Exception:
        return True


def cleanup_stale_staging(staging_root, ttl_seconds=STAGING_TTL_SECONDS):
    """Remove abandoned upload staging directories older than ttl_seconds."""
    if not os.path.isdir(staging_root):
        return 0
    now = time.time()
    removed = 0
    try:
        for entry in os.scandir(staging_root):
            try:
                if now - entry.stat(follow_symlinks=False).st_mtime > ttl_seconds:
                    if entry.is_dir(follow_symlinks=False):
                        shutil.rmtree(entry.path, ignore_errors=True)
                    else:
                        os.unlink(entry.path)
                    removed += 1
            except OSError:
                continue
    except OSError:
        pass
    return removed


def atomic_write_bytes(path, data):
    """Crash-safe atomic write (write temp + flush/fsync + os.replace)."""
    parent = os.path.dirname(os.path.abspath(path)) or "."
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix=".kyoko_tmp_", dir=parent)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            try:
                os.fsync(f.fileno())
            except OSError:
                pass
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def atomic_write_json(path, obj):
    """Crash-safe atomic JSON persistence."""
    raw = json.dumps(obj, ensure_ascii=False, indent=2).encode("utf-8")
    atomic_write_bytes(path, raw)


def _is_blocked_ssrf_host(host):
    h = (host or "").strip().lower().strip("[]")
    if not h or h in ("localhost", "0.0.0.0", "::", "::1"):
        return True
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_unspecified
    except ValueError:
        return h.endswith(".local") or h.endswith(".internal")


def is_safe_http_url(url, allow_schemes=_WEB_SEED_SCHEMES, block_private=True):
    """Validate URL scheme and block SSRF targets (file://, metadata IPs, loopback)."""
    s = strip_control_chars(url, max_len=2048).strip()
    if not s:
        return False
    try:
        p = urllib.parse.urlparse(s)
    except Exception:
        return False
    if p.scheme.lower() not in allow_schemes or not p.hostname:
        return False
    if block_private and _is_blocked_ssrf_host(p.hostname):
        return False
    return True


def filter_tracker_urls(urls, limit=MAX_TRACKERS):
    """Filter and deduplicate BitTorrent tracker URLs against SSRF and bad schemes."""
    seen, out = set(), []
    for raw in urls or []:
        u = strip_control_chars(raw, max_len=1024).strip()
        if not u or u in seen:
            continue
        if is_safe_http_url(u, allow_schemes=_TRACKER_SCHEMES, block_private=True):
            seen.add(u)
            out.append(u)
            if len(out) >= limit:
                break
    return out


def filter_web_seeds(urls, limit=MAX_WEB_SEEDS):
    """Filter and deduplicate HTTP(S) web seed URLs."""
    seen, out = set(), []
    for raw in urls or []:
        u = strip_control_chars(raw, max_len=2048).strip()
        if not u or u in seen:
            continue
        if is_safe_http_url(u, allow_schemes=_WEB_SEED_SCHEMES, block_private=True):
            seen.add(u)
            out.append(u)
            if len(out) >= limit:
                break
    return out


def is_valid_magnet_or_hash(raw):
    """Validate a Magnet URI or bare v1/v2 infohash."""
    s = strip_control_chars(raw).strip()
    if not s or len(s) > MAX_MAGNET_LEN:
        return False
    if s.lower().startswith("magnet:?"):
        qs = urllib.parse.parse_qs(s[8:])
        xts = qs.get("xt") or []
        return any(
            x.lower().startswith("urn:btih:") or x.lower().startswith("urn:btmh:")
            for x in xts
        )
    return bool(_HEX40_RE.match(s) or _B32_RE.match(s))


def clamp_piece_length(value):
    """Validate torrent piece_length: 0 (auto) or power-of-2 between 16 KiB and 64 MiB."""
    n = clamp_int(value, 0, 64 * 1024 * 1024, 0)
    return n if n in _VALID_PIECE_LENGTHS else 0


def sanitize_search_query(raw):
    """Sanitize and bound search queries to prevent ReDoS and oversized payloads."""
    return strip_control_chars(raw, max_len=MAX_SEARCH_LEN).strip()


def consume_upload_batch(upload_batch, up_base):
    """Validate, incrementally SHA-256 hash, and promote a streamed upload batch."""
    bid = sanitize_batch_id(upload_batch)
    if not bid:
        raise ValueError("Invalid upload batch ID.")
    staging_root = os.path.join(up_base, ".staging")
    batch_dir = os.path.join(staging_root, bid)
    if not os.path.isdir(batch_dir) or not is_within_dir(batch_dir, staging_root) or has_symlink_component(batch_dir, up_base):
        raise ValueError("Upload batch not found or expired.")
    files = sorted(
        f for f in os.listdir(batch_dir)
        if not f.endswith(".part") and os.path.isfile(os.path.join(batch_dir, f)) and not os.path.islink(os.path.join(batch_dir, f))
    )
    if not files:
        raise ValueError("Upload batch is empty.")
    if len(files) > MAX_BATCH_FILES:
        raise ValueError(f"Batch exceeds {MAX_BATCH_FILES} files limit.")
    total_b, h = 0, hashlib.sha256()
    for fn in files:
        fp = os.path.join(batch_dir, fn)
        total_b += os.path.getsize(fp)
        if total_b > MAX_UPLOAD_BYTES:
            raise ValueError("Upload batch exceeds 2 GB limit.")
        h.update(fn.encode("utf-8"))
        with open(fp, "rb") as rf:
            while True:
                blk = rf.read(UPLOAD_CHUNK_BYTES)
                if not blk:
                    break
                h.update(blk)
    digest = h.hexdigest()[:12]
    os.makedirs(up_base, exist_ok=True)
    if len(files) == 1:
        dest = os.path.join(up_base, f"{digest}_{files[0]}")
        if not os.path.isfile(dest):
            shutil.move(os.path.join(batch_dir, files[0]), dest)
        shutil.rmtree(batch_dir, ignore_errors=True)
        cleanup_stale_staging(staging_root)
        return dest
    up_root = os.path.join(up_base, f"bundle_{digest}")
    os.makedirs(up_root, exist_ok=True)
    for fn in files:
        dest = os.path.join(up_root, fn)
        if not os.path.isfile(dest):
            shutil.move(os.path.join(batch_dir, fn), dest)
    shutil.rmtree(batch_dir, ignore_errors=True)
    cleanup_stale_staging(staging_root)
    return up_root
def clamp_page(page, page_size, total, min_ps=5, max_ps=100, default_ps=15):
    ps = clamp_int(page_size if page_size is not None else default_ps, min_ps, max_ps, default_ps)
    tot = max(0, int(total or 0))
    total_pages = max(1, (tot + ps - 1) // ps) if tot > 0 else 1
    pg = clamp_int(page if page is not None else 1, 1, MAX_PAGE_NUM, 1)
    if pg > total_pages:
        pg = total_pages
    start = (pg - 1) * ps
    return pg, ps, total_pages, start


def is_safe_xml(raw):
    head = str(raw or "")[:4096].lower()
    return ("<!doctype" not in head) and ("<!entity" not in head)

MAX_RENAME_LEN = 180


def sanitize_display_name(raw, max_len=MAX_RENAME_LEN):
    """Strip ASCII control chars, collapse whitespace, and cap display name length."""
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", str(raw or ""))
    text = re.sub(r"\s+", " ", text).strip()
    return text[: int(max_len or MAX_RENAME_LEN)]
