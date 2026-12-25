import json
import tempfile
import unittest
import urllib.request
from pathlib import Path

from app.engine.search import _extract_hash_from_uri
from app.server.http import KyokoHttpServer
from app.cli.tui import build_tui_layout
from app.ui.pages.docs import (
    render_help_page,
    render_privacy_page,
    render_security_page,
    render_terms_page,
)
from app.ui.pages.shell import render_upload_page
from app.ui.pages.workstation import build_ui_html

ROOT = Path(__file__).resolve().parents[2]

class _DummyManager:
    settings = {"theme": "dark", "time_format": "12h", "torrent_engine_mode": "auto"}
    created_dir = Path("/tmp/kyoko_test_created")
    uploads = []

    def get_uploads(self):
        return []

class TestKyokoV2Features(unittest.TestCase):
    def test_extension_workspace_removed_and_popup_ready(self):
        ext = ROOT / "extension"
        self.assertFalse((ext / "workspace.html").exists())
        self.assertFalse((ext / "workspace.js").exists())
        bg = (ext / "background" / "service_worker.js").read_text(encoding="utf-8")
        self.assertIn('.toLowerCase() === "kyoko"', bg)
        self.assertIn("/workstation", bg)
        popup_html = (ext / "popup" / "popup.html").read_text(encoding="utf-8")
        self.assertIn("icons/icon48.png", popup_html)
        self.assertNotIn("btnAutoSync", popup_html)
        self.assertNotIn("btnSearchClear", popup_html)
        self.assertNotIn("btnSearchGo", popup_html)
        self.assertNotIn("btnPairNow", popup_html)
        self.assertIn("btnOpenHub", popup_html)
        self.assertIn('data-ico="torrent"', popup_html)
        self.assertNotIn('data-mode="webtorrent"', popup_html)
        self.assertIn('id="btnOpenSettings"', popup_html)
        self.assertIn('data-theme-val="light"', popup_html)
        self.assertIn('data-theme-val="dark"', popup_html)

    def test_upload_page_stacked_layout_and_no_drive_icon(self):
        html = render_upload_page(_DummyManager(), 6888, "tok")
        self.assertIn("form-card", html)
        self.assertIn("accordion-body", html)
        self.assertNotIn("upload-stats", html)
        self.assertNotIn("up-grid", html)
        self.assertNotIn("4285F4", html)
        self.assertNotIn("0F9D58", html)

    def test_hub_no_live_tag_and_colab_bar(self):
        desktop = build_ui_html(6888, "tok", standalone=True)
        self.assertNotIn(">LIVE<", desktop)
        self.assertIn("sSource", desktop)
        self.assertIn("Fraunces", desktop)
        self.assertIn("DM Sans", desktop)
        self.assertIn("Bricolage Grotesque", desktop)
        self.assertIn("Plus Jakarta Sans", desktop)
        self.assertIn("IBM Plex Mono", desktop)
        self.assertNotIn("'Inter'", desktop)
        self.assertNotIn("'Newsreader'", desktop)
        colab = build_ui_html(6888, "tok", standalone=False)
        self.assertIn("colabBar", colab)

    def test_docs_pages_include_security_and_toc(self):
        for fn, title in (
            (render_help_page, "Kyoko - Help"),
            (render_privacy_page, "Kyoko - Privacy"),
            (render_terms_page, "Kyoko - Terms"),
            (render_security_page, "Kyoko - Security"),
        ):
            html = fn(settings={"theme": "dark"})
            self.assertIn(f"<title>{title}</title>", html)
            self.assertIn('class="toc"', html)

    def test_custom_search_extracts_v1_and_v2_hashes(self):
        h1 = "a" * 40
        h2 = "b" * 64
        self.assertEqual(_extract_hash_from_uri(f"magnet:?xt=urn:btih:{h1}&dn=Ubuntu"), h1)
        self.assertEqual(_extract_hash_from_uri(f"magnet:?xt=urn:btmh:1220{h2}&dn=Blender"), h2)

    def test_tui_renders_cleanly_at_80_cols(self):
        try:
            import rich
        except ImportError:
            self.skipTest("rich not installed in this environment")
        snap = {
            "jobs": [
                {
                    "id": "t1",
                    "name": "Ubuntu 24.04 LTS Desktop",
                    "status": "downloading",
                    "pct": 42.5,
                    "dl_speed": 1024 * 512,
                    "ul_speed": 1024 * 64,
                    "peers": 8,
                    "info_hash": "a" * 40,
                }
            ],
            "total_dl": 1024 * 512,
            "total_ul": 1024 * 64,
            "active_cnt": 1,
            "settings": {"torrent_engine_mode": "auto"},
        }
        layout = build_tui_layout(snap, selected_idx=0, active_tab="all", show_inspector=True, width=80)
        self.assertIsNotNone(layout)

    def test_live_http_server_ext_pair_and_routes(self):
        with tempfile.TemporaryDirectory() as tmp:
            pages = {
                "home": lambda: "<!DOCTYPE html><html><head><title>Kyoko</title></head><body>ok</body></html>",
                "hub": lambda: build_ui_html(6888, "test_tok_123", standalone=True),
                "security": lambda: render_security_page(settings={"theme": "dark"}),
            }
            srv = KyokoHttpServer(
                work_dir=tmp,
                page_provider=lambda name: pages.get(name, lambda: "<!DOCTYPE html><html><body>ok</body></html>")(),
                port=0,
                token="test_tok_123",
                settings_provider=lambda: {"torrent_engine_mode": "auto"},
            )
            port = srv.start()
            try:
                for route in ("/", "/dashboard", "/security"):
                    with urllib.request.urlopen(f"http://127.0.0.1:{port}{route}", timeout=3) as r:
                        self.assertEqual(r.status, 200)
                cross_req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/ext_pair",
                    headers={"Origin": "https://evil.example", "Sec-Fetch-Site": "cross-site"},
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(cross_req, timeout=3)
                self.assertEqual(ctx.exception.code, 403)
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/api/ext_pair",
                    headers={"X-Kyoko-Token": srv.token},
                )
                with urllib.request.urlopen(req, timeout=3) as r:
                    self.assertEqual(r.status, 200)
                    data = json.loads(r.read().decode("utf-8"))
                    self.assertTrue(data.get("ok"))
                    self.assertEqual(str(data.get("app", "")).lower(), "kyoko")
                    self.assertEqual(data.get("scope"), "extension")
                    self.assertTrue(str(data.get("token", "")).startswith("kye_"))
                    self.assertNotEqual(data.get("token"), srv.token)
                    self.assertEqual(data.get("torrent_engine_mode"), "auto")
            finally:
                srv.stop()

if __name__ == "__main__":
    unittest.main()
