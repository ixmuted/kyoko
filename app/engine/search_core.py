"""Core torrent search providers and result normalization (split from app/engine/search.py)."""
from app.engine.search import *
from app.engine.helpers import _plain_query, _regex_or_words
from app.engine.search_smart import analyze_smart_query, score_result_relevance
from app.engine.search import (
    _CACHE_FALLBACK_LOCK, _MAX_HTTP_READ_BYTES, _SEARCH_NET_CFG, _cf_wait,
    _clear_host_health, _extract_hash_from_uri, _fetch_json, _fetch_xml,
    _host_is_cooling, _is_safe_archive_ident, _is_safe_result_link,
    _is_valid_infohash, _parse_xml_safe, _race_mirrors, _read_resp,
    _record_host_fail, _record_host_ok, _tokens_match, _urlopen_proxied,
)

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
        smart_plan = None if use_regex else analyze_smart_query(q_raw_search)
        q = (smart_plan["primary"] if smart_plan and smart_plan.get("primary") else _plain_query(q))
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
        cache_key = f"{q_raw_search.lower()}|{want_src}|{'rx' if use_regex else 'sm'}"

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
                if q:
                    if smart_plan is not None:
                        if score_result_relevance(it, smart_plan) <= 0.0:
                            continue
                    elif not match(it.get("name") or ""):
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
                if smart_plan is not None:
                    out.sort(
                        key=lambda x: (
                            score_result_relevance(x, smart_plan),
                            int(x.get("seeders") or 0),
                            int(x.get("size") or 0),
                        ),
                        reverse=True,
                    )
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

        # Smart multi-variant fallback for long/descriptive queries when primary returns sparse results
        if (
            smart_plan is not None
            and len(filtered) < 3
            and not sess.get("smart_fallback_done")
            and len(smart_plan.get("variants") or []) > 1
            and want_src in ("all", "knaben", "apibay", "torrents-csv", "bitsearch", "yts", "nyaa")
        ):
            sess["smart_fallback_done"] = True
            pool = getattr(self, "_search_pool", None)
            if pool is None:
                pool = ThreadPoolExecutor(max_workers=14)
                self._search_pool = pool
            ua_fb = {"User-Agent": "KYOKO/2.0", "Accept-Encoding": "gzip"}
            for alt_q in smart_plan["variants"][1:]:
                if len(filtered) >= 6:
                    break
                alt_enc = urllib.parse.quote(alt_q, safe="")
                def _fb_knaben(aq=alt_q):
                    out = []
                    try:
                        body = json.dumps({"query": aq, "size": 60, "from": 0, "order_by": "seeders", "order_direction": "desc"}).encode("utf-8")
                        req = urllib.request.Request("https://api.knaben.org/v1", data=body, headers={**ua_fb, "Content-Type": "application/json"})
                        with _urlopen_proxied(req, timeout=3.5) as r:
                            data = json.loads(_read_resp(r, _MAX_HTTP_READ_BYTES))
                        for row in (data.get("hits") or [])[:60]:
                            nm = str(row.get("title") or "").strip()
                            mg = str(row.get("magnetUrl") or "").strip()
                            ih = str(row.get("hash") or "").strip()
                            if not mg and _is_valid_infohash(ih):
                                mg = f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(nm, safe='')}"
                            if nm and mg and _is_safe_result_link(mg):
                                out.append({"name": nm, "magnet": mg, "info_hash": ih.lower() if _is_valid_infohash(ih) else _extract_hash_from_uri(mg), "size": int(row.get("bytes") or 0), "seeders": int(row.get("seeders") or 0), "leechers": int(row.get("peers") or 0), "source": "Knaben"})
                    except Exception:
                        pass
                    return out
                def _fb_apibay(ae=alt_enc):
                    out = []
                    try:
                        req = urllib.request.Request(f"https://apibay.org/q.php?q={ae}", headers=ua_fb)
                        with _urlopen_proxied(req, timeout=3.5) as r:
                            raw = _read_resp(r, _MAX_HTTP_READ_BYTES).lstrip()
                        if raw.startswith(("[", "{")):
                            data = json.loads(raw)
                            if isinstance(data, list):
                                for row in data[:60]:
                                    ih = str(row.get("info_hash") or "").strip()
                                    nm = str(row.get("name") or "").strip()
                                    if _is_valid_infohash(ih) and nm:
                                        out.append({"name": nm, "magnet": f"magnet:?xt=urn:btih:{ih}&dn={urllib.parse.quote(nm, safe='')}", "info_hash": ih.lower(), "size": int(row.get("size") or 0), "seeders": int(row.get("seeders") or 0), "leechers": int(row.get("leechers") or 0), "source": "APIBay"})
                    except Exception:
                        pass
                    return out
                fb_wave = [_fb_knaben, _fb_apibay, (lambda ae=alt_enc: fetch_bitsearch(ae, ua_fb, page=1, limit=50))]
                filtered = run_parallel_wave(pool, fb_wave, sess, _filter_sort, need)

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

