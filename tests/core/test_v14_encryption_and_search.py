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


if __name__ == "__main__":
    unittest.main()
