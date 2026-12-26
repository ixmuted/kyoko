import html as html_lib
import http.client
import ipaddress
import json
import os
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait as _cf_wait
from html.parser import HTMLParser

try:
    from defusedxml import ElementTree as ET  # type: ignore
except ImportError:
    import xml.etree.ElementTree as ET

from app.core.config import load_search_history, save_search_history, save_settings
from app.core.guards import (
    MAX_CUSTOM_SEARCH_URLS,
    clamp_page,
    is_safe_http_url,
    is_safe_xml,
    sanitize_search_query,
)
from app.core.security import open_safe_external_url, validate_safe_external_url
from app.engine.helpers import (
    _plain_query,
    _regex_or_words,
    bounded_gzip_decompress,
    effective_proxy_url,
)

_MAX_HTTP_READ_BYTES = 4 * 1024 * 1024
_MAX_DECOMPRESSED_BYTES = 8 * 1024 * 1024
_HEX40_RE = re.compile(r"^[0-9a-fA-F]{40}$")
_B32_RE = re.compile(r"^[A-Za-z2-7]{32}$")
_HEX64_RE = re.compile(r"^[0-9a-fA-F]{64}$")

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

EXTRA_INDEX_ALIASES = {
    "bitsearch": "bitsearch",
    "eztv": "eztv",
    "subsplease": "subsplease",
    "tokyotosho": "tokyotosho",
    "distrowatch": "distrowatch",
    "linuxtracker": "linuxtracker",
}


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


def _is_valid_infohash(raw):
    s = str(raw or "").strip()
    if not s or s == "0" * 40:
        return False
    return bool(_HEX40_RE.match(s) or _B32_RE.match(s) or _HEX64_RE.match(s))


def _is_safe_archive_ident(ident):
    s = str(ident or "").strip()
    if not s or len(s) > 200:
        return False
    if "/" in s or "\\" in s or ".." in s or any(ord(c) < 32 for c in s):
        return False
    return True


def _is_safe_result_link(link):
    s = str(link or "").strip()
    if not s or any(ord(c) < 32 for c in s):
        return False
    low = s.lower()
    if low.startswith("magnet:?"):
        return bool(_extract_hash_from_uri(s))
    return is_safe_http_url(s, allow_schemes=frozenset({"http", "https"}), block_private=True)


def _tokens_match(text, query):
    q = str(query or "").strip().lower()
    if not q:
        return True
    hay = str(text or "").lower()
    toks = [t for t in re.split(r"[\s._\-/]+", q) if t]
    return all(tok in hay for tok in toks)


def _read_resp(r, limit=_MAX_HTTP_READ_BYTES):
    cap = min(int(limit or _MAX_HTTP_READ_BYTES), _MAX_HTTP_READ_BYTES)
    raw = r.read(cap + 1)
    if len(raw) > cap:
        raise ValueError("Remote response exceeded size limit.")
    if r.headers.get("Content-Encoding", "").lower() == "gzip" or raw[:2] == b"\x1f\x8b":
        try:
            raw = bounded_gzip_decompress(raw, max_bytes=_MAX_DECOMPRESSED_BYTES)
        except Exception:
            raise ValueError("Invalid or oversized compressed response.")
    return raw.decode("utf-8", errors="ignore")


def _parse_xml_safe(raw):
    if not is_safe_xml(raw):
        return None
    return ET.fromstring(raw)


_SEARCH_NET_CFG = {"proxy": "", "doh": False}
_CACHE_FALLBACK_LOCK = threading.Lock()


def configure_search_network(settings):
    """Apply active proxy/Tor and DoH settings to torrent search requests."""
    _SEARCH_NET_CFG["proxy"] = effective_proxy_url(settings or {})
    _SEARCH_NET_CFG["doh"] = bool((settings or {}).get("doh_enabled", False))


def _is_non_public_ip_str(host):
    h = str(host or "").strip().lower().strip("[]")
    if not h or h in ("localhost", "localhost.localdomain", "0.0.0.0", "::", "::1"):
        return True
    if h.endswith((".local", ".internal", ".localhost")):
        return True
    try:
        ip = ipaddress.ip_address(h)
        mapped = getattr(ip, "ipv4_mapped", None)
        if mapped is not None:
            ip = mapped
        return (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_multicast
            or ip.is_reserved
            or ip.is_unspecified
        )
    except ValueError:
        return False


def _build_socks_opener(proxy_url, max_redirects=5):
    """Build a per-request urllib opener routing via PySocks WITHOUT monkeypatching socket.socket."""
    import socks  # type: ignore

    p = urllib.parse.urlparse(proxy_url if "://" in proxy_url else f"socks5://{proxy_url}")
    scheme = (p.scheme or "").lower()
    if scheme.startswith("socks5"):
        stype = socks.SOCKS5
    elif scheme.startswith("socks4"):
        stype = socks.SOCKS4
    else:
        raise urllib.error.URLError(f"Unsupported SOCKS scheme: {scheme or 'unknown'} (fail-closed).")
    if not p.hostname:
        raise urllib.error.URLError("Invalid SOCKS proxy hostname (fail-closed).")
    proxy_host = p.hostname
    proxy_port = p.port or 9050
    proxy_user = urllib.parse.unquote(p.username) if p.username else None
    proxy_pass = urllib.parse.unquote(p.password) if p.password else None

    def _connect_socks(host, port, timeout):
        s = socks.socksocket()
        s.set_proxy(stype, proxy_host, proxy_port, rdns=True, username=proxy_user, password=proxy_pass)
        if timeout is not None:
            s.settimeout(timeout)
        s.connect((host, port))
        return s

    class _SocksHTTPConnection(http.client.HTTPConnection):
        def connect(self):
            self.sock = _connect_socks(self.host, self.port, self.timeout)

    class _SocksHTTPSConnection(http.client.HTTPSConnection):
        def connect(self):
            raw_sock = _connect_socks(self.host, self.port, self.timeout)
            ctx = getattr(self, "_context", None) or ssl.create_default_context()
            self.sock = ctx.wrap_socket(raw_sock, server_hostname=self.host)

    class _SocksHTTPHandler(urllib.request.HTTPHandler):
        def http_open(self, req):
            return self.do_open(_SocksHTTPConnection, req)

    class _SocksHTTPSHandler(urllib.request.HTTPSHandler):
        def https_open(self, req):
            return self.do_open(_SocksHTTPSConnection, req, context=ssl.create_default_context())

    hops = {"count": 0}

    class _SocksSafeRedirectHandler(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, hdrs, newurl):
            hops["count"] += 1
            if hops["count"] > max_redirects:
                raise urllib.error.URLError("Too many redirects (SSRF guard).")
            resolved = urllib.parse.urljoin(req.full_url, newurl)
            pr = urllib.parse.urlparse(resolved)
            if pr.scheme.lower() not in ("http", "https") or _is_non_public_ip_str(pr.hostname):
                raise urllib.error.URLError("Blocked redirect target (SSRF guard).")
            return super().redirect_request(req, fp, code, msg, hdrs, resolved)

    return urllib.request.build_opener(_SocksSafeRedirectHandler(), _SocksHTTPHandler(), _SocksHTTPSHandler())


def _urlopen_proxied(req, timeout=3.8):
    """Fetch an external URL with per-hop SSRF validation and per-request proxy isolation."""
    url = req.full_url if isinstance(req, urllib.request.Request) else str(req)
    hdrs = dict(req.header_items()) if isinstance(req, urllib.request.Request) else {}
    data = req.data if isinstance(req, urllib.request.Request) else None
    proxy = (_SEARCH_NET_CFG.get("proxy") or "").strip()

    if proxy:
        p = urllib.parse.urlparse(proxy if "://" in proxy else f"socks5://{proxy}")
        scheme = (p.scheme or "").lower()
        if scheme in ("http", "https"):
            if data is not None:
                # open_safe_external_url handles GET; handle POST safely with redirect guard.
                ok_u, clean_u, err_u = validate_safe_external_url(url)
                if not ok_u:
                    raise urllib.error.URLError(err_u or "Blocked URL")
                opener = urllib.request.build_opener(urllib.request.ProxyHandler({"http": proxy, "https": proxy}))
                post_req = urllib.request.Request(clean_u, data=data, headers=hdrs)
                return opener.open(post_req, timeout=timeout)
            return open_safe_external_url(url, headers=hdrs, timeout=timeout, proxy=proxy)
        if scheme.startswith("socks"):
            pr = urllib.parse.urlparse(url)
            if pr.scheme.lower() not in ("http", "https") or _is_non_public_ip_str(pr.hostname):
                raise urllib.error.URLError("Blocked target URL (SSRF guard).")
            try:
                import socks  # noqa: F401
            except ImportError as exc:
                raise urllib.error.URLError("SOCKS proxy configured but PySocks is not installed (fail-closed).") from exc
            opener = _build_socks_opener(proxy)
            out_req = urllib.request.Request(url, data=data, headers=hdrs)
            return opener.open(out_req, timeout=timeout)
        raise urllib.error.URLError(f"Unsupported proxy scheme: {scheme or 'unknown'} (fail-closed).")

    # Direct fetch: route through open_safe_external_url (validates DNS, redirects, and connected peer IP).
    if data is not None:
        ok_u, clean_u, err_u = validate_safe_external_url(url)
        if not ok_u:
            raise urllib.error.URLError(err_u or "Blocked URL")
        hops = {"count": 0}

        class _SafePostRedirectHandler(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, r, fp, code, msg, h, newurl):
                hops["count"] += 1
                if hops["count"] > 5:
                    raise urllib.error.URLError("Too many redirects (SSRF guard).")
                resolved = urllib.parse.urljoin(r.full_url, newurl)
                ok_r, clean_r, err_r = validate_safe_external_url(resolved)
                if not ok_r:
                    raise urllib.error.URLError(err_r or "Blocked redirect target (SSRF guard).")
                return super().redirect_request(r, fp, code, msg, h, clean_r)

        opener = urllib.request.build_opener(_SafePostRedirectHandler())
        return opener.open(urllib.request.Request(clean_u, data=data, headers=hdrs), timeout=timeout)

    # Note: DoH pre-lookup is intentionally skipped on direct connections because urllib
    # resolves DNS via the OS resolver; fake DoH warming added latency without privacy gain.
    return open_safe_external_url(url, headers=hdrs, timeout=timeout, proxy=None)


_HOST_HEALTH_LOCK = threading.Lock()
_HOST_HEALTH = {}  # host -> (consecutive_failures, cooldown_until_monotonic)
_HOST_COOLDOWN_SEC = 180.0
_HOST_FAIL_THRESHOLD = 2


def _host_is_cooling(host):
    now = time.monotonic()
    with _HOST_HEALTH_LOCK:
        entry = _HOST_HEALTH.get(host)
        if not entry:
            return False
        _, until = entry
        if until <= 0.0:
            return False
        if now >= until:
            _HOST_HEALTH.pop(host, None)
            return False
        return True


def _record_host_ok(host):
    with _HOST_HEALTH_LOCK:
        _HOST_HEALTH.pop(host, None)


def _record_host_fail(host):
    now = time.monotonic()
    with _HOST_HEALTH_LOCK:
        fails, _ = _HOST_HEALTH.get(host, (0, 0.0))
        fails += 1
        until = (now + _HOST_COOLDOWN_SEC) if fails >= _HOST_FAIL_THRESHOLD else 0.0
        _HOST_HEALTH[host] = (fails, until)


def _clear_host_health():
    with _HOST_HEALTH_LOCK:
        _HOST_HEALTH.clear()


_MIRROR_POOL_LOCK = threading.Lock()
_MIRROR_POOL = None


def _get_mirror_pool():
    global _MIRROR_POOL
    if _MIRROR_POOL is None:
        with _MIRROR_POOL_LOCK:
            if _MIRROR_POOL is None:
                _MIRROR_POOL = ThreadPoolExecutor(max_workers=12, thread_name_prefix="kyoko-mirror")
    return _MIRROR_POOL


def _race_mirrors(host_fn_pairs, timeout=3.8):
    """Race mirror fetchers in parallel; return first non-empty result (or first valid empty)."""
    healthy = [(h, fn) for h, fn in host_fn_pairs if not _host_is_cooling(h)]
    candidates = healthy if healthy else list(host_fn_pairs)
    if not candidates:
        return []
    if len(candidates) == 1:
        host, fn = candidates[0]
        try:
            res = fn()
            _record_host_ok(host)
            return res or []
        except Exception:
            _record_host_fail(host)
            return []
    ex = _get_mirror_pool()
    fut_to_host = {ex.submit(fn): host for host, fn in candidates}
    pending = set(fut_to_host.keys())
    deadline = time.monotonic() + timeout
    first_valid = None
    while pending:
        rem = deadline - time.monotonic()
        if rem <= 0:
            break
        done, pending = _cf_wait(pending, timeout=max(0.05, rem), return_when=FIRST_COMPLETED)
        if not done:
            break
        for fut in done:
            host = fut_to_host[fut]
            try:
                res = fut.result(timeout=0)
                _record_host_ok(host)
                if res:
                    for p_fut in pending:
                        p_fut.cancel()
                    return res
                if first_valid is None:
                    first_valid = []
            except Exception:
                _record_host_fail(host)
    for p_fut in pending:
        _record_host_fail(fut_to_host[p_fut])
        p_fut.cancel()
    return first_valid if first_valid is not None else []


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
    return _parse_xml_safe(raw)


def fetch_bitsearch(enc, ua, page=1, limit=100):
    pg = max(1, int(page or 1))
    lim = max(10, min(int(limit or 100), 100))

    def _one(host):
        out = []
        data = _fetch_json(f"https://{host}/api/v1/search?q={enc}&sort=seeders&limit={lim}&page={pg}", ua)
        rows = data.get("results") if isinstance(data, dict) else (data if isinstance(data, list) else [])
        for row in (rows or [])[:lim]:
            if not isinstance(row, dict):
                continue
            name = str(row.get("title") or row.get("name") or "").strip()
            ih = str(row.get("infohash") or row.get("info_hash") or "").strip()
            mag = str(row.get("magnet") or "").strip()
            if not mag and _is_valid_infohash(ih):
                mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name, safe='')}"
            if name and mag and _is_safe_result_link(mag):
                out.append({
                    "name": name,
                    "magnet": mag,
                    "info_hash": ih.lower() if _is_valid_infohash(ih) else _extract_hash_from_uri(mag),
                    "size": int(row.get("size") or 0),
                    "seeders": int(row.get("seeders") or 0),
                    "leechers": int(row.get("leechers") or 0),
                    "source": "BitSearch",
                })
        return out

    return _race_mirrors([("bitsearch.eu", lambda: _one("bitsearch.eu")), ("bitsearch.to", lambda: _one("bitsearch.to"))], timeout=3.8)


def fetch_eztv(q, ua, page=1, limit=100):
    pg = max(1, int(page or 1))
    lim = max(10, min(int(limit or 100), 100))

    def _one(host):
        out = []
        data = _fetch_json(f"https://{host}/api/get-torrents?limit={lim}&page={pg}", ua)
        rows = (data.get("torrents") if isinstance(data, dict) else []) or []
        for row in rows:
            name = str(row.get("title") or row.get("filename") or "").strip()
            if not name or not _tokens_match(name, q):
                continue
            ih = str(row.get("hash") or "").strip()
            mag = str(row.get("magnet_url") or "").strip()
            if not mag and _is_valid_infohash(ih):
                mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name, safe='')}"
            if mag and _is_safe_result_link(mag):
                out.append({
                    "name": name,
                    "magnet": mag,
                    "info_hash": ih.lower() if _is_valid_infohash(ih) else _extract_hash_from_uri(mag),
                    "size": int(row.get("size_bytes") or 0),
                    "seeders": int(row.get("seeds") or 0),
                    "leechers": int(row.get("peers") or 0),
                    "source": "EZTV",
                })
        return out[:60]

    return _race_mirrors([("eztvx.to", lambda: _one("eztvx.to")), ("eztv.re", lambda: _one("eztv.re"))], timeout=3.8)


def fetch_subsplease(enc, ua):
    out = []
    try:
        data = _fetch_json(f"https://subsplease.org/api/?f=search&tz=UTC&s={enc}", ua)
        if isinstance(data, dict):
            for key, entry in list(data.items())[:50]:
                if not isinstance(entry, dict):
                    continue
                show = str(entry.get("show") or key).strip()
                ep = str(entry.get("episode") or "").strip()
                for dl in (entry.get("downloads") or [])[:4]:
                    mag = str(dl.get("magnet") or "").strip()
                    res = str(dl.get("res") or "").strip()
                    if not mag or not _is_safe_result_link(mag):
                        continue
                    title = f"[SubsPlease] {show} - {ep} ({res}p)".strip() if ep else f"[SubsPlease] {show} ({res}p)".strip()
                    out.append({
                        "name": title,
                        "magnet": mag,
                        "info_hash": _extract_hash_from_uri(mag),
                        "size": 0,
                        "seeders": 1,
                        "leechers": 0,
                        "source": "SubsPlease",
                    })
    except Exception:
        pass
    return out[:80]


def fetch_tokyotosho(enc, ua):
    out = []
    try:
        root = _fetch_xml(f"https://www.tokyotosho.info/rss.php?terms={enc}", ua)
        if root is None:
            return out
        for it in root.findall(".//item")[:75]:
            name = (it.findtext("title") or "").strip()
            link = (it.findtext("link") or "").strip()
            desc = html_lib.unescape(it.findtext("description") or "")
            mag_m = re.search(r"magnet:\?xt=urn:btih:[a-zA-Z0-9]{32,40}[^\"'<>\s]*", desc, re.IGNORECASE)
            mag = mag_m.group(0) if mag_m else link
            if name and mag and _is_safe_result_link(mag):
                out.append({
                    "name": name,
                    "magnet": mag,
                    "info_hash": _extract_hash_from_uri(mag),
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
            if link and _is_safe_result_link(link):
                out.append({
                    "name": name,
                    "magnet": link,
                    "info_hash": _extract_hash_from_uri(link),
                    "size": sz,
                    "seeders": 1,
                    "leechers": 0,
                    "source": source_name,
                })
    except Exception:
        pass
    return out[:20]


def fetch_nyaa_with_mirror(enc, ua, page=1):
    out = []
    pg = max(1, int(page or 1))
    ns = {"nyaa": "https://nyaa.si/xmlns/nyaa"}
    for base in ("https://nyaa.si", "https://nyaa.land"):
        try:
            root = _fetch_xml(f"{base}/?page=rss&q={enc}&c=0_0&f=0&p={pg}", ua)
            if root is None:
                continue
            for it in root.findall(".//item")[:75]:
                name = (it.findtext("title") or "").strip()
                ih = (it.findtext("nyaa:infoHash", "", ns) or "").strip()
                if _is_valid_infohash(ih) and name:
                    out.append({
                        "name": name,
                        "magnet": f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name, safe='')}",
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


def run_parallel_wave(pool, fns, sess, filter_fn, need, deadline_sec=3.0, grace_sec=0.45):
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


class _TorrentLinkParser(HTMLParser):
    """Safe linear-time HTML parser for extracting magnet and .torrent links without ReDoS."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.magnet_anchors = []
        self.torrent_hrefs = []
        self._cur_href = None
        self._cur_text = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() != "a":
            return
        href = ""
        for k, v in attrs:
            if k and k.lower() == "href" and v:
                href = v.strip()
                break
        if not href:
            return
        low = href.lower()
        if low.startswith("magnet:?"):
            self._cur_href = href
            self._cur_text = []
        elif ".torrent" in low:
            self.torrent_hrefs.append(href)

    def handle_data(self, data):
        if self._cur_href is not None and data:
            self._cur_text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._cur_href is not None:
            text = " ".join("".join(self._cur_text).split())
            self.magnet_anchors.append((self._cur_href, text))
            self._cur_href = None
            self._cur_text = []


class SearchCoreMixin:
    def _get_cache_lock(self):
        lk = getattr(self, "_search_cache_lock", None)
        if lk is None:
            lk = _CACHE_FALLBACK_LOCK
        return lk

    def search_torrents_paged(self, query, source="all", page=1, page_size=12, min_seeders=0, max_seeders=0, seeders_mode="auto", use_regex=False, sort_by="default", no_cache=False):
        """Multi-source parallel search across 13 public torrent indexes and Custom URLs."""
        q = sanitize_search_query(query)
        if not q:
            return {"ok": True, "results": [], "sources": [], "total": 0, "page": 1, "page_size": page_size, "has_more": False}
        pg, ps, _, _ = clamp_page(page, page_size, 100000, min_ps=6, max_ps=40, default_ps=12)
        q_raw_search = q
        q = _plain_query(q)
        src_low = str(source or "all").lower()
        src_aliases = {
            "apibay": "apibay", "archive": "internet archive", "yts": "yts",
            "torrentscsv": "torrents-csv", "nyaa": "nyaa", "solidtorrents": "solidtorrents",
            "knaben": "knaben", **EXTRA_INDEX_ALIASES,
        }
        want_src = src_aliases.get(src_low, src_low)
        s_mode = str(seeders_mode or "auto").strip().lower()
        if s_mode not in ("auto", "min", "max"):
            s_mode = "auto"
        min_s = max(0, int(min_seeders or 0))
        max_s = max(0, int(max_seeders or 0))
        match = _regex_or_words(q_raw_search, use_regex=bool(use_regex))
        cache_key = f"{q.lower()}|{want_src}"

        cache_lock = self._get_cache_lock()
        if no_cache:
            _clear_host_health()
        with cache_lock:
            sess = None if no_cache else self._search_cache.get(cache_key)
            if not sess or (time.time() - sess.get("ts", 0)) >= 180:
                sess = {"ts": time.time(), "items": [], "seen": set(), "next_wave": 0, "done": False, "pending_futs": set(), "tcsv_cursor": None, "tcsv_done": False, "lock": threading.Lock()}
                if len(self._search_cache) >= 40:
                    oldest = min(self._search_cache, key=lambda k: self._search_cache[k].get("ts", 0))
                    self._search_cache.pop(oldest, None)
                self._search_cache[cache_key] = sess

        if not sess["done"]:
            enc = urllib.parse.quote(q, safe="")
            ua = {"User-Agent": "KYOKO/2.0", "Accept-Encoding": "gzip"}

            def _read_text(resp):
                return _read_resp(resp, _MAX_HTTP_READ_BYTES)

            def _fetch_apibay():
                out = []
                try:
                    req = urllib.request.Request(f"https://apibay.org/q.php?q={enc}", headers=ua)
                    with _urlopen_proxied(req, timeout=3.8) as r:
                        raw = _read_text(r).lstrip()
                    if not raw.startswith(("[", "{")):
                        return out
                    data = json.loads(raw)
                    if isinstance(data, list):
                        for row in data[:100]:
                            ih = str(row.get("info_hash") or "").strip()
                            name = str(row.get("name") or "").strip()
                            if not _is_valid_infohash(ih) or not name:
                                continue
                            mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name, safe='')}"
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

            def _fetch_archive(page=1):
                out = []
                try:
                    pg_num = max(1, int(page or 1))
                    url = (
                        f"https://archive.org/advancedsearch.php?q={enc}+AND+format%3A%22Archive+BitTorrent%22"
                        f"&fl[]=identifier&fl[]=title&fl[]=item_size&fl[]=downloads&rows=100&page={pg_num}&output=json"
                    )
                    req = urllib.request.Request(url, headers=ua)
                    with _urlopen_proxied(req, timeout=4.2) as r:
                        data = json.loads(_read_text(r))
                    docs = (data.get("response") or {}).get("docs") or []
                    for d in docs:
                        ident = str(d.get("identifier") or "").strip()
                        title = str(d.get("title") or ident).strip()
                        if not _is_safe_archive_ident(ident):
                            continue
                        enc_id = urllib.parse.quote(ident, safe="")
                        tor_url = f"https://archive.org/download/{enc_id}/{enc_id}_archive.torrent"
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

            def _fetch_yts(page=1):
                pg_num = max(1, int(page or 1))

                def _one(host):
                    out = []
                    req = urllib.request.Request(
                        f"https://{host}/api/v2/list_movies.json?query_term={enc}&limit=50&page={pg_num}",
                        headers=ua,
                    )
                    with _urlopen_proxied(req, timeout=3.8) as r:
                        data = json.loads(_read_text(r))
                    movies = ((data.get("data") or {}).get("movies")) or []
                    for mv in movies:
                        title = f"{mv.get('title', '')} ({mv.get('year', '')})".strip()
                        for t in (mv.get("torrents") or [])[:4]:
                            h = str(t.get("hash") or "").strip()
                            if not _is_valid_infohash(h):
                                continue
                            qlabel = f"{title} [{t.get('quality', '')} {t.get('type', '')}]".strip()
                            mag = f"magnet:?xt=urn:btih:{h}&dn={urllib.parse.quote(qlabel, safe='')}"
                            out.append({
                                "name": qlabel,
                                "magnet": mag,
                                "info_hash": h.lower(),
                                "size": int(t.get("size_bytes") or 0),
                                "seeders": int(t.get("seeds") or 0),
                                "leechers": int(t.get("peers") or 0),
                                "source": "YTS",
                            })
                    return out

                return _race_mirrors([(h, (lambda h=h: _one(h))) for h in ("yts.lt", "yts.am", "yts.bz", "yts.mx")], timeout=3.8)

            def _fetch_custom(entry):
                out = []
                try:
                    u = str(entry.get("url") or "").replace("{query}", enc).replace("{q}", enc)
                    src_name = str(entry.get("name") or "Custom")
                    with open_safe_external_url(u, headers=ua, timeout=3.8, proxy=(_SEARCH_NET_CFG.get("proxy") or None), **self._custom_ssrf_kwargs()) as r:
                        raw = _read_text(r)
                    if raw.lstrip().startswith(("{", "[")):
                        parsed = json.loads(raw)
                        rows = parsed if isinstance(parsed, list) else (parsed.get("results") or parsed.get("items") or [])
                        for row in rows[:50]:
                            if not isinstance(row, dict):
                                continue
                            name = str(row.get("name") or row.get("title") or "").strip()
                            ih = str(row.get("info_hash") or row.get("hash") or "").strip()
                            mag = str(row.get("magnet") or row.get("link") or row.get("url") or "").strip()
                            if not mag and _is_valid_infohash(ih):
                                mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name, safe='')}"
                            if name and mag and _is_safe_result_link(mag):
                                out.append({
                                    "name": name,
                                    "magnet": mag,
                                    "info_hash": ih.lower() if _is_valid_infohash(ih) else _extract_hash_from_uri(mag),
                                    "size": int(row.get("size") or 0),
                                    "seeders": int(row.get("seeders") or row.get("seeds") or 0),
                                    "leechers": int(row.get("leechers") or row.get("peers") or 0),
                                    "source": src_name,
                                })
                    else:
                        root = _parse_xml_safe(raw)
                        if root is None:
                            return out
                        for item in root.findall(".//item")[:50]:
                            name = (item.findtext("title") or "").strip()
                            link = (item.findtext("link") or "").strip()
                            enc_el = item.find("enclosure")
                            if enc_el is not None and enc_el.attrib.get("url"):
                                link = enc_el.attrib["url"]
                            if name and link and _is_safe_result_link(link):
                                out.append({
                                    "name": name,
                                    "magnet": link,
                                    "info_hash": _extract_hash_from_uri(link),
                                    "size": int((enc_el.attrib.get("length") if enc_el is not None else 0) or 0),
                                    "seeders": 0,
                                    "leechers": 0,
                                    "source": src_name,
                                })
                except Exception:
                    pass
                return out

            def _fetch_torrentscsv(step=0):
                out = []
                if _host_is_cooling("torrents-csv.com"):
                    return out
                if step > 0 and (sess.get("tcsv_done") or not sess.get("tcsv_cursor")):
                    return out
                after = sess.get("tcsv_cursor") if step > 0 else None
                try:
                    url = f"https://torrents-csv.com/service/search?q={enc}&size=100"
                    if after is not None:
                        url += f"&after={urllib.parse.quote(str(after), safe='')}"
                    req = urllib.request.Request(url, headers=ua)
                    with _urlopen_proxied(req, timeout=3.8) as r:
                        data = json.loads(_read_text(r))
                    _record_host_ok("torrents-csv.com")
                    rows = data.get("torrents") if isinstance(data, dict) else (data if isinstance(data, list) else [])
                    if not rows:
                        sess["tcsv_done"] = True
                        return out
                    for row in rows[:100]:
                        ih = str(row.get("infohash") or "").strip()
                        name = str(row.get("name") or "").strip()
                        if _is_valid_infohash(ih) and name:
                            out.append({
                                "name": name,
                                "magnet": f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name, safe='')}",
                                "info_hash": ih.lower(),
                                "size": int(row.get("size_bytes") or 0),
                                "seeders": int(row.get("seeders") or 0),
                                "leechers": int(row.get("leechers") or 0),
                                "source": "Torrents-CSV",
                            })
                    nxt = data.get("next") if isinstance(data, dict) else None
                    if not nxt or nxt == after:
                        sess["tcsv_done"] = True
                        sess["tcsv_cursor"] = None
                    else:
                        sess["tcsv_cursor"] = nxt
                except Exception:
                    _record_host_fail("torrents-csv.com")
                return out

            def _fetch_solidtorrents(page=1):
                out = []
                try:
                    pg_num = max(1, int(page or 1))
                    req = urllib.request.Request(
                        f"https://solidtorrents.to/api/v1/search?q={enc}&sort=seeders&page={pg_num}",
                        headers=ua,
                    )
                    with _urlopen_proxied(req, timeout=3.8) as r:
                        data = json.loads(_read_text(r))
                    for row in (data.get("results") or [])[:50]:
                        name = str(row.get("title") or "").strip()
                        mag = str(row.get("magnet") or "").strip()
                        ih = str(row.get("infohash") or "").strip()
                        if not mag and _is_valid_infohash(ih):
                            mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name, safe='')}"
                        if name and mag and _is_safe_result_link(mag):
                            sw = row.get("swarm") or {}
                            out.append({
                                "name": name,
                                "magnet": mag,
                                "info_hash": ih.lower() if _is_valid_infohash(ih) else _extract_hash_from_uri(mag),
                                "size": int(row.get("size") or 0),
                                "seeders": int(sw.get("seeders") or 0),
                                "leechers": int(sw.get("leechers") or 0),
                                "source": "SolidTorrents",
                            })
                except Exception:
                    pass
                return out

            def _fetch_knaben(offset=0):
                out = []
                try:
                    body = json.dumps({
                        "query": q,
                        "size": 100,
                        "from": max(0, int(offset or 0)),
                        "order_by": "seeders",
                        "order_direction": "desc",
                    }).encode("utf-8")
                    req = urllib.request.Request("https://api.knaben.org/v1", data=body, headers={**ua, "Content-Type": "application/json"})
                    with _urlopen_proxied(req, timeout=4.2) as r:
                        data = json.loads(_read_text(r))
                    for row in (data.get("hits") or [])[:100]:
                        name = str(row.get("title") or "").strip()
                        mag = str(row.get("magnetUrl") or "").strip()
                        ih = str(row.get("hash") or "").strip()
                        if not mag and _is_valid_infohash(ih):
                            mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name, safe='')}"
                        if name and mag and _is_safe_result_link(mag):
                            out.append({
                                "name": name,
                                "magnet": mag,
                                "info_hash": ih.lower() if _is_valid_infohash(ih) else _extract_hash_from_uri(mag),
                                "size": int(row.get("bytes") or 0),
                                "seeders": int(row.get("seeders") or 0),
                                "leechers": int(row.get("peers") or 0),
                                "source": "Knaben",
                            })
                except Exception:
                    pass
                return out

            customs = list(self.settings.get("custom_search_urls") or [])
            by_src = {
                "apibay": _fetch_apibay, "torrents-csv": _fetch_torrentscsv,
                "knaben": _fetch_knaben, "yts": _fetch_yts,
                "nyaa": lambda: fetch_nyaa_with_mirror(enc, ua, page=1),
                "solidtorrents": _fetch_solidtorrents,
                "bitsearch": lambda: fetch_bitsearch(enc, ua, page=1, limit=100),
                "internet archive": _fetch_archive,
                "eztv": lambda: fetch_eztv(q, ua, page=1, limit=100),
                "subsplease": lambda: fetch_subsplease(enc, ua),
                "tokyotosho": lambda: fetch_tokyotosho(enc, ua),
                "distrowatch": lambda: fetch_rss_catalog("https://distrowatch.com/news/torrents.xml", "DistroWatch", q, ua),
                "linuxtracker": lambda: fetch_rss_catalog("https://linuxtracker.org/rss_torrents.php?feed=dl", "LinuxTracker", q, ua),
            }
            if want_src == "all":
                waves = [
                    [by_src["apibay"], by_src["torrents-csv"], by_src["knaben"], by_src["yts"], by_src["nyaa"], by_src["solidtorrents"], by_src["bitsearch"]],
                    [
                        by_src["internet archive"], by_src["eztv"], by_src["subsplease"], by_src["tokyotosho"],
                        by_src["distrowatch"], by_src["linuxtracker"],
                        lambda: _fetch_knaben(offset=100),
                        lambda: _fetch_torrentscsv(step=1),
                        lambda: fetch_bitsearch(enc, ua, page=2, limit=100),
                        lambda: _fetch_solidtorrents(page=2),
                        lambda: fetch_nyaa_with_mirror(enc, ua, page=2),
                        lambda: _fetch_yts(page=2),
                    ] + [(lambda c=c: _fetch_custom(c)) for c in customs[:4]],
                    [
                        lambda: _fetch_knaben(offset=200),
                        lambda: _fetch_torrentscsv(step=2),
                        lambda: fetch_bitsearch(enc, ua, page=3, limit=100),
                        lambda: _fetch_solidtorrents(page=3),
                        lambda: fetch_nyaa_with_mirror(enc, ua, page=3),
                        lambda: _fetch_archive(page=2),
                        lambda: fetch_eztv(q, ua, page=2, limit=100),
                    ],
                ]
            elif want_src == "torrents-csv":
                waves = [[lambda: _fetch_torrentscsv(step=0)], [lambda: _fetch_torrentscsv(step=1)], [lambda: _fetch_torrentscsv(step=2)]]
            elif want_src == "knaben":
                waves = [[lambda: _fetch_knaben(offset=0)], [lambda: _fetch_knaben(offset=100)], [lambda: _fetch_knaben(offset=200)]]
            elif want_src == "bitsearch":
                waves = [[lambda: fetch_bitsearch(enc, ua, page=1, limit=100)], [lambda: fetch_bitsearch(enc, ua, page=2, limit=100)], [lambda: fetch_bitsearch(enc, ua, page=3, limit=100)]]
            elif want_src == "solidtorrents":
                waves = [[lambda: _fetch_solidtorrents(page=1)], [lambda: _fetch_solidtorrents(page=2)], [lambda: _fetch_solidtorrents(page=3)]]
            elif want_src == "nyaa":
                waves = [[lambda: fetch_nyaa_with_mirror(enc, ua, page=1)], [lambda: fetch_nyaa_with_mirror(enc, ua, page=2)], [lambda: fetch_nyaa_with_mirror(enc, ua, page=3)]]
            elif want_src == "internet archive":
                waves = [[lambda: _fetch_archive(page=1)], [lambda: _fetch_archive(page=2)], [lambda: _fetch_archive(page=3)]]
            elif want_src == "yts":
                waves = [[lambda: _fetch_yts(page=1)], [lambda: _fetch_yts(page=2)]]
            elif want_src == "eztv":
                waves = [[lambda: fetch_eztv(q, ua, page=1, limit=100)], [lambda: fetch_eztv(q, ua, page=2, limit=100)]]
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
                seeds_val = int(it.get("seeders") or 0)
                if s_mode == "min":
                    eff_min = min_s if min_s > 0 else 1
                    if seeds_val < eff_min:
                        continue
                elif s_mode == "max":
                    if max_s > 0 and seeds_val > max_s:
                        continue
                elif s_mode == "auto" and min_s > 0 and seeds_val < min_s:
                    continue
                if q and not match(it.get("name") or ""):
                    continue
                if bool(getattr(self, "settings", {}).get("safe_search", False)) and is_unsafe_or_inappropriate_result(it):
                    continue
                out.append(it)
            if s_mode == "max" and max_s == 0 and min_s == 0 and out:
                seeded_vals = sorted((int(x.get("seeders") or 0) for x in out if int(x.get("seeders") or 0) > 0), reverse=True)
                if seeded_vals:
                    top_idx = max(0, min(len(seeded_vals) - 1, len(seeded_vals) // 3))
                    dyn_floor = max(1, min(seeded_vals[0], max(10, seeded_vals[top_idx]) if seeded_vals[0] >= 10 else seeded_vals[top_idx]))
                    hi = [x for x in out if int(x.get("seeders") or 0) >= dyn_floor]
                    if hi:
                        out = hi
            sb = str(sort_by or "default").lower()
            if sb in ("default", "none", ""):
                pass
            elif sb == "size":
                out.sort(key=lambda x: (int(x.get("size") or 0), int(x.get("seeders") or 0)), reverse=True)
            elif sb == "size_asc":
                out.sort(key=lambda x: (int(x.get("size") or 0), -int(x.get("seeders") or 0)))
            elif sb == "seeders_asc":
                out.sort(key=lambda x: (int(x.get("seeders") or 0), -int(x.get("size") or 0)))
            elif sb == "leechers":
                out.sort(key=lambda x: (int(x.get("leechers") or 0), int(x.get("seeders") or 0)), reverse=True)
            elif sb == "name":
                out.sort(key=lambda x: str(x.get("name") or "").lower())
            elif sb == "seeders":
                out.sort(key=lambda x: (int(x.get("seeders") or 0), int(x.get("size") or 0)), reverse=True)
            return out

        slock = sess.setdefault("lock", threading.Lock())
        with slock:
            filtered = _filter_sort(list(sess["items"]))
            in_flight = set(sess.get("pending_futs") or ())
        need = pg * ps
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
        q = sanitize_search_query(query)
        if not q:
            return {"ok": False, "error": "Enter a search term.", "results": []}

        results = []
        enc = urllib.parse.quote(q, safe="")
        try:
            url = f"https://apibay.org/q.php?q={enc}"
            req = urllib.request.Request(url, headers={"User-Agent": "KYOKO-Search/1.0"})
            with _urlopen_proxied(req, timeout=3.5) as resp:
                data = json.loads(_read_resp(resp, 2 * 1024 * 1024))
            if isinstance(data, list):
                for row in data[:25]:
                    ih = str(row.get("info_hash") or "").strip()
                    name = str(row.get("name") or "").strip()
                    if not _is_valid_infohash(ih) or not name:
                        continue
                    magnet = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name, safe='')}"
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
                url = f"https://nyaa.si/?page=rss&q={enc}"
                req = urllib.request.Request(url, headers={"User-Agent": "KYOKO-Search/1.0"})
                with _urlopen_proxied(req, timeout=3.5) as resp:
                    xml_text = _read_resp(resp, 2 * 1024 * 1024)
                root = _parse_xml_safe(xml_text)
                if root is None:
                    raise ValueError("Unsafe XML response")
                ns = {"nyaa": "https://nyaa.si/xmlns/nyaa"}
                for it in root.findall(".//item")[:20]:
                    title = (it.findtext("title") or "").strip()
                    ih = (it.findtext("nyaa:infoHash", default="", namespaces=ns) or "").strip()
                    seeders = int(it.findtext("nyaa:seeders", default="0", namespaces=ns) or 0)
                    leechers = int(it.findtext("nyaa:leechers", default="0", namespaces=ns) or 0)
                    link = (it.findtext("link") or "").strip()
                    magnet = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(title, safe='')}" if _is_valid_infohash(ih) else link
                    if title and magnet and _is_safe_result_link(magnet):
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

    def _custom_ssrf_kwargs(self):
        bports = set()
        for raw_p in (self.settings.get("lan_port"), os.environ.get("KYOKO_PORT"), 8000):
            try:
                pv = int(raw_p or 0)
                if pv > 0:
                    bports.add(pv)
            except (TypeError, ValueError):
                pass
        return {
            "allow_lan": bool(self.settings.get("allow_lan_indexers", False)),
            "allow_loopback": bool(self.settings.get("allow_loopback_indexers", False)),
            "blocked_ports": bports,
        }

    def add_custom_search_url(self, name, url):
        nm = str(name or "").strip()[:60]
        u = str(url or "").strip()
        if not nm or not u or ("{query}" not in u and "{q}" not in u) or not u.startswith(("http://", "https://")):
            return {"ok": False, "error": "Provide a name and an http(s) URL containing {query}."}
        ok_u, _, err_u = validate_safe_external_url(u.replace("{query}", "test").replace("{q}", "test"), **self._custom_ssrf_kwargs())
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
        q = sanitize_search_query(query)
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

    @staticmethod
    def _keyword_match(text, query):
        """Fast tokenized multi-keyword AND matcher (order-independent)."""
        return _tokens_match(text, query)


def _extract_hash_from_uri(uri):
    s = str(uri or "")
    m = re.search(r"urn:btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})", s, re.IGNORECASE)
    if m:
        return m.group(1).lower()
    m2 = re.search(r"urn:btmh:1220([a-fA-F0-9]{64})", s, re.IGNORECASE)
    if m2:
        return m2.group(1).lower()
    return ""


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
            if not ih:
                return {"ok": False, "error": "Invalid magnet URI (missing infohash).", "results": []}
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

        ok_url, clean_url, err = validate_safe_external_url(raw_url, **self._custom_ssrf_kwargs())
        if not ok_url:
            return {"ok": False, "error": err, "results": []}

        q = sanitize_search_query(query)
        enc = urllib.parse.quote(q, safe="")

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
        elif (host == "archive.org" or host.endswith(".archive.org")) and q:
            target_urls.append(
                f"https://archive.org/advancedsearch.php?q={enc}+AND+format%3A%22Archive+BitTorrent%22"
                "&fl[]=identifier&fl[]=title&fl[]=item_size&fl[]=downloads&rows=100&page=1&output=json"
            )
        elif (host == "nyaa.si" or host.endswith(".nyaa.si")) and q:
            target_urls.append(f"https://nyaa.si/?page=rss&q={enc}")
        elif (host == "apibay.org" or host.endswith(".apibay.org")) and q:
            target_urls.append(f"https://apibay.org/q.php?q={enc}")
        elif (host in ("yts.mx", "yts.lt", "yts.am", "yts.bz") or host.endswith(".yts.mx")) and q:
            target_urls.append(f"https://{parsed.netloc}/api/v2/list_movies.json?query_term={enc}&limit=50")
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
            if not mag or mag in seen or not _is_safe_result_link(mag):
                return
            seen.add(mag)
            results.append({
                "name": str(name or "Torrent").strip()[:220],
                "magnet": mag,
                "info_hash": (str(ih or "").strip().lower() if _is_valid_infohash(ih) else _extract_hash_from_uri(mag)),
                "size": int(size or 0),
                "seeders": int(seeders or 0),
                "leechers": int(leechers or 0),
                "source": label,
            })

        for turl in target_urls[:3]:
            try:
                req = urllib.request.Request(turl, headers=headers)
                with _urlopen_proxied(req, timeout=10) as resp:
                    ctype = (resp.headers.get("Content-Type") or "").lower()
                    raw = _read_resp(resp, 2 * 1024 * 1024)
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
                            if _is_safe_archive_ident(ident):
                                enc_id = urllib.parse.quote(ident, safe="")
                                _add(
                                    d.get("title") or ident,
                                    f"https://archive.org/download/{enc_id}/{enc_id}_archive.torrent",
                                    size=d.get("item_size") or 0,
                                    seeders=max(1, int(d.get("downloads") or 1) // 50),
                                )
                    elif isinstance(data, dict) and isinstance(((data.get("data") or {}).get("movies")), list):
                        detected = "yts_json"
                        for mv in data["data"]["movies"][:20]:
                            title = f"{mv.get('title', '')} ({mv.get('year', '')})".strip()
                            for t in (mv.get("torrents") or [])[:2]:
                                h = str(t.get("hash") or "").strip()
                                if _is_valid_infohash(h):
                                    ql = f"{title} [{t.get('quality', '')} {t.get('type', '')}]".strip()
                                    _add(ql, f"magnet:?xt=urn:btih:{h}&dn={urllib.parse.quote(ql, safe='')}", t.get("size_bytes") or 0, t.get("seeds") or 0, t.get("peers") or 0, ih=h)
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
                                if not mag and _is_valid_infohash(ih):
                                    mag = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(name, safe='')}"
                                if mag:
                                    _add(name, mag, row.get("size") or 0, row.get("seeders") or row.get("seeds") or 0, row.get("leechers") or row.get("peers") or 0, ih=ih)
                    if results:
                        break
                except Exception:
                    pass

            low_head = stripped[:350].lower()
            if "xml" in ctype or "rss" in ctype or "atom" in ctype or low_head.startswith("<?xml") or "<rss" in low_head or "<feed" in low_head:
                try:
                    root = _parse_xml_safe(raw)
                    if root is None:
                        raise ValueError("Unsafe XML")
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

            parser = _TorrentLinkParser()
            try:
                parser.feed(raw)
                parser.close()
            except Exception:
                pass
            mags = re.findall(
                r'magnet:\?xt=urn:(?:btih:[a-zA-Z0-9]{32,40}|btmh:1220[a-fA-F0-9]{64})[^"\x27<>\s]*',
                raw,
                re.IGNORECASE,
            )
            if parser.magnet_anchors or mags or parser.torrent_hrefs:
                detected = "html_torrent_page"
                for href, anchor_txt in parser.magnet_anchors[:50]:
                    m_clean = html_lib.unescape(href)
                    dn_m = re.search(r"[?&]dn=([^&]+)", m_clean, re.IGNORECASE)
                    title = anchor_txt if len(anchor_txt) >= 3 else (urllib.parse.unquote_plus(dn_m.group(1)) if dn_m else m_clean[:56])
                    if not q or self._keyword_match(title + " " + m_clean, q):
                        _add(title, m_clean)
                for m in mags[:50]:
                    m_clean = html_lib.unescape(m)
                    dn_m = re.search(r"[?&]dn=([^&]+)", m_clean, re.IGNORECASE)
                    title = urllib.parse.unquote_plus(dn_m.group(1)) if dn_m else m_clean[:56]
                    if not q or self._keyword_match(title, q):
                        _add(title, m_clean)
                for th in parser.torrent_hrefs[:30]:
                    abs_t = urllib.parse.urljoin(turl, html_lib.unescape(th))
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
