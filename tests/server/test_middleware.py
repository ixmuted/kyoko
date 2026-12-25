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
        self.assertTrue(_FakeHandler("chrome-extension://abcdefghijklmnopabcdefghijklmnop")._is_valid_origin())
        self.assertTrue(_FakeHandler("moz-extension://12345678-1234-5678-1234-567812345678")._is_valid_origin())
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
        import hashlib
        import secrets
        import urllib.request
        import urllib.error
        import json

        srv = KyokoHttpServer(
            "/tmp",
            port=0,
            api_handler=lambda ep, payload: {"ok": True, "settings": {"theme": "dark", "proxy_url": "socks5://user:pass@127.0.0.1:9050"}},
            settings_provider=lambda: dict(DEFAULT_SETTINGS),
            page_provider=lambda route: "<html>ok</html>",
        )
        srv.start()
        try:
            base = f"http://127.0.0.1:{srv.port}"
            ext_origin = "chrome-extension://" + ("a" * 32)
            # Single-GET /api/ext_pair must NEVER leak the master token
            req_plain = urllib.request.Request(
                f"{base}/api/ext_pair",
                headers={"Origin": ext_origin, "X-Kyoko-Ext": "1"},
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx_p:
                urllib.request.urlopen(req_plain, timeout=3)
            self.assertEqual(ctx_p.exception.code, 403)

            # Step 1: Challenge
            req_ch = urllib.request.Request(
                f"{base}/api/ext_pair?step=challenge",
                headers={"Origin": ext_origin, "X-Kyoko-Ext": "1"},
            )
            with urllib.request.urlopen(req_ch, timeout=3) as resp:
                ch = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(ch["ok"])
                self.assertEqual(ch["step"], "challenge")
                self.assertNotIn("token", ch)

            # Step 2: Verify with single-use challenge proof -> scoped kye_ token
            client_nonce = secrets.token_hex(32)
            proof = hashlib.sha256(
                f"{ch['challenge_mac']}:{client_nonce}:{ext_origin}:{srv.port}".encode("utf-8")
            ).hexdigest()
            verify_body = json.dumps({
                "step": "verify",
                "nonce": ch["nonce"],
                "ts": ch["ts"],
                "challenge_mac": ch["challenge_mac"],
                "client_nonce": client_nonce,
                "proof": proof,
            }).encode("utf-8")
            req_ver = urllib.request.Request(
                f"{base}/api/ext_pair",
                data=verify_body,
                headers={"Origin": ext_origin, "X-Kyoko-Ext": "1", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_ver, timeout=3) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(data["ok"])
                self.assertEqual(data["scope"], "extension")
                ext_tok = data["token"]
                self.assertTrue(ext_tok.startswith("kye_"))
                self.assertNotEqual(ext_tok, srv.token)

            # Replay of the same challenge nonce must be rejected (403)
            req_replay = urllib.request.Request(
                f"{base}/api/ext_pair",
                data=verify_body,
                headers={"Origin": ext_origin, "X-Kyoko-Ext": "1", "Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx_r:
                urllib.request.urlopen(req_replay, timeout=3)
            self.assertEqual(ctx_r.exception.code, 403)

            # Scoped extension token cannot hit /api/security_info or non-theme settings
            req_sec = urllib.request.Request(
                f"{base}/api/security_info",
                data=b"{}",
                headers={"X-Kyoko-Token": ext_tok, "Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx_s:
                urllib.request.urlopen(req_sec, timeout=3)
            self.assertEqual(ctx_s.exception.code, 403)

            req_set = urllib.request.Request(
                f"{base}/api/settings",
                data=json.dumps({"proxy_url": "http://evil.example"}).encode("utf-8"),
                headers={"X-Kyoko-Token": ext_tok, "Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx_st:
                urllib.request.urlopen(req_set, timeout=3)
            self.assertEqual(ctx_st.exception.code, 403)

            # Scoped extension token CAN poll and proxy_url is stripped
            req_poll = urllib.request.Request(
                f"{base}/api/poll",
                data=b"{}",
                headers={"X-Kyoko-Token": ext_tok, "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_poll, timeout=3) as resp:
                pdata = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(pdata["ok"])
                self.assertEqual(pdata["settings"]["theme"], "dark")
                self.assertNotIn("proxy_url", pdata["settings"])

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
