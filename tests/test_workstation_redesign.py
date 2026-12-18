# tests/test_workstation_redesign.py — Workstation rename, topbar chrome, and page-level UI patterns.

import unittest

from kyoko.config import DEFAULT_SETTINGS
from kyoko.ui_pages import (
    render_help_page, render_history_page, render_home_page, render_not_found_page,
    render_settings_page, render_upload_page,
)
from kyoko.web_ui import build_ui_html


class _Mgr:
    def __init__(self):
        self.settings = dict(DEFAULT_SETTINGS)
        self.trackers = ["udp://tracker.example:80/announce"]


class TestWorkstationRedesign(unittest.TestCase):
    def setUp(self):
        self.mgr = _Mgr()
        self.tok = "tok"

    def _topbar(self, html):
        a = html.index('<header class="desktop-topbar"')
        return html[a:html.index("</header>", a)]

    def test_transfers_renamed_to_workstation(self):
        html = build_ui_html(6888, self.tok, settings=self.mgr.settings)
        tb = self._topbar(html)
        self.assertIn(">Workstation<", tb)
        self.assertNotIn(">Transfers<", tb)
        self.assertIn('href="/workstation"', tb)
        self.assertIn('<h1 class="page-title">Workstation</h1>', html)
        self.assertNotIn('id="appSidebar"', html)

    def test_topbar_has_no_ctrl_k_hint(self):
        for html in (
            build_ui_html(6888, self.tok, settings=self.mgr.settings),
            render_upload_page(self.mgr, 6888, self.tok),
        ):
            tb = self._topbar(html)
            self.assertNotIn("Ctrl K", tb)
            self.assertNotIn("<kbd", tb)
            self.assertIn('id="dtSearchBtn"', tb)

    def test_library_has_clear_history_and_select_in_page_header(self):
        html = render_history_page(self.mgr, 6888, self.tok)
        self.assertIn('id="hClear"', html)
        self.assertIn('id="hClearInline"', html)
        self.assertIn('id="hFloatBar"', html)
        self.assertIn("bulk_delete_history", html)
        self.assertIn("delete_history_range", html)
        self.assertIn('id="hBulkDelete"', html)

    def test_upload_published_list_supports_multi_select(self):
        html = render_upload_page(self.mgr, 6888, self.tok)
        for needle in ('id="upSelectMode"', 'id="upBulkStop"', "bulk_delete_uploads", 'id="createTorrentSheet"'):
            self.assertIn(needle, html)

    def test_workstation_toolbar_has_select_sort_and_composer_actions(self):
        html = build_ui_html(6888, self.tok, settings=self.mgr.settings)
        for needle in ('id="btnSelectMode"', 'id="qSortDd"', 'id="wsFilterDd"', 'id="btnPaste"', 'id="btnImportFile"', 'id="queueToolbar"'):
            self.assertIn(needle, html)

    def test_settings_advanced_mode_lives_in_danger_zone(self):
        html = render_settings_page(self.mgr, 6888, self.tok)
        self.assertNotIn('id="modeBtn"', html)
        self.assertIn('id="advModeSwitch"', html)

    def test_docs_and_home_use_single_minimal_footer(self):
        for html in (render_home_page(self.mgr, 6888, self.tok), render_help_page(self.mgr.settings, 6888, self.tok), render_not_found_page("/x", self.mgr.settings)):
            self.assertEqual(html.count('<footer class="page-foot"'), 1)
            self.assertNotIn("Local-first BitTorrent workspace", html)

    def test_no_native_select_styles_leak_without_custom_dropdown(self):
        html = build_ui_html(6888, self.tok, settings=self.mgr.settings)
        self.assertIn("ky-dd-trigger", html)


if __name__ == "__main__":
    unittest.main()
