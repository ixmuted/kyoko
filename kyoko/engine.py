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

from .security import scan_path_security, create_safe_zip, get_crypto, encrypt_e2ee_vault, decrypt_e2ee_vault, validate_safe_external_url, panic_wipe_traces
from .config import (
    DEFAULT_SETTINGS, DEFAULT_SHORTCUTS, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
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


# ==============================================================================
# 1. ARIA2C JSON-RPC DAEMON WRAPPER
# ==============================================================================
class Aria2Engine:
    """Manages an isolated, configurable aria2c JSON-RPC daemon."""

    def __init__(self):
        self.proc = None
        self.port = None
        self.secret = uuid.uuid4().hex
        self.endpoint = None
        self._rpc_lock = threading.Lock()
        self._http_conn = None

    def start(self, settings=None, max_parallel=None, speed_limit=None, log_fn=None):
        self.stop()
        ensure_aria2_installed(log_fn=log_fn)
        cfg = dict(settings or load_settings())
        if max_parallel is not None:
            cfg["max_parallel"] = int(max_parallel)
        if speed_limit is not None:
            cfg["dl_limit"] = str(speed_limit)

        self.port = find_free_port()
        self.endpoint = f"http://127.0.0.1:{self.port}/jsonrpc"
        os.makedirs(CONFIG["WORK_DIR"], exist_ok=True)
        os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)

        active_dl = cfg["alt_dl_limit"] if cfg.get("alt_speed_enabled") else cfg.get("dl_limit", "0")
        active_ul = cfg["alt_ul_limit"] if cfg.get("alt_speed_enabled") else cfg.get("ul_limit", "0")
        seed_time = max(0, int(cfg.get("seed_time", 0) or 0))
        seed_ratio = max(0.0, float(cfg.get("seed_ratio", 0.0) or 0.0))
        bt_port = int(cfg.get("bt_port", 6881) or 6881)
        max_peers = max(10, min(500, int(cfg.get("max_peers", 200) or 200)))

        cmd = [
            "aria2c",
            "--enable-rpc=true",
            "--rpc-listen-all=false",
            f"--rpc-listen-port={self.port}",
            f"--rpc-secret={self.secret}",
            "--rpc-max-request-size=32M",
            f"--max-concurrent-downloads={max(1, min(16, int(cfg.get('max_parallel', 4))))}",
            f"--max-overall-download-limit={active_dl or '0'}",
            f"--max-overall-upload-limit={active_ul or '0'}",
            f"--max-connection-per-server={max(1, min(16, int(cfg.get('max_connections_per_server', 16) or 16)))}",
            f"--split={max(1, min(64, int(cfg.get('split_count', 16) or 16)))}",
            f"--min-split-size={cfg.get('min_split_size') or '1M'}",
            f"--listen-port={bt_port}",
            f"--bt-max-peers={max_peers}",
            f"--bt-max-open-files={max(16, min(2048, int(cfg.get('bt_max_open_files', 256) or 256)))}",
            f"--disk-cache={max(16, min(256, int(cfg.get('disk_cache_mb', 64) or 64)))}M",
            f"--optimize-concurrent-downloads={'true' if cfg.get('optimize_concurrent_downloads', True) else 'false'}",
            "--async-dns=true",
            "--enable-mmap=false",
            f"--bt-request-peer-speed-limit={cfg.get('bt_request_peer_speed_limit') or '200K'}",
            f"--bt-tracker-connect-timeout={max(3, min(120, int(cfg.get('tracker_timeout', 15) or 15)))}",
            f"--bt-tracker-timeout={max(3, min(120, int(cfg.get('tracker_timeout', 15) or 15)))}",
            "--bt-min-crypto-level=arc4",
            f"--bt-require-crypto={'true' if cfg.get('require_crypto') else 'false'}",
            f"--enable-dht={'true' if cfg.get('enable_dht', True) else 'false'}",
            f"--enable-dht6={'true' if (cfg.get('enable_dht', True) and cfg.get('enable_dht6', True)) else 'false'}",
            f"--bt-enable-lpd={'true' if cfg.get('enable_lpd', True) else 'false'}",
            f"--enable-peer-exchange={'true' if cfg.get('enable_pex', True) else 'false'}",
            "--follow-torrent=true",
            f"--bt-save-metadata={'true' if cfg.get('save_metadata', True) else 'false'}",
            "--rpc-save-upload-metadata=true",
            f"--seed-time={seed_time}",
            f"--seed-ratio={seed_ratio:.2f}",
            "--bt-detach-seed-only=true",
            f"--file-allocation={cfg.get('file_allocation') if cfg.get('file_allocation') in ('none', 'prealloc', 'trunc', 'falloc') else 'trunc'}",
            "--continue=true",
            f"--allow-overwrite={'true' if cfg.get('allow_overwrite', True) else 'false'}",
            "--auto-file-renaming=false",
            f"--bt-stop-timeout={CONFIG['STALL_TIMEOUT_SEC']}",
            "--console-log-level=error",
        ]
        cmd.append(f"--max-tries={max(0, min(30, int(cfg.get('max_tries', 8) or 0)))}")
        cmd.append(f"--retry-wait={max(0, min(60, int(cfg.get('piece_retry_wait', 2) or 0)))}")
        cmd.append(f"--connect-timeout={max(3, min(120, int(cfg.get('connect_timeout', 15) or 15)))}")
        cmd.append(f"--reuse-uri={'true' if cfg.get('reuse_uri', True) else 'false'}")
        cmd.append(f"--check-integrity={'true' if cfg.get('check_integrity') else 'false'}")
        if cfg.get("user_agent"):
            cmd.append(f"--user-agent={str(cfg['user_agent'])[:120]}")
        if cfg.get("first_last_piece"):
            cmd.append("--bt-prioritize-piece=head=2M,tail=2M")
        if cfg.get("proxy_url"):
            cmd.append(f"--all-proxy={cfg['proxy_url'].strip()}")
        if cfg.get("net_interface"):
            cmd.append(f"--interface={cfg['net_interface'].strip()}")

        self.proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        for _ in range(35):
            try:
                self.rpc("aria2.getVersion")
                return
            except Exception:
                time.sleep(0.15)
        raise RuntimeError("aria2c JSON-RPC daemon failed to initialize.")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.rpc("aria2.forceShutdown")
                self.proc.wait(timeout=3)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
        if self._http_conn is not None:
            try:
                self._http_conn.close()
            except Exception:
                pass
            self._http_conn = None
        self.proc = None

    def _send_jsonrpc(self, data):
        with self._rpc_lock:
            last_err = None
            for attempt in range(2):
                try:
                    if self._http_conn is None:
                        self._http_conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
                    self._http_conn.request(
                        "POST",
                        "/jsonrpc",
                        body=data,
                        headers={"Content-Type": "application/json", "Connection": "keep-alive"},
                    )
                    resp = self._http_conn.getresponse()
                    raw = resp.read().decode("utf-8", errors="ignore")
                    if resp.status >= 400:
                        try:
                            msg = json.loads(raw).get("error", {}).get("message", f"HTTP {resp.status}")
                        except Exception:
                            msg = f"HTTP {resp.status}"
                        raise RuntimeError(msg)
                    body = json.loads(raw)
                    if "error" in body:
                        raise RuntimeError(body["error"].get("message", "RPC error"))
                    return body["result"]
                except RuntimeError:
                    raise
                except Exception as e:
                    last_err = e
                    try:
                        if self._http_conn is not None:
                            self._http_conn.close()
                    except Exception:
                        pass
                    self._http_conn = None
            raise RuntimeError(str(last_err or "RPC connection failed"))

    def rpc(self, method, params=None):
        payload = {
            "jsonrpc": "2.0",
            "id": uuid.uuid4().hex[:8],
            "method": method,
            "params": [f"token:{self.secret}"] + (params or []),
        }
        return self._send_jsonrpc(json.dumps(payload, separators=(",", ":")).encode("utf-8"))

    def multicall(self, calls):
        """Execute multiple aria2 JSON-RPC calls in a single HTTP/1.1 round-trip."""
        if not calls:
            return []
        batch = [
            {"methodName": m, "params": [f"token:{self.secret}"] + (p or [])}
            for m, p in calls
        ]
        payload = {
            "jsonrpc": "2.0",
            "id": uuid.uuid4().hex[:8],
            "method": "system.multicall",
            "params": [batch],
        }
        res = self._send_jsonrpc(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        out = []
        for item in res:
            if isinstance(item, list) and item:
                out.append(item[0])
            else:
                out.append(None)
        return out


# ==============================================================================
# 2. PARALLEL TORRENT MANAGER (PERSISTENT QUEUE + ADVANCED TRANSFER ENGINE)
# ==============================================================================
# Settings baked into the aria2c command line / HTTP listener at launch.
ENGINE_RESTART_KEYS = {
    "disk_cache_mb", "file_allocation", "max_connections_per_server", "split_count", "min_split_size",
    "bt_max_open_files", "bt_request_peer_speed_limit", "piece_retry_wait", "max_tries", "connect_timeout",
    "tracker_timeout", "user_agent", "optimize_concurrent_downloads", "save_metadata", "check_integrity",
    "allow_overwrite", "reuse_uri", "enable_dht6",
}
SERVER_RESTART_KEYS = {"lan_enabled", "lan_port"}


def _regex_or_words(query):
    """Always-on search matcher: valid regex matches as regex, otherwise (or additionally) every word must appear."""
    q = str(query or "").strip()
    if not q:
        return lambda text: True
    try:
        rx = re.compile(q, re.IGNORECASE)
    except re.error:
        rx = None
    toks = [t for t in re.split(r"[\s._\-/]+", q.lower()) if t]

    def _m(text):
        t = str(text or "")
        if rx is not None and rx.search(t):
            return True
        low = t.lower()
        return all(k in low for k in toks)
    return _m


def _plain_query(q):
    """Strip regex metacharacters so remote indexes get a plain keyword query."""
    return re.sub(r"\s+", " ", re.sub(r"[\\^$.*+?()\[\]{}|]", " ", str(q or ""))).strip() or str(q or "")


class ParallelTorrentManager:
    """
    Coordinates concurrent aria2c downloads with persistent state, categories,
    tags, selective file picking, per-torrent limits, alt-speed mode, tracker/peer
    inspection, RSS auto-downloader, torrent search, Google Drive sync, and Zip64.
    """

    def __init__(self, engine, trackers, settings=None):
        self.engine = engine
        self.trackers = trackers
        self.trackers_csv = ",".join(trackers)
        self.settings = dict(settings or load_settings())

        self.max_parallel = int(self.settings.get("max_parallel", 4))
        self.speed_limit = str(self.settings.get("dl_limit", "0"))
        self.ul_limit = str(self.settings.get("ul_limit", "0"))
        self.alt_speed_enabled = bool(self.settings.get("alt_speed_enabled", False))
        self.sequential = bool(self.settings.get("sequential", False))
        self.auto_drive = bool(self.settings.get("auto_drive", False))

        self.lock = threading.RLock()
        self.jobs = OrderedDict()
        self.speed_history = deque(maxlen=60)
        self.ul_history = deque(maxlen=60)
        self.peak_agg_speed = 0
        self.stop_event = threading.Event()
        self.io_pool = ThreadPoolExecutor(max_workers=CONFIG["MAX_IO_WORKERS"])
        self._last_queue_save = 0.0
        self._rss_seen = set()
        self._last_rss_poll = 0.0
        self._last_sched_check = 0.0
        self.logs = deque(maxlen=200)
        self.history = load_history()
        self._storage_used = 0
        self._last_storage_scan = 0.0
        self._search_cache = {}
        self._log("info", "KYOKO engine initialized")

        self._restore_queue()

        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()

    def shutdown(self):
        self.stop_event.set()
        self._persist_queue(force=True)
        self.io_pool.shutdown(wait=False)

    # --------------------------------------------------------------------------
    # QUEUE PERSISTENCE
    # --------------------------------------------------------------------------
    def _persist_queue(self, force=False):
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
                        "dedupe_key": j.get("dedupe_key") or "",
                        "job_dir": j.get("job_dir") or "",
                        "name": j.get("name") or "",
                        "category": j.get("category") or "Default",
                        "tags": list(j.get("tags") or []),
                        "status": j.get("status") or "queued",
                        "dl_limit": j.get("dl_limit") or "0",
                        "ul_limit": j.get("ul_limit") or "0",
                        "sequential": bool(j.get("sequential", False)),
                        "drive_path": j.get("drive_path"),
                        "zip_path": j.get("zip_path"),
                        "created_at": j.get("created_at", now),
                    })
            tmp = CONFIG["QUEUE_FILE"] + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh, indent=2)
            os.replace(tmp, CONFIG["QUEUE_FILE"])
        except Exception:
            pass

    def _restore_queue(self):
        if not os.path.isfile(CONFIG["QUEUE_FILE"]):
            return
        try:
            with open(CONFIG["QUEUE_FILE"], "r", encoding="utf-8") as fh:
                saved = json.load(fh)
            if not isinstance(saved, list):
                return
        except Exception:
            return

        for rec in saved:
            jid = rec.get("id") or uuid.uuid4().hex[:8]
            jdir = rec.get("job_dir") or os.path.join(CONFIG["WORK_DIR"], f"job_{jid}")
            st = rec.get("status", "complete")
            src_uri = rec.get("source_uri") or ""
            cat = rec.get("category") or "Default"
            tags = list(rec.get("tags") or [])

            if st == "complete" and os.path.isdir(jdir):
                files_list = list_job_files(jdir)
                if not files_list:
                    continue
                total_b = sum(f["size"] for f in files_list)
                self.jobs[jid] = {
                    "id": jid,
                    "gid": None,
                    "source_uri": src_uri,
                    "dedupe_key": rec.get("dedupe_key") or f"restored:{jid}",
                    "job_dir": jdir,
                    "name": rec.get("name") or os.path.basename(files_list[0]["rel"]),
                    "category": self._auto_category_for(label, cat),
                    "tags": tags,
                    "status": "complete",
                    "done_bytes": total_b,
                    "total_bytes": total_b,
                    "pct": 100.0,
                    "dl_speed": 0,
                    "ul_speed": 0,
                    "dl_limit": rec.get("dl_limit", "0"),
                    "ul_limit": rec.get("ul_limit", "0"),
                    "sequential": bool(rec.get("sequential", False)),
                    "peers": 0,
                    "seeders": 0,
                    "ratio": 0.0,
                    "eta": 0,
                    "indeterminate": False,
                    "disk_checked": True,
                    "files": files_list,
                    "zip_path": rec.get("zip_path") if (rec.get("zip_path") and os.path.isfile(rec.get("zip_path"))) else None,
                    "zip_just_ready": False,
                    "drive_path": rec.get("drive_path"),
                    "note": f"Restored from session ({fmt_bytes(total_b)})",
                    "note_level": "ok",
                    "io_cancel": threading.Event(),
                    "created_at": rec.get("created_at", time.time()),
                }
            elif st in ("resolving", "downloading", "queued", "paused") and src_uri:
                os.makedirs(jdir, exist_ok=True)
                opts = {"dir": jdir, "bt-tracker": self.trackers_csv}
                if rec.get("sequential"):
                    opts["bt-prioritize-piece"] = "head=5M,tail=5M"
                if rec.get("dl_limit") and rec["dl_limit"] != "0":
                    opts["max-download-limit"] = rec["dl_limit"]
                if rec.get("ul_limit") and rec["ul_limit"] != "0":
                    opts["max-upload-limit"] = rec["ul_limit"]
                if st == "paused":
                    opts["pause"] = "true"
                try:
                    gid = self.engine.rpc("aria2.addUri", [[src_uri], opts])
                except Exception:
                    continue
                self.jobs[jid] = {
                    "id": jid,
                    "gid": gid,
                    "source_uri": src_uri,
                    "dedupe_key": rec.get("dedupe_key") or f"restored:{jid}",
                    "job_dir": jdir,
                    "name": rec.get("name") or "Restored Torrent",
                    "category": cat,
                    "tags": tags,
                    "status": "paused" if st == "paused" else "resolving",
                    "done_bytes": 0,
                    "total_bytes": 0,
                    "pct": 0.0,
                    "dl_speed": 0,
                    "ul_speed": 0,
                    "dl_limit": rec.get("dl_limit", "0"),
                    "ul_limit": rec.get("ul_limit", "0"),
                    "sequential": bool(rec.get("sequential", False)),
                    "peers": 0,
                    "seeders": 0,
                    "ratio": 0.0,
                    "eta": None,
                    "indeterminate": st != "paused",
                    "disk_checked": False,
                    "files": [],
                    "zip_path": None,
                    "zip_just_ready": False,
                    "drive_path": None,
                    "note": "Resuming from saved session...",
                    "note_level": "info",
                    "io_cancel": threading.Event(),
                    "created_at": rec.get("created_at", time.time()),
                }

    # --------------------------------------------------------------------------
    # SETTINGS & GLOBAL CONTROLS
    # --------------------------------------------------------------------------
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

    def update_settings(self, patch):
        """Validate, persist, and live-apply settings from /settings."""
        if not isinstance(patch, dict):
            return {"ok": False, "error": "Invalid settings payload."}

        restart_needed = False
        with self.lock:
            s = dict(self.settings)

            if "download_dir" in patch and str(patch["download_dir"]).strip():
                new_dir = os.path.abspath(os.path.expanduser(str(patch["download_dir"]).strip()))
                os.makedirs(new_dir, exist_ok=True)
                s["download_dir"] = new_dir
                CONFIG["WORK_DIR"] = new_dir

            if "max_parallel" in patch:
                s["max_parallel"] = max(1, min(16, int(patch["max_parallel"])))
                self.max_parallel = s["max_parallel"]

            for key in ("dl_limit", "ul_limit", "alt_dl_limit", "alt_ul_limit"):
                if key in patch:
                    val = str(patch[key] or "0").strip().upper()
                    if not re.fullmatch(r"(0|\d+[KM])", val):
                        return {"ok": False, "error": f"Invalid speed value for {key}: use 0, 512K, 2M, 10M."}
                    s[key] = val

            if "alt_speed_enabled" in patch:
                s["alt_speed_enabled"] = bool(patch["alt_speed_enabled"])
            if "sequential" in patch:
                s["sequential"] = bool(patch["sequential"])
            if "first_last_piece" in patch:
                s["first_last_piece"] = bool(patch["first_last_piece"])
            if "auto_drive" in patch:
                s["auto_drive"] = bool(patch["auto_drive"])
            if "seed_ratio" in patch:
                s["seed_ratio"] = max(0.0, min(100.0, float(patch["seed_ratio"] or 0.0)))
                restart_needed = True
            if "seed_time" in patch:
                s["seed_time"] = max(0, min(525600, int(patch["seed_time"] or 0)))
                restart_needed = True
            if "bt_port" in patch:
                new_port = max(1024, min(65535, int(patch["bt_port"] or 6881)))
                if new_port != s.get("bt_port"):
                    s["bt_port"] = new_port
                    restart_needed = True
            if "max_peers" in patch:
                s["max_peers"] = max(10, min(500, int(patch["max_peers"] or 200)))
            for bkey in ("enable_dht", "enable_pex", "enable_lpd", "require_crypto"):
                if bkey in patch:
                    nv = bool(patch[bkey])
                    if nv != s.get(bkey):
                        s[bkey] = nv
                        restart_needed = True
            if "proxy_url" in patch:
                np = str(patch["proxy_url"] or "").strip()
                if np != s.get("proxy_url", ""):
                    s["proxy_url"] = np
            if "net_interface" in patch:
                ni = str(patch["net_interface"] or "").strip()
                if ni != s.get("net_interface", ""):
                    s["net_interface"] = ni
                    restart_needed = True
            if "categories" in patch and isinstance(patch["categories"], list):
                cats = [str(c).strip() for c in patch["categories"] if str(c).strip()]
                if "Default" not in cats:
                    cats.insert(0, "Default")
                s["categories"] = list(dict.fromkeys(cats))
            if "rss_feeds" in patch and isinstance(patch["rss_feeds"], list):
                s["rss_feeds"] = patch["rss_feeds"]
            if "rss_poll_minutes" in patch:
                s["rss_poll_minutes"] = max(1, min(1440, int(patch["rss_poll_minutes"] or 15)))
            if "theme" in patch and patch["theme"] in ("dark", "light", "system"):
                s["theme"] = patch["theme"]

            # Every remaining known setting is validated against its default's type and persisted.
            handled = {
                "download_dir", "max_parallel", "dl_limit", "ul_limit", "alt_dl_limit", "alt_ul_limit",
                "alt_speed_enabled", "sequential", "first_last_piece", "auto_drive", "seed_ratio", "seed_time",
                "bt_port", "max_peers", "enable_dht", "enable_pex", "enable_lpd", "require_crypto", "proxy_url",
                "net_interface", "categories", "rss_feeds", "rss_poll_minutes", "theme",
            }
            choices = {
                "file_allocation": ("none", "prealloc", "trunc", "falloc"),
                "time_format": ("12h", "24h"),
                "card_detail_level": ("minimal", "balanced", "detailed"),
                "save_device_zip_mode": ("multi_only", "always_zip", "never_zip"),
                "zip_compression_level": ("store", "fast", "balanced", "max"),
                "show_save_to_device_btn": ("auto", "always", "never"),
                "default_sort": ("added_desc", "added_asc", "name", "size", "progress"),
            }
            ranges = {
                "disk_cache_mb": (16, 256), "max_connections_per_server": (1, 16), "split_count": (1, 64),
                "bt_max_open_files": (16, 2048), "piece_retry_wait": (0, 60), "max_tries": (0, 30),
                "connect_timeout": (3, 120), "tracker_timeout": (3, 120), "lan_port": (1024, 65535),
                "search_rate_limit": (0, 100000), "api_rate_limit": (0, 1000000), "min_seeders_default": (0, 100000),
            }
            for key, val in patch.items():
                if key in handled or key not in DEFAULT_SETTINGS:
                    continue
                dv = DEFAULT_SETTINGS[key]
                try:
                    if key in choices:
                        nv = str(val)
                        if nv not in choices[key]:
                            return {"ok": False, "error": f"Invalid value for {key}."}
                    elif key in ranges:
                        lo, hi = ranges[key]
                        nv = max(lo, min(hi, int(val)))
                    elif key in ("min_split_size", "bt_request_peer_speed_limit", "alt_schedule_start", "alt_schedule_end"):
                        nv = str(val).strip().upper() if key != "alt_schedule_start" and key != "alt_schedule_end" else str(val).strip()
                        if key.startswith("alt_schedule"):
                            if not re.fullmatch(r"\d{1,2}:\d{2}", nv):
                                return {"ok": False, "error": "Use HH:MM for schedule times."}
                        elif key == "min_split_size":
                            if not re.fullmatch(r"\d{1,4}M", nv) or not 1 <= int(nv[:-1]) <= 1024:
                                return {"ok": False, "error": "Minimum split size must be between 1M and 1024M."}
                        elif not re.fullmatch(r"\d+[KM]", nv):
                            return {"ok": False, "error": f"Invalid size for {key}: use 200K, 1M, 10M."}
                    elif key == "user_agent":
                        nv = re.sub(r"[\r\n]+", " ", str(val)).strip()[:120] or dv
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
                except (TypeError, ValueError):
                    return {"ok": False, "error": f"Invalid value for {key}."}
                if nv != s.get(key):
                    s[key] = nv
                    if key in ENGINE_RESTART_KEYS or key in SERVER_RESTART_KEYS:
                        restart_needed = True

            self.settings = s
            self.speed_limit = s["dl_limit"]
            self.ul_limit = s["ul_limit"]
            self.alt_speed_enabled = s["alt_speed_enabled"]
            self.sequential = s["sequential"]
            self.auto_drive = s["auto_drive"]
            save_settings(s)

        # Apply live aria2 global options
        global_opts = {
            "max-concurrent-downloads": str(self.max_parallel),
            "bt-max-peers": str(self.settings["max_peers"]),
            "all-proxy": self.settings.get("proxy_url", ""),
        }
        try:
            self.engine.rpc("aria2.changeGlobalOption", [global_opts])
        except Exception:
            pass
        self._apply_active_speed_limits()
        return {"ok": True, "settings": dict(self.settings), "restart_needed": restart_needed}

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
        enabled = bool(enabled)
        res = self.update_settings({"auto_drive": enabled})
        synced = 0
        if enabled and is_drive_mounted():
            synced = self.sync_all_unsynced()["started"]
        res["synced"] = synced
        return res

    # --------------------------------------------------------------------------
    # ADDING & MANAGING TORRENTS
    # --------------------------------------------------------------------------
    def add_batch(self, raw_text="", uploaded_files=None, auto_drive=None, category="Default", tags=None, start_paused=False):
        if self.settings.get("privacy_mask_ip") and self.settings.get("privacy_kill_switch"):
            proxy_val = str(self.settings.get("tor_socks5_proxy") or "").strip()
            if not proxy_val:
                return {"ok": False, "added": 0, "error": "Proxy Kill-Switch active: configure a VPN/Tor SOCKS5 proxy URL in Settings before starting transfers."}
            try:
                import socket as _sock
                p_parsed = urllib.parse.urlparse(proxy_val if "://" in proxy_val else "socks5://" + proxy_val)
                p_host = p_parsed.hostname or ""
                p_port = p_parsed.port or 9050
                if not p_host:
                    return {"ok": False, "added": 0, "error": "Proxy Kill-Switch active: invalid proxy hostname."}
                with _sock.create_connection((p_host, p_port), timeout=1.5):
                    pass
            except Exception:
                return {"ok": False, "added": 0, "error": f"Proxy Kill-Switch blocked transfer: proxy {proxy_val} is unreachable."}
        """Queue magnets, info hashes, URLs, or .torrent files with deduplication."""
        uploaded_files = uploaded_files or []
        parsed_text, invalid_tokens = parse_batch_text_inputs(raw_text)

        items = list(parsed_text)
        seen_batch = {it[3] for it in items}
        for uf in uploaded_files:
            try:
                raw_b64 = uf.get("b64", "")
                if "," in raw_b64:
                    raw_b64 = raw_b64.split(",", 1)[1]
                raw_bytes = base64.b64decode(raw_b64)
                key = f"file:{hashlib.sha256(raw_bytes).hexdigest()}"
                if key not in seen_batch:
                    seen_batch.add(key)
                    items.append(("torrent_bytes", raw_bytes, uf.get("name", "uploaded.torrent"), key))
            except Exception:
                invalid_tokens.append(uf.get("name", "invalid.torrent"))

        if not items:
            err = "Provide at least one magnet URI, info hash, .torrent URL, or .torrent file."
            if invalid_tokens:
                err = f"Unrecognized input: {', '.join(invalid_tokens[:3])}"
            return {"ok": False, "error": err}

        if auto_drive is not None:
            with self.lock:
                self.auto_drive = bool(auto_drive)

        clean_cat = str(category or "Default").strip() or "Default"
        clean_tags = [str(t).strip() for t in (tags or []) if str(t).strip()]

        with self.lock:
            existing_keys = {
                j.get("dedupe_key")
                for j in self.jobs.values()
                if j.get("dedupe_key") and j["status"] != "error"
            }
            seq_mode = self.sequential or bool(self.settings.get("first_last_piece"))

        hist_dedupe_map = {}
        if self.settings.get("dedupe_downloads", True):
            for _he in (load_history() or []):
                _hmag = _he.get("magnet") or ""
                _hkey = canonical_uri_key(_hmag) if _hmag else ""
                _hpath = _he.get("save_path") or ""
                if _hkey and _hpath and os.path.exists(_hpath):
                    hist_dedupe_map[_hkey] = (_he.get("name") or os.path.basename(_hpath), _hpath)

        added = 0
        duplicates = []
        errors = []

        for kind, payload, label, dkey in items:
            if dkey in hist_dedupe_map and self.settings.get("dedupe_downloads", True):
                ex_name, ex_path = hist_dedupe_map[dkey]
                duplicates.append(f"{ex_name} (already on disk: {ex_path})")
                continue
            if dkey in existing_keys:
                duplicates.append(label)
                continue

            job_id = uuid.uuid4().hex[:8]
            job_dir = os.path.join(CONFIG["WORK_DIR"], f"job_{job_id}")
            os.makedirs(job_dir, exist_ok=True)
            opts = {"dir": job_dir, "bt-tracker": self.trackers_csv}
            if seq_mode:
                opts["bt-prioritize-piece"] = "head=5M,tail=5M"
            if start_paused:
                opts["pause"] = "true"

            try:
                if kind == "uri":
                    gid = self.engine.rpc("aria2.addUri", [[payload], opts])
                    src_uri = payload
                else:
                    b64 = base64.b64encode(payload).decode("ascii")
                    gid = self.engine.rpc("aria2.addTorrent", [b64, [], opts])
                    src_uri = ""
            except Exception as e:
                shutil.rmtree(job_dir, ignore_errors=True)
                errors.append(f"{label}: {e}")
                continue

            job = {
                "id": job_id,
                "gid": gid,
                "source_uri": src_uri,
                "dedupe_key": dkey,
                "job_dir": job_dir,
                "name": label,
                "category": clean_cat,
                "tags": list(clean_tags),
                "status": "paused" if start_paused else "resolving",
                "done_bytes": 0,
                "total_bytes": 0,
                "pct": 0.0,
                "dl_speed": 0,
                "ul_speed": 0,
                "dl_limit": "0",
                "ul_limit": "0",
                "sequential": seq_mode,
                "peers": 0,
                "seeders": 0,
                "ratio": 0.0,
                "eta": None,
                "indeterminate": not start_paused,
                "disk_checked": False,
                "files": [],
                "zip_path": None,
                "zip_just_ready": False,
                "drive_path": None,
                "note": "Paused on add." if start_paused else "Connecting to DHT and trackers...",
                "note_level": "warn" if start_paused else "info",
                "io_cancel": threading.Event(),
                "created_at": time.time(),
            }
            with self.lock:
                self.jobs[job_id] = job
                existing_keys.add(dkey)
            added += 1

        if added:
            self._persist_queue(force=True)

        warn_parts = []
        if duplicates:
            warn_parts.append(f"Skipped {len(duplicates)} duplicate(s)")
        if invalid_tokens:
            warn_parts.append(f"Skipped invalid input: {', '.join(invalid_tokens[:2])}")
        if errors:
            warn_parts.append("; ".join(errors[:2]))

        return {
            "ok": added > 0,
            "added": added,
            "duplicates": len(duplicates),
            "warning": " | ".join(warn_parts) if warn_parts else None,
            "error": None if added > 0 else (" | ".join(warn_parts) or "Could not queue torrent."),
        }

    # --------------------------------------------------------------------------
    # TORRENT INSPECTOR: FILES, PEERS, TRACKERS, PER-JOB LIMITS, PRIORITY
    # --------------------------------------------------------------------------
    def get_job_details(self, job_id):
        """Return live aria2 file list (for selective picking), connected peers, and trackers."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            gid = job.get("gid")
            base_info = {
                "id": job["id"],
                "name": job["name"],
                "status": job["status"],
                "category": job.get("category", "Default"),
                "tags": list(job.get("tags") or []),
                "dl_limit": job.get("dl_limit", "0"),
                "ul_limit": job.get("ul_limit", "0"),
                "sequential": bool(job.get("sequential", False)),
                "source_uri": job.get("source_uri") or "",
                "job_dir": job.get("job_dir") or "",
            }

        files_out = []
        peers_out = []
        trackers_out = []

        if gid:
            try:
                afiles = self.engine.rpc("aria2.getFiles", [gid]) or []
                for f in afiles:
                    length = int(f.get("length", 0))
                    done = int(f.get("completedLength", 0))
                    full_p = f.get("path", "")
                    rel = os.path.relpath(full_p, base_info["job_dir"]) if (full_p and base_info["job_dir"]) else os.path.basename(full_p)
                    files_out.append({
                        "index": int(f.get("index", 1)),
                        "rel": rel,
                        "full": full_p,
                        "size": length,
                        "done": done,
                        "pct": round((done / length * 100.0), 1) if length > 0 else 0.0,
                        "selected": str(f.get("selected", "true")).lower() == "true",
                    })
            except Exception:
                pass

            try:
                apeers = self.engine.rpc("aria2.getPeers", [gid]) or []
                for p in apeers[:60]:
                    peers_out.append({
                        "ip": p.get("ip", ""),
                        "port": p.get("port", ""),
                        "dl_speed": int(p.get("downloadSpeed", 0)),
                        "ul_speed": int(p.get("uploadSpeed", 0)),
                        "seeder": str(p.get("seeder", "false")).lower() == "true",
                    })
            except Exception:
                pass

            try:
                st = self.engine.rpc("aria2.tellStatus", [gid]) or {}
                bt = st.get("bittorrent") or {}
                for tier in bt.get("announceList") or []:
                    for tr in tier:
                        if tr not in trackers_out:
                            trackers_out.append(tr)
            except Exception:
                pass

        if not files_out:
            with self.lock:
                job = self.jobs.get(job_id)
                if job and job.get("files"):
                    for idx, f in enumerate(job["files"], 1):
                        files_out.append({
                            "index": idx,
                            "rel": f["rel"],
                            "full": f["full"],
                            "size": f["size"],
                            "done": f["size"],
                            "pct": 100.0,
                            "selected": True,
                        })

        pieces_map = []
        num_pieces = 0
        piece_length = 0
        source_uri = ""
        with self.lock:
            jref = self.jobs.get(job_id)
            if jref:
                source_uri = jref.get("source_uri") or ""
                base_info["seed_ratio"] = jref.get("seed_ratio", 0.0)
                base_info["seed_time"] = jref.get("seed_time", 0)
                base_info["job_dir"] = jref.get("job_dir", "")
                base_info["source_uri"] = source_uri
        if gid:
            try:
                st_p = self.engine.rpc("aria2.tellStatus", [gid, ["bitfield", "numPieces", "pieceLength"]]) or {}
                bf = st_p.get("bitfield") or ""
                num_pieces = int(st_p.get("numPieces", 0) or 0)
                piece_length = int(st_p.get("pieceLength", 0) or 0)
                if bf and num_pieces > 0:
                    bits = []
                    for ch in bf:
                        v = int(ch, 16)
                        bits.extend([(v >> 3) & 1, (v >> 2) & 1, (v >> 1) & 1, v & 1])
                    bits = bits[:num_pieces]
                    buckets = min(120, num_pieces)
                    for bi in range(buckets):
                        s = int(bi * num_pieces / buckets)
                        e = max(s + 1, int((bi + 1) * num_pieces / buckets))
                        seg = bits[s:e]
                        pieces_map.append(round(sum(seg) / len(seg), 2) if seg else 0.0)
            except Exception:
                pass
        elif base_info.get("status") == "complete":
            pieces_map = [1.0] * 60

        return {
            "ok": True,
            "job": base_info,
            "files": files_out,
            "peers": peers_out,
            "trackers": trackers_out,
            "pieces": pieces_map,
            "num_pieces": num_pieces,
            "piece_length": piece_length,
        }

    def select_files(self, job_id, indices):
        """Select specific 1-based file indices to download inside a torrent."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("gid"):
                return {"ok": False, "error": "Active torrent required for file selection."}
            gid = job["gid"]

        clean = sorted({int(i) for i in (indices or []) if int(i) >= 1})
        if not clean:
            return {"ok": False, "error": "Select at least one file."}
        spec = ",".join(str(i) for i in clean)
        try:
            self.engine.rpc("aria2.changeOption", [gid, {"select-file": spec}])
            return {"ok": True, "selected": clean}
        except Exception as e:
            return {"ok": False, "error": str(e)}


    def _log(self, level, message):
        self.logs.append({
            "ts": time.strftime("%H:%M:%S"),
            "level": str(level or "info"),
            "msg": str(message or ""),
        })

    def _record_history(self, job, event="added"):
        try:
            jid = job.get("id") or uuid.uuid4().hex[:8]
            entry = {
                "id": jid,
                "name": job.get("name") or "Unknown",
                "category": job.get("category") or "Default",
                "tags": list(job.get("tags") or []),
                "status": event,
                "size": int(job.get("total_bytes") or job.get("done_bytes") or 0),
                "source_uri": job.get("source_uri") or "",
                "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "ts": time.time(),
            }
            with self.lock:
                self.history = [h for h in self.history if h.get("id") != jid]
                self.history.insert(0, entry)
                self.history = self.history[:500]
            save_history(self.history)
        except Exception:
            pass

    def get_history(self, query="", category="all", status="all", page=1, page_size=15, use_regex=False):
        q_raw = str(query or "").strip()
        match = _regex_or_words(q_raw)
        cat = str(category or "all")
        st = str(status or "all")
        pg = max(1, int(page or 1))
        ps = max(5, min(100, int(page_size or 15)))
        with self.lock:
            items = list(self.history)
        filtered = []
        for it in items:
            if cat != "all" and (it.get("category") or "Default") != cat:
                continue
            if st != "all" and (it.get("status") or "") != st:
                continue
            hay = f"{it.get('name') or ''} {it.get('category') or ''}"
            if q_raw and not match(hay):
                continue
            filtered.append(it)
        total = len(filtered)
        start = (pg - 1) * ps
        chunk = filtered[start:start + ps]
        return {
            "ok": True,
            "items": chunk,
            "total": total,
            "page": pg,
            "page_size": ps,
            "total_pages": max(1, (total + ps - 1) // ps),
        }

    def delete_history_entry(self, entry_id):
        with self.lock:
            before = len(self.history)
            self.history = [h for h in self.history if h.get("id") != entry_id]
        save_history(self.history)
        return {"ok": True, "deleted": before - len(self.history)}

    def clear_history(self):
        with self.lock:
            self.history = []
        save_history(self.history)
        self._log("info", "Cleared transfer history")
        return {"ok": True}

    def delete_history_range(self, start_ts=None, end_ts=None):
        """Delete history entries whose finished_at falls between start_ts and end_ts."""
        try:
            s_ts = float(start_ts) if start_ts not in (None, "") else 0.0
            e_ts = float(end_ts) if end_ts not in (None, "") else float("inf")
        except Exception:
            return {"ok": False, "error": "Invalid date/time range."}
        if s_ts > e_ts:
            return {"ok": False, "error": "Start time must be before end time."}
        with self.lock:
            before = len(self.history)
            kept = []
            for h in self.history:
                ts = float(h.get("finished_at") or h.get("added_at") or h.get("ts") or 0)
                if s_ts <= ts <= e_ts:
                    continue
                kept.append(h)
            removed = before - len(kept)
            self.history = kept
            save_history(self.history)
        return {"ok": True, "removed": removed, "remaining": len(self.history)}

    def open_in_folder(self, path=None, job_id=None):
        """Safely reveal a downloaded file/folder in the OS file manager and return verified path info."""
        target = str(path or "").strip()
        if not target and job_id:
            with self.lock:
                j = self.jobs.get(job_id)
                if j:
                    target = j.get("save_path") or j.get("save_dir") or ""
        if not target:
            target = CONFIG["WORK_DIR"]
        real_t = os.path.realpath(os.path.expanduser(target))
        work_root = os.path.realpath(CONFIG["WORK_DIR"])
        home_root = os.path.realpath(os.path.expanduser("~"))
        if not (real_t.startswith(work_root) or real_t.startswith(home_root)):
            return {"ok": False, "error": "Path outside permitted directories."}
        folder = real_t if os.path.isdir(real_t) else os.path.dirname(real_t)
        opened = False
        if os.path.isdir(folder):
            try:
                if sys.platform.startswith("linux") and shutil.which("xdg-open"):
                    subprocess.Popen(["xdg-open", folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    opened = True
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", folder], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    opened = True
                elif os.name == "nt":
                    os.startfile(folder)  # type: ignore
                    opened = True
            except Exception:
                opened = False
        dl_url = ""
        if os.path.isfile(real_t):
            b64p = base64.urlsafe_b64encode(real_t.encode("utf-8")).decode("ascii").rstrip("=")
            dl_url = f"/download?p={b64p}"
        return {"ok": True, "path": real_t, "folder": folder, "exists": os.path.exists(real_t), "opened": opened, "download_url": dl_url}

    def create_torrent(self, target_path="", uploaded_files=None, name="", trackers="", comment="", piece_length=0, private=False, web_seeds="", auto_seed=True):
        """Create a real .torrent file and Magnet URI from a local path or uploaded files."""
        from kyoko.torrent_maker import build_torrent_from_path
        src_path = str(target_path or "").strip()
        if uploaded_files:
            up_base = CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads")
            os.makedirs(up_base, exist_ok=True)
            saved = []
            if len(uploaded_files) == 1:
                uf = uploaded_files[0]
                fn = sanitize_filename(os.path.basename(str(uf.get("name") or "file.bin")))
                raw = base64.b64decode(str(uf.get("content_b64") or ""))
                digest = hashlib.sha256(raw).hexdigest()[:12]
                dest = os.path.join(up_base, f"{digest}_{fn}")
                if not os.path.isfile(dest):
                    with open(dest, "wb") as f:
                        f.write(raw)
                saved.append(dest)
                src_path = dest
            else:
                batch_h = hashlib.sha256()
                decoded = []
                for uf in uploaded_files:
                    fn = sanitize_filename(os.path.basename(str(uf.get("name") or "file.bin")))
                    raw = base64.b64decode(str(uf.get("content_b64") or ""))
                    batch_h.update(fn.encode("utf-8"))
                    batch_h.update(hashlib.sha256(raw).digest())
                    decoded.append((fn, raw))
                up_root = os.path.join(up_base, f"bundle_{batch_h.hexdigest()[:12]}")
                os.makedirs(up_root, exist_ok=True)
                for fn, raw in decoded:
                    dest = os.path.join(up_root, fn)
                    if not os.path.isfile(dest):
                        with open(dest, "wb") as f:
                            f.write(raw)
                    saved.append(dest)
                src_path = up_root
        if not src_path:
            return {"ok": False, "error": "Select a local file/folder or drop files to package."}

        tr_list = [t.strip() for t in re.split(r"[\r\n,]+", str(trackers or "")) if t.strip()]
        if not tr_list:
            tr_list = list(self.trackers[:16]) or list(CONFIG["FALLBACK_TRACKERS"][:12])
        ws_list = [w.strip() for w in re.split(r"[\r\n,]+", str(web_seeds or "")) if w.strip()]
        out_dir = os.path.join(CONFIG["STATE_DIR"], "created")
        try:
            res = build_torrent_from_path(
                src_path,
                out_dir,
                name=name or None,
                trackers=tr_list,
                comment=comment or "",
                piece_length=int(piece_length or 0),
                private=bool(private),
                web_seeds=ws_list,
            )
        except Exception as e:
            return {"ok": False, "error": str(e)}

        b64p = base64.urlsafe_b64encode(res["torrent_path"].encode("utf-8")).decode("ascii").rstrip("=")
        res["download_url"] = f"/download?p={b64p}"
        res["total_size_h"] = fmt_bytes(res["total_size"])
        res["source_path"] = src_path
        now_ts = time.time()
        up_id = "up_" + uuid.uuid4().hex[:10]
        rec = {
            "id": up_id,
            "name": res.get("name") or os.path.basename(src_path),
            "info_hash": res.get("info_hash", ""),
            "magnet": res.get("magnet", ""),
            "torrent_path": res.get("torrent_path", ""),
            "source_path": src_path,
            "download_url": res["download_url"],
            "size": int(res.get("total_size") or 0),
            "size_h": res["total_size_h"],
            "created_at": now_ts,
            "private": bool(private),
        }
        res["upload_id"] = up_id
        res["created_at"] = now_ts
        with self.lock:
            ups = [u for u in load_uploads() if u.get("info_hash") != rec["info_hash"]]
            ups.insert(0, rec)
            save_uploads(ups[:300])
            # Also record in unified History without duplicating file data
            self.history = [h for h in self.history if h.get("id") != up_id]
            self.history.insert(0, {
                "id": up_id,
                "name": rec["name"],
                "category": "Uploads",
                "status": "uploaded",
                "size": rec["size"],
                "size_h": rec["size_h"],
                "magnet": rec["magnet"],
                "save_path": rec["source_path"],
                "torrent_path": rec["torrent_path"],
                "finished_at": now_ts,
                "added_at": now_ts,
            })
            save_history(self.history[:500])
        if auto_seed:
            try:
                self.add_batch(raw_text=res["magnet"], category="Uploads", start_paused=False)
                res["seeding_queued"] = True
            except Exception:
                res["seeding_queued"] = False
        return res

    def browse_dir(self, path=None, include_files=False):
        """Safely list subdirectories for the interactive Folder Picker."""
        raw = str(path or "").strip() or os.path.expanduser("~")
        target = os.path.abspath(os.path.expanduser(raw))
        if not os.path.isdir(target):
            target = os.path.expanduser("~")
        parent = os.path.dirname(target) if target != os.path.dirname(target) else ""
        dirs = []
        try:
            with os.scandir(target) as it:
                for entry in it:
                    if entry.name.startswith("."):
                        continue
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            dirs.append({"name": entry.name, "path": entry.path})
                    except Exception:
                        continue
            dirs.sort(key=lambda d: d["name"].lower())
        except Exception as e:
            return {"ok": False, "error": str(e), "current": target, "parent": parent, "dirs": []}
        files = []
        if include_files:
            try:
                with os.scandir(target) as it2:
                    for entry in it2:
                        if entry.name.startswith("."):
                            continue
                        try:
                            if entry.is_file(follow_symlinks=False):
                                files.append({"name": entry.name, "path": entry.path, "size": entry.stat().st_size, "size_h": fmt_bytes(entry.stat().st_size)})
                        except Exception:
                            continue
                files.sort(key=lambda x: x["name"].lower())
            except Exception:
                pass
        return {"ok": True, "current": target, "parent": parent, "dirs": dirs[:200], "files": files[:200]}

    def create_dir(self, parent_path, name):
        clean = re.sub(r'[/\\<>:"|?*]+', "_", str(name or "").strip())
        if not clean or clean in (".", ".."):
            return {"ok": False, "error": "Invalid folder name."}
        base = os.path.abspath(os.path.expanduser(str(parent_path or os.path.expanduser("~"))))
        new_path = os.path.join(base, clean)
        try:
            os.makedirs(new_path, exist_ok=True)
            return {"ok": True, "path": new_path}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def _auto_category_for(self, name, requested_cat):
        if requested_cat and requested_cat != "Default":
            return requested_cat
        low = str(name or "").lower()
        for rule in (self.settings.get("auto_cat_rules") or []):
            exts = [e.strip().lower().lstrip(".") for e in str(rule.get("ext") or "").split(",") if e.strip()]
            cat = str(rule.get("category") or "").strip()
            if not cat:
                continue
            for ext in exts:
                if low.endswith("." + ext) or f".{ext}" in low or (len(ext) >= 3 and ext in low):
                    return cat
        return requested_cat or "Default"

    def bulk_action(self, sub_action, job_ids, category=None, delete_files=True):
        ids = [str(i) for i in (job_ids or []) if i]
        if not ids:
            return {"ok": False, "error": "No transfers selected."}
        done = 0
        for jid in ids:
            if sub_action == "pause":
                if self.pause_job(jid).get("ok"): done += 1
            elif sub_action == "resume":
                if self.resume_job(jid).get("ok"): done += 1
            elif sub_action == "remove":
                if self.remove_job(jid, delete_files=delete_files).get("ok"): done += 1
            elif sub_action == "category" and category:
                if self.set_job_meta(jid, category=category).get("ok"): done += 1
        self._log("info", f"Bulk {sub_action} applied to {done} transfer(s)")
        return {"ok": True, "count": done}

    def reset_settings(self):
        fresh = reset_settings_to_defaults()
        res = self.update_settings(fresh)
        self._log("info", "Reset settings to defaults")
        return res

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

    def _compute_storage_used(self):
        now = time.time()
        if (now - self._last_storage_scan) < 12.0:
            return self._storage_used
        self._last_storage_scan = now
        total = 0
        try:
            root = CONFIG["WORK_DIR"]
            if os.path.isdir(root):
                for dp, _, fns in os.walk(root):
                    for fn in fns:
                        try:
                            total += os.path.getsize(os.path.join(dp, fn))
                        except Exception:
                            pass
        except Exception:
            pass
        self._storage_used = total
        return total

    def search_torrents_paged(self, query, source="all", page=1, page_size=12, min_seeders=0, use_regex=False):
        """Multi-source parallel search across APIBay, Internet Archive, YTS, and Custom URLs."""
        q = str(query or "").strip()
        if not q:
            return {"ok": True, "results": [], "sources": [], "total": 0, "page": 1, "page_size": page_size, "has_more": False}
        pg = max(1, int(page or 1))
        ps = max(6, min(40, int(page_size or 12)))
        q_raw_search = q
        q = _plain_query(q)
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
        match = _regex_or_words(q_raw_search)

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
            if q and not match(it.get("name") or ""):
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

    def get_logs(self):
        return {"ok": True, "logs": list(self.logs)}

    def force_start_job(self, job_id):
        """Force-start a queued or paused torrent, bypassing max_parallel."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            gid = job.get("gid")
            job["force_started"] = True
        if gid:
            try:
                self.engine.rpc("aria2.unpause", [gid])
                self.engine.rpc("aria2.changePosition", [gid, 0, "POS_SET"])
            except Exception as e:
                return {"ok": False, "error": str(e)}
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["status"] = "downloading"
                    self.jobs[job_id]["note"] = "Force started"
            self._log("info", f"Force started {self.jobs[job_id]['name']}")
            self._persist_queue(force=True)
            return {"ok": True}
        return {"ok": False, "error": "No active engine handle to force start."}

    def rename_job(self, job_id, new_name):
        clean = str(new_name or "").strip()
        if not clean:
            return {"ok": False, "error": "Name cannot be empty."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            old = job["name"]
            job["name"] = clean[:180]
            job["custom_name"] = True
        self._log("info", f"Renamed '{old}' -> '{clean[:80]}'")
        self._persist_queue(force=True)
        return {"ok": True, "name": clean[:180]}

    def toggle_job_sequential(self, job_id, enabled=None):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            val = (not bool(job.get("sequential"))) if enabled is None else bool(enabled)
            job["sequential"] = val
            gid = job.get("gid")
        if gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {"bt-prioritize-piece": "head=2M,tail=2M" if val else ""}])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True, "sequential": val}

    def set_job_share_limits(self, job_id, seed_ratio=0.0, seed_time=0):
        try:
            ratio = max(0.0, float(seed_ratio or 0.0))
            stime = max(0, int(seed_time or 0))
        except Exception:
            return {"ok": False, "error": "Invalid share limit values."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            job["seed_ratio"] = ratio
            job["seed_time"] = stime
            gid = job.get("gid")
        if gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {
                    "seed-ratio": f"{ratio:.2f}",
                    "seed-time": str(stime),
                }])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True, "seed_ratio": ratio, "seed_time": stime}

    def recheck_job(self, job_id):
        """Re-verify local downloaded files against torrent piece hashes."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            src = job.get("source_uri") or ""
            jdir = job.get("job_dir") or ""
            old_gid = job.get("gid")
            if not src:
                return {"ok": False, "error": "Cannot recheck without original magnet/URI."}
        if old_gid:
            try:
                self.engine.rpc("aria2.forceRemove", [old_gid])
                self.engine.rpc("aria2.removeDownloadResult", [old_gid])
            except Exception:
                pass
        try:
            opts = {
                "dir": jdir,
                "check-integrity": "true",
                "continue": "true",
                "bt-tracker": self.trackers_csv,
            }
            new_gid = self.engine.rpc("aria2.addUri", [[src], opts])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["gid"] = new_gid
                    self.jobs[job_id]["status"] = "downloading"
                    self.jobs[job_id]["note"] = "Verifying piece integrity..."
                    self.jobs[job_id]["note_level"] = "info"
            self._log("info", f"Started integrity recheck for {job['name']}")
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def move_job_location(self, job_id, new_dir):
        target = os.path.abspath(os.path.expanduser(str(new_dir or "").strip()))
        if not target:
            return {"ok": False, "error": "Destination directory is required."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            if job["status"] not in ("complete", "paused", "error"):
                return {"ok": False, "error": "Pause or wait for completion before moving files."}
            old_dir = job.get("job_dir") or ""
            if not old_dir or not os.path.isdir(old_dir):
                return {"ok": False, "error": "Source directory does not exist on disk."}
        try:
            os.makedirs(target, exist_ok=True)
            dest_job_dir = os.path.join(target, os.path.basename(old_dir.rstrip(os.sep)))
            if os.path.abspath(dest_job_dir) == os.path.abspath(old_dir):
                return {"ok": True, "job_dir": old_dir}
            shutil.move(old_dir, dest_job_dir)
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["job_dir"] = dest_job_dir
                    self.jobs[job_id]["files"] = list_job_files(dest_job_dir)
            self._log("info", f"Moved {job['name']} to {dest_job_dir}")
            self._persist_queue(force=True)
            return {"ok": True, "job_dir": dest_job_dir}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def export_settings_json(self):
        return {"ok": True, "config": dict(self.settings)}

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

    def set_job_limits(self, job_id, dl_limit="0", ul_limit="0"):
        dl = str(dl_limit or "0").strip().upper()
        ul = str(ul_limit or "0").strip().upper()
        if not re.fullmatch(r"(0|\d+[KM])", dl) or not re.fullmatch(r"(0|\d+[KM])", ul):
            return {"ok": False, "error": "Use 0, 512K, 2M, 10M, etc."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            gid = job.get("gid")
            job["dl_limit"] = dl
            job["ul_limit"] = ul
        if gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {
                    "max-download-limit": dl,
                    "max-upload-limit": ul,
                }])
            except Exception as e:
                return {"ok": False, "error": str(e)}
        self._persist_queue(force=True)
        return {"ok": True, "dl_limit": dl, "ul_limit": ul}

    def set_job_meta(self, job_id, category=None, tags=None, sequential=None):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            gid = job.get("gid")
            if category is not None:
                c = str(category).strip() or "Default"
                job["category"] = c
                if c not in self.settings["categories"]:
                    self.settings["categories"].append(c)
                    save_settings(self.settings)
            if tags is not None:
                if isinstance(tags, str):
                    tags = [t.strip() for t in tags.split(",") if t.strip()]
                job["tags"] = list(dict.fromkeys(str(t).strip() for t in tags if str(t).strip()))
            if sequential is not None:
                job["sequential"] = bool(sequential)
        if sequential is not None and gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {
                    "bt-prioritize-piece": "head=5M,tail=5M" if sequential else "",
                }])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True}

    def add_trackers(self, job_id, trackers_text):
        if isinstance(trackers_text, (list, tuple)):
            trackers_text = "\n".join(str(x) for x in trackers_text)
        new_tr = [
            ln.strip()
            for ln in re.split(r"[\r\n,\s]+", trackers_text or "")
            if ln.strip().startswith(("udp://", "http://", "https://", "wss://"))
        ]
        if not new_tr:
            return {"ok": False, "error": "No valid tracker URLs provided."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("gid"):
                return {"ok": False, "error": "Active torrent required."}
            gid = job["gid"]
        merged = ",".join(dict.fromkeys(self.trackers + new_tr))
        try:
            self.engine.rpc("aria2.changeOption", [gid, {"bt-tracker": merged}])
            return {"ok": True, "added": len(new_tr)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def move_job(self, job_id, direction):
        with self.lock:
            keys = list(self.jobs.keys())
            if job_id not in keys:
                return {"ok": False}
            idx = keys.index(job_id)
            gid = self.jobs[job_id].get("gid")
            if direction == "up" and idx > 0:
                keys[idx - 1], keys[idx] = keys[idx], keys[idx - 1]
                self.jobs = OrderedDict((k, self.jobs[k]) for k in keys)
                delta = -1
            elif direction == "down" and idx < len(keys) - 1:
                keys[idx + 1], keys[idx] = keys[idx], keys[idx + 1]
                self.jobs = OrderedDict((k, self.jobs[k]) for k in keys)
                delta = 1
            else:
                return {"ok": True}
        if gid:
            try:
                self.engine.rpc("aria2.changePosition", [gid, delta, "POS_CUR"])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True}

    # --------------------------------------------------------------------------
    # RSS AUTO-DOWNLOADER & BUILT-IN TORRENT SEARCH
    # --------------------------------------------------------------------------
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

    # --------------------------------------------------------------------------
    # JOB ACTIONS
    # --------------------------------------------------------------------------
    def pause_job(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or job["status"] not in ("resolving", "downloading", "queued"):
                return {"ok": False}
            gid = job["gid"]
        try:
            self.engine.rpc("aria2.forcePause", [gid])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["status"] = "paused"
                    self.jobs[job_id]["dl_speed"] = 0
                    self.jobs[job_id]["ul_speed"] = 0
                    self.jobs[job_id]["indeterminate"] = False
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def resume_job(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or job["status"] != "paused":
                return {"ok": False}
            gid = job["gid"]
        try:
            self.engine.rpc("aria2.unpause", [gid])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["status"] = "downloading"
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def pause_all(self):
        try:
            self.engine.rpc("aria2.forcePauseAll")
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def resume_all(self):
        try:
            self.engine.rpc("aria2.unpauseAll")
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def remove_job(self, job_id, delete_files=True):
        with self.lock:
            job = self.jobs.pop(job_id, None)
        if not job:
            return {"ok": False}

        job["io_cancel"].set()
        gid = job.get("gid")
        if gid:
            for m in ("aria2.forceRemove", "aria2.removeDownloadResult"):
                try:
                    self.engine.rpc(m, [gid])
                except Exception:
                    pass

        if delete_files:
            if job.get("zip_path") and os.path.exists(job["zip_path"]):
                try:
                    os.remove(job["zip_path"])
                except OSError:
                    pass
            if job.get("job_dir"):
                shutil.rmtree(job["job_dir"], ignore_errors=True)
        self._persist_queue(force=True)
        return {"ok": True}

    def clear_finished(self):
        with self.lock:
            targets = [
                jid for jid, j in self.jobs.items()
                if j["status"] in ("complete", "error")
            ]
        for jid in targets:
            self.remove_job(jid)
        return {"ok": True, "removed": len(targets)}

    def sync_all_unsynced(self):
        if not is_drive_mounted():
            return {"ok": False, "started": 0, "error": "Google Drive is not connected."}
        with self.lock:
            targets = [
                jid for jid, j in self.jobs.items()
                if j["status"] == "complete" and j["files"] and not j.get("drive_path")
            ]
        started = 0
        for jid in targets:
            if self.start_drive_sync(jid).get("ok"):
                started += 1
        return {"ok": True, "started": started}

    # --------------------------------------------------------------------------
    # BACKGROUND MONITOR LOOP
    # --------------------------------------------------------------------------
    def _monitor_loop(self):
        while not self.stop_event.is_set():
            agg_dl = 0
            agg_ul = 0
            with self.lock:
                tracked = [
                    (jid, j["gid"])
                    for jid, j in self.jobs.items()
                    if j.get("gid") and j["status"] in ("resolving", "downloading", "queued", "paused")
                ]

            self._check_bandwidth_schedule()
            batch_statuses = {}
            if len(tracked) > 1 and hasattr(self.engine, "multicall"):
                try:
                    results = self.engine.multicall([("aria2.tellStatus", [gid]) for _, gid in tracked])
                    for (jid, _), res in zip(tracked, results):
                        if isinstance(res, dict):
                            batch_statuses[jid] = res
                except Exception:
                    batch_statuses = {}

            for jid, gid in tracked:
                if jid in batch_statuses:
                    st = batch_statuses[jid]
                else:
                    try:
                        st = self.engine.rpc("aria2.tellStatus", [gid])
                    except Exception:
                        continue

                followed = st.get("followedBy")
                if followed:
                    new_gid = followed[0]
                    try:
                        self.engine.rpc("aria2.removeDownloadResult", [gid])
                    except Exception:
                        pass
                    with self.lock:
                        if jid in self.jobs:
                            self.jobs[jid]["gid"] = new_gid
                            self.jobs[jid]["disk_checked"] = False
                    continue

                status = st.get("status")
                bt_info = st.get("bittorrent", {}).get("info", {})
                done_b = int(st.get("completedLength", 0))
                total_b = int(st.get("totalLength", 0))
                ul_b = int(st.get("uploadLength", 0))
                dl_spd = int(st.get("downloadSpeed", 0))
                ul_spd = int(st.get("uploadSpeed", 0))
                peers = int(st.get("connections", 0))
                seeders = int(st.get("numSeeders", 0))

                is_metadata = (total_b == 0) or (
                    st.get("bittorrent") is not None and not bt_info
                )

                if status == "active":
                    agg_dl += dl_spd
                    agg_ul += ul_spd

                trigger_complete = False
                with self.lock:
                    job = self.jobs.get(jid)
                    if not job:
                        continue

                    if bt_info.get("name") and not job.get("custom_name"):
                        job["name"] = bt_info["name"]

                    if not is_metadata and not job["disk_checked"] and total_b > 0:
                        job["disk_checked"] = True
                        free_b = get_free_space(CONFIG["WORK_DIR"])
                        if total_b > free_b - CONFIG["DISK_RESERVE_BYTES"]:
                            job["status"] = "error"
                            job["indeterminate"] = False
                            job["dl_speed"] = 0
                            job["note"] = (
                                f"Insufficient storage ({fmt_bytes(total_b)} required, "
                                f"{fmt_bytes(free_b)} available)."
                            )
                            job["note_level"] = "err"
                            try:
                                self.engine.rpc("aria2.forceRemove", [gid])
                            except Exception:
                                pass
                            shutil.rmtree(job["job_dir"], ignore_errors=True)
                            continue

                    job["done_bytes"] = done_b
                    job["total_bytes"] = total_b
                    job["dl_speed"] = dl_spd if status == "active" else 0
                    job["ul_speed"] = ul_spd if status == "active" else 0
                    job["peers"] = peers
                    job["seeders"] = seeders
                    job["ratio"] = round(ul_b / done_b, 2) if done_b > 0 else 0.0
                    job["pct"] = (done_b / total_b * 100.0) if total_b > 0 else 0.0
                    job["eta"] = (
                        ((total_b - done_b) / dl_spd)
                        if (status == "active" and dl_spd > 0 and total_b > done_b)
                        else None
                    )

                    if status == "active":
                        job["status"] = "resolving" if is_metadata else "downloading"
                        job["indeterminate"] = is_metadata
                        if is_metadata:
                            job["note"] = "Resolving metadata via DHT and trackers..."
                            job["note_level"] = "info"
                        else:
                            job["note"] = ""
                    elif status == "waiting":
                        job["status"] = "queued"
                        job["indeterminate"] = False
                        job["note"] = f"Queued (slot limit: {self.max_parallel})."
                        job["note_level"] = "info"
                    elif status == "paused":
                        job["status"] = "paused"
                        job["indeterminate"] = False
                        job["note"] = "Paused."
                        job["note_level"] = "warn"
                    elif status == "error":
                        err_msg = st.get("errorMessage") or f"Code {st.get('errorCode', '?')}"
                        job["status"] = "error"
                        job["indeterminate"] = False
                        job["note"] = f"Transfer failed: {err_msg}"
                        job["note_level"] = "err"
                    elif status == "complete":
                        trigger_complete = True

                if trigger_complete:
                    self._on_job_download_complete(jid)

            with self.lock:
                for j in self.jobs.values():
                    if j["status"] in ("syncing_drive", "packaging"):
                        agg_dl += j["dl_speed"]
                self.speed_history.append(agg_dl)
                self.ul_history.append(agg_ul)
                if agg_dl > self.peak_agg_speed:
                    self.peak_agg_speed = agg_dl

            # Periodic RSS feed polling
            poll_sec = max(60, int(self.settings.get("rss_poll_minutes", 15)) * 60)
            if self.settings.get("rss_feeds") and (time.time() - self._last_rss_poll) >= poll_sec:
                self._last_rss_poll = time.time()
                self.io_pool.submit(self.poll_rss_feeds)

            self._persist_queue(force=False)
            time.sleep(CONFIG["MONITOR_INTERVAL_SEC"])

    def _on_job_download_complete(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            job_dir = job["job_dir"]

        files_list = list_job_files(job_dir)
        total_b = sum(f["size"] for f in files_list)
        should_auto_drive = False

        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            if not files_list:
                job["status"] = "error"
                job["indeterminate"] = False
                job["note"] = "Completed without output files."
                job["note_level"] = "err"
                return

            job["files"] = files_list
            job["done_bytes"] = total_b
            job["total_bytes"] = total_b
            job["pct"] = 100.0
            job["dl_speed"] = 0
            job["ul_speed"] = 0
            job["eta"] = 0
            job["indeterminate"] = False
            job["status"] = "complete"

            over_fat32 = any(f["size"] > CONFIG["FAT32_LIMIT_BYTES"] for f in files_list)
            fat_hint = " (Files over 4 GB require exFAT/NTFS.)" if over_fat32 else ""

            if IN_COLAB and self.auto_drive and is_drive_mounted():
                should_auto_drive = True
            elif IN_COLAB and self.auto_drive and not is_drive_mounted():
                job["note"] = f"Completed ({fmt_bytes(total_b)}) — connect Drive to auto-sync, or save to device.{fat_hint}"
                job["note_level"] = "warn"
            elif IN_COLAB:
                job["note"] = f"Completed ({fmt_bytes(total_b)}) — ready to save to device or upload to Drive.{fat_hint}"
                job["note_level"] = "ok"
            else:
                job["note"] = f"Saved to {job_dir} ({fmt_bytes(total_b)})"
                job["note_level"] = "ok"

        self._persist_queue(force=True)
        if should_auto_drive:
            self.start_drive_sync(job_id)

    # --------------------------------------------------------------------------
    # GOOGLE DRIVE SYNC & ZIP64 PACKAGING
    # --------------------------------------------------------------------------
    def start_drive_sync(self, job_id, selected_path=None):
        if not IN_COLAB:
            return {"ok": False, "error": "Google Drive integration is available in Google Colab."}
        if not is_drive_mounted():
            return {"ok": False, "error": "Google Drive is not connected."}

        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job["files"]:
                return {"ok": False, "error": "No completed files found."}
            if job["status"] in ("syncing_drive", "packaging"):
                return {"ok": False, "error": "Item is already being processed."}

            if selected_path and selected_path != "__ALL__":
                target_files = [f for f in job["files"] if f["full"] == selected_path]
                if not target_files:
                    return {"ok": False, "error": "Selected file not found."}
            else:
                target_files = list(job["files"])

            job["status"] = "syncing_drive"
            job["pct"] = 0.0
            job["dl_speed"] = 0
            job["io_cancel"].clear()
            job["note"] = f"Uploading {len(target_files)} file(s) to {CONFIG['DRIVE_SUBDIR']}..."
            job["note_level"] = "info"

        self.io_pool.submit(self._drive_sync_worker, job_id, target_files)
        return {"ok": True}

    def _drive_sync_worker(self, job_id, files_list):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            t_name = job["name"]
            cancel_ev = job["io_cancel"]

        total_bytes = sum(f["size"] for f in files_list)
        drive_root = os.path.join(CONFIG["DRIVE_MOUNT"], CONFIG["DRIVE_SUBDIR"])

        try:
            os.makedirs(drive_root, exist_ok=True)
            dr_free = get_free_space(drive_root)
            if dr_free and total_bytes > dr_free - (50 * 1024 * 1024):
                raise RuntimeError(f"Insufficient Drive storage ({fmt_bytes(total_bytes)} required, {fmt_bytes(dr_free)} available).")

            is_single = len(files_list) == 1
            safe_root = sanitize_filename(t_name)
            target_base = drive_root if is_single else os.path.join(drive_root, safe_root)
            os.makedirs(target_base, exist_ok=True)

            copied = 0
            t0 = time.time()
            last_upd = 0.0
            final_dest = target_base

            for f in files_list:
                if is_single:
                    dst_path = os.path.join(drive_root, sanitize_filename(os.path.basename(f["full"])))
                    final_dest = dst_path
                else:
                    parts = [sanitize_filename(p) for p in f["rel"].split(os.sep)]
                    dst_path = os.path.join(target_base, *parts)
                    os.makedirs(os.path.dirname(dst_path), exist_ok=True)

                with open(f["full"], "rb") as src, open(dst_path, "wb") as dst:
                    while True:
                        if cancel_ev.is_set():
                            raise InterruptedError("Drive upload cancelled.")
                        buf = src.read(CONFIG["COPY_CHUNK_BYTES"])
                        if not buf:
                            break
                        dst.write(buf)
                        copied += len(buf)
                        now = time.time()
                        if now - last_upd >= 0.25 or copied == total_bytes:
                            spd = copied / max(now - t0, 0.01)
                            eta = (total_bytes - copied) / spd if spd > 0 else 0
                            with self.lock:
                                if job_id in self.jobs:
                                    j = self.jobs[job_id]
                                    j["done_bytes"] = copied
                                    j["total_bytes"] = total_bytes
                                    j["pct"] = (copied / total_bytes * 100.0) if total_bytes else 100.0
                                    j["dl_speed"] = int(spd)
                                    j["eta"] = eta
                            last_upd = now

            rel_drive = final_dest.replace(CONFIG["DRIVE_MOUNT"] + "/", "")
            with self.lock:
                if job_id in self.jobs:
                    j = self.jobs[job_id]
                    j["status"] = "complete"
                    j["pct"] = 100.0
                    j["done_bytes"] = sum(x["size"] for x in j["files"])
                    j["total_bytes"] = j["done_bytes"]
                    j["dl_speed"] = 0
                    j["eta"] = 0
                    j["drive_path"] = rel_drive
                    j["note"] = f"Uploaded to Drive: {rel_drive}"
                    j["note_level"] = "ok"
            self._persist_queue(force=True)
        except Exception as e:
            with self.lock:
                if job_id in self.jobs:
                    j = self.jobs[job_id]
                    j["status"] = "complete"
                    j["pct"] = 100.0
                    j["dl_speed"] = 0
                    j["note"] = f"Drive upload failed: {e}"
                    j["note_level"] = "err"

    def prepare_zip(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job["files"]:
                return {"ok": False, "error": "No files available to archive."}
            if job.get("zip_path") and os.path.exists(job["zip_path"]):
                return {"ok": True, "ready": True, "path": job["zip_path"]}
            if job["status"] in ("syncing_drive", "packaging"):
                return {"ok": False, "error": "Archive is already being prepared."}

            total_bytes = sum(f["size"] for f in job["files"])
            vm_free = get_free_space(CONFIG["WORK_DIR"])
            if total_bytes > vm_free - CONFIG["DISK_RESERVE_BYTES"]:
                return {
                    "ok": False,
                    "error": f"Insufficient storage for ZIP ({fmt_bytes(total_bytes)} required, {fmt_bytes(vm_free)} available).",
                }

            job["status"] = "packaging"
            job["pct"] = 0.0
            job["dl_speed"] = 0
            job["zip_just_ready"] = False
            job["io_cancel"].clear()
            job["note"] = "Creating uncompressed Zip64 archive..."
            job["note_level"] = "info"

        self.io_pool.submit(self._zip_worker, job_id)
        return {"ok": True, "ready": False}

    def _zip_worker(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            files_list = list(job["files"])
            t_name = job["name"]
            cancel_ev = job["io_cancel"]

        total_bytes = sum(f["size"] for f in files_list)
        zip_path = os.path.join(CONFIG["WORK_DIR"], f"{sanitize_filename(t_name)}_{job_id}.zip")

        try:
            written = 0
            t0 = time.time()
            last_upd = 0.0
            with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_STORED, allowZip64=True) as zf:
                for f in files_list:
                    zinfo = zipfile.ZipInfo(f["rel"])
                    zinfo.compress_type = zipfile.ZIP_STORED
                    with open(f["full"], "rb") as src, zf.open(zinfo, mode="w", force_zip64=True) as dst:
                        while True:
                            if cancel_ev.is_set():
                                raise InterruptedError("Archiving cancelled.")
                            buf = src.read(CONFIG["COPY_CHUNK_BYTES"])
                            if not buf:
                                break
                            dst.write(buf)
                            written += len(buf)
                            now = time.time()
                            if now - last_upd >= 0.25 or written == total_bytes:
                                spd = written / max(now - t0, 0.01)
                                with self.lock:
                                    if job_id in self.jobs:
                                        j = self.jobs[job_id]
                                        j["done_bytes"] = written
                                        j["total_bytes"] = total_bytes
                                        j["pct"] = (written / total_bytes * 100.0) if total_bytes else 100.0
                                        j["dl_speed"] = int(spd)
                                last_upd = now

            with self.lock:
                if job_id in self.jobs:
                    j = self.jobs[job_id]
                    j["status"] = "complete"
                    j["pct"] = 100.0
                    j["done_bytes"] = total_bytes
                    j["dl_speed"] = 0
                    j["zip_path"] = zip_path
                    j["zip_just_ready"] = True
                    j["note"] = "ZIP archive ready — starting download."
                    j["note_level"] = "ok"
        except Exception as e:
            if os.path.exists(zip_path):
                try:
                    os.remove(zip_path)
                except OSError:
                    pass
            with self.lock:
                if job_id in self.jobs:
                    j = self.jobs[job_id]
                    j["status"] = "complete"
                    j["pct"] = 100.0
                    j["dl_speed"] = 0
                    j["note"] = f"Archive error: {e}"
                    j["note_level"] = "err"

    def consume_zip_ready(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("zip_just_ready"):
                return None
            job["zip_just_ready"] = False
            return job.get("zip_path")

    # --------------------------------------------------------------------------
    # STATE SNAPSHOT
    # --------------------------------------------------------------------------
    def snapshot(self):
        drive_ok = is_drive_mounted()
        vm_free = get_free_space(CONFIG["WORK_DIR"])
        dr_free = get_free_space(os.path.join(CONFIG["DRIVE_MOUNT"], "MyDrive")) if drive_ok else 0

        with self.lock:
            jobs_out = []
            agg_dl = 0
            agg_ul = 0
            active_cnt = 0
            queued_cnt = 0
            done_cnt = 0
            unsynced_cnt = 0

            for j in self.jobs.values():
                st = j["status"]
                if st in ("resolving", "downloading", "syncing_drive", "packaging"):
                    active_cnt += 1
                    agg_dl += j["dl_speed"]
                    agg_ul += j["ul_speed"]
                elif st == "queued":
                    queued_cnt += 1
                elif st == "complete":
                    done_cnt += 1
                    if j["files"] and not j.get("drive_path"):
                        unsynced_cnt += 1

                jobs_out.append({
                    "id": j["id"],
                    "name": j["name"],
                    "category": j.get("category", "Default"),
                    "tags": list(j.get("tags") or []),
                    "status": st,
                    "done_bytes": j["done_bytes"],
                    "total_bytes": j["total_bytes"],
                    "pct": round(j["pct"], 1),
                    "dl_speed": j["dl_speed"],
                    "ul_speed": j["ul_speed"],
                    "dl_limit": j.get("dl_limit", "0"),
                    "ul_limit": j.get("ul_limit", "0"),
                    "sequential": bool(j.get("sequential", False)),
                    "peers": j["peers"],
                    "seeders": j["seeders"],
                    "ratio": j.get("ratio", 0.0),
                    "eta": j["eta"],
                    "indeterminate": j["indeterminate"],
                    "files": j["files"],
                    "job_dir": j.get("job_dir") or "",
                    "source_uri": j.get("source_uri") or "",
                    "zip_path": j["zip_path"],
                    "zip_just_ready": j["zip_just_ready"],
                    "drive_path": j["drive_path"],
                    "note": j["note"],
                    "note_level": j["note_level"],
                })

            session_bytes = sum(j["done_bytes"] for j in self.jobs.values())
            return {
                "in_colab": IN_COLAB,
                "work_dir": CONFIG["WORK_DIR"],
                "tracker_count": len(self.trackers),
                "max_parallel": self.max_parallel,
                "speed_limit": self.speed_limit,
                "ul_limit": self.ul_limit,
                "alt_speed_enabled": self.alt_speed_enabled,
                "sequential": self.sequential,
                "auto_drive": self.auto_drive,
                "categories": list(self.settings.get("categories") or ["Default"]),
                "network_interfaces": list_network_interfaces(),
                "log_count": len(self.logs),
                "settings": dict(self.settings),
                "vm_free": vm_free,
                "storage_used": self._compute_storage_used(),
                "history_count": len(self.history),
                "drive_mounted": drive_ok,
                "drive_free": dr_free,
                "agg_dl": agg_dl,
                "agg_ul": agg_ul,
                "peak_dl": self.peak_agg_speed,
                "session_bytes": session_bytes,
                "active_cnt": active_cnt,
                "queued_cnt": queued_cnt,
                "done_cnt": done_cnt,
                "unsynced_cnt": unsynced_cnt,
                "sparkline": list(self.speed_history),
                "ul_sparkline": list(self.ul_history),
                "jobs": jobs_out,
            }


# ==============================================================================
# 3. UNIFIED API DISPATCHER
# ==============================================================================
    # --------------------------------------------------------------------------
    # KEYWORD INDEX MATCHER, SHORTCUTS, SEARCH HISTORY, MULTISELECT ZIP & SCAN
    # --------------------------------------------------------------------------
    @staticmethod
    def _keyword_match(text, query):
        """Fast tokenized multi-keyword AND matcher (order-independent)."""
        q = str(query or "").strip().lower()
        if not q:
            return True
        hay = str(text or "").lower()
        tokens = [t for t in re.split(r"[\s._\-/]+", q) if t]
        return all(tok in hay for tok in tokens)

    def get_shortcuts(self):
        return {"ok": True, "shortcuts": load_shortcuts(), "defaults": dict(DEFAULT_SHORTCUTS)}

    def save_shortcuts_map(self, shortcuts):
        saved = save_shortcuts(shortcuts)
        return {"ok": True, "shortcuts": saved}

    def reset_shortcuts_map(self):
        saved = save_shortcuts(DEFAULT_SHORTCUTS)
        return {"ok": True, "shortcuts": saved}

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

    def bulk_delete_history(self, entry_ids):
        ids = set(str(x) for x in (entry_ids or []) if x)
        if not ids:
            return {"ok": False, "error": "No history items selected."}
        with self.lock:
            before = len(self.history)
            self.history = [h for h in self.history if str(h.get("id")) not in ids]
            removed = before - len(self.history)
        save_history(self.history)
        return {"ok": True, "removed": removed}

    def _collect_paths_for_zip(self, paths=None, job_ids=None, history_ids=None):
        collected = []
        for p in (paths or []):
            if p and os.path.exists(p):
                collected.append(str(p))
        with self.lock:
            for jid in (job_ids or []):
                j = self.jobs.get(jid)
                if not j:
                    continue
                if j.get("files"):
                    for f in j["files"]:
                        fp = f.get("path") if isinstance(f, dict) else str(f)
                        if fp and os.path.exists(fp):
                            collected.append(fp)
                elif j.get("job_dir") and os.path.exists(j["job_dir"]):
                    collected.append(j["job_dir"])
            if history_ids:
                hset = set(str(x) for x in history_ids)
                for h in self.history:
                    if str(h.get("id")) in hset:
                        sp = h.get("save_path") or h.get("path") or ""
                        if sp and os.path.exists(sp):
                            collected.append(sp)
        return collected

    def zip_items(self, paths=None, job_ids=None, history_ids=None, archive_name="kyoko_bundle.zip", force_zip=False):
        targets = self._collect_paths_for_zip(paths=paths, job_ids=job_ids, history_ids=history_ids)
        if not targets:
            return {"ok": False, "error": "No existing files found on disk for the selected items."}
        roots = [
            self.settings.get("download_dir", CONFIG["WORK_DIR"]),
            CONFIG["WORK_DIR"],
            CONFIG["STATE_DIR"],
        ]
        zip_mode = "always_zip" if force_zip else str(self.settings.get("save_device_zip_mode", "multi_only")).lower()
        comp_lvl = str(self.settings.get("zip_compression_level", "store")).lower()

        # Zero-duplication direct streaming for a single file unless Always ZIP is chosen
        if len(targets) == 1 and os.path.isfile(targets[0]) and zip_mode != "always_zip":
            real_f = os.path.realpath(targets[0])
            norm_roots = [os.path.realpath(os.path.abspath(r)) for r in roots if r]
            if any(real_f == r or real_f.startswith(r + os.sep) for r in norm_roots):
                return {
                    "ok": True,
                    "mode": "direct",
                    "zipped": False,
                    "filename": os.path.basename(real_f),
                    "size_bytes": os.path.getsize(real_f),
                    "url": f"/download_file?path={urllib.parse.quote(real_f, safe='')}",
                }

        if zip_mode == "never_zip":
            return {
                "ok": False,
                "open_inspector": True,
                "error": "ZIP packaging is disabled (Never ZIP mode). Use Inspect & Files or Open in Folder to access individual files directly.",
            }

        res = create_safe_zip(targets, roots, archive_name=archive_name, compression_level=comp_lvl)
        if res.get("ok"):
            res["mode"] = "zip"
            res["zipped"] = True
            res["url"] = f"/download_zip?id={res['zip_id']}"
        return res

    def scan_item(self, job_id=None, history_id=None, path=None):
        target = None
        if path and os.path.exists(path):
            target = path
        elif job_id:
            with self.lock:
                j = self.jobs.get(job_id)
                if j:
                    if j.get("files"):
                        f0 = j["files"][0]
                        cand = f0.get("path") if isinstance(f0, dict) else str(f0)
                        if cand and os.path.exists(cand):
                            target = cand
                    if not target and j.get("job_dir") and os.path.exists(j["job_dir"]):
                        target = j["job_dir"]
        elif history_id:
            with self.lock:
                for h in self.history:
                    if str(h.get("id")) == str(history_id):
                        sp = h.get("save_path") or h.get("path") or ""
                        if sp and os.path.exists(sp):
                            target = sp
                        break
        if not target:
            return {"ok": False, "error": "File or folder not found on disk."}
        return scan_path_security(
            target,
            blocked_exts=self.settings.get("blocked_extensions", ""),
            magic_scan=bool(self.settings.get("malware_magic_scan", True)),
        )

    def export_signed_backup(self):
        payload = {
            "version": "KYOKO-2.5",
            "exported_at": time.time(),
            "settings": dict(self.settings),
            "shortcuts": load_shortcuts(),
            "history": list(self.history),
            "search_history": load_search_history(),
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        crypto = get_crypto()
        pub = crypto.get_public_info()
        return {
            "ok": True,
            "backup": payload,
            "sha512": hashlib.sha512(canonical).hexdigest(),
            "rsa_signature_sha512": crypto.sign_sha512(canonical),
            "rsa_fingerprint": pub.get("fingerprint_short", ""),
            "algorithm": pub.get("algorithm", ""),
        }

    def import_signed_backup(self, bundle):
        if not isinstance(bundle, dict):
            return {"ok": False, "error": "Invalid backup JSON."}
        payload = bundle.get("backup") if "backup" in bundle else bundle
        sig = bundle.get("rsa_signature_sha512")
        sig_verified = None
        if sig and isinstance(payload, dict):
            canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
            sig_verified = get_crypto().verify_sha512(canonical, sig)
        if isinstance(payload.get("settings"), dict):
            self.update_settings(payload["settings"])
        if isinstance(payload.get("shortcuts"), dict):
            save_shortcuts(payload["shortcuts"])
        if isinstance(payload.get("history"), list):
            with self.lock:
                self.history = payload["history"][:500]
            save_history(self.history)
        if isinstance(payload.get("search_history"), dict):
            save_search_history(payload["search_history"])
        return {"ok": True, "signature_verified": sig_verified}


    def get_uploads(self, query="", page=1, page_size=12, use_regex=False):
        q_raw = str(query or "").strip()
        match = _regex_or_words(q_raw)
        pg = max(1, int(page or 1))
        ps = max(5, min(100, int(page_size or 12)))
        items = load_uploads()
        filtered = []
        for it in items:
            hay = f"{it.get('name','')} {it.get('info_hash','')} {it.get('source_path','')}"
            if q_raw and not match(hay):
                continue
            filtered.append(it)
        total = len(filtered)
        start = (pg - 1) * ps
        return {
            "ok": True,
            "items": filtered[start:start + ps],
            "total": total,
            "page": pg,
            "page_size": ps,
            "total_pages": max(1, (total + ps - 1) // ps),
            "uploads_dir": CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads"),
            "torrents_dir": os.path.join(CONFIG["STATE_DIR"], "created"),
        }

    def delete_upload(self, upload_id, delete_file=True):
        uid = str(upload_id or "").strip()
        if not uid:
            return {"ok": False, "error": "Missing upload_id"}
        items = load_uploads()
        target = None
        kept = []
        for it in items:
            if str(it.get("id")) == uid:
                target = it
            else:
                kept.append(it)
        if not target:
            return {"ok": False, "error": "Upload record not found"}
        if delete_file:
            tp = target.get("torrent_path") or ""
            if tp and os.path.isfile(tp):
                try:
                    os.remove(tp)
                except OSError:
                    pass
            sp = target.get("source_path") or ""
            up_base = os.path.realpath(CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads"))
            if sp and os.path.exists(sp) and os.path.realpath(sp).startswith(up_base + os.sep):
                try:
                    if os.path.isdir(sp):
                        shutil.rmtree(sp, ignore_errors=True)
                    else:
                        os.remove(sp)
                except OSError:
                    pass
        save_uploads(kept)
        with self.lock:
            self.history = [h for h in self.history if str(h.get("id")) != uid]
            save_history(self.history)
        return {"ok": True}

    def bulk_delete_uploads(self, upload_ids, delete_files=True):
        removed = 0
        for uid in (upload_ids or []):
            if self.delete_upload(uid, delete_file=delete_files).get("ok"):
                removed += 1
        return {"ok": True, "removed": removed}


    # --------------------------------------------------------------------------
    # ROBUST CUSTOM URL TORRENT SEARCH ENGINE (AUTO-DETECT + SSRF GUARD)
    # --------------------------------------------------------------------------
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

    def panic_wipe(self):
        with self.lock:
            self.history = []
        res = panic_wipe_traces()
        return res

    def delete_all_user_data(self):
        """Permanently delete KYOKO history, search history, saved uploads, temp zips, and logs."""
        with self.lock:
            self.history = []
            self.logs.clear()
        save_history([])
        save_search_history({})
        save_uploads([])
        wiped = ["history", "search_history", "uploads", "logs"]
        for dkey in ("UPLOADS_DIR", "TORRENTS_DIR", "TMP_ZIPS_DIR"):
            dpath = CONFIG.get(dkey)
            if dpath and os.path.isdir(dpath):
                try:
                    for fn in os.listdir(dpath):
                        fp = os.path.join(dpath, fn)
                        if os.path.isfile(fp) or os.path.islink(fp):
                            os.unlink(fp)
                        elif os.path.isdir(fp):
                            shutil.rmtree(fp, ignore_errors=True)
                    wiped.append(dkey.lower())
                except OSError:
                    pass
        panic_wipe_traces()
        return {"ok": True, "wiped": wiped, "message": "All KYOKO user data (history, search logs, saved uploads, and temp archives) has been deleted."}

    def export_e2ee_backup(self, passphrase):
        payload = {
            "version": "KYOKO-2.5",
            "exported_at": time.time(),
            "settings": dict(self.settings),
            "shortcuts": load_shortcuts(),
            "history": list(self.history),
            "uploads": load_uploads(),
        }
        return encrypt_e2ee_vault(payload, passphrase)

    def import_e2ee_backup(self, vault, passphrase):
        dec = decrypt_e2ee_vault(vault, passphrase)
        if not dec.get("ok"):
            return dec
        data = dec["data"]
        if isinstance(data.get("settings"), dict):
            self.update_settings(data["settings"])
        if isinstance(data.get("shortcuts"), dict):
            save_shortcuts(data["shortcuts"])
        if isinstance(data.get("history"), list):
            with self.lock:
                self.history = data["history"][:500]
            save_history(self.history)
        if isinstance(data.get("uploads"), list):
            save_uploads(data["uploads"][:300])
        return {"ok": True, "decrypted": True}


def dispatch_api(manager, endpoint, payload):
    payload = payload or {}
    if endpoint in ("poll", "api/poll"):
        return manager.snapshot()

    if endpoint in ("settings", "api/settings"):
        if payload:
            res = manager.update_settings(payload)
            res["state"] = manager.snapshot()
            return res
        return {"ok": True, "settings": dict(manager.settings)}

    if endpoint in ("add", "api/add"):
        raw_text = payload.get("text", "")
        uploads = payload.get("files", [])
        auto_drive = payload.get("auto_drive")
        category = payload.get("category", "Default")
        tags = payload.get("tags") or []
        start_paused = bool(payload.get("start_paused", False))
        if IN_COLAB and auto_drive and not is_drive_mounted():
            try:
                colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
            except Exception as e:
                return {"ok": False, "error": f"Drive connection failed: {e}", "state": manager.snapshot()}
        res = manager.add_batch(
            raw_text=raw_text,
            uploaded_files=uploads,
            auto_drive=bool(auto_drive) if (IN_COLAB and auto_drive is not None) else None,
            category=category,
            tags=tags,
            start_paused=start_paused,
        )
        res["state"] = manager.snapshot()
        return res

    if endpoint in ("action", "api/action"):
        act = payload.get("action")
        jid = payload.get("job_id")
        res = {"ok": False, "error": "Unknown action"}
        try:
            if act == "pause":
                res = manager.pause_job(jid)
            elif act == "resume":
                res = manager.resume_job(jid)
            elif act == "remove":
                res = manager.remove_job(jid, delete_files=payload.get("delete_files", True))
            elif act == "pause_all":
                res = manager.pause_all()
            elif act == "resume_all":
                res = manager.resume_all()
            elif act == "clear_finished":
                res = manager.clear_finished()
            elif act == "set_parallel":
                res = manager.set_max_parallel(payload.get("count", 4))
            elif act == "set_speed_limit":
                res = manager.set_speed_limit(payload.get("limit", "0"))
            elif act == "set_ul_limit":
                res = manager.set_ul_limit(payload.get("limit", "0"))
            elif act == "toggle_alt_speed":
                res = manager.toggle_alt_speed(payload.get("enabled"))
            elif act == "set_sequential":
                res = manager.set_sequential(payload.get("enabled", False))
            elif act == "update_settings":
                res = manager.update_settings(payload.get("settings") or {})
            elif act == "get_details":
                res = manager.get_job_details(jid)
            elif act == "select_files":
                res = manager.select_files(jid, payload.get("indices") or [])
            elif act == "set_job_limits":
                res = manager.set_job_limits(jid, payload.get("dl_limit", "0"), payload.get("ul_limit", "0"))
            elif act == "set_job_meta":
                res = manager.set_job_meta(
                    jid,
                    category=payload.get("category"),
                    tags=payload.get("tags"),
                    sequential=payload.get("sequential"),
                )
            elif act == "add_trackers":
                res = manager.add_trackers(jid, payload.get("trackers", ""))
            elif act == "move_job":
                res = manager.move_job(jid, payload.get("direction", "up"))
            elif act == "add_rss":
                res = manager.add_rss_feed(
                    payload.get("name", ""),
                    payload.get("url", ""),
                    payload.get("pattern", ""),
                    payload.get("category", "Default"),
                    payload.get("enabled", True),
                )
            elif act == "remove_rss":
                res = manager.remove_rss_feed(payload.get("feed_id", ""))
            elif act == "poll_rss":
                res = manager.poll_rss_feeds()
            elif act == "search":
                res = manager.search_torrents_paged(
                    payload.get("query", ""),
                    source=payload.get("source", "all"),
                    page=payload.get("page", 1),
                    page_size=payload.get("page_size", 12),
                    min_seeders=payload.get("min_seeders", 0),
                    use_regex=bool(payload.get("regex", False)),
                )
            elif act == "get_history":
                res = manager.get_history(
                    query=payload.get("query", ""),
                    category=payload.get("category", "all"),
                    status=payload.get("status", "all"),
                    page=payload.get("page", 1),
                    page_size=payload.get("page_size", 15),
                    use_regex=bool(payload.get("regex", False)),
                )
            elif act == "delete_history":
                res = manager.delete_history_entry(payload.get("entry_id", ""))
            elif act == "delete_history_range":
                res = manager.delete_history_range(payload.get("start_ts"), payload.get("end_ts"))
            elif act == "clear_history":
                res = manager.clear_history()
            elif act == "open_in_folder":
                res = manager.open_in_folder(path=payload.get("path"), job_id=jid)
            elif act == "create_torrent":
                res = manager.create_torrent(
                    target_path=payload.get("path", ""),
                    uploaded_files=payload.get("files"),
                    name=payload.get("name", ""),
                    trackers=payload.get("trackers", ""),
                    comment=payload.get("comment", ""),
                    piece_length=payload.get("piece_length", 0),
                    private=bool(payload.get("private", False)),
                    web_seeds=payload.get("web_seeds", ""),
                    auto_seed=bool(payload.get("auto_seed", True)),
                )
            elif act == "browse_dir":
                res = manager.browse_dir(payload.get("path"), include_files=bool(payload.get("include_files", False)))
            elif act == "create_dir":
                res = manager.create_dir(payload.get("parent"), payload.get("name"))
            elif act == "bulk_action":
                res = manager.bulk_action(
                    payload.get("sub_action", ""),
                    payload.get("job_ids") or [],
                    category=payload.get("category"),
                    delete_files=payload.get("delete_files", True),
                )
            elif act == "reset_settings":
                res = manager.reset_settings()
            elif act == "add_custom_search":
                res = manager.add_custom_search_url(payload.get("name", ""), payload.get("url", ""))
            elif act == "remove_custom_search":
                res = manager.remove_custom_search_url(payload.get("id", ""))
            elif act == "set_auto_drive":
                enabled = bool(payload.get("enabled", False))
                if IN_COLAB and enabled and not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                res = manager.set_auto_drive(enabled)
            elif act == "mount_drive":
                if IN_COLAB and not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                mounted = is_drive_mounted()
                synced = manager.sync_all_unsynced().get("started", 0) if (mounted and manager.auto_drive) else 0
                res = {"ok": mounted, "synced": synced}
            elif act == "sync_drive":
                if IN_COLAB and not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                res = manager.start_drive_sync(jid, selected_path=payload.get("path"))
            elif act == "sync_all_drive":
                if IN_COLAB and not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                res = manager.sync_all_unsynced()
            elif act == "prepare_zip":
                res = manager.prepare_zip(jid)
            elif act == "consume_zip_ready":
                zp = manager.consume_zip_ready(jid)
                res = {"ok": bool(zp), "path": zp}
            elif act == "force_start":
                res = manager.force_start_job(jid)
            elif act == "rename":
                res = manager.rename_job(jid, payload.get("name", ""))
            elif act == "toggle_job_sequential":
                res = manager.toggle_job_sequential(jid, payload.get("enabled"))
            elif act == "set_share_limits":
                res = manager.set_job_share_limits(jid, payload.get("seed_ratio", 0.0), payload.get("seed_time", 0))
            elif act == "recheck":
                res = manager.recheck_job(jid)
            elif act == "move_location":
                res = manager.move_job_location(jid, payload.get("path", ""))
            elif act == "get_logs":
                res = manager.get_logs()
            elif act == "export_settings":
                res = manager.export_settings_json()
            elif act == "import_settings":
                res = manager.import_settings_json(payload.get("config") or {})
            elif act == "get_shortcuts":
                res = manager.get_shortcuts()
            elif act == "save_shortcuts":
                res = manager.save_shortcuts_map(payload.get("shortcuts") or {})
            elif act == "reset_shortcuts":
                res = manager.reset_shortcuts_map()
            elif act == "get_search_history":
                res = manager.get_search_history(payload.get("scope", "all"))
            elif act == "add_search_history":
                res = manager.add_search_history(payload.get("scope", "global"), payload.get("query", ""))
            elif act == "delete_search_history":
                res = manager.delete_search_history(payload.get("scope", "global"), payload.get("query", ""))
            elif act == "clear_search_history":
                res = manager.clear_search_history(payload.get("scope", "all"))
            elif act == "bulk_delete_history":
                res = manager.bulk_delete_history(payload.get("entry_ids") or [])
            elif act == "zip_items":
                res = manager.zip_items(
                    paths=payload.get("paths"),
                    job_ids=payload.get("job_ids"),
                    history_ids=payload.get("history_ids"),
                    archive_name=payload.get("archive_name", "kyoko_bundle.zip"),
                    force_zip=bool(payload.get("force_zip", False)),
                )
            elif act == "scan_item":
                res = manager.scan_item(
                    job_id=jid,
                    history_id=payload.get("history_id"),
                    path=payload.get("path"),
                )
            elif act == "export_backup":
                res = manager.export_signed_backup()
            elif act == "import_backup":
                res = manager.import_signed_backup(payload.get("bundle") or {})
            elif act == "get_uploads":
                res = manager.get_uploads(
                    query=payload.get("query", ""),
                    page=payload.get("page", 1),
                    page_size=payload.get("page_size", 12),
                    use_regex=bool(payload.get("regex", False)),
                )
            elif act == "delete_upload":
                res = manager.delete_upload(payload.get("upload_id", ""), delete_file=bool(payload.get("delete_file", True)))
            elif act == "bulk_delete_uploads":
                res = manager.bulk_delete_uploads(payload.get("upload_ids") or [], delete_files=bool(payload.get("delete_files", True)))
            elif act == "search_custom_url":
                res = manager.search_custom_url(
                    url=payload.get("url", ""),
                    query=payload.get("query", ""),
                    save_source=bool(payload.get("save_source", False)),
                    source_name=payload.get("source_name", ""),
                )
            elif act == "panic_wipe":
                res = manager.panic_wipe()
            elif act == "delete_all_user_data":
                res = manager.delete_all_user_data()
            elif act == "export_e2ee_backup":
                res = manager.export_e2ee_backup(payload.get("passphrase", ""))
            elif act == "import_e2ee_backup":
                res = manager.import_e2ee_backup(payload.get("vault") or {}, payload.get("passphrase", ""))
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        res["state"] = manager.snapshot()
        return res

    return {"ok": False, "error": "Unknown endpoint"}
