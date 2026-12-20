# kyoko/engine_parts/aria2.py — Isolated aria2c JSON-RPC daemon wrapper.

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
    ensure_aria2_installed, resolve_aria2_binary, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)


class Aria2Engine:
    """Manages an isolated, configurable aria2c JSON-RPC daemon."""

    def __init__(self):
        self.proc = None
        self.port = None
        self.secret = uuid.uuid4().hex
        self.endpoint = None
        self._rpc_lock = threading.Lock()
        self._restart_lock = threading.Lock()
        self._http_conn = None
        self._last_settings = None
        self._last_restart_at = 0.0

    def start(self, settings=None, max_parallel=None, speed_limit=None, log_fn=None):
        self.stop()
        ensure_aria2_installed(log_fn=log_fn)
        cfg = dict(settings or load_settings())
        if max_parallel is not None:
            cfg["max_parallel"] = int(max_parallel)
        if speed_limit is not None:
            cfg["dl_limit"] = str(speed_limit)

        self._last_settings = dict(cfg)
        self.port = find_free_port()
        self.endpoint = f"http://127.0.0.1:{self.port}/jsonrpc"
        os.makedirs(CONFIG["WORK_DIR"], exist_ok=True)
        os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)

        active_dl = cfg["alt_dl_limit"] if cfg.get("alt_speed_enabled") else cfg.get("dl_limit", "0")
        active_ul = cfg["alt_ul_limit"] if cfg.get("alt_speed_enabled") else cfg.get("ul_limit", "0")
        seed_time = max(0, int(cfg.get("seed_time", 0) or 0))
        seed_ratio = max(0.0, float(cfg.get("seed_ratio", 0.0) or 0.0))
        bt_port = int(cfg.get("bt_port", 6881) or 6881)
        is_android = bool(os.environ.get("ANDROID_ROOT") or os.environ.get("ANDROID_DATA") or os.environ.get("KYOKO_ARIA2_BIN"))
        raw_mp = str(cfg.get("max_peers", "auto") or "auto").strip().lower()
        max_peers = (110 if is_android else 200) if raw_mp == "auto" else max(10, min(500, int(raw_mp)))
        raw_psl = str(cfg.get("bt_request_peer_speed_limit", "auto") or "auto").strip().lower()
        peer_speed_limit = ("1M" if is_android else "2M") if (not raw_psl or raw_psl == "auto") else raw_psl.upper()

        file_alloc = "none" if is_android else (cfg.get("file_allocation") if cfg.get("file_allocation") in ("none", "prealloc", "trunc", "falloc") else "trunc")
        dht_path = os.path.join(CONFIG["STATE_DIR"], "dht.dat")
        dht6_path = os.path.join(CONFIG["STATE_DIR"], "dht6.dat")
        log_path = os.path.join(CONFIG["STATE_DIR"], "aria2.log")
        aria2_bin = resolve_aria2_binary() or "aria2c"

        effective_peers = min(140, max_peers) if is_android else max_peers
        effective_open_files = min(64, max(32, int(cfg.get("bt_max_open_files", 64) or 64))) if is_android else max(16, min(2048, int(cfg.get("bt_max_open_files", 256) or 256)))
        effective_cache_mb = min(24, max(16, int(cfg.get("disk_cache_mb", 16) or 16))) if is_android else max(16, min(256, int(cfg.get("disk_cache_mb", 64) or 64)))
        listen_port_arg = f"{bt_port}-{min(65535, bt_port + 64)}" if is_android else str(bt_port)
        enable_dht = bool(cfg.get("enable_dht", True))

        def _has_ipv6():
            import socket as _sock
            try:
                with _sock.socket(_sock.AF_INET6, _sock.SOCK_DGRAM) as s6:
                    s6.settimeout(0.2)
                    s6.connect(("2001:4860:4860::8888", 53))
                    return True
            except Exception:
                return False

        enable_dht6 = enable_dht and bool(cfg.get("enable_dht6", True)) and _has_ipv6()
        enable_lpd = bool(cfg.get("enable_lpd", True))
        tr_to = max(3, min(120, int(cfg.get("tracker_timeout", 15) or 15)))
        tr_conn_to = min(10, tr_to) if is_android else tr_to
        tr_read_to = min(12, tr_to) if is_android else tr_to
        mc_srv = min(8, max(1, int(cfg.get("max_connections_per_server", 8) or 8))) if is_android else max(1, min(16, int(cfg.get("max_connections_per_server", 16) or 16)))
        split_cnt = min(8, max(1, int(cfg.get("split_count", 8) or 8))) if is_android else max(1, min(64, int(cfg.get("split_count", 16) or 16)))

        cmd = [
            aria2_bin,
            "--enable-rpc=true",
            "--rpc-listen-all=false",
            f"--rpc-listen-port={self.port}",
            f"--rpc-secret={self.secret}",
            "--rpc-max-request-size=32M",
            f"--max-concurrent-downloads={max(1, min(16, int(cfg.get('max_parallel', 4))))}",
            f"--max-overall-download-limit={active_dl or '0'}",
            f"--max-overall-upload-limit={active_ul or '0'}",
            f"--max-connection-per-server={mc_srv}",
            f"--split={split_cnt}",
            f"--min-split-size={cfg.get('min_split_size') or '1M'}",
            f"--listen-port={listen_port_arg}",
            f"--bt-max-peers={effective_peers}",
            f"--bt-max-open-files={effective_open_files}",
            f"--disk-cache={effective_cache_mb}M",
            f"--optimize-concurrent-downloads={'true' if cfg.get('optimize_concurrent_downloads', True) else 'false'}",
            f"--async-dns={'false' if is_android else 'true'}",
            "--enable-mmap=false",
            f"--bt-request-peer-speed-limit={peer_speed_limit}",
            f"--bt-tracker-connect-timeout={tr_conn_to}",
            f"--bt-tracker-timeout={tr_read_to}",
            "--bt-tracker-interval=0",
            "--bt-min-crypto-level=arc4",
            f"--bt-require-crypto={'true' if cfg.get('require_crypto') else 'false'}",
            f"--enable-dht={'true' if enable_dht else 'false'}",
            f"--enable-dht6={'true' if enable_dht6 else 'false'}",
            f"--dht-file-path={dht_path}",
            "--dht-entry-point=router.bittorrent.com:6881",
            f"--bt-enable-lpd={'true' if enable_lpd else 'false'}",
            f"--enable-peer-exchange={'true' if cfg.get('enable_pex', True) else 'false'}",
            "--follow-torrent=true",
            f"--bt-save-metadata={'true' if cfg.get('save_metadata', True) else 'false'}",
            "--bt-load-saved-metadata=true",
            "--rpc-save-upload-metadata=true",
            f"--seed-time={seed_time}",
            f"--seed-ratio={seed_ratio:.2f}",
            "--bt-detach-seed-only=true",
            f"--file-allocation={file_alloc}",
            "--continue=true",
            f"--allow-overwrite={'true' if cfg.get('allow_overwrite', True) else 'false'}",
            "--auto-file-renaming=false",
            f"--bt-stop-timeout={CONFIG['STALL_TIMEOUT_SEC']}",
            "--console-log-level=error" if is_android else "--console-log-level=warn",
            "--summary-interval=0",
        ]
        if enable_dht6:
            cmd.extend([f"--dht-file-path6={dht6_path}", "--dht-entry-point6=dht.transmissionbt.com:6881"])
        if is_android:
            cmd.extend([
                f"--dht-listen-port={listen_port_arg}",
                "--bt-hash-check-seed=false",
                "--lowest-speed-limit=0",
                "--check-certificate=false",
                "--max-download-result=50",
                "--auto-save-interval=120",
                "--bt-enable-hook-after-hash-check=false",
            ])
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

        def _spawn_and_wait(argv):
            log_fh = None
            try:
                log_fh = open(log_path, "ab")
                self.proc = subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=log_fh)
            except Exception:
                self.proc = subprocess.Popen(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            finally:
                if log_fh is not None:
                    try:
                        log_fh.close()
                    except Exception:
                        pass
            for _ in range(35):
                if self.proc.poll() is not None:
                    return False
                try:
                    self._rpc_raw_ping()
                    return True
                except Exception:
                    time.sleep(0.15)
            return False

        if _spawn_and_wait(cmd):
            return

        # Fallback minimal command (guards against Android aria2c builds missing optional flags)
        self.stop()
        self.port = find_free_port()
        self.endpoint = f"http://127.0.0.1:{self.port}/jsonrpc"
        fallback_cmd = [
            aria2_bin,
            "--enable-rpc=true",
            "--rpc-listen-all=false",
            f"--rpc-listen-port={self.port}",
            f"--rpc-secret={self.secret}",
            f"--listen-port={listen_port_arg}",
            f"--bt-max-peers={effective_peers}",
            f"--bt-request-peer-speed-limit={peer_speed_limit}",
            f"--disk-cache={effective_cache_mb}M",
            f"--max-connection-per-server={mc_srv}",
            f"--split={split_cnt}",
            f"--file-allocation={file_alloc}",
            "--enable-dht=true",
            f"--dht-file-path={dht_path}",
            "--enable-peer-exchange=true",
            "--follow-torrent=true",
            "--continue=true",
            "--allow-overwrite=true",
            "--auto-file-renaming=false",
            "--check-certificate=false",
            f"--async-dns={'false' if is_android else 'true'}",
            "--dht-entry-point=router.bittorrent.com:6881",
            "--enable-mmap=false",
            "--bt-tracker-interval=0",
            "--summary-interval=0",
        ]
        if _spawn_and_wait(fallback_cmd):
            return

        tail = ""
        try:
            if os.path.exists(log_path):
                with open(log_path, "r", encoding="utf-8", errors="ignore") as lf:
                    tail = lf.read()[-300:].strip()
        except Exception:
            pass
        raise RuntimeError(f"aria2c JSON-RPC daemon failed to initialize. {tail}".strip())

    def _rpc_raw_ping(self):
        payload = json.dumps({
            "jsonrpc": "2.0",
            "id": "ping",
            "method": "aria2.getVersion",
            "params": [f"token:{self.secret}"],
        }, separators=(",", ":")).encode("utf-8")
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
        try:
            conn.request("POST", "/jsonrpc", body=payload, headers={"Content-Type": "application/json"})
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8", errors="ignore")
            if resp.status >= 400:
                raise RuntimeError(f"HTTP {resp.status}")
            body = json.loads(raw)
            if "error" in body:
                raise RuntimeError(body["error"].get("message", "RPC error"))
            return body["result"]
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _ensure_alive(self):
        if self.port is not None and self.proc is not None and self.proc.poll() is None:
            return True
        now = time.monotonic()
        with self._restart_lock:
            if self.port is not None and self.proc is not None and self.proc.poll() is None:
                return True
            if now - self._last_restart_at < 3.0:
                return False
            self._last_restart_at = now
            try:
                self.start(settings=self._last_settings)
                return True
            except Exception:
                return False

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
        if self.port is None or (self.proc is not None and self.proc.poll() is not None):
            self._ensure_alive()
        with self._rpc_lock:
            last_err = None
            for attempt in range(2):
                try:
                    if self.port is None:
                        raise RuntimeError("aria2c engine is not running")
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
