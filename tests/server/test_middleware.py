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

    def test_cors_origin_prefix_bypass_blocked_and_extension_allowed(self):
        from app.server.middleware import KyokoHandlerBase

        class _FakeHandler(KyokoHandlerBase):
            def __init__(self, origin, ip="127.0.0.1", settings=None):
                self.headers = {"Origin": origin}
                self.client_address = (ip, 54321)
                self.server_ref = KyokoHttpServer("/tmp", port=0, settings_provider=lambda: dict(settings or DEFAULT_SETTINGS))

        # Malicious lookalike origins must be rejected
        self.assertFalse(_FakeHandler("http://localhost.evil.com")._is_valid_origin())
        self.assertFalse(_FakeHandler("http://127.0.0.1.evil.com")._is_valid_origin())
        self.assertFalse(_FakeHandler("http://localhost@evil.com")._is_valid_origin())
        # Legitimate local and desktop extension origins must be allowed
        self.assertTrue(_FakeHandler("http://127.0.0.1:8787")._is_valid_origin())
        self.assertTrue(_FakeHandler("http://localhost:8787")._is_valid_origin())
        self.assertTrue(_FakeHandler("chrome-extension://abcdefghijklmnop")._is_valid_origin())
        self.assertTrue(_FakeHandler("moz-extension://1234-5678")._is_valid_origin())
        # Non-loopback client spoofing extension origin must be rejected when unpinned
        self.assertFalse(_FakeHandler("chrome-extension://abcdefghijklmnop", ip="192.168.1.50")._is_valid_origin())

    def test_ipv4_mapped_ipv6_ssrf_blocked(self):
        from app.core.guards import _is_blocked_ssrf_host
        from app.core.security import validate_safe_external_url

        for addr in ("::ffff:127.0.0.1", "::ffff:169.254.169.254", "::ffff:10.0.0.1", "localhost.localdomain"):
            self.assertTrue(_is_blocked_ssrf_host(addr), f"Expected blocked host: {addr}")
        ok, _, _ = validate_safe_external_url("http://[::ffff:127.0.0.1]:8787/api/ext_pair")
        self.assertFalse(ok)

    def test_libtorrent_binds_net_interface(self):
        from app.engine.libtorrent import build_speed_settings_pack

        cfg = dict(DEFAULT_SETTINGS)
        cfg["net_interface"] = "wg0"
        cfg["bt_port"] = 51413
        pack = build_speed_settings_pack(cfg)
        self.assertEqual(pack["listen_interfaces"], "wg0:51413")
        self.assertEqual(pack["outgoing_interfaces"], "wg0")

    def test_ext_pair_desktop_loopback_and_lan_cookie_guard(self):
        import threading
        import urllib.request
        import urllib.error
        import json

        srv = KyokoHttpServer(
            "/tmp",
            port=0,
            settings_provider=lambda: dict(DEFAULT_SETTINGS),
            page_provider=lambda route: "<html>ok</html>",
        )
        srv.start()
        try:
            base = f"http://127.0.0.1:{srv.port}"
            # Desktop extension auto-connect over loopback must succeed
            req = urllib.request.Request(
                f"{base}/api/ext_pair",
                headers={"Origin": "chrome-extension://desktoptestext", "X-Kyoko-Ext": "1"},
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(data["ok"])
                self.assertEqual(data["token"], srv.token)
            # Cross-site fetch to /api/ext_pair must be blocked
            req_xs = urllib.request.Request(
                f"{base}/api/ext_pair",
                headers={"Origin": "https://evil.example", "Sec-Fetch-Site": "cross-site"},
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req_xs, timeout=3)
            self.assertEqual(ctx.exception.code, 403)
            # Loopback GET / still sets kyoko_session cookie for desktop UI
            with urllib.request.urlopen(f"{base}/", timeout=3) as resp:
                set_cookie = resp.headers.get("Set-Cookie", "")
                self.assertIn("kyoko_session=", set_cookie)
        finally:
            srv.stop()

if __name__ == "__main__":
    unittest.main()
