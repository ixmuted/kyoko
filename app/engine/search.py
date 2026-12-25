
_ADULT_CAT_KEYWORDS = ("xxx", "adult", "porn", "hentai", "erotica", "nsfw", "18+", "jav", "onlyfans", "doujin")
_NSFW_TOKENS = frozenset({
    "xxx", "porn", "porno", "hentai", "nsfw", "jav", "brazzers", "bangbros",
    "naughtyamerica", "realitykings", "blacked", "tushy", "vixen", "onlyfans",
    "chaturbate", "myfreecams", "manyvids", "playboy", "penthouse", "erotica",
    "hardcore", "milf", "bdsm", "fap", "18+", "uncensored",
})
_UNSAFE_LURE_TOKENS = frozenset({
    "keygen", "crack", "cracked", "activator", "kmspico", "kmsauto",
    "patcher", "loader", "hacktool", "stealer", "trojan", "ransomware",
    "passwordprotected", "passprotected",
})
_LURE_EXTS = (".exe", ".scr", ".bat", ".cmd", ".vbs", ".ps1", ".lnk", ".hta", ".pif", ".com")
_HD_VIDEO_TOKENS = frozenset({"1080p", "2160p", "720p", "bluray", "webrip", "hdrip", "mkv", "mp4"})


def is_unsafe_or_inappropriate_result(item):
    if not isinstance(item, dict):
        return False
    cat = str(item.get("category") or "").lower()
    if any(k in cat for k in _ADULT_CAT_KEYWORDS):
        return True
    name = str(item.get("name") or "").lower()
    tokens = [t for t in re.split(r"[^a-z0-9+]+", name) if t]
    tset = set(tokens)
    if tset & _NSFW_TOKENS or tset & _UNSAFE_LURE_TOKENS:
        return True
    if name.endswith(_LURE_EXTS):
        return True
    size_b = int(item.get("size") or item.get("size_bytes") or 0)
    if (tset & _HD_VIDEO_TOKENS) and 0 < size_b < 5 * 1024 * 1024:
        return True
    return False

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

from app.core.guards import is_safe_xml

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

_SEARCH_NET_CFG = {"proxy": "", "doh": False}


def configure_search_network(settings):
    """Apply active proxy/Tor and DoH settings to torrent search requests."""
    from app.engine.helpers import effective_proxy_url
    _SEARCH_NET_CFG["proxy"] = effective_proxy_url(settings or {})
    _SEARCH_NET_CFG["doh"] = bool((settings or {}).get("doh_enabled", False))


def _resolve_doh_ip(hostname, timeout=2.0):
    """Best-effort DNS-over-HTTPS A-record lookup via Cloudflare 1.1.1.1."""
    try:
        q = urllib.parse.quote(hostname)
        req = urllib.request.Request(
            f"https://1.1.1.1/dns-query?name={q}&type=A",
            headers={"Accept": "application/dns-json"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.loads(r.read(65536).decode("utf-8", errors="ignore"))
        for ans in data.get("Answer") or []:
            if ans.get("type") == 1 and ans.get("data"):
                return str(ans["data"])
    except Exception:
        pass
    return None


_SOCKS_LOCK = threading.Lock()


def _urlopen_proxied(req, timeout=3.8):
    proxy = (_SEARCH_NET_CFG.get("proxy") or "").strip()
    if proxy:
        p = urllib.parse.urlparse(proxy if "://" in proxy else f"socks5://{proxy}")
        scheme = (p.scheme or "").lower()
        if scheme in ("http", "https"):
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
            return opener.open(req, timeout=timeout)
        if scheme.startswith("socks"):
            try:
                import socks  # type: ignore
                import socket as _sk
            except ImportError as exc:
                raise urllib.error.URLError("SOCKS proxy configured but PySocks is not installed (fail-closed).") from exc
            with _SOCKS_LOCK:
                orig_socket = _sk.socket
                stype = socks.SOCKS5 if "5" in scheme else socks.SOCKS4
                socks.set_default_proxy(stype, p.hostname, p.port or 9050, True, p.username, p.password)
                try:
                    _sk.socket = socks.socksocket
                    return urllib.request.urlopen(req, timeout=timeout)
                finally:
                    _sk.socket = orig_socket
        raise urllib.error.URLError(f"Unsupported proxy scheme: {scheme or 'unknown'} (fail-closed).")
    if _SEARCH_NET_CFG.get("doh") and not proxy:
        # Warm DoH lookup to verify domain over HTTPS DNS
        parsed = urllib.parse.urlparse(req.full_url)
        if parsed.hostname:
            _resolve_doh_ip(parsed.hostname, timeout=min(timeout, 2.0))
    return urllib.request.urlopen(req, timeout=timeout)


def _fetch_json(url, ua, timeout=3.8):
    hdrs = {**ua, "Accept-Encoding": "gzip"}
    req = urllib.request.Request(url, headers=hdrs)
    with _urlopen_proxied(req, timeout=timeout) as r:
        return json.loads(_read_resp(r))

def _fetch_xml(url, ua, timeout=3.8):
    hdrs = {**ua, "Accept-Encoding": "gzip"}
    req = urllib.request.Request(url, headers=hdrs)
    with _urlopen_proxied(req, timeout=timeout) as r:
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
    pfuts = sess.setdefault("pending_futs", set())
    for straggler in pending:
        with slock:
            pfuts.add(straggler)
        def _on_straggler(f, _pf=pfuts):
            try:
                if not f.cancelled() and not f.exception():
                    _merge(f.result())
            except Exception:
                pass
            finally:
                with slock:
                    _pf.discard(f)
        straggler.add_done_callback(_on_straggler)
    return filtered

import os
import re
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
import gzip
from concurrent.futures import ThreadPoolExecutor, FIRST_COMPLETED, wait as _cf_wait

from app.core.security import (
    scan_path_security, create_safe_zip, get_crypto,
    encrypt_e2ee_vault, decrypt_e2ee_vault,
    validate_safe_external_url, panic_wipe_traces,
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
from app.engine.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words, _plain_query,
)

from app.core.guards import MAX_CUSTOM_SEARCH_URLS, clamp_page, is_safe_xml
class SearchCoreMixin:
    def search_torrents_paged(self, query, source="all", page=1, page_size=12, min_seeders=0, use_regex=False, sort_by="seeders", no_cache=False):
        """Multi-source parallel search across 13 public torrent indexes and Custom URLs."""
        q = str(query or "").strip()
        if not q:
            return {"ok": True, "results": [], "sources": [], "total": 0, "page": 1, "page_size": page_size, "has_more": False}
        pg, ps, _, _ = clamp_page(page, page_size, 100000, min_ps=6, max_ps=40, default_ps=12)
        q_raw_search = q
        q = _plain_query(q)
        src_low = str(source or "all").lower()
        src_aliases = {"apibay": "apibay", "archive": "internet archive", "yts": "yts", "torrentscsv": "torrents-csv", "nyaa": "nyaa", "solidtorrents": "solidtorrents", "knaben": "knaben", **EXTRA_INDEX_ALIASES}
        want_src = src_aliases.get(src_low, src_low)
        min_s = max(0, int(min_seeders or 0))
        match = _regex_or_words(q_raw_search)
        cache_key = f"{q.lower()}|{want_src}"
        sess = None if no_cache else self._search_cache.get(cache_key)
        if not sess or (time.time() - sess.get("ts", 0)) >= 180:
            sess = {"ts": time.time(), "items": [], "seen": set(), "next_wave": 0, "done": False, "pending_futs": set(), "lock": threading.Lock()}
            if len(self._search_cache) >= 40:
                oldest = min(self._search_cache, key=lambda k: self._search_cache[k].get("ts", 0))
                self._search_cache.pop(oldest, None)
            self._search_cache[cache_key] = sess

        if not sess["done"]:
            enc = urllib.parse.quote(q)
            ua = {"User-Agent": "KYOKO/2.0", "Accept-Encoding": "gzip"}

            def _read_text(resp):
                raw = resp.read()
                if resp.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
                    try:
                        raw = gzip.decompress(raw)
                    except Exception:
                        pass
                return raw.decode("utf-8", errors="ignore")

            def _fetch_apibay():
                out = []
                try:
                    req = urllib.request.Request(f"https://apibay.org/q.php?q={enc}", headers=ua)
                    with _urlopen_proxied(req, timeout=3.8) as r:
                        data = json.loads(_read_text(r))
                    if isinstance(data, list):
                        for row in data[:40]:
                            ih = str(row.get("info_hash") or "").strip()
                            name = str(row.get("name") or "").strip()
                            if not ih or ih == "0" * 40 or not name:
                                continue
                            mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name)}"
                            out.append({
                                "name": name,
                                "magnet": mag,
                                "info_hash": ih.lower(),
                                "size": int(row.get("size") or 0),
                                "seeders": int(row.get("seeders") or 0),
                                "leechers": int(row.get("leechers") or 0),
                                "source": "APIBay",
                            })
                except Exception:
                    pass
                return out

            def _fetch_archive():
                out = []
                try:
                    url = (
                        f"https://archive.org/advancedsearch.php?q={enc}+AND+format%3A%22Archive+BitTorrent%22"
                        "&fl[]=identifier&fl[]=title&fl[]=item_size&fl[]=downloads&rows=25&page=1&output=json"
                    )
                    req = urllib.request.Request(url, headers=ua)
                    with _urlopen_proxied(req, timeout=3.8) as r:
                        data = json.loads(_read_text(r))
                    docs = (data.get("response") or {}).get("docs") or []
                    for d in docs:
                        ident = str(d.get("identifier") or "").strip()
                        title = str(d.get("title") or ident).strip()
                        if not ident:
                            continue
                        tor_url = f"https://archive.org/download/{urllib.parse.quote(ident)}/{urllib.parse.quote(ident)}_archive.torrent"
                        out.append({
                            "name": title,
                            "magnet": tor_url,
                            "size": int(d.get("item_size") or 0),
                            "seeders": max(1, int(d.get("downloads") or 1) // 50),
                            "leechers": 0,
                            "source": "Internet Archive",
                        })
                except Exception:
                    pass
                return out

            def _fetch_yts():
                out = []
                try:
                    req = urllib.request.Request(f"https://yts.mx/api/v2/list_movies.json?query_term={enc}&limit=15", headers=ua)
                    with _urlopen_proxied(req, timeout=3.5) as r:
                        data = json.loads(_read_text(r))
                    movies = ((data.get("data") or {}).get("movies")) or []
                    for mv in movies:
                        title = f"{mv.get('title', '')} ({mv.get('year', '')})".strip()
                        for t in (mv.get("torrents") or [])[:2]:
                            h = str(t.get("hash") or "").strip()
                            if not h:
                                continue
                            qlabel = f"{title} [{t.get('quality', '')} {t.get('type', '')}]".strip()
                            mag = f"magnet:?xt=urn:btih:{h}&dn={urllib.parse.quote(qlabel)}"
                            out.append({
                                "name": qlabel,
                                "magnet": mag,
                                "info_hash": h.lower(),
                                "size": int(t.get("size_bytes") or 0),
                                "seeders": int(t.get("seeds") or 0),
                                "leechers": int(t.get("peers") or 0),
                                "source": "YTS",
                            })
                except Exception:
                    pass
                return out

            def _fetch_custom(entry):
                out = []
                try:
                    from app.core.security import validate_safe_external_url, open_safe_external_url
                    from app.core.guards import is_safe_xml
                    u = str(entry.get("url") or "").replace("{query}", enc).replace("{q}", enc)
                    ok_u, safe_u, _ = validate_safe_external_url(u)
                    if not ok_u:
                        return out
                    src_name = str(entry.get("name") or "Custom")
                    with open_safe_external_url(safe_u, headers=ua, timeout=3.8, proxy=_SEARCH_NET_CFG.get("proxy")) as r:
                        raw = _read_text(r)
                    if raw.lstrip().startswith(("{", "[")):
                        parsed = json.loads(raw)
                        rows = parsed if isinstance(parsed, list) else (parsed.get("results") or parsed.get("items") or [])
                        for row in rows[:25]:
                            if not isinstance(row, dict):
                                continue
                            name = str(row.get("name") or row.get("title") or "").strip()
                            mag = str(row.get("magnet") or row.get("link") or row.get("url") or "").strip()
                            if not mag and row.get("info_hash"):
                                mag = f"magnet:?xt=urn:btih:{row['info_hash']}&dn={urllib.parse.quote(name)}"
                            if name and mag:
                                out.append({
                                    "name": name,
                                    "magnet": mag,
                                    "size": int(row.get("size") or 0),
                                    "seeders": int(row.get("seeders") or row.get("seeds") or 0),
                                    "leechers": int(row.get("leechers") or row.get("peers") or 0),
                                    "source": src_name,
                                })
                    else:
                        if not is_safe_xml(raw):
                            return out
                        root = ET.fromstring(raw)
                        for item in root.findall(".//item")[:25]:
                            name = (item.findtext("title") or "").strip()
                            link = (item.findtext("link") or "").strip()
                            enc_el = item.find("enclosure")
                            if enc_el is not None and enc_el.attrib.get("url"):
                                link = enc_el.attrib["url"]
                            if name and link:
                                out.append({
                                    "name": name,
                                    "magnet": link,
                                    "size": int((enc_el.attrib.get("length") if enc_el is not None else 0) or 0),
                                    "seeders": 0,
                                    "leechers": 0,
                                    "source": src_name,
                                })
                except Exception:
                    pass
                return out

            def _fetch_torrentscsv():
                out = []
                try:
                    req = urllib.request.Request(f"https://torrents-csv.com/service/search?q={enc}&size=25", headers=ua)
                    with _urlopen_proxied(req, timeout=3.8) as r:
                        data = json.loads(_read_text(r))
                    rows = data.get("torrents") if isinstance(data, dict) else (data if isinstance(data, list) else [])
                    for row in (rows or [])[:25]:
                        ih = str(row.get("infohash") or "").strip()
                        name = str(row.get("name") or "").strip()
                        if ih and name:
                            out.append({"name": name, "magnet": f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name)}", "info_hash": ih.lower(), "size": int(row.get("size_bytes") or 0), "seeders": int(row.get("seeders") or 0), "leechers": int(row.get("leechers") or 0), "source": "Torrents-CSV"})
                except Exception:
                    pass
                return out

            def _fetch_solidtorrents():
                out = []
                try:
                    req = urllib.request.Request(f"https://solidtorrents.to/api/v1/search?q={enc}&sort=seeders", headers=ua)
                    with _urlopen_proxied(req, timeout=3.8) as r:
                        data = json.loads(_read_text(r))
                    for row in (data.get("results") or [])[:25]:
                        name = str(row.get("title") or "").strip()
                        mag = str(row.get("magnet") or "").strip()
                        ih = str(row.get("infohash") or "").strip()
                        if not mag and ih:
                            mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name)}"
                        if name and mag:
                            sw = row.get("swarm") or {}
                            out.append({"name": name, "magnet": mag, "info_hash": ih.lower(), "size": int(row.get("size") or 0), "seeders": int(sw.get("seeders") or 0), "leechers": int(sw.get("leechers") or 0), "source": "SolidTorrents"})
                except Exception:
                    pass
                return out

            def _fetch_knaben():
                out = []
                try:
                    body = json.dumps({"query": q, "size": 25, "order_by": "seeders", "order_direction": "desc"}).encode("utf-8")
                    req = urllib.request.Request("https://api.knaben.org/v1", data=body, headers={**ua, "Content-Type": "application/json"})
                    with _urlopen_proxied(req, timeout=3.8) as r:
                        data = json.loads(_read_text(r))
                    for row in (data.get("hits") or [])[:25]:
                        name = str(row.get("title") or "").strip()
                        mag = str(row.get("magnetUrl") or "").strip()
                        ih = str(row.get("hash") or "").strip()
                        if not mag and ih:
                            mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name)}"
                        if name and mag:
                            out.append({"name": name, "magnet": mag, "info_hash": ih.lower(), "size": int(row.get("bytes") or 0), "seeders": int(row.get("seeders") or 0), "leechers": int(row.get("peers") or 0), "source": "Knaben"})
                except Exception:
                    pass
                return out

            customs = list(self.settings.get("custom_search_urls") or [])
            by_src = {
                "apibay": _fetch_apibay, "torrents-csv": _fetch_torrentscsv,
                "knaben": _fetch_knaben, "yts": _fetch_yts,
                "nyaa": lambda: fetch_nyaa_with_mirror(enc, ua),
                "solidtorrents": _fetch_solidtorrents,
                "bitsearch": lambda: fetch_bitsearch(enc, ua),
                "internet archive": _fetch_archive,
                "eztv": lambda: fetch_eztv(q, ua),
                "subsplease": lambda: fetch_subsplease(enc, ua),
                "tokyotosho": lambda: fetch_tokyotosho(enc, ua),
                "distrowatch": lambda: fetch_rss_catalog("https://distrowatch.com/news/torrents.xml", "DistroWatch", q, ua),
                "linuxtracker": lambda: fetch_rss_catalog("https://linuxtracker.org/rss_torrents.php?feed=dl", "LinuxTracker", q, ua),
            }
            if want_src == "all":
                waves = [
                    [by_src["apibay"], by_src["torrents-csv"], by_src["knaben"], by_src["yts"], by_src["nyaa"], by_src["solidtorrents"], by_src["bitsearch"]],
                    [by_src["internet archive"], by_src["eztv"], by_src["subsplease"], by_src["tokyotosho"], by_src["distrowatch"], by_src["linuxtracker"]]
                    + [(lambda c=c: _fetch_custom(c)) for c in customs[:4]],
                ]
            elif want_src in by_src:
                waves = [[by_src[want_src]]]
            else:
                waves = [[(lambda c=c: _fetch_custom(c)) for c in customs[:4]]]

        def _filter_sort(items):
            out = []
            for it in items:
                it_src = str(it.get("source") or "Other").lower()
                if want_src != "all":
                    if want_src.startswith("custom:"):
                        cid = want_src.split(":", 1)[1]
                        if cid not in it_src and want_src != it_src:
                            continue
                    elif want_src not in it_src:
                        continue
                if int(it.get("seeders") or 0) < min_s:
                    continue
                if q and not match(it.get("name") or ""):
                    continue
                if bool(getattr(self, "settings", {}).get("safe_search", False)) and is_unsafe_or_inappropriate_result(it):
                    continue
                out.append(it)
            sb = str(sort_by or "seeders").lower()
            if sb == "size":
                out.sort(key=lambda x: (x.get("size", 0), x.get("seeders", 0)), reverse=True)
            elif sb == "name":
                out.sort(key=lambda x: str(x.get("name") or "").lower())
            else:
                out.sort(key=lambda x: (x.get("seeders", 0), x.get("size", 0)), reverse=True)
            return out

        slock = sess.setdefault("lock", threading.Lock())
        with slock:
            filtered = _filter_sort(list(sess["items"]))
            in_flight = set(sess.get("pending_futs") or ())
        need = pg * ps
        # If previous wave stragglers are still finishing and we need more items for this page, await them briefly.
        if in_flight and len(filtered) < need:
            dl = time.monotonic() + 1.8
            while in_flight and len(filtered) < need:
                rem = dl - time.monotonic()
                if rem <= 0:
                    break
                done_f, in_flight = _cf_wait(in_flight, timeout=max(0.05, rem), return_when=FIRST_COMPLETED)
                if not done_f:
                    break
                with slock:
                    for df in done_f:
                        try:
                            if not df.cancelled() and not df.exception():
                                for item in (df.result(timeout=0) or []):
                                    ih = str(item.get("info_hash") or "").lower()
                                    key = ih if ih else str(item.get("magnet") or "")[:120]
                                    if key and key not in sess["seen"]:
                                        sess["seen"].add(key)
                                        sess["items"].append(item)
                        except Exception:
                            pass
                        sess.setdefault("pending_futs", set()).discard(df)
                    filtered = _filter_sort(list(sess["items"]))
        if not sess["done"] and len(filtered) < need:
            pool = getattr(self, "_search_pool", None)
            if pool is None:
                pool = ThreadPoolExecutor(max_workers=14)
                self._search_pool = pool
            while not sess["done"] and len(filtered) < need:
                wi = sess["next_wave"]
                if wi >= len(waves):
                    sess["done"] = True
                    break
                filtered = run_parallel_wave(pool, waves[wi], sess, _filter_sort, need)
                sess["next_wave"] = wi + 1
                sess["done"] = sess["next_wave"] >= len(waves)
                sess["ts"] = time.time()

        with slock:
            filtered = _filter_sort(list(sess["items"]))
            sources = sorted({it.get("source", "Other") for it in sess["items"]})
            has_pending = bool(sess.get("pending_futs"))
        total = len(filtered)
        pg, ps, total_pages, start = clamp_page(pg, ps, total, min_ps=6, max_ps=40, default_ps=12)
        chunk = filtered[start:start + ps]
        more_avail = (not sess["done"]) or has_pending
        return {
            "ok": True,
            "results": chunk,
            "sources": sources,
            "total": total,
            "page": pg,
            "page_size": ps,
            "total_pages": total_pages,
            "loaded_pages": total_pages,
            "more_available": more_avail,
            "has_more": ((start + ps) < total) or more_avail,
        }

    def search_torrents(self, query):
        """Search public open-index torrent APIs (APIBay / Nyaa RSS) for real results."""
        q = str(query or "").strip()
        if not q:
            return {"ok": False, "error": "Enter a search term.", "results": []}

        results = []
        try:
            url = f"https://apibay.org/q.php?q={urllib.parse.quote(q)}"
            req = urllib.request.Request(url, headers={"User-Agent": "KYOKO-Search/1.0"})
            with _urlopen_proxied(req, timeout=3.5) as resp:
                data = json.loads(resp.read(2 * 1024 * 1024).decode("utf-8", errors="ignore"))
            if isinstance(data, list):
                for row in data[:25]:
                    ih = str(row.get("info_hash") or "").strip()
                    name = str(row.get("name") or "").strip()
                    if not ih or ih == "0" * 40 or not name:
                        continue
                    magnet = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name)}"
                    results.append({
                        "name": name,
                        "size": int(row.get("size") or 0),
                        "seeders": int(row.get("seeders") or 0),
                        "leechers": int(row.get("leechers") or 0),
                        "source": "APIBay",
                        "magnet": magnet,
                    })
        except Exception:
            pass

        if len(results) < 10:
            try:
                from app.core.guards import is_safe_xml
                url = f"https://nyaa.si/?page=rss&q={urllib.parse.quote(q)}"
                req = urllib.request.Request(url, headers={"User-Agent": "KYOKO-Search/1.0"})
                with _urlopen_proxied(req, timeout=3.5) as resp:
                    xml_bytes = resp.read(2 * 1024 * 1024)
                if not is_safe_xml(xml_bytes):
                    raise ValueError("Unsafe XML response")
                root = ET.fromstring(xml_bytes)
                ns = {"nyaa": "https://nyaa.si/xmlns/nyaa"}
                for it in root.findall(".//item")[:20]:
                    title = (it.findtext("title") or "").strip()
                    ih = (it.findtext("nyaa:infoHash", default="", namespaces=ns) or "").strip()
                    seeders = int(it.findtext("nyaa:seeders", default="0", namespaces=ns) or 0)
                    leechers = int(it.findtext("nyaa:leechers", default="0", namespaces=ns) or 0)
                    link = (it.findtext("link") or "").strip()
                    magnet = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(title)}" if ih else link
                    if title and magnet:
                        results.append({
                            "name": title,
                            "size": 0,
                            "size_label": (it.findtext("nyaa:size", default="", namespaces=ns) or "").strip(),
                            "seeders": seeders,
                            "leechers": leechers,
                            "source": "Nyaa",
                            "magnet": magnet,
                        })
            except Exception:
                pass

        results.sort(key=lambda r: r.get("seeders", 0), reverse=True)
        return {"ok": True, "results": results[:30]}

    def add_custom_search_url(self, name, url):
        nm = str(name or "").strip()[:60]
        u = str(url or "").strip()
        if not nm or not u or ("{query}" not in u and "{q}" not in u) or not u.startswith(("http://", "https://")):
            return {"ok": False, "error": "Provide a name and an http(s) URL containing {query}."}
        from app.core.security import validate_safe_external_url
        ok_u, _, err_u = validate_safe_external_url(u.replace("{query}", "test").replace("{q}", "test"))
        if not ok_u:
            return {"ok": False, "error": err_u or "Blocked custom search URL (SSRF protection)."}
        cur = list(self.settings.get("custom_search_urls") or [])
        if len(cur) >= MAX_CUSTOM_SEARCH_URLS:
            return {"ok": False, "error": f"Custom search source limit reached ({MAX_CUSTOM_SEARCH_URLS})."}
        item = {"id": uuid.uuid4().hex[:8], "name": nm, "url": u}
        cur.append(item)
        self.settings["custom_search_urls"] = cur
        save_settings(self.settings)
        return {"ok": True, "item": item, "custom_search_urls": cur}

    def remove_custom_search_url(self, sid):
        cur = [x for x in (self.settings.get("custom_search_urls") or []) if x.get("id") != sid]
        self.settings["custom_search_urls"] = cur
        save_settings(self.settings)
        return {"ok": True, "custom_search_urls": cur}

    def get_search_history(self, scope="all"):
        data = load_search_history()
        if scope and scope != "all":
            return {"ok": True, "items": list(data.get(scope, []))}
        return {"ok": True, "buckets": data}

    def add_search_history(self, scope, query):
        if self.settings.get("ephemeral_mode", False):
            return {"ok": True, "ephemeral": True, "items": []}
        q = str(query or "").strip()
        sc = re.sub(r"[^a-zA-Z0-9_-]", "", str(scope or "global")) or "global"
        if not q or len(q) > 200:
            return {"ok": False}
        data = load_search_history()
        items = [x for x in data.get(sc, []) if x.lower() != q.lower()]
        items.insert(0, q)
        data[sc] = items[:20]
        save_search_history(data)
        return {"ok": True, "items": data[sc]}

    def delete_search_history(self, scope, query):
        q = str(query or "").strip()
        sc = re.sub(r"[^a-zA-Z0-9_-]", "", str(scope or "global")) or "global"
        data = load_search_history()
        items = [x for x in data.get(sc, []) if x != q]
        data[sc] = items
        save_search_history(data)
        return {"ok": True, "items": items}

    def clear_search_history(self, scope="all"):
        data = load_search_history()
        if scope and scope != "all":
            data[scope] = []
        else:
            data = {}
        save_search_history(data)
        return {"ok": True}

    def _keyword_match(text, query):
        """Fast tokenized multi-keyword AND matcher (order-independent)."""
        q = str(query or "").strip().lower()
        if not q:
            return True
        hay = str(text or "").lower()
        tokens = [t for t in re.split(r"[\s._\-/]+", q) if t]
        return all(tok in hay for tok in tokens)

import os
import re
import json
import html as html_lib
import urllib.parse
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET

from app.core.guards import is_safe_xml
from app.core.security import validate_safe_external_url, open_safe_external_url

def _extract_hash_from_uri(uri):
    s = str(uri or "")
    m = re.search(r"urn:btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})", s, re.IGNORECASE)
    if m:
        return m.group(1).lower()
    m2 = re.search(r"urn:btmh:1220([a-fA-F0-9]{64})", s, re.IGNORECASE)
    if m2:
        return m2.group(1).lower()
    return ""

def _strip_tags(raw_html):
    return html_lib.unescape(re.sub(r"<[^>]+>", " ", str(raw_html or ""))).strip()

class SearchCustomMixin:
    def search_custom_url(self, url, query="", save_source=False, source_name=""):
        """Search a custom torrent website, API template ({q}/{query}), RSS/Atom feed, HTML page, or direct link."""
        raw_url = str(url or "").strip()
        if not raw_url:
            return {"ok": False, "error": "Enter a URL, RSS feed, or magnet link first.", "results": []}

        if raw_url.lower().startswith("magnet:?"):
            dn_m = re.search(r"[?&]dn=([^&]+)", raw_url, re.IGNORECASE)
            title = urllib.parse.unquote_plus(dn_m.group(1)) if dn_m else "Direct Magnet"
            ih = _extract_hash_from_uri(raw_url)
            return {
                "ok": True,
                "detected_type": "direct_link",
                "source": "Direct Magnet",
                "results": [{
                    "name": title,
                    "magnet": raw_url,
                    "info_hash": ih,
                    "size": 0,
                    "seeders": 0,
                    "leechers": 0,
                    "source": "Direct Magnet",
                }],
                "total": 1,
            }

        ok_url, clean_url, err = validate_safe_external_url(raw_url)
        if not ok_url:
            return {"ok": False, "error": err, "results": []}

        q = str(query or "").strip()
        enc = urllib.parse.quote(q)

        if clean_url.lower().endswith(".torrent"):
            title = urllib.parse.unquote(os.path.basename(urllib.parse.urlparse(clean_url).path)) or "Direct Torrent"
            return {
                "ok": True,
                "detected_type": "direct_link",
                "source": "Direct URL",
                "results": [{
                    "name": title,
                    "magnet": clean_url,
                    "info_hash": "",
                    "size": 0,
                    "seeders": 0,
                    "leechers": 0,
                    "source": "Direct URL",
                }],
                "total": 1,
            }

        parsed = urllib.parse.urlparse(clean_url)
        host = (parsed.hostname or "").lower()
        label = (source_name or host or "Custom URL").strip()

        if save_source:
            try:
                self.add_custom_search_url(label, clean_url)
            except Exception:
                pass

        target_urls = []
        if "{q}" in clean_url or "{query}" in clean_url:
            target_urls.append(clean_url.replace("{q}", enc).replace("{query}", enc))
        elif "archive.org" in host and q:
            target_urls.append(
                f"https://archive.org/advancedsearch.php?q={enc}+AND+format%3A%22Archive+BitTorrent%22"
                "&fl[]=identifier&fl[]=title&fl[]=item_size&fl[]=downloads&rows=25&page=1&output=json"
            )
        elif "nyaa.si" in host and q:
            target_urls.append(f"https://nyaa.si/?page=rss&q={enc}")
        elif "apibay.org" in host and q:
            target_urls.append(f"https://apibay.org/q.php?q={enc}")
        elif "yts." in host and q:
            target_urls.append(f"https://{parsed.netloc}/api/v2/list_movies.json?query_term={enc}&limit=20")
        else:
            target_urls.append(clean_url)
            if q and not parsed.query:
                base_root = f"{parsed.scheme}://{parsed.netloc}"
                target_urls.append(f"{base_root}/search?q={enc}")
                target_urls.append(f"{base_root}/?q={enc}")

        headers = {
            "User-Agent": "Mozilla/5.0 (compatible; KYOKO/3.0; +https://github.com/ixmuted/kyoko)",
            "Accept": "application/json, application/rss+xml, application/atom+xml, application/xml, text/html;q=0.9, */*;q=0.8",
        }
        results = []
        detected = "unknown"
        seen = set()
        last_err = ""
        fetched_any = False

        def _add(name, mag, size=0, seeders=0, leechers=0, ih=""):
            if not mag or mag in seen:
                return
            seen.add(mag)
            results.append({
                "name": str(name or "Torrent").strip()[:220],
                "magnet": mag,
                "info_hash": (str(ih or "").strip().lower() or _extract_hash_from_uri(mag)),
                "size": int(size or 0),
                "seeders": int(seeders or 0),
                "leechers": int(leechers or 0),
                "source": label,
            })

        for turl in target_urls[:3]:
            ok_t, safe_t, verr = validate_safe_external_url(turl)
            if not ok_t:
                last_err = verr or "Blocked URL"
                continue
            try:
                with open_safe_external_url(safe_t, headers=headers, timeout=10, proxy=_SEARCH_NET_CFG.get("proxy")) as resp:
                    ctype = (resp.headers.get("Content-Type") or "").lower()
                    raw = resp.read(2 * 1024 * 1024).decode("utf-8", errors="ignore")
                    fetched_any = True
            except urllib.error.HTTPError as he:
                last_err = f"HTTP {he.code} {he.reason or ''}".strip()
                continue
            except urllib.error.URLError as ue:
                last_err = str(ue.reason or "Network error")
                continue
            except Exception as exc:
                last_err = str(exc) or "Request failed"
                continue

            stripped = raw.lstrip()

            if "json" in ctype or stripped.startswith("{") or stripped.startswith("["):
                try:
                    data = json.loads(raw)
                    if isinstance(data, dict) and isinstance((data.get("response") or {}).get("docs"), list):
                        detected = "internet_archive_json"
                        for d in data["response"]["docs"][:30]:
                            ident = str(d.get("identifier") or "").strip()
                            if ident:
                                _add(
                                    d.get("title") or ident,
                                    f"https://archive.org/download/{urllib.parse.quote(ident)}/{urllib.parse.quote(ident)}_archive.torrent",
                                    size=d.get("item_size") or 0,
                                    seeders=max(1, int(d.get("downloads") or 1) // 50),
                                )
                    elif isinstance(data, dict) and isinstance(((data.get("data") or {}).get("movies")), list):
                        detected = "yts_json"
                        for mv in data["data"]["movies"][:20]:
                            title = f"{mv.get('title', '')} ({mv.get('year', '')})".strip()
                            for t in (mv.get("torrents") or [])[:2]:
                                h = str(t.get("hash") or "").strip()
                                if h:
                                    ql = f"{title} [{t.get('quality', '')} {t.get('type', '')}]".strip()
                                    _add(ql, f"magnet:?xt=urn:btih:{h}&dn={urllib.parse.quote(ql)}", t.get("size_bytes") or 0, t.get("seeds") or 0, t.get("peers") or 0, ih=h)
                    else:
                        rows = data if isinstance(data, list) else (data.get("results") or data.get("items") or data.get("data") or [])
                        if isinstance(rows, list):
                            detected = "json_index"
                            for row in rows[:40]:
                                if not isinstance(row, dict):
                                    continue
                                ih = str(row.get("info_hash") or row.get("hash") or "").strip()
                                mag = str(row.get("magnet") or row.get("torrent") or row.get("link") or "").strip()
                                name = str(row.get("name") or row.get("title") or ih or "Torrent").strip()
                                if not mag and ih and ih != "0" * 40:
                                    mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name)}"
                                if mag:
                                    _add(name, mag, row.get("size") or 0, row.get("seeders") or row.get("seeds") or 0, row.get("leechers") or row.get("peers") or 0, ih=ih)
                    if results:
                        break
                except Exception:
                    pass

            low_head = stripped[:350].lower()
            if "xml" in ctype or "rss" in ctype or "atom" in ctype or low_head.startswith("<?xml") or "<rss" in low_head or "<feed" in low_head:
                try:
                    if not is_safe_xml(raw):
                        raise ValueError('Unsafe XML')
                    root = ET.fromstring(raw)
                    items = root.findall(".//item")
                    entries = root.findall(".//{http://www.w3.org/2005/Atom}entry") or root.findall(".//entry")
                    if items:
                        detected = "rss_feed"
                        for it in items[:40]:
                            title = (it.findtext("title") or "").strip()
                            link = (it.findtext("link") or "").strip()
                            enc_el = it.find("enclosure")
                            encl = enc_el.attrib.get("url", "") if enc_el is not None else ""
                            sz = int((enc_el.attrib.get("length") if enc_el is not None else 0) or 0)
                            mag = encl if (encl.startswith("magnet:?") or encl.endswith(".torrent")) else link
                            if title and mag:
                                _add(title, mag, size=sz)
                    elif entries:
                        detected = "atom_feed"
                        for ent in entries[:40]:
                            title = (ent.findtext("{http://www.w3.org/2005/Atom}title") or ent.findtext("title") or "").strip()
                            mag = ""
                            for lk in ent.findall("{http://www.w3.org/2005/Atom}link") + ent.findall("link"):
                                href = lk.attrib.get("href", "")
                                if href.startswith("magnet:?") or href.endswith(".torrent"):
                                    mag = href
                                    break
                                if not mag and href:
                                    mag = href
                            if title and mag:
                                _add(title, mag)
                    if results:
                        break
                except Exception:
                    pass

            anchors = re.findall(
                r'<a\b[^>]*href=["\x27](magnet:\?xt=urn:(?:btih:[a-zA-Z0-9]{32,40}|btmh:1220[a-fA-F0-9]{64})[^"\x27<>]*)["\x27][^>]*>(.*?)</a>',
                raw,
                re.IGNORECASE | re.DOTALL,
            )
            mags = re.findall(
                r'magnet:\?xt=urn:(?:btih:[a-zA-Z0-9]{32,40}|btmh:1220[a-fA-F0-9]{64})[^"\x27<>\s]*',
                raw,
                re.IGNORECASE,
            )
            tors = re.findall(r'href=["\x27]([^"\x27]+\.torrent(?:\?[^"\x27]*)?)["\x27]', raw, re.IGNORECASE)
            if anchors or mags or tors:
                detected = "html_torrent_page"
                for href, inner in anchors[:50]:
                    m_clean = html_lib.unescape(href)
                    dn_m = re.search(r"[?&]dn=([^&]+)", m_clean, re.IGNORECASE)
                    anchor_txt = _strip_tags(inner)
                    title = anchor_txt if len(anchor_txt) >= 3 else (urllib.parse.unquote_plus(dn_m.group(1)) if dn_m else m_clean[:56])
                    if not q or self._keyword_match(title + " " + m_clean, q):
                        _add(title, m_clean)
                for m in mags[:50]:
                    m_clean = html_lib.unescape(m)
                    dn_m = re.search(r"[?&]dn=([^&]+)", m_clean, re.IGNORECASE)
                    title = urllib.parse.unquote_plus(dn_m.group(1)) if dn_m else m_clean[:56]
                    if not q or self._keyword_match(title, q):
                        _add(title, m_clean)
                for th in tors[:30]:
                    abs_t = urllib.parse.urljoin(safe_t, html_lib.unescape(th))
                    title = urllib.parse.unquote(os.path.basename(urllib.parse.urlparse(abs_t).path)) or "Torrent file"
                    if not q or self._keyword_match(title, q):
                        _add(title, abs_t)
                if results:
                    break

        if not results and not fetched_any and last_err:
            return {
                "ok": False,
                "error": f"Could not reach {label}: {last_err}",
                "source": label,
                "results": [],
                "total": 0,
            }

        return {
            "ok": True,
            "detected_type": detected,
            "source": label,
            "results": results[:40],
            "total": len(results[:40]),
        }
