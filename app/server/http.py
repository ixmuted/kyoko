import os
import re
import gzip
import hmac
import json
import time
import base64
import secrets
import threading
import ipaddress
import urllib.parse
from collections import defaultdict, deque
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app.core.config import CONFIG, IN_COLAB
from app.core.security import load_or_create_api_token, rotate_api_token, get_crypto
from app.server.routes import build_handler_class

class KyokoHttpServer:
    """
    10-Tier hardened local-first HTTP server for KYOKO:
      - Tier 1: Loopback-only binding (127.0.0.1) by default; opt-in LAN binding
      - Tier 2: Strict IP / CIDR allowlist for cross-device LAN sharing
      - Tier 3: HttpOnly; SameSite=Strict session cookie + hmac.compare_digest auth
      - Tier 4: Strict Origin CSRF validation
      - Tier 5: Generous per-IP sliding-window API & search rate limiting (429)
      - Tier 6: CSP, nosniff, SAMEORIGIN, no-referrer, Permissions-Policy, CORP headers
      - Tier 7: os.path.realpath symlink & traversal jail on file downloads
      - Tier 10: Security audit log + live token rotation
      - Routes: /, /upload, /history, /settings, /help, /privacy, /terms (/tos), /health, /download, /api/*
    """

    def __init__(self, work_dir, api_handler=None, page_provider=None, port=None, token=None, settings_provider=None):
        self.work_dir = work_dir
        self.api_handler = api_handler
        self.page_provider = page_provider
        self.preferred_port = port
        self.token = load_or_create_api_token(token)
        self.crypto = get_crypto()
        self.settings_provider = settings_provider
        self.port = None
        self.bind_host = "127.0.0.1"
        self._server = None
        self._thread = None
        self._lock = threading.Lock()
        self._rate_api = defaultdict(deque)
        self._rate_search = defaultdict(deque)
        self._sec_log = deque(maxlen=250)
        self._auth_fails = defaultdict(deque)
        self._auth_locked_until = {}

    def _get_settings(self):
        if callable(self.settings_provider):
            try:
                return self.settings_provider() or {}
            except Exception:
                return {}
        return {}

    def audit(self, event, detail=""):
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] {event}: {detail}" if detail else f"[{ts}] {event}"
        with self._lock:
            self._sec_log.append(line)
        s = self._get_settings()
        if s.get("security_audit_enabled", True):
            try:
                log_path = CONFIG.get("SECURITY_LOG_FILE")
                if log_path:
                    os.makedirs(os.path.dirname(log_path), exist_ok=True)
                    with self._lock:
                        with open(log_path, "a", encoding="utf-8") as f:
                            f.write(line + "\n")
                        if os.path.getsize(log_path) > 512 * 1024:
                            with open(log_path, "rb") as rf:
                                rf.seek(-128 * 1024, os.SEEK_END)
                                tail = rf.read()
                            nl = tail.find(b"\n")
                            if nl != -1:
                                tail = tail[nl + 1:]
                            tmp_log = log_path + ".tmp"
                            with open(tmp_log, "wb") as wf:
                                wf.write(tail)
                            os.replace(tmp_log, log_path)
            except Exception:
                pass

    def get_security_logs(self):
        with self._lock:
            return list(self._sec_log)

    def rotate_token(self):
        with self._lock:
            self.token = rotate_api_token()
            tok = self.token
        self.audit("TOKEN_ROTATED", "128-character API token & session cookie rotated")
        return tok

    def rotate_rsa(self):
        info = self.crypto.regenerate_keys()
        self.audit("RSA_KEY_ROTATED", f"New RSA-2048 SHA-512 keypair ({info.get('fingerprint_short','')})")
        return info

    def _is_ip_allowed(self, client_ip):
        if not client_ip:
            return False
        if client_ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
            return True
        s = self._get_settings()
        if not s.get("lan_enabled", False):
            return False
        raw_list = str(s.get("lan_allowed_ips") or "").strip()
        if not raw_list:
            return False
        try:
            addr = ipaddress.ip_address(client_ip.replace("::ffff:", ""))
        except Exception:
            return False
        for item in re.split(r"[,\s;]+", raw_list):
            item = item.strip()
            if not item:
                continue
            try:
                if "/" in item:
                    if addr in ipaddress.ip_network(item, strict=False):
                        return True
                else:
                    if addr == ipaddress.ip_address(item):
                        return True
            except Exception:
                continue
        return False

    def _check_rate(self, client_ip, is_search=False):
        s = self._get_settings()
        limit = int(s.get("search_rate_limit", 1000) if is_search else s.get("api_rate_limit", 5000))
        if limit <= 0:
            return True, 0
        now = time.time()
        window = 60.0
        bucket = self._rate_search[client_ip] if is_search else self._rate_api[client_ip]
        with self._lock:
            while bucket and (now - bucket[0]) > window:
                bucket.popleft()
            if len(bucket) >= limit:
                retry = max(1, int(window - (now - bucket[0])))
                return False, retry
            bucket.append(now)
        return True, 0

    def _check_auth_lockout(self, client_ip):
        now = time.time()
        with self._lock:
            until = self._auth_locked_until.get(client_ip, 0.0)
            if until > now:
                return False, max(1, int(until - now))
            if client_ip in self._auth_locked_until:
                del self._auth_locked_until[client_ip]
        return True, 0

    def _record_auth_failure(self, client_ip):
        now = time.time()
        locked = False
        with self._lock:
            q = self._auth_fails[client_ip]
            while q and (now - q[0]) > 60.0:
                q.popleft()
            q.append(now)
            if len(q) >= 10:
                self._auth_locked_until[client_ip] = now + 60.0
                q.clear()
                locked = True
        if locked:
            self.audit("AUTH_LOCKOUT", f"{client_ip} locked out for 60s after repeated auth failures")

    def _clear_auth_failures(self, client_ip):
        with self._lock:
            self._auth_fails.pop(client_ip, None)

    def start(self):
        s = self._get_settings()
        lan_ok = bool(s.get("lan_enabled", False)) and not IN_COLAB
        self.bind_host = "0.0.0.0" if lan_ok else "127.0.0.1"
        Handler = build_handler_class(self)

        class ReusableThreadingHTTPServer(ThreadingHTTPServer):
            allow_reuse_address = True
            daemon_threads = True

        bind_port = self.preferred_port if self.preferred_port is not None else 0
        try:
            self._server = ReusableThreadingHTTPServer((self.bind_host, bind_port), Handler)
        except OSError:
            self._server = ReusableThreadingHTTPServer((self.bind_host, 0), Handler)

        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        self.audit("SERVER_STARTED", f"Listening on {self.bind_host}:{self.port}")
        return self.port

    def stop(self):
        if self._server:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception:
                pass
            self._server = None
