"""Multi-source torrent search, custom URL endpoints, and RSS feed polling."""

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
from concurrent.futures import ThreadPoolExecutor

from kyoko.security import (
    scan_path_security,
    create_safe_zip,
    get_crypto,
    encrypt_e2ee_vault,
    decrypt_e2ee_vault,
    validate_safe_external_url,
    panic_wipe_traces,
)
from kyoko.config import (
    DEFAULT_SHORTCUTS,
    load_shortcuts,
    save_shortcuts,
    load_search_history,
    save_search_history,
    load_uploads,
    save_uploads,
    IN_COLAB,
    CONFIG,
    colab_drive,
    fmt_bytes,
    sanitize_filename,
    get_free_space,
    is_drive_mounted,
    find_free_port,
    parse_batch_text_inputs,
    canonical_uri_key,
    list_job_files,
    ensure_aria2_installed,
    load_settings,
    save_settings,
    list_network_interfaces,
    load_history,
    save_history,
    reset_settings_to_defaults,
)


class SearchOpsMixin:
    """Multi-source torrent search, custom URL endpoints, and RSS feed polling."""

    def add_custom_search_url(self, name, url):
        nm = str(name or "").strip()[:60]
        u = str(url or "").strip()
        if not nm or not u or "{query}" not in u or not u.startswith(("http://", "https://")):
            return {"ok": False, "error": "Provide a name and an http(s) URL containing {query}."}
        cur = list(self.settings.get("custom_search_urls") or [])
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

    def search_torrents_paged(self, query, source="all", page=1, page_size=12, min_seeders=0, use_regex=True):
        """Multi-source parallel search across APIBay, Internet Archive, YTS, and Custom URLs."""
        q = str(query or "").strip()
        if not q:
            return {"ok": True, "results": [], "sources": [], "total": 0, "page": 1, "page_size": page_size, "has_more": False}
        pg = max(1, int(page or 1))
        ps = max(6, min(40, int(page_size or 12)))
        cache_key = q.lower()
        cached = self._search_cache.get(cache_key)
        if cached and (time.time() - cached["ts"]) < 180:
            all_items = list(cached["items"])
        else:
            all_items = []
            enc = urllib.parse.quote(q)
            ua = {"User-Agent": "KYOKO/2.0"}

            def _fetch_apibay():
                out = []
                try:
                    req = urllib.request.Request(f"https://apibay.org/q.php?q={enc}", headers=ua)
                    with urllib.request.urlopen(req, timeout=7) as r:
                        data = json.loads(r.read().decode("utf-8", errors="ignore"))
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
                    with urllib.request.urlopen(req, timeout=7) as r:
                        data = json.loads(r.read().decode("utf-8", errors="ignore"))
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
                    with urllib.request.urlopen(req, timeout=6) as r:
                        data = json.loads(r.read().decode("utf-8", errors="ignore"))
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
                    u = str(entry.get("url") or "").replace("{query}", enc)
                    src_name = str(entry.get("name") or "Custom")
                    req = urllib.request.Request(u, headers=ua)
                    with urllib.request.urlopen(req, timeout=7) as r:
                        raw = r.read().decode("utf-8", errors="ignore")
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

            customs = list(self.settings.get("custom_search_urls") or [])
            futs = [
                self.io_pool.submit(_fetch_apibay),
                self.io_pool.submit(_fetch_archive),
                self.io_pool.submit(_fetch_yts),
            ] + [self.io_pool.submit(_fetch_custom, c) for c in customs[:4]]

            seen_mags = set()
            for fut in futs:
                try:
                    for item in fut.result(timeout=9):
                        key = item["magnet"][:120]
                        if key not in seen_mags:
                            seen_mags.add(key)
                            all_items.append(item)
                except Exception:
                    pass

            all_items.sort(key=lambda x: (x.get("seeders", 0), x.get("size", 0)), reverse=True)
            self._search_cache[cache_key] = {"ts": time.time(), "items": all_items}

        sources = sorted({it.get("source", "Other") for it in all_items})
        src_low = str(source or "all").lower()
        src_aliases = {"apibay": "apibay", "archive": "internet archive", "yts": "yts"}
        want_src = src_aliases.get(src_low, src_low)
        min_s = max(0, int(min_seeders or 0))
        rx = None
        if use_regex and q:
            try:
                rx = re.compile(q, re.IGNORECASE)
            except re.error:
                rx = re.compile(re.escape(q), re.IGNORECASE)

        filtered = []
        for it in all_items:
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
            if rx is not None and not rx.search(str(it.get("name") or "")):
                continue
            filtered.append(it)

        total = len(filtered)
        total_pages = max(1, (total + ps - 1) // ps) if total > 0 else 1
        start = (pg - 1) * ps
        chunk = filtered[start:start + ps]
        return {
            "ok": True,
            "results": chunk,
            "sources": sources,
            "total": total,
            "page": pg,
            "page_size": ps,
            "total_pages": total_pages,
            "has_more": (start + ps) < total,
        }

    def add_rss_feed(self, name, url, pattern="", category="Default", enabled=True):
        url = str(url or "").strip()
        if not url.startswith(("http://", "https://")):
            return {"ok": False, "error": "Enter a valid http:// or https:// RSS feed URL."}
        feed = {
            "id": uuid.uuid4().hex[:8],
            "name": str(name or url).strip()[:60],
            "url": url,
            "pattern": str(pattern or "").strip(),
            "category": str(category or "Default").strip() or "Default",
            "enabled": bool(enabled),
            "last_checked": 0,
            "matched": 0,
        }
        with self.lock:
            feeds = list(self.settings.get("rss_feeds") or [])
            feeds.append(feed)
            self.settings["rss_feeds"] = feeds
            save_settings(self.settings)
        return {"ok": True, "feed": feed}

    def remove_rss_feed(self, feed_id):
        with self.lock:
            feeds = [f for f in (self.settings.get("rss_feeds") or []) if f.get("id") != feed_id]
            self.settings["rss_feeds"] = feeds
            save_settings(self.settings)
        return {"ok": True}

    def poll_rss_feeds(self):
        """Fetch enabled RSS feeds and auto-queue matching magnet/.torrent items."""
        with self.lock:
            feeds = list(self.settings.get("rss_feeds") or [])
        total_added = 0
        for feed in feeds:
            if not feed.get("enabled", True):
                continue
            try:
                req = urllib.request.Request(feed["url"], headers={"User-Agent": "KYOKO-RSS/1.0"})
                with urllib.request.urlopen(req, timeout=8) as resp:
                    xml_bytes = resp.read()
                root = ET.fromstring(xml_bytes)
                pat = feed.get("pattern") or ""
                rx = re.compile(pat, re.IGNORECASE) if pat else None

                items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
                for it in items[:40]:
                    title_el = it.find("title")
                    if title_el is None:
                        title_el = it.find("{http://www.w3.org/2005/Atom}title")
                    title = (title_el.text or "").strip() if title_el is not None else ""
                    if rx and not rx.search(title):
                        continue

                    link = ""
                    enc = it.find("enclosure")
                    if enc is not None and enc.attrib.get("url"):
                        link = enc.attrib["url"]
                    if not link:
                        lk = it.find("link")
                        if lk is not None:
                            link = (lk.text or lk.attrib.get("href") or "").strip()
                    if not link or not (link.startswith("magnet:?") or link.lower().endswith(".torrent") or "torrent" in link.lower()):
                        continue

                    sig = f"{feed['id']}:{link}"
                    if sig in self._rss_seen:
                        continue
                    self._rss_seen.add(sig)
                    res = self.add_batch(raw_text=link, category=feed.get("category", "Default"))
                    if res.get("added", 0) > 0:
                        total_added += res["added"]
                        feed["matched"] = int(feed.get("matched", 0)) + res["added"]
                feed["last_checked"] = int(time.time())
            except Exception:
                continue

        with self.lock:
            self.settings["rss_feeds"] = feeds
            save_settings(self.settings)
        return {"ok": True, "added": total_added}

    def search_torrents(self, query):
        """Search public open-index torrent APIs (APIBay / Nyaa RSS) for real results."""
        q = str(query or "").strip()
        if not q:
            return {"ok": False, "error": "Enter a search term.", "results": []}

        results = []
        # 1. APIBay JSON index
        try:
            url = f"https://apibay.org/q.php?q={urllib.parse.quote(q)}"
            req = urllib.request.Request(url, headers={"User-Agent": "KYOKO-Search/1.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="ignore"))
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

        # 2. Fallback: Nyaa public RSS search
        if len(results) < 10:
            try:
                url = f"https://nyaa.si/?page=rss&q={urllib.parse.quote(q)}"
                req = urllib.request.Request(url, headers={"User-Agent": "KYOKO-Search/1.0"})
                with urllib.request.urlopen(req, timeout=6) as resp:
                    root = ET.fromstring(resp.read())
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

    def search_custom_url(self, url, query="", save_source=False, source_name=""):
        """Search a custom torrent website, API template ({q}), RSS feed, HTML page, or direct .torrent/magnet URL."""
        ok_url, clean_url, err = validate_safe_external_url(url)
        if not ok_url:
            return {"ok": False, "error": err, "results": []}

        q = str(query or "").strip()
        enc = urllib.parse.quote(q)

        # Case 1: Direct magnet:? or .torrent URL
        if clean_url.lower().startswith("magnet:?") or clean_url.lower().endswith(".torrent"):
            dn_m = re.search(r"[?&]dn=([^&]+)", clean_url, re.IGNORECASE)
            title = urllib.parse.unquote_plus(dn_m.group(1)) if dn_m else os.path.basename(urllib.parse.urlparse(clean_url).path) or "Direct Torrent"
            return {
                "ok": True,
                "detected_type": "direct_link",
                "results": [{"name": title, "magnet": clean_url, "size": 0, "seeders": 0, "leechers": 0, "source": "Direct URL"}],
                "total": 1,
            }

        parsed = urllib.parse.urlparse(clean_url)
        host = (parsed.hostname or "").lower()
        label = (source_name or host or "Custom URL").strip()

        # Optional persistence into custom_search_urls
        if save_source:
            try:
                self.add_custom_search_url(label, clean_url)
            except Exception:
                pass

        # Case 2: Known torrent index auto-detection (Internet Archive, APIBay, Nyaa)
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
        else:
            target_urls.append(clean_url)
            if q and not parsed.query:
                base_root = f"{parsed.scheme}://{parsed.netloc}"
                target_urls.append(f"{base_root}/search?q={enc}")
                target_urls.append(f"{base_root}/?q={enc}")

        ua = {"User-Agent": "KYOKO/2.5"}
        results = []
        detected = "unknown"
        seen = set()

        def _add(name, mag, size=0, seeders=0, leechers=0):
            if not mag or mag in seen:
                return
            seen.add(mag)
            results.append({
                "name": str(name or "Torrent").strip()[:220],
                "magnet": mag,
                "size": int(size or 0),
                "seeders": int(seeders or 0),
                "leechers": int(leechers or 0),
                "source": label,
            })

        for turl in target_urls[:3]:
            ok_t, safe_t, _ = validate_safe_external_url(turl)
            if not ok_t:
                continue
            try:
                req = urllib.request.Request(safe_t, headers=ua)
                with urllib.request.urlopen(req, timeout=8) as resp:
                    ctype = (resp.headers.get("Content-Type") or "").lower()
                    raw = resp.read(2 * 1024 * 1024).decode("utf-8", errors="ignore")
            except Exception:
                continue

            # Try JSON parsing (APIBay, Internet Archive, Torznab JSON, generic arrays)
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
                                    _add(name, mag, row.get("size") or 0, row.get("seeders") or 0, row.get("leechers") or 0)
                    if results:
                        break
                except Exception:
                    pass

            # Try RSS / Atom XML parsing
            if "xml" in ctype or "rss" in ctype or stripped.startswith("<?xml") or "<rss" in stripped[:300].lower():
                try:
                    root = ET.fromstring(raw)
                    detected = "rss_feed"
                    for it in root.findall(".//item")[:40]:
                        title = (it.findtext("title") or "").strip()
                        link = (it.findtext("link") or "").strip()
                        enc_el = it.find("enclosure")
                        encl = enc_el.attrib.get("url", "") if enc_el is not None else ""
                        mag = encl if (encl.startswith("magnet:?") or encl.endswith(".torrent")) else link
                        if title and mag:
                            _add(title, mag)
                    if results:
                        break
                except Exception:
                    pass

            # Fallback HTML parser: extract magnet:? links and .torrent hrefs
            mags = re.findall(r'magnet:\?xt=urn:btih:[a-zA-Z0-9]{32,64}[^"\x27<>\s]*', raw, re.IGNORECASE)
            tors = re.findall(r'href=["\x27]([^"\x27]+\.torrent(?:\?[^"\x27]*)?)["\x27]', raw, re.IGNORECASE)
            if mags or tors:
                detected = "html_torrent_page"
                for m in mags[:40]:
                    m_clean = m.replace("&amp;", "&")
                    dn_m = re.search(r"[?&]dn=([^&]+)", m_clean, re.IGNORECASE)
                    title = urllib.parse.unquote_plus(dn_m.group(1)) if dn_m else m_clean[:56]
                    if not q or self._keyword_match(title, q):
                        _add(title, m_clean)
                for th in tors[:30]:
                    abs_t = urllib.parse.urljoin(safe_t, th.replace("&amp;", "&"))
                    title = urllib.parse.unquote(os.path.basename(urllib.parse.urlparse(abs_t).path)) or "Torrent file"
                    if not q or self._keyword_match(title, q):
                        _add(title, abs_t)
                if results:
                    break

        return {
            "ok": True,
            "detected_type": detected,
            "source": label,
            "results": results[:40],
            "total": len(results[:40]),
        }

