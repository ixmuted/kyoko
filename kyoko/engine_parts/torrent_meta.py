# kyoko/engine_parts/torrent_meta.py — Fast magnet-to-.torrent metadata pre-resolver.
# Fetches cached .torrent metadata over HTTPS (using Python/system DNS) so Android/NAT
# clients skip slow DHT metadata waits whenever public caches already have the infohash.

import base64
import gzip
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


def _fetch_one(url, timeout):
    req = urllib.request.Request(url, headers=_UA)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read(2 * 1024 * 1024)
        if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
            try:
                raw = gzip.decompress(raw)
            except Exception:
                pass
    # Basic bencode sanity check: .torrent files are dicts containing an 'info' key
    if raw and len(raw) >= 64 and raw[:1] == b"d" and b"4:info" in raw:
        return raw
    return None


def resolve_magnet_torrent_bytes(uri, timeout=2.0):
    """Try fast parallel HTTPS metadata cache lookup for a magnet URI. Returns bytes or None."""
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
        futs = [pool.submit(_fetch_one, u, timeout) for u in urls]
        for fut in as_completed(futs, timeout=timeout + 0.4):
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
