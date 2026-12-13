# kyoko/engine_parts/search_custom.py — SearchCustomMixin for ParallelTorrentManager.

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


class SearchCustomMixin:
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

