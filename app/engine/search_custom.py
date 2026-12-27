"""Custom tracker & RSS/HTML torrent search (split from app/engine/search.py)."""
from app.engine.search import *
from app.engine.search import (
    _is_safe_archive_ident, _is_safe_result_link, _is_valid_infohash,
    _parse_xml_safe, _read_resp, _tokens_match, _urlopen_proxied,
)
from app.engine.search_core import _TorrentLinkParser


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
