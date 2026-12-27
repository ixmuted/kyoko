"""Tests for v1.4.0 AES-256-GCM at-rest user data encryption and smart torrent search."""

import json
import os
import tempfile
import unittest

from app.core import config as cfg
from app.core.security import decrypt_json_at_rest, encrypt_json_at_rest
from app.engine.search_smart import analyze_smart_query, score_result_relevance

try:
    import cryptography  # noqa: F401
    _HAS_CRYPTO = True
except ImportError:
    _HAS_CRYPTO = False


class TestV14EncryptionAndSmartSearch(unittest.TestCase):
    @unittest.skipUnless(_HAS_CRYPTO, "cryptography package required")
    def test_aes256_gcm_at_rest_roundtrip_and_tamper_protection(self):
        orig_work = cfg.CONFIG["WORK_DIR"]
        orig_state = cfg.CONFIG["STATE_DIR"]
        try:
            with tempfile.TemporaryDirectory() as td:
                cfg.configure_paths(work_dir=os.path.join(td, "dl"), state_dir=os.path.join(td, "st"))
                sample = [{"id": "h1", "name": "Ubuntu 24.04 Secret", "magnet": "magnet:?xt=urn:btih:" + "a" * 40}]
                cfg.save_history(sample)
                raw_txt = open(cfg.CONFIG["HISTORY_FILE"], "r", encoding="utf-8").read()
                self.assertNotIn("Ubuntu 24.04 Secret", raw_txt)
                self.assertIn("AES-256-GCM", raw_txt)
                self.assertEqual(cfg.load_history(), sample)

                # Wrong AAD context must fail decryption
                env = json.loads(raw_txt)
                self.assertIsNone(decrypt_json_at_rest(env, "uploads.json"))

                # Tampered ciphertext must fail GCM authentication
                tampered = dict(env)
                tampered["ct_b64"] = "AAAA" + tampered["ct_b64"][4:]
                self.assertIsNone(decrypt_json_at_rest(tampered, "history.json"))

                # Legacy plaintext JSON migrates seamlessly
                with open(cfg.CONFIG["SEARCH_HISTORY_FILE"], "w", encoding="utf-8") as fh:
                    json.dump({"global": ["fedora 41"]}, fh)
                self.assertEqual(cfg.load_search_history(), {"global": ["fedora 41"]})
                cfg.save_search_history({"global": ["fedora 41"]})
                raw_sh = open(cfg.CONFIG["SEARCH_HISTORY_FILE"], "r", encoding="utf-8").read()
                self.assertNotIn("fedora 41", raw_sh)
                self.assertIn("AES-256-GCM", raw_sh)
        finally:
            cfg.configure_paths(work_dir=orig_work, state_dir=orig_state)

    def test_smart_search_long_description_and_typo_ranking(self):
        plan = analyze_smart_query(
            "I am looking for the latest Ubuntu 24.04 desktop Linux ISO torrent download please"
        )
        self.assertEqual(plan["primary"], "ubuntu 24.04 desktop linux iso")
        self.assertIn("24.04", plan["structured"])
        self.assertGreaterEqual(len(plan["variants"]), 2)

        good = score_result_relevance({"name": "Ubuntu-24.04.1-desktop-amd64.iso", "seeders": 150}, plan)
        noise = score_result_relevance({"name": "Completely Unrelated Random File", "seeders": 9999}, plan)
        self.assertGreater(good, 40.0)
        self.assertEqual(noise, 0.0)

        plan_typo = analyze_smart_query("interstelar 2014 1080p")
        typo_score = score_result_relevance({"name": "Interstellar.2014.1080p.BluRay.x264", "seeders": 80}, plan_typo)
        self.assertGreater(typo_score, 40.0)


    def test_at_rest_key_creation_is_thread_safe_and_fails_closed(self):
        from concurrent.futures import ThreadPoolExecutor
        from app.core.security_net import _get_or_create_at_rest_key

        orig_work = cfg.CONFIG["WORK_DIR"]
        orig_state = cfg.CONFIG["STATE_DIR"]
        orig_key = cfg.CONFIG.get("AES_KEY_FILE")
        try:
            with tempfile.TemporaryDirectory() as td:
                cfg.configure_paths(work_dir=os.path.join(td, "dl"), state_dir=os.path.join(td, "st"))
                with ThreadPoolExecutor(max_workers=8) as pool:
                    keys = list(pool.map(lambda _: _get_or_create_at_rest_key(), range(16)))
                self.assertEqual(len(set(keys)), 1)
                self.assertEqual(len(keys[0]), 32)

                # Corrupt existing key file must raise rather than returning an ephemeral key
                key_file = os.path.join(cfg.CONFIG["STATE_DIR"], "security", "keys", ".kyoko_aes256.key")
                with open(key_file, "wb") as fh:
                    fh.write(b"short")
                with self.assertRaises(OSError):
                    _get_or_create_at_rest_key()
        finally:
            cfg.configure_paths(work_dir=orig_work, state_dir=orig_state)
            if orig_key is not None:
                cfg.CONFIG["AES_KEY_FILE"] = orig_key

    def test_socks5h_skips_local_dns_while_blocking_literal_ssrf(self):
        from unittest import mock
        from app.core.security_net import validate_safe_external_url

        with mock.patch("socket.getaddrinfo", side_effect=AssertionError("local DNS leaked")):
            ok, clean, err = validate_safe_external_url("https://example.org/search", skip_dns_resolve=True)
            self.assertTrue(ok, err)
            self.assertEqual(clean, "https://example.org/search")

            ok_loc, _, _ = validate_safe_external_url("http://127.0.0.1/admin", skip_dns_resolve=True)
            self.assertFalse(ok_loc)
            ok_meta, _, _ = validate_safe_external_url("http://169.254.169.254/latest", skip_dns_resolve=True)
            self.assertFalse(ok_meta)

    def test_short_token_does_not_false_positive_substring(self):
        plan = analyze_smart_query("go")
        self.assertGreater(score_result_relevance({"name": "Go Programming Language", "seeders": 10}, plan), 0.0)
        self.assertEqual(score_result_relevance({"name": "Good Morning Algorithm", "seeders": 999}, plan), 0.0)

    def test_search_core_shares_apibay_and_knaben_helpers(self):
        import app.engine.search  # noqa: F401
        from app.engine import search_core
        self.assertTrue(callable(search_core._fetch_apibay_results))
        self.assertTrue(callable(search_core._fetch_knaben_results))

if __name__ == "__main__":
    unittest.main()
