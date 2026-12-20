# kyoko/engine_parts/search_indexes.py — Additional public torrent search index fetchers.

import gzip
import threading
import time
from concurrent.futures import FIRST_COMPLETED, wait as _cf_wait
import html as html_lib
import json
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

from kyoko.guards import is_safe_xml

EXTRA_INDEX_ALIASES = {
    "bitsearch": "bitsearch",
    "eztv": "eztv",
    "subsplease": "subsplease",
    "tokyotosho": "tokyotosho",
    "distrowatch": "distrowatch",
    "linuxtracker": "linuxtracker",
}


def _tokens_match(text, query):
    q = str(query or "").strip().lower()
    if not q:
        return True
    hay = str(text or "").lower()
    toks = [t for t in re.split(r"[\s._\-/]+", q) if t]
    return all(tok in hay for tok in toks)


def _read_resp(r, limit=None):
    raw = r.read(limit) if limit else r.read()
    if r.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
        try:
            raw = gzip.decompress(raw)
        except Exception:
            pass
    return raw.decode("utf-8", errors="ignore")


def _fetch_json(url, ua, timeout=3.8):
    hdrs = {**ua, "Accept-Encoding": "gzip"}
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(_read_resp(r))


def _fetch_xml(url, ua, timeout=3.8):
    hdrs = {**ua, "Accept-Encoding": "gzip"}
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = _read_resp(r, 2 * 1024 * 1024)
    if not is_safe_xml(raw):
        return None
    return ET.fromstring(raw)


def fetch_bitsearch(enc, ua):
    out = []
    try:
        data = _fetch_json(f"https://bitsearch.eu/api/v1/search?q={enc}&sort=seeders&limit=25", ua)
        rows = data.get("results") if isinstance(data, dict) else (data if isinstance(data, list) else [])
        for row in (rows or [])[:25]:
            if not isinstance(row, dict):
                continue
            name = str(row.get("title") or row.get("name") or "").strip()
            ih = str(row.get("infohash") or row.get("info_hash") or "").strip()
            mag = str(row.get("magnet") or "").strip()
            if not mag and ih:
                mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name)}"
            if name and mag:
                out.append({
                    "name": name,
                    "magnet": mag,
                    "info_hash": ih.lower(),
                    "size": int(row.get("size") or 0),
                    "seeders": int(row.get("seeders") or 0),
                    "leechers": int(row.get("leechers") or 0),
                    "source": "BitSearch",
                })
    except Exception:
        pass
    return out


def fetch_eztv(q, ua):
    out = []
    for base in ("https://eztvx.to", "https://eztv.re"):
        try:
            data = _fetch_json(f"{base}/api/get-torrents?limit=50&page=1", ua)
            rows = (data.get("torrents") if isinstance(data, dict) else []) or []
            for row in rows:
                name = str(row.get("title") or row.get("filename") or "").strip()
                if not name or not _tokens_match(name, q):
                    continue
                ih = str(row.get("hash") or "").strip()
                mag = str(row.get("magnet_url") or "").strip()
                if not mag and ih:
                    mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name)}"
                if mag:
                    out.append({
                        "name": name,
                        "magnet": mag,
                        "info_hash": ih.lower(),
                        "size": int(row.get("size_bytes") or 0),
                        "seeders": int(row.get("seeds") or 0),
                        "leechers": int(row.get("peers") or 0),
                        "source": "EZTV",
                    })
            if out:
                break
        except Exception:
            continue
    return out[:25]


def fetch_subsplease(enc, ua):
    out = []
    try:
        data = _fetch_json(f"https://subsplease.org/api/?f=search&tz=UTC&s={enc}", ua)
        if isinstance(data, dict):
            for key, entry in list(data.items())[:20]:
                if not isinstance(entry, dict):
                    continue
                show = str(entry.get("show") or key).strip()
                ep = str(entry.get("episode") or "").strip()
                for dl in (entry.get("downloads") or [])[:2]:
                    mag = str(dl.get("magnet") or "").strip()
                    res = str(dl.get("res") or "").strip()
                    if not mag:
                        continue
                    title = f"[SubsPlease] {show} - {ep} ({res}p)".strip() if ep else f"[SubsPlease] {show} ({res}p)".strip()
                    out.append({
                        "name": title,
                        "magnet": mag,
                        "size": 0,
                        "seeders": 1,
                        "leechers": 0,
                        "source": "SubsPlease",
                    })
    except Exception:
        pass
    return out[:25]


def fetch_tokyotosho(enc, ua):
    out = []
    try:
        root = _fetch_xml(f"https://www.tokyotosho.info/rss.php?terms={enc}", ua)
        if root is None:
            return out
        for it in root.findall(".//item")[:25]:
            name = (it.findtext("title") or "").strip()
            link = (it.findtext("link") or "").strip()
            desc = html_lib.unescape(it.findtext("description") or "")
            mag_m = re.search(r"magnet:\?xt=urn:btih:[a-zA-Z0-9]{32,40}[^\"'<>\s]*", desc, re.IGNORECASE)
            mag = mag_m.group(0) if mag_m else link
            if name and mag:
                out.append({
                    "name": name,
                    "magnet": mag,
                    "size": 0,
                    "seeders": 0,
                    "leechers": 0,
                    "source": "TokyoTosho",
                })
    except Exception:
        pass
    return out


def fetch_rss_catalog(url, source_name, q, ua):
    out = []
    try:
        root = _fetch_xml(url, ua)
        if root is None:
            return out
        for it in root.findall(".//item")[:60]:
            name = (it.findtext("title") or "").strip()
            if not name or not _tokens_match(name, q):
                continue
            enc_el = it.find("enclosure")
            link = (enc_el.attrib.get("url") if enc_el is not None else "") or (it.findtext("link") or "").strip()
            sz = int((enc_el.attrib.get("length") if enc_el is not None else 0) or 0)
            if link:
                out.append({
                    "name": name,
                    "magnet": link,
                    "size": sz,
                    "seeders": 1,
                    "leechers": 0,
                    "source": source_name,
                })
    except Exception:
        pass
    return out[:20]


def fetch_nyaa_with_mirror(enc, ua):
    out = []
    ns = {"nyaa": "https://nyaa.si/xmlns/nyaa"}
    for base in ("https://nyaa.si", "https://nyaa.land"):
        try:
            root = _fetch_xml(f"{base}/?page=rss&q={enc}&c=0_0&f=0", ua)
            if root is None:
                continue
            for it in root.findall(".//item")[:25]:
                name = (it.findtext("title") or "").strip()
                ih = (it.findtext("nyaa:infoHash", "", ns) or "").strip()
                if ih and name:
                    out.append({
                        "name": name,
                        "magnet": f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name)}",
                        "info_hash": ih.lower(),
                        "size": 0,
                        "seeders": int(it.findtext("nyaa:seeders", "0", ns) or 0),
                        "leechers": int(it.findtext("nyaa:leechers", "0", ns) or 0),
                        "source": "Nyaa",
                    })
            if out:
                break
        except Exception:
            continue
    return out


def submit_extra_indexes(io_pool, q, enc, ua):
    """Submit all additional public torrent search indexers to io_pool."""
    return [
        io_pool.submit(fetch_bitsearch, enc, ua),
        io_pool.submit(fetch_eztv, q, ua),
        io_pool.submit(fetch_subsplease, enc, ua),
        io_pool.submit(fetch_tokyotosho, enc, ua),
        io_pool.submit(fetch_rss_catalog, "https://distrowatch.com/news/torrents.xml", "DistroWatch", q, ua),
        io_pool.submit(fetch_rss_catalog, "https://linuxtracker.org/rss_torrents.php?feed=dl", "LinuxTracker", q, ua),
    ]


def run_parallel_wave(pool, fns, sess, filter_fn, need, deadline_sec=3.5, grace_sec=0.55):
    """Run all index fetchers concurrently; return early once enough results arrive, merging stragglers in background."""
    slock = sess.setdefault("lock", threading.Lock())
    def _merge(new_items):
        if not new_items:
            return
        with slock:
            for item in new_items:
                ih = str(item.get("info_hash") or "").lower()
                key = ih if ih else str(item.get("magnet") or "")[:120]
                if key and key not in sess["seen"]:
                    sess["seen"].add(key)
                    sess["items"].append(item)
    pending = {pool.submit(fn) for fn in fns}
    deadline = time.monotonic() + deadline_sec
    first_hit_at = None
    done_cnt = 0
    with slock:
        filtered = filter_fn(list(sess["items"]))
    while pending:
        rem = deadline - time.monotonic()
        if rem <= 0:
            break
        if first_hit_at is not None and len(filtered) >= need:
            grace = (first_hit_at + grace_sec) - time.monotonic()
            if done_cnt >= 3 or grace <= 0:
                break
            rem = min(rem, grace)
        done_futs, pending = _cf_wait(pending, timeout=max(0.05, rem), return_when=FIRST_COMPLETED)
        if not done_futs:
            break
        for fut in done_futs:
            done_cnt += 1
            try:
                _merge(fut.result(timeout=0) or [])
            except Exception:
                pass
        with slock:
            filtered = filter_fn(list(sess["items"]))
        if filtered and first_hit_at is None:
            first_hit_at = time.monotonic()
    for straggler in pending:
        straggler.add_done_callback(lambda f: _merge(f.result()) if not f.cancelled() and not f.exception() else None)
    return filtered
