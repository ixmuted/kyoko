"""Unit tests for KYOKO HTTP middleware (IP allowlist, rate limiter, audit log)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from kyoko.http.middleware import RateLimiter, SecurityAuditLog, is_ip_allowed


class TestHttpMiddleware(unittest.TestCase):
    def test_loopback_always_allowed(self) -> None:
        for ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
            self.assertTrue(is_ip_allowed(ip, {"lan_enabled": False}))

    def test_lan_disabled_blocks_non_loopback(self) -> None:
        self.assertFalse(is_ip_allowed("192.168.1.42", {"lan_enabled": False, "lan_allowed_ips": "192.168.1.0/24"}))

    def test_lan_cidr_and_exact_ip(self) -> None:
        settings = {"lan_enabled": True, "lan_allowed_ips": "192.168.1.0/24, 10.0.0.5"}
        self.assertTrue(is_ip_allowed("192.168.1.99", settings))
        self.assertTrue(is_ip_allowed("10.0.0.5", settings))
        self.assertFalse(is_ip_allowed("10.0.0.6", settings))
        self.assertFalse(is_ip_allowed("not-an-ip", settings))
        self.assertFalse(is_ip_allowed("", settings))

    def test_rate_limiter_enforces_bucket_separately(self) -> None:
        rl = RateLimiter(window_seconds=60.0)
        ok1, _ = rl.check("127.0.0.1", limit=2, is_search=False)
        ok2, _ = rl.check("127.0.0.1", limit=2, is_search=False)
        ok3, retry = rl.check("127.0.0.1", limit=2, is_search=False)
        self.assertTrue(ok1)
        self.assertTrue(ok2)
        self.assertFalse(ok3)
        self.assertGreaterEqual(retry, 1)

        # Search bucket is independent
        ok_search, _ = rl.check("127.0.0.1", limit=1, is_search=True)
        self.assertTrue(ok_search)

    def test_security_audit_log_records_and_persists(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            log_file = Path(tmpdir) / "security.log"
            audit = SecurityAuditLog(maxlen=3, log_path_provider=lambda: str(log_file))
            audit.record("TEST_EVENT", "detail-1", persist=True)
            entries = audit.entries()
            self.assertEqual(len(entries), 1)
            self.assertIn("TEST_EVENT: detail-1", entries[0])
            self.assertIn("TEST_EVENT: detail-1", log_file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
