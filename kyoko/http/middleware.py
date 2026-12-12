"""HTTP security middleware: IP/CIDR allowlisting, sliding-window rate limiting, and audit logging."""

from __future__ import annotations

import ipaddress
import os
import re
import threading
import time
from collections import defaultdict, deque
from typing import Any, Callable

from kyoko.config import CONFIG

_LOOPBACK_ADDRS = frozenset({"127.0.0.1", "::1", "::ffff:127.0.0.1"})


def is_ip_allowed(client_ip: str, settings: dict[str, Any]) -> bool:
    """Return True if *client_ip* is loopback or explicitly listed in LAN allowlist."""
    if not client_ip:
        return False
    if client_ip in _LOOPBACK_ADDRS:
        return True
    if not settings.get("lan_enabled", False):
        return False
    raw_list = str(settings.get("lan_allowed_ips") or "").strip()
    if not raw_list:
        return False
    try:
        addr = ipaddress.ip_address(client_ip.replace("::ffff:", ""))
    except ValueError:
        return False
    for item in re.split(r"[,\s;]+", raw_list):
        item = item.strip()
        if not item:
            continue
        try:
            if "/" in item:
                if addr in ipaddress.ip_network(item, strict=False):
                    return True
            elif addr == ipaddress.ip_address(item):
                return True
        except ValueError:
            continue
    return False


class RateLimiter:
    """Thread-safe per-IP 60-second sliding-window rate limiter for API and search routes."""

    def __init__(self, window_seconds: float = 60.0) -> None:
        self._window = window_seconds
        self._lock = threading.Lock()
        self._api_buckets: dict[str, deque[float]] = defaultdict(deque)
        self._search_buckets: dict[str, deque[float]] = defaultdict(deque)

    def check(self, client_ip: str, limit: int, *, is_search: bool = False) -> tuple[bool, int]:
        """Record a request if under *limit*. Returns ``(allowed, retry_after_seconds)``."""
        if limit <= 0:
            return True, 0
        now = time.time()
        bucket = self._search_buckets[client_ip] if is_search else self._api_buckets[client_ip]
        with self._lock:
            while bucket and (now - bucket[0]) > self._window:
                bucket.popleft()
            if len(bucket) >= limit:
                retry = max(1, int(self._window - (now - bucket[0])))
                return False, retry
            bucket.append(now)
        return True, 0


class SecurityAuditLog:
    """Thread-safe bounded audit ring buffer with optional append-only log persistence."""

    def __init__(self, maxlen: int = 250, log_path_provider: Callable[[], str | None] | None = None) -> None:
        self._lock = threading.Lock()
        self._entries: deque[str] = deque(maxlen=maxlen)
        self._log_path_provider = log_path_provider

    def record(self, event: str, detail: str = "", *, persist: bool = True) -> str:
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] {event}: {detail}" if detail else f"[{ts}] {event}"
        with self._lock:
            self._entries.append(line)
        if persist:
            try:
                log_path = (
                    self._log_path_provider()
                    if callable(self._log_path_provider)
                    else CONFIG.get("SECURITY_LOG_FILE")
                )
                if log_path:
                    os.makedirs(os.path.dirname(log_path), exist_ok=True)
                    with open(log_path, "a", encoding="utf-8") as fh:
                        fh.write(line + "\n")
            except OSError:
                pass
        return line

    def entries(self) -> list[str]:
        with self._lock:
            return list(self._entries)
