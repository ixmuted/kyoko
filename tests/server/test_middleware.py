import unittest

from app.core.config import DEFAULT_SETTINGS
from app.server.http import KyokoHttpServer

class _DummyManager:
    def __init__(self, overrides=None):
        self.settings = dict(DEFAULT_SETTINGS)
        if overrides:
            self.settings.update(overrides)

class TestHttpMiddleware(unittest.TestCase):
    def test_loopback_ip_allowed_by_default(self):
        srv = KyokoHttpServer("/tmp", port=0, settings_provider=lambda: dict(DEFAULT_SETTINGS))
        self.assertTrue(srv._is_ip_allowed("127.0.0.1"))
        self.assertTrue(srv._is_ip_allowed("::1"))
        self.assertFalse(srv._is_ip_allowed("192.168.1.50"))

    def test_lan_allowlist_cidr(self):
        mgr = _DummyManager({"lan_enabled": True, "lan_allowed_ips": "192.168.1.0/24"})
        srv = KyokoHttpServer("/tmp", port=0, settings_provider=lambda: mgr.settings)
        self.assertTrue(srv._is_ip_allowed("192.168.1.42"))
        self.assertFalse(srv._is_ip_allowed("10.0.0.5"))

    def test_rate_limiter_enforces_limit(self):
        mgr = _DummyManager({"api_rate_limit": 2})
        srv = KyokoHttpServer("/tmp", port=0, settings_provider=lambda: mgr.settings)
        self.assertTrue(srv._check_rate("127.0.0.1", False)[0])
        self.assertTrue(srv._check_rate("127.0.0.1", False)[0])
        self.assertFalse(srv._check_rate("127.0.0.1", False)[0])

if __name__ == "__main__":
    unittest.main()
