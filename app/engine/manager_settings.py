
def _mgr_call(name, *args, **kwargs):
    import app.engine.manager as _m
    return getattr(_m, name)(*args, **kwargs)

from app.engine.manager_common import *  # noqa: F401,F403
from app.engine.manager_common import (  # noqa: F401
    _MAX_RSS_FEEDS,
    _MAX_RSS_SEEN,
    _SECRET_FILENAMES,
    _SECRET_SUFFIXES,
    _WIN_RESERVED_NAMES,
    _chmod_private,
    _harden_downloaded_files,
    _is_blocked_system_dir,
    _is_safe_torrent_store_path,
    _is_state_secret_or_dotfile,
    _is_strict_child,
    _is_unsafe_clear_dir,
    _make_torrent_job_dir,
    _parse_batch_inputs_safe,
    _redact_settings_for_view,
    _sanitize_imported_records,
    _validate_category_name,
)


class SettingsQueueMixin:
    def _persist_queue(self, force=False):
        if self.settings.get("ephemeral_mode", False):
            return
        now = time.time()
        if not force and (now - self._last_queue_save) < 4.0:
            return
        self._last_queue_save = now
        try:
            os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
            with self.lock:
                data = []
                for j in self.jobs.values():
                    data.append({
                        "id": j["id"],
                        "source_uri": j.get("source_uri") or "",
                        "torrent_path": j.get("torrent_path") or "",
                        "dedupe_key": j.get("dedupe_key") or "",
                        "job_dir": j.get("job_dir") or "",
                        "owns_job_dir": bool(j.get("owns_job_dir", False)),
                        "name": j.get("name") or "",
                        "category": j.get("category") or "Default",
                        "tags": list(j.get("tags") or []),
                        "status": j.get("status") or "queued",
                        "done_bytes": int(j.get("done_bytes") or 0),
                        "total_bytes": int(j.get("total_bytes") or 0),
                        "pct": float(j.get("pct") or 0.0),
                        "manual_seed_override": bool(j.get("manual_seed_override", False)),
                        "malware_detected": bool(j.get("malware_detected", False)),
                        "malware_reason": str(j.get("malware_reason") or ""),
                        "dl_limit": j.get("dl_limit") or "0",
                        "ul_limit": j.get("ul_limit") or "0",
                        "sequential": bool(j.get("sequential", False)),
                        "drive_path": j.get("drive_path"),
                        "zip_path": j.get("zip_path"),
                        "created_at": j.get("created_at", now),
                    })
            os.makedirs(os.path.dirname(CONFIG["QUEUE_FILE"]), mode=0o700, exist_ok=True)
            atomic_write_json(CONFIG["QUEUE_FILE"], data)
            _chmod_private(CONFIG["QUEUE_FILE"])
        except Exception:
            pass

    def _restore_queue(self):
        if self.settings.get("ephemeral_mode", False):
            return
        if not os.path.isfile(CONFIG["QUEUE_FILE"]):
            return
        try:
            with open(CONFIG["QUEUE_FILE"], "r", encoding="utf-8") as fh:
                saved = json.load(fh)
            if not isinstance(saved, list):
                return
        except Exception:
            return

        from app.engine.helpers import check_proxy_kill_switch, curated_trackers_csv
        ks_err = check_proxy_kill_switch(self.settings)
        https_only = bool(self.settings.get("https_trackers_only", False))
        work_real = os.path.realpath(CONFIG["WORK_DIR"])

        for rec in saved:
            if not isinstance(rec, dict):
                continue
            jid = str(rec.get("id") or uuid.uuid4().hex[:8])
            owns_dir = bool(rec.get("owns_job_dir", False))
            raw_jdir = rec.get("job_dir") or os.path.join(CONFIG["WORK_DIR"], f"job_{jid}")
            if os.path.islink(raw_jdir) or not _is_strict_child(raw_jdir, work_real):
                if owns_dir:
                    jdir = os.path.join(CONFIG["WORK_DIR"], f"job_{re.sub(r'[^a-zA-Z0-9_-]', '', jid) or uuid.uuid4().hex[:8]}")
                else:
                    continue
            else:
                jdir = raw_jdir
            st = rec.get("status", "complete")
            src_uri = str(rec.get("source_uri") or "")
            torrent_path = str(rec.get("torrent_path") or "")
            has_torrent_file = bool(torrent_path and os.path.isfile(torrent_path) and _is_safe_torrent_store_path(torrent_path))
            if not has_torrent_file:
                torrent_path = ""
            cat = rec.get("category") or "Default"
            tags = list(rec.get("tags") or [])

            if st == "complete":
                continue
            elif st in ("resolving", "downloading", "queued", "paused") and (src_uri or has_torrent_file):
                os.makedirs(jdir, exist_ok=True)
                opts = {"dir": jdir, "bt-tracker": curated_trackers_csv(self.trackers_csv, https_only=https_only)}
                if rec.get("sequential"):
                    opts["bt-prioritize-piece"] = "head=5M,tail=5M"
                if rec.get("dl_limit") and rec["dl_limit"] != "0":
                    opts["max-download-limit"] = rec["dl_limit"]
                _eff_ul = rec.get("ul_limit") if (rec.get("ul_limit") and rec["ul_limit"] != "0") else self._effective_download_ul_limit(rec)
                if _eff_ul and _eff_ul != "0":
                    opts["max-upload-limit"] = _eff_ul
                force_paused = (st == "paused") or bool(ks_err) or bool(rec.get("malware_detected", False))
                if force_paused:
                    opts["pause"] = "true"
                try:
                    if src_uri:
                        if src_uri.lower().startswith(("http://", "https://")):
                            ok_u, clean_u, _ = validate_safe_external_url(src_uri)
                            if not ok_u:
                                continue
                            src_uri = clean_u
                        gid = self.engine.rpc("aria2.addUri", [[src_uri], opts])
                    else:
                        with open(torrent_path, "rb") as _tf:
                            b64 = base64.b64encode(_tf.read(MAX_TORRENT_FILE_BYTES)).decode("ascii")
                        gid = self.engine.rpc("aria2.addTorrent", [b64, [], opts])
                except Exception:
                    continue
                saved_done = max(0, int(rec.get("done_bytes") or 0))
                saved_tot = max(0, int(rec.get("total_bytes") or 0))
                saved_pct = max(0.0, min(100.0, float(rec.get("pct") or 0.0)))
                mw_flag = bool(rec.get("malware_detected", False))
                mw_reason = str(rec.get("malware_reason") or "")
                with self.lock:
                    self.jobs[jid] = {
                        "id": jid,
                        "gid": gid,
                        "source_uri": src_uri,
                        "torrent_path": torrent_path,
                        "dedupe_key": rec.get("dedupe_key") or f"restored:{jid}",
                        "job_dir": jdir,
                        "owns_job_dir": owns_dir,
                        "name": sanitize_display_name(rec.get("name") or "Restored Torrent"),
                        "category": cat,
                        "tags": tags,
                        "status": "paused" if force_paused else "resolving",
                        "done_bytes": saved_done,
                        "total_bytes": saved_tot,
                        "pct": saved_pct,
                        "dl_speed": 0,
                        "ul_speed": 0,
                        "dl_limit": rec.get("dl_limit", "0"),
                        "ul_limit": rec.get("ul_limit", "0"),
                        "sequential": bool(rec.get("sequential", False)),
                        "manual_seed_override": bool(rec.get("manual_seed_override", False)),
                        "malware_detected": mw_flag,
                        "malware_reason": mw_reason,
                        "peers": 0,
                        "seeders": 0,
                        "ratio": 0.0,
                        "eta": None,
                        "indeterminate": not force_paused and saved_tot <= 0,
                        "disk_checked": False,
                        "files": [],
                        "zip_path": None,
                        "zip_just_ready": False,
                        "drive_path": None,
                        "note": (mw_reason if mw_flag else (ks_err.get("error") if ks_err and st != "paused" else "Resuming from saved session...")),
                        "note_level": "err" if (mw_flag or (ks_err and st != "paused")) else "info",
                        "io_cancel": threading.Event(),
                        "created_at": rec.get("created_at", time.time()),
                    }

    def _effective_download_ul_limit(self, job=None):
        if job is not None:
            dk = str(job.get("dedupe_key") or "")
            if dk.startswith("seed:") or bool(job.get("manual_seed_override")) or str(job.get("category") or "").lower() == "uploads" or str(job.get("status") or "").lower() in ("seeding", "complete"):
                return str(job.get("ul_limit") or "0")
            custom_ul = str(job.get("ul_limit") or "0").strip().upper()
            if custom_ul and custom_ul != "0":
                return custom_ul
        return str(self.settings.get("dl_ul_limit", "64K") or "64K").strip().upper() or "64K"

    def _apply_download_ul_limits(self):
        targets = []
        with self.lock:
            for j in self.jobs.values():
                gid = j.get("gid")
                if not gid:
                    continue
                st = str(j.get("status") or "").lower()
                dk = str(j.get("dedupe_key") or "")
                if st in ("resolving", "downloading", "queued", "paused") and not dk.startswith("seed:") and not j.get("manual_seed_override"):
                    targets.append((gid, self._effective_download_ul_limit(j)))
        for gid, ul_val in targets:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {"max-upload-limit": ul_val}])
            except Exception:
                pass

    def _apply_active_speed_limits(self):
        dl = self.settings["alt_dl_limit"] if self.alt_speed_enabled else self.settings["dl_limit"]
        ul = self.settings["alt_ul_limit"] if self.alt_speed_enabled else self.settings["ul_limit"]
        try:
            self.engine.rpc("aria2.changeGlobalOption", [{
                "max-overall-download-limit": str(dl or "0"),
                "max-overall-upload-limit": str(ul or "0"),
            }])
        except Exception:
            pass
        self._apply_download_ul_limits()

    @staticmethod
    def _parse_strict_int(val, lo, hi, label):
        if isinstance(val, bool) or val is None:
            raise ValueError(f"Enter a whole number between {lo} and {hi} for {label}.")
        if isinstance(val, int):
            num = val
        elif isinstance(val, float):
            if not math.isfinite(val) or not val.is_integer():
                raise ValueError(f"Enter a whole number between {lo} and {hi} for {label}.")
            num = int(val)
        else:
            raw = str(val).strip()
            if not re.fullmatch(r"-?\d+", raw):
                raise ValueError(f"Enter a whole number between {lo} and {hi} for {label}.")
            num = int(raw)
        if num < lo or num > hi:
            raise ValueError(f"Enter a value between {lo} and {hi} for {label}.")
        return num

    @staticmethod
    def _validate_proxy_url(raw, label):
        val = str(raw if raw is not None else "").strip()
        if not val:
            return ""
        if any(ch.isspace() for ch in val):
            raise ValueError(f"Invalid {label}: spaces are not allowed.")
        parsed = urllib.parse.urlparse(val)
        if parsed.scheme.lower() not in ("http", "https", "socks4", "socks4a", "socks5", "socks5h"):
            raise ValueError(f"Invalid {label}: use http://, https://, or socks5://host:port.")
        if not parsed.hostname:
            raise ValueError(f"Invalid {label}: missing host name.")
        try:
            port = parsed.port
        except ValueError:
            raise ValueError(f"Invalid {label}: port must be between 1 and 65535.")
        if port is not None and not (1 <= port <= 65535):
            raise ValueError(f"Invalid {label}: port must be between 1 and 65535.")
        return val

    def update_settings(self, patch):
        """Validate, persist, and live-apply settings from /settings."""
        if not isinstance(patch, dict):
            return {"ok": False, "error": "Invalid settings payload."}

        # Live-verify newly entered VirusTotal / MalwareBazaar keys before acquiring engine lock
        keys_to_verify = []
        with self.lock:
            cur_s = dict(self.settings)
        for k_name in ("virustotal_api_key", "malwarebazaar_api_key"):
            if k_name in patch:
                raw_k = str(patch.get(k_name) if patch.get(k_name) is not None else "").strip()
                if raw_k and raw_k != "********" and raw_k != str(cur_s.get(k_name) or ""):
                    if len(raw_k) > 256 or any(ord(ch) < 33 or ord(ch) > 126 for ch in raw_k):
                        return {"ok": False, "error": "Enter a valid API key with no spaces or control characters (max 256 chars).", "invalid_key": k_name}
                    keys_to_verify.append((k_name, raw_k))
        if keys_to_verify and not patch.get("_skip_key_verify"):
            from app.core.deep_scan import verify_threat_api_key
            eff_cfg = dict(cur_s)
            for net_k in ("proxy_url", "tor_socks5_proxy"):
                if net_k in patch:
                    eff_cfg[net_k] = patch[net_k]
            for k_name, raw_k in keys_to_verify:
                vres = verify_threat_api_key(k_name, raw_k, settings=eff_cfg)
                if not vres.get("ok"):
                    return {"ok": False, "error": vres.get("error") or f"Invalid {k_name}.", "invalid_key": k_name}

        import ipaddress
        restart_needed = False
        backend_changed = False
        with self.lock:
            s = dict(self.settings)
            prev_backend = str(s.get("engine_backend") or "libtorrent").strip().lower()

            if "download_dir" in patch:
                raw_dir = str(patch["download_dir"] if patch["download_dir"] is not None else "").strip()
                if not raw_dir or any(c in raw_dir for c in ("\x00", "\r", "\n")):
                    return {"ok": False, "error": "Download folder cannot be empty."}
                if not re.match(r"^(/|~|[A-Za-z]:[\\/]|\\\\)", raw_dir):
                    return {"ok": False, "error": "Enter a valid folder path (for example /path/to/downloads or C:\\Downloads)."}
                check_part = re.sub(r"^[A-Za-z]:", "", raw_dir)
                if re.search(r'[<>"|?*]', check_part):
                    return {"ok": False, "error": "Download folder contains invalid path characters."}
                expanded_dir = os.path.abspath(os.path.expanduser(raw_dir))
                real_dir = os.path.realpath(expanded_dir)
                state_real = os.path.realpath(CONFIG["STATE_DIR"]) if CONFIG.get("STATE_DIR") else ""
                if os.path.islink(expanded_dir) or _is_unsafe_clear_dir(real_dir, state_real):
                    return {"ok": False, "error": "Download folder cannot be a root, home, app state, or system directory."}
                try:
                    os.makedirs(expanded_dir, exist_ok=True)
                except OSError:
                    return {"ok": False, "error": "Could not access or create that download folder."}
                s["download_dir"] = expanded_dir
                CONFIG["WORK_DIR"] = expanded_dir
                self._last_storage_scan = 0.0

            if "max_parallel" in patch:
                try:
                    s["max_parallel"] = self._parse_strict_int(patch["max_parallel"], 1, 16, "Parallel downloads")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
                self.max_parallel = s["max_parallel"]

            from app.engine.helpers import normalize_size_limit
            for qkey, qlabel in (("max_storage_limit", "Maximum storage limit"), ("daily_data_limit", "Daily data limit")):
                if qkey in patch:
                    try:
                        s[qkey] = normalize_size_limit(patch[qkey], qlabel)
                    except ValueError as exc:
                        return {"ok": False, "error": str(exc)}
            if "min_battery_percent" in patch:
                try:
                    s["min_battery_percent"] = self._parse_strict_int(patch["min_battery_percent"], 0, 20, "Battery pause threshold")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
            if "battery_saver_on_battery" in patch:
                s["battery_saver_on_battery"] = bool(patch["battery_saver_on_battery"])
            for pkey in ("anonymous_mode", "privacy_mask_ip", "privacy_kill_switch", "disable_dht_anon", "disable_lpd_pex_anon", "doh_enabled", "ip_blocklist_enabled"):
                if pkey in patch:
                    nv = bool(patch[pkey])
                    if nv != s.get(pkey):
                        s[pkey] = nv
                        if pkey in ("anonymous_mode", "privacy_mask_ip", "disable_dht_anon", "disable_lpd_pex_anon", "ip_blocklist_enabled"):
                            restart_needed = True
            from app.engine.helpers import normalize_speed_limit
            for key in ("dl_limit", "ul_limit", "dl_ul_limit", "alt_dl_limit", "alt_ul_limit"):
                if key in patch:
                    try:
                        s[key] = normalize_speed_limit(patch[key], key.replace("_", " "))
                    except ValueError as exc:
                        return {"ok": False, "error": str(exc)}

            if "alt_speed_enabled" in patch:
                s["alt_speed_enabled"] = bool(patch["alt_speed_enabled"])
            if "sequential" in patch:
                s["sequential"] = bool(patch["sequential"])
            if "first_last_piece" in patch:
                s["first_last_piece"] = bool(patch["first_last_piece"])
            if "auto_recheck_missing" in patch:
                s["auto_recheck_missing"] = bool(patch["auto_recheck_missing"])
            if "auto_drive" in patch:
                s["auto_drive"] = bool(patch["auto_drive"]) if IN_COLAB else False
            if "seed_ratio" in patch:
                try:
                    raw_sr = patch["seed_ratio"]
                    if isinstance(raw_sr, bool) or raw_sr is None or str(raw_sr).strip() == "":
                        raise ValueError()
                    sr = float(raw_sr)
                    if not math.isfinite(sr) or sr < 0.0 or sr > 100.0:
                        raise ValueError()
                except (TypeError, ValueError):
                    return {"ok": False, "error": "Enter a seed ratio between 0 and 100."}
                s["seed_ratio"] = sr
                restart_needed = True
            if "seed_time" in patch:
                try:
                    s["seed_time"] = self._parse_strict_int(patch["seed_time"], 0, 525600, "Auto-stop seeding")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
                restart_needed = True
            if "bt_port" in patch:
                try:
                    new_port = self._parse_strict_int(patch["bt_port"], 1024, 65535, "BitTorrent port")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
                if new_port != s.get("bt_port"):
                    s["bt_port"] = new_port
                    restart_needed = True
            if "max_peers" in patch:
                raw_mp = str(patch["max_peers"] if patch["max_peers"] is not None else "").strip().lower()
                if raw_mp == "auto":
                    s["max_peers"] = "auto"
                else:
                    try:
                        s["max_peers"] = self._parse_strict_int(raw_mp, 10, 500, "Max peers")
                    except ValueError:
                        return {"ok": False, "error": "Max peers must be auto or a number between 10 and 500."}
            for bkey in ("enable_dht", "enable_pex", "enable_lpd", "require_crypto"):
                if bkey in patch:
                    nv = bool(patch[bkey])
                    if nv != s.get(bkey):
                        s[bkey] = nv
                        restart_needed = True
            if "proxy_url" in patch:
                try:
                    np = self._validate_proxy_url(patch["proxy_url"], "Proxy URL")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
                if np != s.get("proxy_url", ""):
                    s["proxy_url"] = np
                    restart_needed = True
            if "tor_socks5_proxy" in patch:
                try:
                    nt = self._validate_proxy_url(patch["tor_socks5_proxy"], "SOCKS5 proxy")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
                if nt != s.get("tor_socks5_proxy", ""):
                    s["tor_socks5_proxy"] = nt
                    restart_needed = True
            if "net_interface" in patch:
                ni = str(patch["net_interface"] if patch["net_interface"] is not None else "").strip()
                if ni and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:@-]{0,63}", ni):
                    return {"ok": False, "error": "Invalid network interface name (for example eth0, wlan0, wg0)."}
                if ni != s.get("net_interface", ""):
                    s["net_interface"] = ni
                    restart_needed = True
            if "categories" in patch and isinstance(patch["categories"], list):
                cats = []
                for c in patch["categories"]:
                    cs, cerr = _validate_category_name(c)
                    if cerr:
                        return {"ok": False, "error": cerr}
                    cats.append(cs)
                if "Default" not in cats:
                    cats.insert(0, "Default")
                s["categories"] = list(dict.fromkeys(cats))
            if "rss_feeds" in patch:
                if not isinstance(patch["rss_feeds"], list):
                    return {"ok": False, "error": "Invalid RSS feeds list."}
                clean_feeds = []
                for fitem in patch["rss_feeds"][:_MAX_RSS_FEEDS]:
                    if not isinstance(fitem, dict):
                        return {"ok": False, "error": "Invalid RSS feed entry."}
                    furl = str(fitem.get("url") or "").strip()
                    if not is_safe_http_url(furl, allow_schemes=frozenset({"http", "https"}), block_private=True):
                        return {"ok": False, "error": "RSS feed URL must be a valid public http:// or https:// URL."}
                    fcat, fcat_err = _validate_category_name(fitem.get("category", "Default"))
                    if fcat_err:
                        return {"ok": False, "error": fcat_err}
                    fpat = strip_control_chars(fitem.get("pattern", ""), max_len=200).strip()
                    if fpat:
                        try:
                            re.compile(fpat)
                        except re.error:
                            return {"ok": False, "error": "Invalid regex pattern in RSS feed."}
                    clean_feeds.append({
                        "id": re.sub(r"[^a-zA-Z0-9_-]", "", str(fitem.get("id") or ""))[:16] or uuid.uuid4().hex[:8],
                        "name": strip_control_chars(fitem.get("name") or furl, max_len=60).strip() or "Feed",
                        "url": furl,
                        "pattern": fpat,
                        "category": fcat,
                        "enabled": bool(fitem.get("enabled", True)),
                        "last_checked": int(fitem.get("last_checked") or 0),
                        "matched": max(0, int(fitem.get("matched") or 0)),
                    })
                s["rss_feeds"] = clean_feeds
            if "custom_search_urls" in patch:
                if not isinstance(patch["custom_search_urls"], list):
                    return {"ok": False, "error": "Invalid custom search URLs list."}
                clean_cs = []
                for citem in patch["custom_search_urls"][:MAX_CUSTOM_SEARCH_URLS]:
                    if not isinstance(citem, dict):
                        return {"ok": False, "error": "Invalid custom search URL entry."}
                    cu = str(citem.get("url") or "").strip()
                    cn = strip_control_chars(citem.get("name") or "", max_len=60).strip()
                    if not cn or not cu or ("{query}" not in cu and "{q}" not in cu):
                        return {"ok": False, "error": "Each custom search URL needs a name and an http(s) URL containing {query}."}
                    probe_u = cu.replace("{query}", "test").replace("{q}", "test")
                    if not is_safe_http_url(probe_u, allow_schemes=frozenset({"http", "https"}), block_private=True):
                        return {"ok": False, "error": "Custom search URL must be a valid public http:// or https:// URL."}
                    clean_cs.append({
                        "id": re.sub(r"[^a-zA-Z0-9_-]", "", str(citem.get("id") or ""))[:16] or uuid.uuid4().hex[:8],
                        "name": cn,
                        "url": cu,
                    })
                s["custom_search_urls"] = clean_cs
            if "rss_poll_minutes" in patch:
                try:
                    s["rss_poll_minutes"] = self._parse_strict_int(patch["rss_poll_minutes"], 1, 1440, "RSS check interval")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
            if "theme" in patch:
                if patch["theme"] not in ("dark", "light", "system"):
                    return {"ok": False, "error": "Invalid theme."}
                s["theme"] = patch["theme"]

            handled = {
                "download_dir", "max_parallel", "max_storage_limit", "daily_data_limit",
                "min_battery_percent", "battery_saver_on_battery",
                "anonymous_mode", "privacy_mask_ip", "privacy_kill_switch",
                "disable_dht_anon", "disable_lpd_pex_anon", "doh_enabled", "ip_blocklist_enabled",
                "dl_limit", "ul_limit", "dl_ul_limit", "alt_dl_limit", "alt_ul_limit",
                "alt_speed_enabled", "sequential", "first_last_piece", "auto_recheck_missing", "auto_drive",
                "seed_ratio", "seed_time", "bt_port", "max_peers",
                "enable_dht", "enable_pex", "enable_lpd", "require_crypto",
                "proxy_url", "tor_socks5_proxy", "net_interface",
                "categories", "rss_feeds", "rss_poll_minutes", "custom_search_urls", "theme",
            }
            choices = {
                "file_allocation": ("none", "prealloc", "trunc", "falloc"),
                "time_format": ("12h", "24h"),
                "card_detail_level": ("minimal", "balanced", "detailed"),
                "security_protection_level": ("off", "normal", "strict"),
                "save_device_zip_mode": ("multi_only", "always_zip", "never_zip"),
                "zip_compression_level": ("store", "fast", "balanced", "max"),
                "show_save_to_device_btn": ("auto", "always", "never"),
                "default_sort": ("added_desc", "added_asc", "name", "size", "progress"),
                "ui_font": ("editorial", "serif", "sans", "system", "app"),
                "engine_backend": ("libtorrent", "aria2", "auto"),
            }
            ranges = {
                "disk_cache_mb": (16, 256), "max_connections_per_server": (1, 16), "split_count": (1, 64),
                "bt_max_open_files": (16, 2048), "piece_retry_wait": (0, 60), "max_tries": (0, 30),
                "connect_timeout": (3, 120), "tracker_timeout": (3, 120), "lan_port": (1024, 65535),
                "search_rate_limit": (0, 100000), "api_rate_limit": (0, 1000000), "min_seeders_default": (0, 100000),
            }
            eff_backend = str(patch.get("engine_backend") if "engine_backend" in patch else s.get("engine_backend") or "libtorrent").strip().lower()
            eff_mode = str(patch.get("torrent_engine_mode") if "torrent_engine_mode" in patch else s.get("torrent_engine_mode") or "auto").strip().lower()
            eff_anon = bool(patch["anonymous_mode"]) if "anonymous_mode" in patch else bool(s.get("anonymous_mode", False))
            eff_mask = bool(patch["privacy_mask_ip"]) if "privacy_mask_ip" in patch else bool(s.get("privacy_mask_ip", False))
            eff_proxy = str(patch["proxy_url"] if "proxy_url" in patch else s.get("proxy_url", "") or "").strip()
            if eff_mode == "webtorrent" and (eff_anon or eff_mask or eff_proxy):
                return {"ok": False, "error": "WebRTC mode cannot be used with Anonymous mode, IP masking, or a Proxy URL (browsers bypass proxies for WebRTC). Disable privacy/proxy masking or use Normal/Auto mode."}
            if eff_backend == "aria2":
                _aria2_unsupported = ("enable_upnp", "enable_natpmp", "enable_utp", "announce_to_all_trackers", "ip_blocklist_enabled")
                for _uk in _aria2_unsupported:
                    if _uk in patch and bool(patch[_uk]):
                        return {"ok": False, "error": f"{_uk.replace('_', ' ').title()} is only supported by libtorrent (not aria2c)."}
            elif eff_backend == "libtorrent":
                _lt_unsupported = (
                    "file_allocation", "max_connections_per_server", "split_count", "min_split_size",
                    "bt_request_peer_speed_limit", "max_tries", "piece_retry_wait", "tracker_timeout",
                    "optimize_concurrent_downloads", "save_metadata", "check_integrity", "allow_overwrite", "reuse_uri",
                )
                for _uk in _lt_unsupported:
                    if _uk in patch and patch[_uk] != s.get(_uk):
                        return {"ok": False, "error": f"{_uk.replace('_', ' ').title()} is only supported by aria2c (not libtorrent)."}
            for key, val in patch.items():
                if key in handled or key not in DEFAULT_SETTINGS:
                    continue
                dv = DEFAULT_SETTINGS[key]
                try:
                    if key in choices:
                        nv = str(val)
                        if nv not in choices[key]:
                            return {"ok": False, "error": f"Invalid value for {key}."}
                        if key == "security_protection_level":
                            if nv == "off":
                                s["malware_guard"] = False
                            elif nv == "strict":
                                s["malware_guard"] = True
                                s["malware_magic_scan"] = True
                            else:
                                s["malware_guard"] = True
                    elif key in ranges:
                        lo, hi = ranges[key]
                        nv = self._parse_strict_int(val, lo, hi, key.replace("_", " "))
                    elif key in ("min_split_size", "bt_request_peer_speed_limit", "alt_schedule_start", "alt_schedule_end"):
                        nv = str(val if val is not None else "").strip().upper() if key not in ("alt_schedule_start", "alt_schedule_end") else str(val if val is not None else "").strip()
                        if key.startswith("alt_schedule"):
                            m_t = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", nv)
                            if not m_t:
                                return {"ok": False, "error": "Use a valid 24-hour time (HH:MM) for schedule times."}
                            nv = f"{int(m_t.group(1)):02d}:{m_t.group(2)}"
                        elif key == "min_split_size":
                            if not re.fullmatch(r"[1-9]\d{0,3}M", nv) or not 1 <= int(nv[:-1]) <= 1024:
                                return {"ok": False, "error": "Minimum split size must be between 1M and 1024M."}
                        elif key == "bt_request_peer_speed_limit" and nv.lower() == "auto":
                            nv = "auto"
                        elif not re.fullmatch(r"[1-9]\d*[KM]", nv):
                            return {"ok": False, "error": f"Invalid size for {key}: use auto, 200K, 15M, 50M."}
                    elif key == "lan_allowed_ips":
                        raw_ips = str(val if val is not None else "").strip()
                        if not raw_ips:
                            nv = ""
                        else:
                            clean_ips = []
                            for tok in raw_ips.split(","):
                                t = tok.strip()
                                if not t:
                                    return {"ok": False, "error": "Enter comma-separated IP addresses or CIDRs (e.g. 192.168.1.0/24)."}
                                ipaddress.ip_network(t, strict=False)
                                clean_ips.append(t)
                            nv = ",".join(clean_ips)
                    elif key == "blocked_extensions":
                        raw_ext = str(val if val is not None else "").strip()
                        if not raw_ext:
                            nv = ""
                        else:
                            clean_exts = []
                            for tok in raw_ext.split(","):
                                t = tok.strip().lower()
                                if not re.fullmatch(r"\.?[a-z0-9]{1,15}", t):
                                    return {"ok": False, "error": "Flagged extensions must be comma-separated file extensions (e.g. .exe,.bat)."}
                                clean_exts.append(t if t.startswith(".") else "." + t)
                            nv = ",".join(dict.fromkeys(clean_exts))
                    elif key == "auto_cat_rules":
                        if not isinstance(val, list):
                            return {"ok": False, "error": "Invalid automatic category rules."}
                        clean_rules = []
                        for item in val:
                            if not isinstance(item, dict):
                                return {"ok": False, "error": "Invalid automatic category rule."}
                            ext_raw = str(item.get("ext") or "").strip()
                            cat_raw, cat_err = _validate_category_name(item.get("category") or "Default")
                            if cat_err:
                                return {"ok": False, "error": cat_err}
                            if not ext_raw:
                                continue
                            toks = []
                            for tok in ext_raw.split(","):
                                t = tok.strip().lstrip(".").lower()
                                if not re.fullmatch(r"[a-z0-9]{1,15}", t):
                                    return {"ok": False, "error": "Rule extensions must be comma-separated alphanumeric extensions (e.g. mkv,mp4)."}
                                toks.append(t)
                            clean_rules.append({"ext": ",".join(dict.fromkeys(toks)), "category": cat_raw})
                        nv = clean_rules
                    elif key in ("virustotal_api_key", "malwarebazaar_api_key"):
                        raw_key = str(val if val is not None else "").strip()
                        if raw_key == "********":
                            nv = str(s.get(key) or "")
                        elif not raw_key:
                            nv = ""
                        elif len(raw_key) > 256 or any(ord(ch) < 33 or ord(ch) > 126 for ch in raw_key):
                            return {"ok": False, "error": "Enter a valid API key with no spaces or control characters (max 256 chars)."}
                        else:
                            nv = raw_key
                    elif key == "user_agent":
                        raw_ua = str(val if val is not None else "")
                        if any(ord(ch) < 32 for ch in raw_ua):
                            return {"ok": False, "error": "User agent cannot contain control characters."}
                        nv = raw_ua.strip()
                        if not nv or len(nv) > 120 or not re.search(r"[A-Za-z0-9]", nv):
                            return {"ok": False, "error": "Enter a valid user agent (e.g. KYOKO/2.0)."}
                    elif isinstance(dv, bool):
                        nv = bool(val)
                    elif isinstance(dv, int):
                        nv = int(val)
                    elif isinstance(dv, float):
                        nv = float(val)
                    elif isinstance(dv, str):
                        nv = str(val if val is not None else "")
                    elif isinstance(dv, list):
                        if not isinstance(val, list):
                            continue
                        nv = val
                    else:
                        continue
                except (TypeError, ValueError) as exc:
                    return {"ok": False, "error": str(exc) or f"Invalid value for {key}."}
                if nv != s.get(key):
                    s[key] = nv
                    if key in ENGINE_RESTART_KEYS or key in SERVER_RESTART_KEYS:
                        restart_needed = True

            self.settings = s
            self.speed_limit = s["dl_limit"]
            self.ul_limit = s["ul_limit"]
            self.alt_speed_enabled = s["alt_speed_enabled"]
            self.sequential = s["sequential"]
            self.auto_drive = bool(s["auto_drive"]) if IN_COLAB else False
            _mgr_call('save_settings', s)
        try:
            from app.engine.search import configure_search_network
            configure_search_network(s)
        except Exception:
            pass

        new_backend = str(self.settings.get("engine_backend") or "libtorrent").strip().lower()
        backend_changed = new_backend != prev_backend
        if backend_changed:
            from app.engine.aria2 import Aria2Engine
            from app.engine.libtorrent import LibtorrentEngine, is_libtorrent_available
            if isinstance(self.engine, (Aria2Engine, LibtorrentEngine)):
                if new_backend == "libtorrent" and not is_libtorrent_available():
                    with self.lock:
                        self.settings["engine_backend"] = prev_backend
                        _mgr_call('save_settings', self.settings)
                    return {"ok": False, "error": "python-libtorrent is not installed in this environment. Install libtorrent or stay on aria2c."}
                try:
                    self._save_queue()
                except Exception:
                    pass
                try:
                    from app.engine.factory import create_engine
                    new_eng = create_engine(settings=self.settings, auto_install=False)
                    old_eng = self.engine
                    try:
                        old_eng.stop()
                    except Exception:
                        pass
                    new_eng.start(settings=self.settings)
                    self.engine = new_eng
                    try:
                        self._restore_queue()
                    except Exception:
                        pass
                    if set(patch.keys()) == {"engine_backend"}:
                        restart_needed = False
                except Exception as exc:
                    return {"ok": False, "error": f"Failed to switch torrent engine: {exc}"}

        default_mp = "200"
        default_psl = "50M"
        mp_val = self.settings.get("max_peers", "auto")
        psl_val = str(self.settings.get("bt_request_peer_speed_limit", "auto") or "auto").strip()
        self._auto_peer_tier = None
        if str(mp_val).lower() == "auto":
            mp_str = default_mp
        else:
            try:
                mp_str = str(max(10, min(350, int(mp_val))))
            except (TypeError, ValueError):
                mp_str = default_mp
        global_opts = {
            "max-concurrent-downloads": str(self.max_parallel),
            "bt-max-peers": mp_str,
            "bt-request-peer-speed-limit": default_psl if psl_val.lower() == "auto" else psl_val.upper(),
            "all-proxy": effective_proxy_url(self.settings),
        }
        from app.engine.libtorrent import LibtorrentEngine as _LtCls
        if isinstance(self.engine, _LtCls):
            anon_on = bool(self.settings.get("anonymous_mode", False)) or bool(self.settings.get("privacy_mask_ip", False))
            global_opts.update({
                "enable-dht": bool(self.settings.get("enable_dht", True)) and not (anon_on and bool(self.settings.get("disable_dht_anon", True))),
                "enable-lpd": bool(self.settings.get("enable_lpd", True)) and not (anon_on and bool(self.settings.get("disable_lpd_pex_anon", True))),
                "enable-upnp": bool(self.settings.get("enable_upnp", True)) and not anon_on,
                "enable-natpmp": bool(self.settings.get("enable_natpmp", True)) and not anon_on,
                "enable-utp": bool(self.settings.get("enable_utp", True)) and not anon_on and not bool(self.settings.get("privacy_kill_switch", False)) and not bool(effective_proxy_url(self.settings)),
                "announce-to-all-trackers": bool(self.settings.get("announce_to_all_trackers", True)),
                "require-crypto": bool(self.settings.get("require_crypto", False)) or anon_on,
                "disk-cache-mb": int(self.settings.get("disk_cache_mb", 64) or 64),
            })
        try:
            self.engine.rpc("aria2.changeGlobalOption", [global_opts])
        except Exception:
            pass
        if hasattr(self.engine, "auto_recheck_missing"):
            self.engine.auto_recheck_missing = bool(self.settings.get("auto_recheck_missing", True))
        self._apply_active_speed_limits()
        try:
            self._check_battery_power_guard(force=True)
        except Exception:
            pass
        return {"ok": True, "settings": _redact_settings_for_view(self.settings), "restart_needed": restart_needed}

    def set_max_parallel(self, count):
        return self.update_settings({"max_parallel": int(count)})

    def set_speed_limit(self, limit_str):
        return self.update_settings({"dl_limit": str(limit_str or "0")})

    def set_ul_limit(self, limit_str):
        return self.update_settings({"ul_limit": str(limit_str or "0")})

    def toggle_alt_speed(self, enabled=None):
        nxt = (not self.alt_speed_enabled) if enabled is None else bool(enabled)
        return self.update_settings({"alt_speed_enabled": nxt})

    def set_sequential(self, enabled):
        return self.update_settings({"sequential": bool(enabled)})

    def set_auto_drive(self, enabled):
        if not IN_COLAB:
            return {"ok": False, "error": "Google Drive integration is only available in Google Colab.", "synced": 0}
        enabled = bool(enabled)
        res = self.update_settings({"auto_drive": enabled})
        synced = 0
        if enabled and is_drive_mounted():
            synced = self.sync_all_unsynced()["started"]
        res["synced"] = synced
        return res

    def export_settings_json(self):
        return {"ok": True, "config": _redact_settings_for_view(self.settings)}

    def import_settings_json(self, data):
        if not isinstance(data, dict):
            return {"ok": False, "error": "Expected a JSON settings object."}
        res = self.update_settings(data)
        self._log("info", "Imported settings JSON")
        return res

    def _check_bandwidth_schedule(self):
        now = time.time()
        if (now - self._last_sched_check) < 20.0:
            return
        self._last_sched_check = now
        if not self.settings.get("alt_schedule_enabled"):
            return
        start_s = str(self.settings.get("alt_schedule_start") or "09:00")
        end_s = str(self.settings.get("alt_schedule_end") or "23:00")
        try:
            sh, sm = (int(x) for x in start_s.split(":")[:2])
            eh, em = (int(x) for x in end_s.split(":")[:2])
            lt = time.localtime()
            cur = lt.tm_hour * 60 + lt.tm_min
            s_min = sh * 60 + sm
            e_min = eh * 60 + em
            in_window = (s_min <= cur < e_min) if s_min <= e_min else (cur >= s_min or cur < e_min)
            if in_window != self.alt_speed_enabled:
                self.toggle_alt_speed(in_window)
                self._log("info", f"Bandwidth scheduler switched Alt-Speed {'ON' if in_window else 'OFF'}")
        except Exception:
            pass

    def reset_settings(self):
        fresh = reset_settings_to_defaults()
        res = self.update_settings(fresh)
        self._log("info", "Reset settings to defaults")
        return res

