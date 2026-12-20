# kyoko/engine_parts/torrent_meta.py — Verified magnet-to-.torrent metadata resolver & lightweight reader.
# Validates bencode infohash (SHA-1) so corrupt/HTML responses from public caches never poison downloads.

import base64
import gzip
import hashlib
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

_BTIH_HEX_RE = re.compile(r"xt=urn:btih:([0-9a-fA-F]{40})", re.I)
_BTIH_B32_RE = re.compile(r"xt=urn:btih:([A-Z2-7]{32})", re.I)
_UA = {"User-Agent": "KYOKO/2.0", "Accept-Encoding": "gzip"}


def extract_magnet_infohash(uri):
    """Return uppercase 40-char hex BTIH infohash from a magnet URI, or ''."""
    s = str(uri or "").strip()
    if not s.lower().startswith("magnet:?"):
        return ""
    m = _BTIH_HEX_RE.search(s)
    if m:
        return m.group(1).upper()
    m32 = _BTIH_B32_RE.search(s)
    if m32:
        try:
            return base64.b32decode(m32.group(1).upper()).hex().upper()
        except Exception:
            return ""
    return ""


def extract_magnet_trackers(uri):
    """Extract tracker URLs embedded in a magnet URI's tr= query parameters."""
    s = str(uri or "").strip()
    if not s.lower().startswith("magnet:?"):
        return []
    try:
        qs = urllib.parse.parse_qs(s.split("?", 1)[1], keep_blank_values=False)
        out = []
        for tr in qs.get("tr", []):
            tr = str(tr or "").strip()
            if tr and tr not in out:
                out.append(tr)
        return out
    except Exception:
        return []


def _bdecode_at(buf, idx):
    """Minimal safe bencode decoder returning (value, next_idx, info_slice_bounds)."""
    n = len(buf)
    if idx >= n:
        raise ValueError("EOF")
    c = buf[idx:idx + 1]
    if c == b"i":
        end = buf.index(b"e", idx + 1)
        return int(buf[idx + 1:end]), end + 1, None
    if c == b"l":
        out = []
        p = idx + 1
        info_span = None
        while buf[p:p + 1] != b"e":
            v, p, sub = _bdecode_at(buf, p)
            out.append(v)
            if sub and info_span is None:
                info_span = sub
        return out, p + 1, info_span
    if c == b"d":
        out = {}
        p = idx + 1
        info_span = None
        while buf[p:p + 1] != b"e":
            k, p, _ = _bdecode_at(buf, p)
            v_start = p
            v, p, sub = _bdecode_at(buf, p)
            if k == b"info":
                info_span = (v_start, p)
            elif sub and info_span is None:
                info_span = sub
            out[k] = v
        return out, p + 1, info_span
    if b"0" <= c <= b"9":
        colon = buf.index(b":", idx)
        ln = int(buf[idx:colon])
        if ln < 0 or colon + 1 + ln > n:
            raise ValueError("Bad string length")
        start = colon + 1
        return buf[start:start + ln], start + ln, None
    raise ValueError("Invalid bencode token")


def verify_torrent_infohash(raw_bytes, expected_hex):
    """Return True if raw_bytes is a valid bencoded torrent whose info dict SHA-1 matches expected_hex."""
    if not raw_bytes or len(raw_bytes) < 32 or not raw_bytes.startswith(b"d"):
        return False
    try:
        parsed, _, info_span = _bdecode_at(raw_bytes, 0)
        if not isinstance(parsed, dict) or not info_span:
            return False
        s, e = info_span
        digest = hashlib.sha1(raw_bytes[s:e]).hexdigest().upper()
        return digest == str(expected_hex or "").strip().upper()
    except Exception:
        return False


def parse_torrent_summary(torrent_path):
    """Read file list, piece length, and trackers from a local .torrent file safely."""
    try:
        with open(torrent_path, "rb") as fh:
            raw = fh.read(4 * 1024 * 1024)
        parsed, _, _ = _bdecode_at(raw, 0)
        if not isinstance(parsed, dict):
            return {}
        info = parsed.get(b"info") or {}
        piece_length = int(info.get(b"piece length") or 0)
        files = []
        if isinstance(info.get(b"files"), list):
            for idx, f in enumerate(info[b"files"], 1):
                parts = [p.decode("utf-8", errors="replace") for p in (f.get(b"path") or [])]
                rel = "/".join(parts) or f"file_{idx}"
                files.append({"index": idx, "rel": rel, "size": int(f.get(b"length") or 0)})
        elif b"length" in info:
            nm = (info.get(b"name") or b"file").decode("utf-8", errors="replace")
            files.append({"index": 1, "rel": nm, "size": int(info.get(b"length") or 0)})
        trackers = []
        ann = parsed.get(b"announce")
        if isinstance(ann, bytes):
            trackers.append(ann.decode("utf-8", errors="replace"))
        for tier in (parsed.get(b"announce-list") or []):
            if isinstance(tier, list):
                for tr in tier:
                    if isinstance(tr, bytes):
                        u = tr.decode("utf-8", errors="replace")
                        if u not in trackers:
                            trackers.append(u)
        return {
            "piece_length": piece_length,
            "files": files,
            "trackers": trackers,
            "comment": (parsed.get(b"comment") or b"").decode("utf-8", errors="replace"),
        }
    except Exception:
        return {}


def _fetch_one(url, expected_hex, timeout):
    req = urllib.request.Request(url, headers=_UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(2 * 1024 * 1024)
        if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
    if verify_torrent_infohash(raw, expected_hex):
        return raw
    return None


def resolve_magnet_torrent_bytes(uri, timeout=1.2):
    """Try fast parallel HTTPS metadata cache lookup with SHA-1 infohash verification."""
    ih = extract_magnet_infohash(uri)
    if not ih:
        return None
    urls = [
        f"https://itorrents.org/torrent/{ih}.torrent",
        f"https://torrage.info/torrent.php?h={ih}",
        f"https://btcache.me/torrent/{ih}",
    ]
    pool = ThreadPoolExecutor(max_workers=len(urls))
    try:
        futs = [pool.submit(_fetch_one, u, ih, timeout) for u in urls]
        for fut in as_completed(futs, timeout=timeout + 0.3):
            try:
                data = fut.result()
                if data:
                    return data
            except Exception:
                pass
    except Exception:
        pass
    finally:
        pool.shutdown(wait=False, cancel_futures=True)
    return None
