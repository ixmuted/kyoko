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
            ("Hub", build_ui_html(6888, self.tok, settings=self.mgr.settings), "<title>Kyoko - Workstation</title>"),
            ("Upload", render_upload_page(self.mgr, 6888, self.tok), "<title>Kyoko - Upload</title>"),
            ("History", render_history_page(self.mgr, 6888, self.tok), "<title>Kyoko - Library</title>"),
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

    def test_chrome_separation_sidebar_and_homepage_only_footer(self):
        home_html = render_home_page(self.mgr, 6888, self.tok)
        self.assertIn('<footer class="page-foot"', home_html)
        self.assertNotIn('id="appSidebar"', home_html)

        for label, html in [
            ("Hub", build_ui_html(6888, self.tok, settings=self.mgr.settings)),
            ("Upload", render_upload_page(self.mgr, 6888, self.tok)),
            ("History", render_history_page(self.mgr, 6888, self.tok)),
            ("Settings", render_settings_page(self.mgr, 6888, self.tok)),
        ]:
            self.assertIn('id="desktopTopbar"', html, f"{label} missing desktop topbar")
            self.assertNotIn('id="appSidebar"', html, f"{label} should not render legacy sidebar")
            self.assertNotIn('<footer class="page-foot"', html, f"{label} should not render homepage footer")

    def test_hub_is_clean_and_has_webrtc_fallback_and_search_history_clear(self):
        html = build_ui_html(6888, self.tok, settings=self.mgr.settings)
        self.assertIn("webrtcBanner", html)
        self.assertIn("WebRTC Hub", html)
        self.assertIn("sr-progress", html)
        self.assertIn('id="addForm"', html)
        self.assertIn('class="composer"', html)
        self.assertIn("data-shist-del", html)
        self.assertNotIn('id="enginePill"', html)

    def test_upload_uses_stacked_layout_without_drive_slop(self):
        html = render_upload_page(self.mgr, 6888, self.tok)
        self.assertNotIn("up-grid", html)
        self.assertIn("accordion-body", html)

    def test_settings_has_claude_layout_search_popover_shortcuts_and_relocated_toggles(self):
        html = render_settings_page(self.mgr, 6888, self.tok)
        self.assertIn("themePicker", html)
        self.assertIn("advModeSwitch", html)
        self.assertIn("fontPicker", html)
        self.assertIn("btnAddSound", html)
        self.assertIn("btnTestSound", html)
        self.assertIn("addWebRtc", html)
        self.assertIn("settingsSearchPopover", html)
        self.assertIn("Shortcuts", html)


if __name__ == "__main__":
    unittest.main()
