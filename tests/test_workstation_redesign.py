# tests/test_workstation_redesign.py — Workstation rename, sidebar chrome, and page-level UI patterns.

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

    def _sidebar(self, html):
        a = html.index('<aside class="sidebar"')
        return html[a:html.index("</aside>", a)]

    def test_transfers_renamed_to_workstation(self):
        html = build_ui_html(6888, self.tok, settings=self.mgr.settings)
        sb = self._sidebar(html)
        self.assertIn(">Workstation<", sb)
        self.assertNotIn(">Transfers<", sb)
        self.assertIn('href="/workstation"', sb)
        self.assertIn('<h1 class="page-title">Workstation</h1>', html)

    def test_sidebar_has_no_ctrl_k_hint(self):
        for html in (
            build_ui_html(6888, self.tok, settings=self.mgr.settings),
            render_upload_page(self.mgr, 6888, self.tok),
        ):
            sb = self._sidebar(html)
            self.assertNotIn("Ctrl K", sb)
            self.assertNotIn("<kbd", sb)
            self.assertIn('id="sbSearch"', sb)

    def test_library_has_clear_history_and_select_in_page_header(self):
        html = render_history_page(self.mgr, 6888, self.tok)
        head = html[html.index('<header class="page-head">'):html.index("</header>", html.index('<header class="page-head">'))]
        self.assertIn('id="hClearInline"', head)
        self.assertIn('id="hSelectMode"', head)
        self.assertIn("bulk_delete_history", html)
        self.assertIn("delete_history_range", html)
        self.assertIn('id="hBulkDelete"', html)

    def test_upload_published_list_supports_multi_select(self):
        html = render_upload_page(self.mgr, 6888, self.tok)
        for needle in ('id="upSelectMode"', 'id="upBulkStop"', "bulk_delete_uploads"):
            self.assertIn(needle, html)

    def test_workstation_toolbar_has_select_sort_and_composer_actions(self):
        html = build_ui_html(6888, self.tok, settings=self.mgr.settings)
        for needle in ('id="btnSelectMode"', 'id="qSort"', 'id="btnPaste"', 'id="btnImportFile"', 'id="queueToolbar"'):
            self.assertIn(needle, html)

    def test_settings_mode_button_lives_in_page_header(self):
        html = render_settings_page(self.mgr, 6888, self.tok)
        head = html[html.index('<header class="page-head">'):html.index("</header>", html.index('<header class="page-head">'))]
        self.assertIn('id="modeBtn"', head)

    def test_docs_and_home_use_single_minimal_footer(self):
        for html in (render_home_page(self.mgr, 6888, self.tok), render_help_page(self.mgr.settings, 6888, self.tok), render_not_found_page("/x", self.mgr.settings)):
            self.assertEqual(html.count('<footer class="page-foot"'), 1)
            self.assertNotIn("Local-first BitTorrent workspace", html)

    def test_no_native_select_styles_leak_without_custom_dropdown(self):
        html = build_ui_html(6888, self.tok, settings=self.mgr.settings)
        self.assertIn("kdd-trigger", html)


if __name__ == "__main__":
    unittest.main()
