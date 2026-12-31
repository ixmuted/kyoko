import re
import unittest
from pathlib import Path

from app.core.config import parse_batch_text_inputs
from app.core.guards import filter_web_seeds, is_valid_magnet_or_hash
from app.engine.libtorrent_config import build_speed_settings_pack


class TestUtpWebSeedAndParity(unittest.TestCase):
    def test_web_seeds_https_only_ssrf_and_bounds(self):
        candidates = [
            "http://cdn.example.com/file.iso",  # insecure HTTP -> blocked
            "https://user:pass@cdn.example.com/file.iso",  # creds -> blocked
            "https://127.0.0.1/file.iso",  # loopback -> blocked
            "https://169.254.169.254/latest/meta-data/",  # cloud metadata -> blocked
            "https://192.168.1.10/file.iso",  # private LAN -> blocked
            "https://nas.local/file.iso",  # .local -> blocked
            "https://cdn.example.com/" + ("a" * 1050),  # > 1024 chars -> blocked
            "https://cdn1.example.com/file.iso",
            "HTTPS://CDN1.EXAMPLE.COM/file.iso",  # case-insensitive duplicate
            "https://cdn2.example.com/file.iso",
            "https://cdn3.example.com/file.iso",
            "https://cdn4.example.com/file.iso",
            "https://cdn5.example.com/file.iso",
            "https://cdn6.example.com/file.iso",
            "https://cdn7.example.com/file.iso",
            "https://cdn8.example.com/file.iso",
            "https://cdn9.example.com/file.iso",  # exceeds cap of 8
        ]
        cleaned = filter_web_seeds(candidates)
        self.assertEqual(len(cleaned), 8)
        self.assertTrue(all(u.startswith("https://cdn") for u in cleaned))
        self.assertNotIn("https://cdn9.example.com/file.iso", cleaned)

    def test_utp_setting_and_proxy_leak_guards(self):
        p_default = build_speed_settings_pack({"enable_utp": True})
        self.assertTrue(p_default["enable_incoming_utp"])
        self.assertTrue(p_default["enable_outgoing_utp"])

        p_off = build_speed_settings_pack({"enable_utp": False})
        self.assertFalse(p_off["enable_incoming_utp"])
        self.assertFalse(p_off["enable_outgoing_utp"])

        p_proxy = build_speed_settings_pack({"enable_utp": True, "proxy_url": "socks5://127.0.0.1:9050"})
        self.assertFalse(p_proxy["enable_incoming_utp"])
        self.assertFalse(p_proxy["enable_outgoing_utp"])

        p_anon = build_speed_settings_pack({"enable_utp": True, "anonymous_mode": True})
        self.assertFalse(p_anon["enable_incoming_utp"])
        self.assertFalse(p_anon["enable_outgoing_utp"])

        p_ks = build_speed_settings_pack({"enable_utp": True, "privacy_kill_switch": True})
        self.assertFalse(p_ks["enable_incoming_utp"])
        self.assertFalse(p_ks["enable_outgoing_utp"])

    def test_batch_parsing_urns_v2_and_commas(self):
        h40 = "a" * 40
        b32 = "A" * 32
        h64 = "b" * 64
        raw = (
            f"magnet:?xt=urn:btih:{h40}&dn=Alpha,Beta,"
            f"urn:btih:{b32},"
            f"urn:btmh:1220{h64},"
            f"{'c' * 40}"
        )
        valid, invalid = parse_batch_text_inputs(raw, allow_local_paths=False)
        self.assertEqual(invalid, [])
        self.assertEqual(len(valid), 4)
        self.assertIn("Alpha,Beta", valid[0][2])
        self.assertTrue(is_valid_magnet_or_hash(f"urn:btih:{h40}"))
        self.assertTrue(is_valid_magnet_or_hash(f"urn:btih:{b32}"))
        self.assertTrue(is_valid_magnet_or_hash(f"urn:btmh:1220{h64}"))
        self.assertTrue(is_valid_magnet_or_hash(h64))

    def test_standardized_six_digit_error_codes_no_legacy_ky(self):
        root = Path(__file__).resolve().parents[2]
        for rel in ("app/ui/scripts/assets/core_part1.js", "extension/popup/popup_search.js", "docs/ERROR_CODES.md"):
            txt = (root / rel).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"KY-\d{4}", txt), f"Legacy KY- code found in {rel}")
            self.assertIn("ERROR: 400012", txt)
            self.assertIn("ERROR: 900000", txt)


if __name__ == "__main__":
    unittest.main()
