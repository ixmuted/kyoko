import os
import tempfile
import time
import unittest

from app.core import guards
from app.ui.pages.upload import UPLOAD_JS
from app.ui.scripts.core import CORE_JS
from app.ui.tokens import page_shell

class GuardsAndUploadsTest(unittest.TestCase):
    def test_host_header_dns_rebinding_guard(self):
        self.assertTrue(guards.is_valid_host("127.0.0.1:6888", lan_enabled=False))
        self.assertTrue(guards.is_valid_host("localhost:6888", lan_enabled=False))
        self.assertTrue(guards.is_valid_host("[::1]:6888", lan_enabled=False))
        self.assertFalse(guards.is_valid_host("evil.attacker.com:6888", lan_enabled=False))
        self.assertFalse(guards.is_valid_host("192.168.1.50:6888", lan_enabled=False))
        self.assertTrue(guards.is_valid_host("192.168.1.50:6888", lan_enabled=True))
        self.assertFalse(guards.is_valid_host("8.8.8.8:6888", lan_enabled=True))

    def test_content_length_bounds_guard(self):
        ok, clen, code, _ = guards.parse_content_length("1024", guards.MAX_JSON_BYTES)
        self.assertTrue(ok and clen == 1024 and code == 200)
        ok, _, code, _ = guards.parse_content_length("-5", guards.MAX_JSON_BYTES)
        self.assertFalse(ok)
        self.assertEqual(code, 400)
        ok, _, code, _ = guards.parse_content_length("abc", guards.MAX_JSON_BYTES)
        self.assertFalse(ok)
        self.assertEqual(code, 400)
        ok, _, code, _ = guards.parse_content_length(str(guards.MAX_UPLOAD_BYTES + 1), guards.MAX_UPLOAD_BYTES)
        self.assertFalse(ok)
        self.assertEqual(code, 413)

    def test_json_depth_and_node_guard(self):
        shallow = {"a": [1, 2, {"b": "ok"}]}
        self.assertTrue(guards.check_json_depth(shallow))
        deep = {}
        cur = deep
        for _ in range(30):
            nxt = {}
            cur["x"] = nxt
            cur = nxt
        self.assertFalse(guards.check_json_depth(deep))

    def test_filename_and_batch_id_sanitization(self):
        self.assertEqual(guards.sanitize_batch_id("b_123abc_xyz"), "b_123abc_xyz")
        self.assertEqual(guards.sanitize_batch_id("../escape"), "")
        self.assertEqual(guards.sanitize_batch_id("short"), "")
        self.assertEqual(guards.sanitize_upload_name("../../etc/passwd"), "passwd")
        self.assertEqual(guards.sanitize_upload_name("CON.txt"), "_CON.txt")
        self.assertEqual(guards.sanitize_upload_name(".."), "file.bin")
        self.assertEqual(guards.sanitize_upload_name("a\x00b\r\nc.mp4"), "ab c.mp4")

    def test_path_containment_and_symlink_guards(self):
        with tempfile.TemporaryDirectory() as td:
            sub = os.path.join(td, "child")
            os.makedirs(sub)
            self.assertTrue(guards.is_within_dir(sub, td))
            self.assertFalse(guards.is_within_dir(os.path.join(td, "..", "outside"), td))
            link = os.path.join(td, "sym")
            os.symlink(sub, link)
            self.assertTrue(guards.has_symlink_component(link, td))
            self.assertFalse(guards.has_symlink_component(sub, td))

    def test_ssrf_tracker_webseed_and_magnet_guards(self):
        trs = guards.filter_tracker_urls([
            "udp://tracker.opentrackr.org:1337/announce",
            "http://127.0.0.1:8080/announce",
            "http://169.254.169.254/latest/meta-data",
            "file:///etc/passwd",
            "wss://tracker.openwebtorrent.com",
        ])
        self.assertEqual(trs, [
            "udp://tracker.opentrackr.org:1337/announce",
            "wss://tracker.openwebtorrent.com",
        ])
        ws = guards.filter_web_seeds([
            "https://cdn.example.com/file.iso",
            "ftp://example.com/file.iso",
            "http://localhost/secret",
        ])
        self.assertEqual(ws, ["https://cdn.example.com/file.iso"])
        self.assertTrue(guards.is_valid_magnet_or_hash("magnet:?xt=urn:btih:" + "a" * 40))
        self.assertTrue(guards.is_valid_magnet_or_hash("a" * 40))
        self.assertFalse(guards.is_valid_magnet_or_hash("javascript:alert(1)"))

    def test_piece_length_header_and_atomic_write_guards(self):
        self.assertEqual(guards.clamp_piece_length(0), 0)
        self.assertEqual(guards.clamp_piece_length(262144), 262144)
        self.assertEqual(guards.clamp_piece_length(12345), 0)
        self.assertEqual(guards.safe_header_value("ok\r\nX-Evil: 1"), "ok X-Evil: 1")
        with tempfile.TemporaryDirectory() as td:
            p = os.path.join(td, "state.json")
            guards.atomic_write_json(p, {"ok": True, "n": 42})
            self.assertTrue(os.path.isfile(p))

    def test_consume_upload_batch_single_and_stale_cleanup(self):
        with tempfile.TemporaryDirectory() as td:
            staging = os.path.join(td, ".staging")
            old_dir = os.path.join(staging, "b_oldstale123")
            os.makedirs(old_dir)
            old_ts = time.time() - 40000
            os.utime(old_dir, (old_ts, old_ts))

            bid = "b_freshbatch1"
            bdir = os.path.join(staging, bid)
            os.makedirs(bdir)
            with open(os.path.join(bdir, "movie.mkv"), "wb") as f:
                f.write(b"kyoko-streamed-payload")

            promoted = guards.consume_upload_batch(bid, td)
            self.assertTrue(os.path.isfile(promoted))
            self.assertEqual(os.path.basename(promoted), "movie.mkv")
            self.assertEqual(os.path.dirname(os.path.dirname(promoted)), td)
            self.assertFalse(os.path.exists(bdir))
            self.assertFalse(os.path.exists(old_dir))

    def test_ui_contracts_for_view_all_and_2gb_uploads(self):
        self.assertNotIn("sb-more-btn", CORE_JS)
        self.assertIn("va.hidden = filtered.length <= SB_RECENT_MAX", CORE_JS)
        html = page_shell("Test", "upload", "", standalone=True)
        self.assertIn('id="sbViewAll" href="/history" hidden', html)
        self.assertIn("/api/upload_file", UPLOAD_JS)
        self.assertIn("2 * 1024 * 1024 * 1024", UPLOAD_JS)

    def test_pagination_clamping_and_xxe_xml_guard(self):
        pg, ps, tp, start = guards.clamp_page(99, 20, 35)
        self.assertEqual((pg, ps, tp, start), (2, 20, 2, 20))
        pg2, ps2, tp2, start2 = guards.clamp_page("invalid", 500, 0)
        self.assertEqual((pg2, ps2, tp2, start2), (1, 100, 1, 0))
        self.assertTrue(guards.is_safe_xml("<rss><channel></channel></rss>"))
        self.assertFalse(guards.is_safe_xml("<!DOCTYPE foo [<!ENTITY xxe SYSTEM 'file:///etc/passwd'>]>"))


    def test_nat64_rfc6052_and_rfc8215_ssrf_unwrapping(self):
        import ipaddress
        self.assertFalse(guards.is_non_public_ip(ipaddress.ip_address("64:ff9b::1.1.1.1")))
        self.assertFalse(guards.is_non_public_ip(ipaddress.ip_address("64:ff9b:1::1.1.1.1")))
        self.assertFalse(guards.is_non_public_ip(ipaddress.ip_address("64:ff9b:1:abcd::8.8.8.8")))
        for bad in (
            "64:ff9b::127.0.0.1",
            "64:ff9b::10.0.0.1",
            "64:ff9b::169.254.169.254",
            "64:ff9b:1::127.0.0.1",
            "64:ff9b:1::192.168.1.1",
            "64:ff9b:1::169.254.169.254",
        ):
            self.assertTrue(guards.is_non_public_ip(ipaddress.ip_address(bad)), f"Expected blocked: {bad}")

if __name__ == "__main__":
    unittest.main()
