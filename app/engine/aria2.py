import os
import re
import json
import time
import uuid
import secrets
import tempfile
import threading
import subprocess
import http.client

from app.core.config import (
    CONFIG,
    find_free_port,
    ensure_aria2_installed,
    resolve_aria2_binary,
    load_settings,
)

_MAX_RPC_RESPONSE_BYTES = 16 * 1024 * 1024  # 16 MiB cap


def _chmod_private(path):
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _strip_conf_value(val):
    """Strip CR/LF/NUL characters before writing a value to aria2 --conf-path."""
    return re.sub(r"[\x00\r\n]+", "", str(val or ""))


def _b(flag):
    return "true" if flag else "false"


def _has_ipv6():
    import socket as _sock
    try:
        with _sock.socket(_sock.AF_INET6, _sock.SOCK_DGRAM) as s6:
            s6.settimeout(0.2)
            s6.connect(("2001:4860:4860::8888", 53))
            return True
    except Exception:
        return False


class Aria2Engine:
    """Manages an isolated, configurable aria2c JSON-RPC daemon."""

    name = "aria2"

    def __init__(self):
        self.proc = None
        self.port = None
        self.secret = secrets.token_hex(32)
        self.endpoint = None
        self._rpc_lock = threading.Lock()
        self._restart_lock = threading.Lock()
        self._http_conn = None
        self._last_settings = None
        self._last_restart_at = 0.0
        self._stopping = False
        self._conf_path = None

    def _cleanup_conf_file(self):
        cp = self._conf_path
        self._conf_path = None
        if cp:
            try:
                os.unlink(cp)
            except OSError:
                pass

    def _write_conf_file(self, secret, proxy=""):
        """Persist secrets (rpc-secret, all-proxy) in a 0600 temp file instead of argv."""
        state_dir = CONFIG["STATE_DIR"]
        os.makedirs(state_dir, exist_ok=True)
        fd, path = tempfile.mkstemp(prefix=".kyoko_aria2_", suffix=".conf", dir=state_dir)
        lines = [f"rpc-secret={_strip_conf_value(secret)}"]
        if proxy:
            lines.append(f"all-proxy={_strip_conf_value(proxy)}")
        data = ("\n".join(lines) + "\n").encode("utf-8")
        try:
            _chmod_private(path)
            with os.fdopen(fd, "wb") as fh:
                fh.write(data)
                fh.flush()
            _chmod_private(path)
            return path
        except Exception:
            try:
                os.unlink(path)
            except OSError:
                pass
            raise

    def _build_cmd(self, aria2_bin, conf_path, cfg, dht_path, dht6_path, fallback=False):
        active_dl = cfg["alt_dl_limit"] if cfg.get("alt_speed_enabled") else cfg.get("dl_limit", "0")
        active_ul = cfg["alt_ul_limit"] if cfg.get("alt_speed_enabled") else cfg.get("ul_limit", "0")
        seed_time = max(0, int(cfg.get("seed_time", 360) or 0)) if cfg.get("seed_downloads", False) else 0
        seed_ratio = max(0.0, float(cfg.get("seed_ratio", 0.0) or 0.0))
        bt_port = max(1024, min(65535, int(cfg.get("bt_port", 6881) or 6881)))
        raw_mp = str(cfg.get("max_peers", "auto") or "auto").strip().lower()
        max_peers = 200 if raw_mp == "auto" else max(10, min(500, int(raw_mp)))
        raw_psl = str(cfg.get("bt_request_peer_speed_limit", "auto") or "auto").strip().lower()
        peer_speed_limit = "50M" if (not raw_psl or raw_psl == "auto") else _strip_conf_value(raw_psl.upper())

        file_alloc = cfg.get("file_allocation") if cfg.get("file_allocation") in ("none", "prealloc", "trunc", "falloc") else "trunc"
        effective_open_files = max(16, min(2048, int(cfg.get("bt_max_open_files", 256) or 256)))
        effective_cache_mb = max(16, min(256, int(cfg.get("disk_cache_mb", 64) or 64)))
        anon = bool(cfg.get("anonymous_mode", False)) or bool(cfg.get("privacy_mask_ip", False))
        enable_dht = bool(cfg.get("enable_dht", True)) and not (anon and bool(cfg.get("disable_dht_anon", True)))
        enable_dht6 = (not anon) and enable_dht and bool(cfg.get("enable_dht6", True)) and _has_ipv6()
        disable_ipv6 = anon or not enable_dht6
        enable_lpd = bool(cfg.get("enable_lpd", True)) and not (anon and bool(cfg.get("disable_lpd_pex_anon", True)))
        enable_pex = bool(cfg.get("enable_pex", True)) and not (anon and bool(cfg.get("disable_lpd_pex_anon", True)))
        req_crypto = bool(cfg.get("require_crypto")) or anon
        allow_ow = bool(cfg.get("allow_overwrite", True))
        net_iface = _strip_conf_value(str(cfg.get("net_interface") or "").strip())
        tr_to = max(3, min(120, int(cfg.get("tracker_timeout", 15) or 15)))
        mc_srv = max(1, min(16, int(cfg.get("max_connections_per_server", 16) or 16)))
        split_cnt = max(1, min(64, int(cfg.get("split_count", 16) or 16)))

        cmd = [
            aria2_bin,
            f"--conf-path={conf_path}",
            "--enable-rpc=true",
            "--rpc-listen-all=false",
            f"--rpc-listen-port={self.port}",
            "--rpc-max-request-size=32M",
            f"--max-concurrent-downloads={max(1, min(16, int(cfg.get('max_parallel', 4) or 4)))}",
            f"--max-overall-download-limit={_strip_conf_value(active_dl or '0')}",
            f"--max-overall-upload-limit={_strip_conf_value(active_ul or '0')}",
            f"--max-connection-per-server={mc_srv}",
            f"--split={split_cnt}",
            f"--min-split-size={_strip_conf_value(cfg.get('min_split_size') or '1M')}",
            f"--listen-port={bt_port}",
            f"--bt-max-peers={max_peers}",
            f"--bt-request-peer-speed-limit={peer_speed_limit}",
            f"--disk-cache={effective_cache_mb}M",
            "--async-dns=false",
            f"--disable-ipv6={_b(disable_ipv6)}",
            "--enable-mmap=false",
            f"--bt-tracker-connect-timeout={tr_to}",
            f"--bt-tracker-timeout={tr_to}",
            "--bt-tracker-interval=0",
            "--bt-min-crypto-level=arc4",
            f"--bt-require-crypto={_b(req_crypto)}",
            f"--enable-dht={_b(enable_dht)}",
            f"--enable-dht6={_b(enable_dht6)}",
            f"--dht-file-path={dht_path}",
            f"--bt-enable-lpd={_b(enable_lpd)}",
            f"--enable-peer-exchange={_b(enable_pex)}",
            "--follow-torrent=true",
            f"--bt-save-metadata={_b(cfg.get('save_metadata', True))}",
            f"--seed-time={seed_time}",
            f"--seed-ratio={seed_ratio:.2f}",
            f"--file-allocation={file_alloc}",
            "--continue=true",
            f"--allow-overwrite={_b(allow_ow)}",
            "--auto-file-renaming=false",
            f"--bt-stop-timeout={CONFIG['STALL_TIMEOUT_SEC']}",
            "--summary-interval=0",
            f"--max-tries={max(0, min(30, int(cfg.get('max_tries', 8) or 0)))}",
            f"--retry-wait={max(0, min(60, int(cfg.get('piece_retry_wait', 2) or 0)))}",
            f"--connect-timeout={max(3, min(120, int(cfg.get('connect_timeout', 15) or 15)))}",
            f"--reuse-uri={_b(cfg.get('reuse_uri', True))}",
            f"--check-integrity={_b(cfg.get('check_integrity'))}",
        ]
        if enable_dht:
            cmd.append("--dht-entry-point=router.bittorrent.com:6881")
        if enable_dht6:
            cmd.extend([f"--dht-file-path6={dht6_path}", "--dht-entry-point6=dht.transmissionbt.com:6881"])
        if not fallback:
            cmd.extend([
                f"--bt-max-open-files={effective_open_files}",
                f"--optimize-concurrent-downloads={_b(cfg.get('optimize_concurrent_downloads', True))}",
                "--bt-load-saved-metadata=true",
                "--rpc-save-upload-metadata=true",
                "--bt-detach-seed-only=true",
                "--console-log-level=warn",
            ])
        if cfg.get("user_agent"):
            cmd.append(f"--user-agent={_strip_conf_value(cfg['user_agent'])[:120]}")
        if cfg.get("first_last_piece"):
            cmd.append("--bt-prioritize-piece=head=2M,tail=2M")
        if net_iface:
            cmd.append(f"--interface={net_iface}")
        return cmd

    def _start_unlocked(self, settings=None, max_parallel=None, speed_limit=None, log_fn=None):
        self._stop_internal()
        ensure_aria2_installed(log_fn=log_fn)
        cfg = dict(settings or load_settings())
        from app.engine.helpers import effective_proxy_url
        _eff_proxy = (effective_proxy_url(cfg) or "").strip().lower()
        if (
            cfg.get("anonymous_mode")
            or cfg.get("privacy_mask_ip")
            or cfg.get("privacy_kill_switch")
            or _eff_proxy.startswith("socks")
        ):
            raise RuntimeError(
                "aria2c does not safely proxy BitTorrent peer/DHT traffic over SOCKS or Anonymous Mode. Switch engine to libtorrent."
            )
        if max_parallel is not None:
            cfg["max_parallel"] = int(max_parallel)
        if speed_limit is not None:
            cfg["dl_limit"] = str(speed_limit)

        self._last_settings = dict(cfg)
        self.secret = secrets.token_hex(32)
        self.port = find_free_port()
        self.endpoint = f"http://127.0.0.1:{self.port}/jsonrpc"
        os.makedirs(CONFIG["WORK_DIR"], exist_ok=True)
        os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)

        dht_path = CONFIG.get("DHT_FILE") or os.path.join(CONFIG["STATE_DIR"], "engine", "sessions", "dht.dat")
        dht6_path = CONFIG.get("DHT6_FILE") or os.path.join(CONFIG["STATE_DIR"], "engine", "sessions", "dht6.dat")
        log_path = CONFIG.get("ARIA2_LOG_FILE") or os.path.join(CONFIG["STATE_DIR"], "logs", "aria2.log")
        sess_path = CONFIG.get("SESSION_FILE") or os.path.join(CONFIG["STATE_DIR"], "engine", "sessions", "aria2.session")
        for fp in (log_path, dht_path, dht6_path, sess_path):
            if fp:
                os.makedirs(os.path.dirname(fp), mode=0o700, exist_ok=True)
            if fp and os.path.exists(fp):
                _chmod_private(fp)
        aria2_bin = resolve_aria2_binary() or "aria2c"

        from app.engine.helpers import effective_proxy_url
        eff_proxy = effective_proxy_url(cfg)

        def _spawn_and_wait(argv):
            log_fh = None
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
            try:
                fd = os.open(log_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
                _chmod_private(log_path)
                log_fh = os.fdopen(fd, "ab")
                self.proc = subprocess.Popen(
                    argv,
                    stdout=subprocess.DEVNULL,
                    stderr=log_fh,
                    creationflags=creationflags,
                )
            except Exception:
                self.proc = subprocess.Popen(
                    argv,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=creationflags,
                )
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

        self._conf_path = self._write_conf_file(self.secret, eff_proxy)
        try:
            cmd = self._build_cmd(aria2_bin, self._conf_path, cfg, dht_path, dht6_path, fallback=False)
            if _spawn_and_wait(cmd):
                return

            self._stop_internal()
            self.port = find_free_port()
            self.endpoint = f"http://127.0.0.1:{self.port}/jsonrpc"
            self._conf_path = self._write_conf_file(self.secret, eff_proxy)
            fallback_cmd = self._build_cmd(aria2_bin, self._conf_path, cfg, dht_path, dht6_path, fallback=True)
            if _spawn_and_wait(fallback_cmd):
                return
        finally:
            self._cleanup_conf_file()

        tail = ""
        try:
            if os.path.exists(log_path):
                with open(log_path, "r", encoding="utf-8", errors="ignore") as lf:
                    tail = lf.read()[-300:].strip()
        except Exception:
            pass
        raise RuntimeError(f"aria2c JSON-RPC daemon failed to initialize. {tail}".strip())

    def start(self, settings=None, max_parallel=None, speed_limit=None, log_fn=None):
        with self._restart_lock:
            return self._start_unlocked(
                settings=settings,
                max_parallel=max_parallel,
                speed_limit=speed_limit,
                log_fn=log_fn,
            )

    def _read_capped(self, resp):
        chunks = []
        total = 0
        while True:
            buf = resp.read(65536)
            if not buf:
                break
            total += len(buf)
            if total > _MAX_RPC_RESPONSE_BYTES:
                raise RuntimeError("aria2c RPC response exceeded size cap")
            chunks.append(buf)
        return b"".join(chunks).decode("utf-8", errors="ignore")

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
            raw = self._read_capped(resp)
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
        if self._stopping:
            return False
        if self.port is not None and self.proc is not None and self.proc.poll() is None:
            return True
        now = time.monotonic()
        with self._restart_lock:
            if self._stopping:
                return False
            if self.port is not None and self.proc is not None and self.proc.poll() is None:
                return True
            if now - self._last_restart_at < 3.0:
                return False
            self._last_restart_at = now
            try:
                self._start_unlocked(settings=self._last_settings)
                return True
            except Exception:
                return False

    def _stop_internal(self):
        prev_stopping = self._stopping
        self._stopping = True
        try:
            if self.proc and self.proc.poll() is None:
                try:
                    self._send_jsonrpc(
                        json.dumps({
                            "jsonrpc": "2.0",
                            "id": "shutdown",
                            "method": "aria2.forceShutdown",
                            "params": [f"token:{self.secret}"],
                        }, separators=(",", ":")).encode("utf-8"),
                        allow_restart=False,
                    )
                    self.proc.wait(timeout=3)
                except Exception:
                    try:
                        self.proc.kill()
                        self.proc.wait(timeout=2)
                    except Exception:
                        pass
            if self._http_conn is not None:
                try:
                    self._http_conn.close()
                except Exception:
                    pass
                self._http_conn = None
            self.proc = None
            self._cleanup_conf_file()
        finally:
            self._stopping = prev_stopping

    def stop(self):
        self._stop_internal()

    def _send_jsonrpc(self, data, allow_restart=True):
        if allow_restart and (self.port is None or (self.proc is not None and self.proc.poll() is not None)):
            self._ensure_alive()
        with self._rpc_lock:
            last_err = None
            for _attempt in range(2):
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
                    raw = self._read_capped(resp)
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
