import unittest

from kyoko.config import DEFAULT_SETTINGS
from kyoko.ui_pages import (
    render_help_page,
    render_history_page,
    render_home_page,
    render_not_found_page,
    render_privacy_page,
    render_settings_page,
    render_terms_page,
    render_upload_page,
)
from kyoko.web_ui import build_ui_html


class _DummyManager:
    def __init__(self):
        self.settings = dict(DEFAULT_SETTINGS)
        self.trackers = ["udp://tracker.opentrackr.org:1337/announce"]


class TestUiPages(unittest.TestCase):
    def setUp(self):
        self.mgr = _DummyManager()
        self.tok = "test-token-123"

    def test_all_pages_render_valid_html(self):
        pages = [
            ("Home", render_home_page(self.mgr, 6888, self.tok), "<title>Kyoko</title>"),
            ("Hub", build_ui_html(6888, self.tok, settings=self.mgr.settings), "<title>Kyoko - Hub</title>"),
            ("Upload", render_upload_page(self.mgr, 6888, self.tok), "<title>Kyoko - Upload</title>"),
            ("History", render_history_page(self.mgr, 6888, self.tok), "<title>Kyoko - History</title>"),
            ("Settings", render_settings_page(self.mgr, 6888, self.tok), "<title>Kyoko - Settings</title>"),
            ("Help", render_help_page(settings=self.mgr.settings, token=self.tok), "<title>Kyoko - Help</title>"),
            ("Privacy", render_privacy_page(settings=self.mgr.settings, token=self.tok), "<title>Kyoko - Privacy</title>"),
            ("Terms", render_terms_page(settings=self.mgr.settings, token=self.tok), "<title>Kyoko - Terms</title>"),
            ("404", render_not_found_page("/nope", self.mgr.settings), "<title>Kyoko - Not found</title>"),
        ]
        for label, html, title_tag in pages:
            self.assertIn("<!doctype html>", html.lower(), f"{label} missing doctype")
            self.assertIn(title_tag, html, f"{label} wrong title")
            self.assertIn("KYOKO", html, f"{label} missing brand")

    def test_hub_has_webrtc_fallback_and_shimmer_search(self):
        html = build_ui_html(6888, self.tok, settings=self.mgr.settings)
        self.assertIn("webrtcBanner", html)
        self.assertIn("WebRTC Hub", html)
        self.assertIn("sr-progress", html)
        self.assertIn("addWebRtc", html)

    def test_settings_has_theme_picker_and_bottom_adv_button(self):
        html = render_settings_page(self.mgr, 6888, self.tok)
        self.assertIn("themePicker", html)
        self.assertIn("Switch to Advanced settings", html)
        self.assertIn("btnAddSound", html)
        self.assertIn("btnTestSound", html)


if __name__ == "__main__":
    unittest.main()
