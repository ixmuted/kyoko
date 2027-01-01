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
                # Handle proxied POST safely with per-hop SSRF redirect guard.
                ok_u, clean_u, err_u = validate_safe_external_url(url)
                if not ok_u:
                    raise urllib.error.URLError(err_u or "Blocked URL")
                hops_p = {"count": 0}

                class _SafeProxyPostRedirectHandler(urllib.request.HTTPRedirectHandler):
                    def redirect_request(self, r, fp, code, msg, h, newurl):
                        hops_p["count"] += 1
                        if hops_p["count"] > 5:
                            raise urllib.error.URLError("Too many redirects (SSRF guard).")
                        resolved = urllib.parse.urljoin(r.full_url, newurl)
                        ok_r, clean_r, err_r = validate_safe_external_url(resolved)
                        if not ok_r:
                            raise urllib.error.URLError(err_r or "Blocked redirect target (SSRF guard).")
                        return super().redirect_request(r, fp, code, msg, h, clean_r)

                opener = urllib.request.build_opener(
                    urllib.request.ProxyHandler({"http": proxy, "https": proxy}),
                    _SafeProxyPostRedirectHandler(),
                )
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




def _extract_hash_from_uri(uri):
    s = str(uri or "")
    m = re.search(r"urn:btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})", s, re.IGNORECASE)
    if m:
        return m.group(1).lower()
    m2 = re.search(r"urn:btmh:1220([a-fA-F0-9]{64})", s, re.IGNORECASE)
    if m2:
        return m2.group(1).lower()
    return ""

from app.engine.search_core import SearchCoreMixin, _TorrentLinkParser  # noqa: E402, F401
from app.engine.search_custom import SearchCustomMixin, _extract_hash_from_uri  # noqa: E402, F401
