"""Hardened 10-Tier local/LAN HTTP & JSON API server."""

from __future__ import annotations

import threading
from http.server import ThreadingHTTPServer
from typing import Any, Callable

from kyoko.http.handler import build_request_handler
from kyoko.http.middleware import RateLimiter, SecurityAuditLog, is_ip_allowed
from kyoko.security import get_crypto, load_or_create_api_token, rotate_api_token


class ReusableThreadingHTTPServer(ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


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

    def __init__(
        self,
        work_dir: str,
        api_handler: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
        page_provider: Callable[[str], str] | None = None,
        port: int | None = None,
        token: str | None = None,
        settings_provider: Callable[[], dict[str, Any]] | None = None,
    ) -> None:
        self.work_dir = work_dir
        self.api_handler = api_handler
        self.page_provider = page_provider
        self.preferred_port = port
        self.token = load_or_create_api_token(token)
        self.crypto = get_crypto()
        self.settings_provider = settings_provider
        self.port: int | None = None
        self.bind_host = "127.0.0.1"
        self._server: ReusableThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._rate_limiter = RateLimiter(window_seconds=60.0)
        self._audit_log = SecurityAuditLog(maxlen=250)

    def _get_settings(self) -> dict[str, Any]:
        if callable(self.settings_provider):
            try:
                return self.settings_provider() or {}
            except Exception:
                return {}
        return {}

    def audit(self, event: str, detail: str = "") -> None:
        persist = bool(self._get_settings().get("security_audit_enabled", True))
        self._audit_log.record(event, detail, persist=persist)

    def get_security_logs(self) -> list[str]:
        return self._audit_log.entries()

    def rotate_token(self) -> str:
        with self._lock:
            self.token = rotate_api_token()
            tok = self.token
        self.audit("TOKEN_ROTATED", "128-character API token & session cookie rotated")
        return tok

    def rotate_rsa(self) -> dict[str, Any]:
        info = self.crypto.regenerate_keys()
        self.audit("RSA_KEY_ROTATED", f"New RSA-2048 SHA-512 keypair ({info.get('fingerprint_short', '')})")
        return info

    def _is_ip_allowed(self, client_ip: str) -> bool:
        return is_ip_allowed(client_ip, self._get_settings())

    def _check_rate(self, client_ip: str, is_search: bool = False) -> tuple[bool, int]:
        s = self._get_settings()
        limit = int(s.get("search_rate_limit", 1000) if is_search else s.get("api_rate_limit", 5000))
        return self._rate_limiter.check(client_ip, limit, is_search=is_search)

    def start(self) -> int:
        s = self._get_settings()
        self.bind_host = "0.0.0.0" if s.get("lan_enabled", False) else "127.0.0.1"
        handler_cls = build_request_handler(self)

        bind_port = self.preferred_port if self.preferred_port is not None else 0
        try:
            self._server = ReusableThreadingHTTPServer((self.bind_host, bind_port), handler_cls)
        except OSError:
            self._server = ReusableThreadingHTTPServer((self.bind_host, 0), handler_cls)

        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        self.audit("SERVER_STARTED", f"Listening on {self.bind_host}:{self.port}")
        return self.port

    def stop(self) -> None:
        if self._server:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception:
                pass
            self._server = None
