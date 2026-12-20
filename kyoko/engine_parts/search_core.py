# kyoko/engine_parts/search_core.py — SearchCoreMixin for ParallelTorrentManager.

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
from concurrent.futures import ThreadPoolExecutor, wait as _cf_wait

from kyoko.security import (
    scan_path_security, create_safe_zip, get_crypto,
    encrypt_e2ee_vault, decrypt_e2ee_vault,
    validate_safe_external_url, panic_wipe_traces,
)
from kyoko.config import (
    DEFAULT_SETTINGS, DEFAULT_SHORTCUTS, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
    IN_COLAB, CONFIG, colab_drive, fmt_bytes, sanitize_filename,
    get_free_space, is_drive_mounted, find_free_port,
    parse_batch_text_inputs, canonical_uri_key, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from kyoko.engine_parts.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words, _plain_query,
)


from kyoko.guards import MAX_CUSTOM_SEARCH_URLS, clamp_page, is_safe_xml
from kyoko.engine_parts.search_indexes import (
    EXTRA_INDEX_ALIASES, fetch_bitsearch, fetch_eztv, fetch_nyaa_with_mirror,
    fetch_rss_catalog, fetch_subsplease, fetch_tokyotosho,
)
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
            sess = {"ts": time.time(), "items": [], "seen": set(), "next_wave": 0, "done": False}
            if len(self._search_cache) >= 40:
                oldest = min(self._search_cache, key=lambda k: self._search_cache[k].get("ts", 0))
                self._search_cache.pop(oldest, None)
            self._search_cache[cache_key] = sess

        if not sess["done"]:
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
                    u = str(entry.get("url") or "").replace("{query}", enc).replace("{q}", enc)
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

            def _fetch_torrentscsv():
                out = []
                try:
                    req = urllib.request.Request(f"https://torrents-csv.com/service/search?q={enc}&size=25", headers=ua)
                    with urllib.request.urlopen(req, timeout=7) as r:
                        data = json.loads(r.read().decode("utf-8", errors="ignore"))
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
                    with urllib.request.urlopen(req, timeout=7) as r:
                        data = json.loads(r.read().decode("utf-8", errors="ignore"))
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
                    with urllib.request.urlopen(req, timeout=7) as r:
                        data = json.loads(r.read().decode("utf-8", errors="ignore"))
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
                    [by_src["apibay"], by_src["torrents-csv"], by_src["knaben"], by_src["yts"]],
                    [by_src["nyaa"], by_src["solidtorrents"], by_src["bitsearch"], by_src["internet archive"]],
                    [by_src["eztv"], by_src["subsplease"], by_src["tokyotosho"], by_src["distrowatch"], by_src["linuxtracker"]]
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
                out.append(it)
            sb = str(sort_by or "seeders").lower()
            if sb == "size":
                out.sort(key=lambda x: (x.get("size", 0), x.get("seeders", 0)), reverse=True)
            elif sb == "name":
                out.sort(key=lambda x: str(x.get("name") or "").lower())
            else:
                out.sort(key=lambda x: (x.get("seeders", 0), x.get("size", 0)), reverse=True)
            return out

        filtered = _filter_sort(sess["items"])
        need = pg * ps
        if not sess["done"] and len(filtered) < need:
            pool = getattr(self, "_search_pool", None)
            if pool is None:
                pool = ThreadPoolExecutor(max_workers=6)
                self._search_pool = pool
            while not sess["done"] and len(filtered) < need:
                wi = sess["next_wave"]
                if wi >= len(waves):
                    sess["done"] = True
                    break
                futs = [pool.submit(fn) for fn in waves[wi]]
                done_futs, _ = _cf_wait(futs, timeout=5.5)
                for fut in done_futs:
                    try:
                        for item in (fut.result(timeout=0) or []):
                            ih = str(item.get("info_hash") or "").lower()
                            key = ih if ih else str(item.get("magnet") or "")[:120]
                            if key and key not in sess["seen"]:
                                sess["seen"].add(key)
                                sess["items"].append(item)
                    except Exception:
                        pass
                sess["next_wave"] = wi + 1
                sess["done"] = sess["next_wave"] >= len(waves)
                sess["ts"] = time.time()
                filtered = _filter_sort(sess["items"])

        sources = sorted({it.get("source", "Other") for it in sess["items"]})
        total = len(filtered)
        pg, ps, total_pages, start = clamp_page(pg, ps, total, min_ps=6, max_ps=40, default_ps=12)
        chunk = filtered[start:start + ps]
        more_avail = not sess["done"]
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

    def add_custom_search_url(self, name, url):
        nm = str(name or "").strip()[:60]
        u = str(url or "").strip()
        if not nm or not u or ("{query}" not in u and "{q}" not in u) or not u.startswith(("http://", "https://")):
            return {"ok": False, "error": "Provide a name and an http(s) URL containing {query}."}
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
