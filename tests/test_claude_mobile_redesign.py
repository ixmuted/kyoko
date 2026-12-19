"""Contracts for the Claude-parity mobile redesign (shell, menus, sheets, fonts, toggle, settings, android)."""
import pathlib
import unittest

from kyoko.config_defaults import DEFAULT_SETTINGS
from kyoko.ui_css import UI_CSS
from kyoko.ui_icons import ICONS, icon
from kyoko.ui_mobile_js import MOBILE_UI_JS
from kyoko.ui_tokens import _render_docs_topbar, _render_mobile_bar
from kyoko.web_ui import build_ui_html
from kyoko.web_ui_js import DASH_JS

ROOT = pathlib.Path(__file__).resolve().parents[1]
KT = ROOT / "android/app/src/main/java/com/kyoko/app/MainActivity.kt"


class ClaudeMobileRedesignTests(unittest.TestCase):
    def test_icons_have_filled_dock_variants_and_new_glyphs(self):
        for name in ("workstation-filled", "library-filled", "upload-filled", "settings-filled", "sort-lines", "more-vertical", "arrow-left"):
            self.assertIn(name, ICONS)
        self.assertIn('stroke-width="1.8"', icon("search"))

    def test_font_and_toggle_tokens(self):
        self.assertEqual(DEFAULT_SETTINGS["ui_font"], "serif")
        self.assertEqual(DEFAULT_SETTINGS["categories"], ["Default"])
        for needle in ('html[data-font="sans"]', "--accent-toggle:", "--safe-bottom", ".sw input:checked ~ .sw-thumb { transform: translate3d(20px"):
            self.assertIn(needle, UI_CSS)

    def test_workstation_chrome(self):
        html = build_ui_html(6888, "tok")
        for needle in ('id="wsFilterDd"', 'id="mbWsMenu"', 'id="sKebabBtn"', 'id="sSourceDd"', 'data-qact="pause_all"'):
            self.assertIn(needle, html)
        self.assertNotIn("data-empty-search", html)
        self.assertIn("pollDelay", DASH_JS)
        self.assertIn("kyoko_search_cache_v1", DASH_JS)

    def test_dock_uses_line_and_filled_icons(self):
        html = build_ui_html(6888, "tok")
        self.assertIn("ico-fill", html)
        self.assertIn("ico-line", html)

    def test_docs_topbar_has_back_and_switcher_not_workstation_button(self):
        bar = _render_docs_topbar("privacy")
        self.assertIn('id="docBackBtn"', bar)
        self.assertIn('id="docSwitchBtn"', bar)
        self.assertNotIn("Open Workstation", bar)

    def test_menu_and_sheet_controllers(self):
        for needle in ("initMenus", "attachSheetDrag", "KYOKO_ANIMATING", "promoteSheet"):
            self.assertIn(needle, MOBILE_UI_JS)
        block = UI_CSS.split("Claude-grade primitives")[-1].split("#createTorrentSheet.form-card")[0]
        self.assertNotIn("backdrop-filter", block)
        self.assertNotIn("will-change", block)

    def test_history_bar_owns_search_sort_clear(self):
        bar = _render_mobile_bar("history")
        for needle in ('id="hSearch"', 'data-hsort="size_desc"', 'id="hClear"', "data-hselect"):
            self.assertIn(needle, bar)

    def test_android_downloads_use_mediastore_not_download_manager(self):
        kt = KT.read_text()
        self.assertNotIn("DownloadManager", kt)
        self.assertIn("MediaStore.Downloads", kt)
        self.assertIn("IS_PENDING", kt)
        self.assertIn("fun saveToDevice", kt)


if __name__ == "__main__":
    unittest.main()
