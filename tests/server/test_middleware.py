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
        # Legitimate local origins must be allowed
        self.assertTrue(_FakeHandler("http://127.0.0.1:8787")._is_valid_origin())
        self.assertTrue(_FakeHandler("http://localhost:8787")._is_valid_origin())
        # Unpinned/unlisted extension origins must be rejected by default (fail-closed)
        self.assertFalse(_FakeHandler("chrome-extension://abcdefghijklmnopabcdefghijklmnop")._is_valid_origin())
        self.assertFalse(_FakeHandler("moz-extension://12345678-1234-5678-1234-567812345678")._is_valid_origin())
        # Explicitly allowlisted Chrome and Firefox extension IDs must be allowed
        pinned_cfg = dict(DEFAULT_SETTINGS, allowed_extension_ids=[
            "abcdefghijklmnopabcdefghijklmnop",
            "12345678-1234-5678-1234-567812345678",
        ])
        self.assertTrue(_FakeHandler("chrome-extension://abcdefghijklmnopabcdefghijklmnop", settings=pinned_cfg)._is_valid_origin())
        self.assertTrue(_FakeHandler("moz-extension://12345678-1234-5678-1234-567812345678", settings=pinned_cfg)._is_valid_origin())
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
        self.assertNotIn("outgoing_interfaces", pack)

    def test_ext_pair_desktop_loopback_and_lan_cookie_guard(self):
        import base64
        import hashlib
        import hmac
        import json
        import secrets
        import time
        import urllib.error
        import urllib.request
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF

        srv = KyokoHttpServer(
            "/tmp",
            port=0,
            api_handler=lambda ep, payload: {"ok": True, "settings": {"theme": "dark", "proxy_url": "socks5://user:pass@127.0.0.1:9050"}},
            settings_provider=lambda: dict(DEFAULT_SETTINGS, allowed_extension_ids=["a" * 32]),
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

            # Step 1: Challenge with ephemeral ECDH P-256 server public key
            req_ch = urllib.request.Request(
                f"{base}/api/ext_pair?step=challenge",
                headers={"Origin": ext_origin, "X-Kyoko-Ext": "1"},
            )
            with urllib.request.urlopen(req_ch, timeout=3) as resp:
                ch = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(ch["ok"])
                self.assertEqual(ch["step"], "challenge")
                self.assertEqual(ch["alg"], "ECDH-P256+HKDF-SHA256+AES-256-GCM")
                self.assertIn("server_pub", ch)
                self.assertNotIn("token", ch)

            # Step 2: Client ECDH keypair + HKDF-SHA256 + proof
            client_priv = ec.generate_private_key(ec.SECP256R1())
            client_pub_raw = client_priv.public_key().public_bytes(
                encoding=serialization.Encoding.X962,
                format=serialization.PublicFormat.UncompressedPoint,
            )
            client_pub_b64 = base64.b64encode(client_pub_raw).decode("ascii")
            client_nonce = secrets.token_hex(32)
            proof = hashlib.sha256(
                f"{ch['challenge_mac']}:{client_nonce}:{ext_origin}:{srv.port}:{client_pub_b64}".encode("utf-8")
            ).hexdigest()
            verify_body = json.dumps({
                "step": "verify",
                "nonce": ch["nonce"],
                "ts": ch["ts"],
                "challenge_mac": ch["challenge_mac"],
                "client_nonce": client_nonce,
                "client_pub": client_pub_b64,
                "proof": proof,
            }).encode("utf-8")
            req_ver = urllib.request.Request(
                f"{base}/api/ext_pair",
                data=verify_body,
                headers={"Origin": ext_origin, "X-Kyoko-Ext": "1", "Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req_ver, timeout=3) as resp:
                env = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(env["ok"])
                self.assertEqual(env["alg"], "ECDH-P256+HKDF-SHA256+AES-256-GCM")
                self.assertNotIn("token", env)
                self.assertNotIn("pop_key", env)

            # Decrypt AES-256-GCM envelope using ECDH-derived key
            server_pub = ec.EllipticCurvePublicKey.from_encoded_point(
                ec.SECP256R1(), base64.b64decode(ch["server_pub"], validate=True)
            )
            shared = client_priv.exchange(ec.ECDH(), server_pub)
            salt = hashlib.sha256(f"{ch['nonce']}:{client_nonce}".encode("utf-8")).digest()
            info = f"KYOKO-EXT-HANDSHAKE-V2|{ext_origin}|{srv.port}".encode("utf-8")
            aes_key = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=info).derive(shared)
            aad = f"KYOKO-EXT-V2|{ext_origin}|{srv.port}|{ch['nonce']}|{client_nonce}".encode("utf-8")
            pt = AESGCM(aes_key).decrypt(base64.b64decode(env["iv"]), base64.b64decode(env["ciphertext"]), aad)
            bundle = json.loads(pt.decode("utf-8"))
            ext_tok = bundle["token"]
            pop_key = base64.b64decode(bundle["pop_key"], validate=True)
            self.assertEqual(bundle["scope"], "extension")
            self.assertTrue(ext_tok.startswith("kye_"))
            self.assertNotEqual(ext_tok, srv.token)
            self.assertEqual(len(pop_key), 32)

            # Replay of the same handshake nonce must be rejected (403)
            req_replay = urllib.request.Request(
                f"{base}/api/ext_pair",
                data=verify_body,
                headers={"Origin": ext_origin, "X-Kyoko-Ext": "1", "Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx_r:
                urllib.request.urlopen(req_replay, timeout=3)
            self.assertEqual(ctx_r.exception.code, 403)

            def pop_headers(path, body_bytes, ts=None, rnonce=None):
                t = str(int(time.time()) if ts is None else ts)
                rn = rnonce or secrets.token_hex(16)
                bh = hashlib.sha256(body_bytes).hexdigest()
                sig = hmac.new(pop_key, f"POST\n{path}\n{t}\n{rn}\n{bh}".encode("utf-8"), hashlib.sha256).hexdigest()
                return {
                    "X-Kyoko-Token": ext_tok,
                    "X-Kyoko-Ts": t,
                    "X-Kyoko-Nonce": rn,
                    "X-Kyoko-Sig": sig,
                    "Content-Type": "application/json",
                }

            # Stolen token WITHOUT PoP signature must be rejected (401)!
            req_stolen = urllib.request.Request(
                f"{base}/api/poll",
                data=b"{}",
                headers={"X-Kyoko-Token": ext_tok, "Content-Type": "application/json"},
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx_stl:
                urllib.request.urlopen(req_stolen, timeout=3)
            self.assertEqual(ctx_stl.exception.code, 401)

            # Scoped PoP-signed request CANNOT hit /api/security_info or non-theme settings (403)
            req_sec = urllib.request.Request(
                f"{base}/api/security_info",
                data=b"{}",
                headers=pop_headers("/api/security_info", b"{}"),
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx_s:
                urllib.request.urlopen(req_sec, timeout=3)
            self.assertEqual(ctx_s.exception.code, 403)

            set_body = json.dumps({"proxy_url": "http://evil.example"}).encode("utf-8")
            req_set = urllib.request.Request(
                f"{base}/api/settings",
                data=set_body,
                headers=pop_headers("/api/settings", set_body),
                method="POST",
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx_st:
                urllib.request.urlopen(req_set, timeout=3)
            self.assertEqual(ctx_st.exception.code, 403)

            # PoP-signed poll SUCCEEDS and proxy_url is stripped
            hdrs_poll = pop_headers("/api/poll", b"{}")
            req_poll = urllib.request.Request(f"{base}/api/poll", data=b"{}", headers=hdrs_poll, method="POST")
            with urllib.request.urlopen(req_poll, timeout=3) as resp:
                pdata = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(pdata["ok"])
                self.assertEqual(pdata["settings"]["theme"], "dark")
                self.assertNotIn("proxy_url", pdata["settings"])

            # Replaying the exact same PoP nonce must be rejected (401)!
            req_poll_replay = urllib.request.Request(f"{base}/api/poll", data=b"{}", headers=hdrs_poll, method="POST")
            with self.assertRaises(urllib.error.HTTPError) as ctx_pr:
                urllib.request.urlopen(req_poll_replay, timeout=3)
            self.assertEqual(ctx_pr.exception.code, 401)

            # Cross-site fetch to /api/ext_pair must be blocked
            req_xs = urllib.request.Request(
                f"{base}/api/ext_pair",
                headers={"Origin": "https://evil.example", "Sec-Fetch-Site": "cross-site"},
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req_xs, timeout=3)
            self.assertEqual(ctx.exception.code, 403)
            # Unlisted extension ID must be rejected (403)
            req_unlisted = urllib.request.Request(
                f"{base}/api/ext_pair?step=challenge",
                headers={"Origin": "chrome-extension://" + ("b" * 32), "X-Kyoko-Ext": "1"},
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx_u:
                urllib.request.urlopen(req_unlisted, timeout=3)
            self.assertEqual(ctx_u.exception.code, 403)
            # Unauthenticated loopback GET / must NOT leak kyoko_session cookie
            with urllib.request.urlopen(f"{base}/", timeout=3) as resp:
                set_cookie = resp.headers.get("Set-Cookie", "")
                self.assertNotIn("kyoko_session=", set_cookie)
            # Authenticated bootstrap GET /?token=<token> mints kyoko_session cookie
            class _NoRedir(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, *a, **kw):
                    return None
            opener_nr = urllib.request.build_opener(_NoRedir())
            with self.assertRaises(urllib.error.HTTPError) as ctx_boot:
                opener_nr.open(f"{base}/?token={srv.token}", timeout=3)
            self.assertEqual(ctx_boot.exception.code, 302)
            self.assertIn("kyoko_session=", ctx_boot.exception.headers.get("Set-Cookie", ""))
        finally:
            srv.stop()


    def test_lan_tls_failure_fails_closed_to_loopback(self):
        import ssl
        import tempfile
        from unittest import mock
        from app.core.config import CONFIG

        with tempfile.TemporaryDirectory() as td:
            srv = KyokoHttpServer(
                work_dir=td,
                port=0,
                token="t" * 128,
                settings_provider=lambda: {
                    "lan_enabled": True,
                    "lan_tls": True,
                    "lan_allowed_cidrs": ["192.168.1.0/24"],
                },
            )
            with mock.patch.dict(CONFIG, {"STATE_DIR": td}), mock.patch.object(ssl, "SSLContext", side_effect=RuntimeError("simulated TLS failure")):
                try:
                    srv.start()
                    self.assertEqual(srv.bind_host, "127.0.0.1")
                    self.assertEqual(srv.scheme, "http")
                    self.assertTrue(bool(srv.lan_tls_error))
                    self.assertEqual(srv._server.server_address[0], "127.0.0.1")
                finally:
                    srv.stop()

    def test_ext_pair_returns_503_when_cryptography_missing(self):
        import json
        import tempfile
        import urllib.error
        import urllib.request
        from unittest import mock
        from app.server.http import CryptoUnavailableError

        with tempfile.TemporaryDirectory() as td:
            srv = KyokoHttpServer(
                work_dir=td,
                port=0,
                token="t" * 128,
                settings_provider=lambda: {"lan_enabled": False, "allowed_extension_ids": ["a" * 32]},
            )
            try:
                port = srv.start()
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/ext_pair?step=challenge",
                    headers={
                        "Origin": "chrome-extension://aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
                        "X-Kyoko-Ext": "1",
                    },
                )
                with mock.patch.object(
                    srv,
                    "create_ext_challenge",
                    side_effect=CryptoUnavailableError("Extension pairing requires the 'cryptography' package."),
                ):
                    with self.assertRaises(urllib.error.HTTPError) as ctx:
                        urllib.request.urlopen(req, timeout=3)
                    self.assertEqual(ctx.exception.code, 503)
                    body = json.loads(ctx.exception.read().decode("utf-8"))
                    self.assertFalse(body.get("ok"))
                    self.assertIn("cryptography", body.get("error", ""))
            finally:
                srv.stop()

if __name__ == "__main__":
    unittest.main()
