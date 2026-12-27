import base64
import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.core import config as core_config
from app.core import security, security_net


class TestSecurityHardeningV14(unittest.TestCase):
    def test_sanitize_log_text_redacts_proxies_queries_and_tokens(self):
        raw = (
            "Search failed via socks5h://alice:s3cr3t@proxy.corp:1080 "
            "url=https://tracker.test/api?q=confidential+query&token=tok_987654321 "
            "kyoko_session=sess_abcdef123456 Authorization=Bearer eyJ0eXAiOiJKV1Q "
            "proxy_url=http://bob:pw@10.0.0.2:8080"
        )
        clean = security.sanitize_log_text(raw)
        for leaked in (
            "alice",
            "s3cr3t",
            "proxy.corp",
            "confidential+query",
            "tok_987654321",
            "sess_abcdef123456",
            "eyJ0eXAiOiJKV1Q",
            "bob",
            "pw",
        ):
            self.assertNotIn(leaked, clean, f"Leaked sensitive value {leaked!r} in: {clean}")
        self.assertIn("[REDACTED]", clean)

    def test_vault_roundtrip_and_legacy_pbkdf2_compat(self):
        payload = {"settings": {"proxy_url": ""}, "history": ["item1"]}
        pw = "correct-horse-battery-staple"
        enc = security.encrypt_e2ee_vault(payload, pw)
        self.assertTrue(enc["ok"])
        self.assertIn(enc["algorithm"], ("AES-256-GCM+ARGON2ID", "AES-256-GCM+PBKDF2-SHA512"))
        dec = security.decrypt_e2ee_vault(enc, pw)
        self.assertTrue(dec["ok"])
        self.assertEqual(dec["data"], payload)

        # Wrong passphrase must fail
        bad = security.decrypt_e2ee_vault(enc, "wrong-passphrase-12345")
        self.assertFalse(bad["ok"])

        # Legacy PBKDF2-HMAC-SHA512 vault must still decrypt cleanly
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM

        salt = b"0123456789abcdef"
        nonce = b"123456789012"
        key = hashlib.pbkdf2_hmac("sha512", pw.encode("utf-8"), salt, 210_000, dklen=32)
        ct = AESGCM(key).encrypt(nonce, json.dumps(payload).encode("utf-8"), b"KYOKO-E2EE-V1")
        legacy_vault = {
            "format": "KYOKO-E2EE-VAULT-1",
            "algorithm": "AES-256-GCM+PBKDF2-SHA512",
            "kdf_iterations": 210_000,
            "salt_b64": base64.b64encode(salt).decode("ascii"),
            "nonce_b64": base64.b64encode(nonce).decode("ascii"),
            "ciphertext_b64": base64.b64encode(ct).decode("ascii"),
        }
        dec_legacy = security.decrypt_e2ee_vault(legacy_vault, pw)
        self.assertTrue(dec_legacy["ok"])
        self.assertEqual(dec_legacy["data"], payload)

        # Out-of-range Argon2id parameters must be rejected
        bad_a2 = dict(legacy_vault, algorithm="AES-256-GCM+ARGON2ID", kdf_memory_kib=1024, kdf_iterations=1, kdf_parallelism=1)
        res_bad = security.decrypt_e2ee_vault(bad_a2, pw)
        self.assertFalse(res_bad["ok"])

    def test_at_rest_key_dpapi_sealing_and_migration(self):
        with tempfile.TemporaryDirectory() as td:
            key_file = Path(td) / "security" / "keys" / ".kyoko_aes256.key"
            key_file.parent.mkdir(parents=True, exist_ok=True)
            legacy_key = os.urandom(32)
            key_file.write_bytes(legacy_key)

            with mock.patch.dict(core_config.CONFIG, {"AES_KEY_FILE": str(key_file), "STATE_DIR": td}):
                with mock.patch.object(security_net.sys, "platform", "win32"), \
                     mock.patch.object(security_net, "_dpapi_protect", side_effect=lambda b: b"SEALED:" + b), \
                     mock.patch.object(security_net, "_dpapi_unprotect", side_effect=lambda b: b[len(b"SEALED:"):] if b.startswith(b"SEALED:") else None):
                    loaded = security_net._get_or_create_at_rest_key()
                    self.assertEqual(loaded, legacy_key)
                    self.assertEqual(security_net.get_at_rest_key_storage_backend(), "windows-dpapi")
                    # File on disk must now be DPAPI-sealed, not raw 32 bytes
                    on_disk = key_file.read_bytes()
                    self.assertTrue(on_disk.startswith(security_net._DPAPI_MAGIC))
                    # Subsequent load unseals the exact same key
                    loaded2 = security_net._get_or_create_at_rest_key()
                    self.assertEqual(loaded2, legacy_key)

    def test_dependabot_and_ci_audit_configured(self):
        repo_root = Path(__file__).resolve().parents[2]
        dep = (repo_root / ".github" / "dependabot.yml").read_text(encoding="utf-8")
        for eco in ('"pip"', '"cargo"', '"gradle"', '"github-actions"'):
            self.assertIn(eco, dep)
        ci = (repo_root / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        self.assertIn("pip-audit", ci)
        self.assertIn("cargo audit", ci)


if __name__ == "__main__":
    unittest.main()
