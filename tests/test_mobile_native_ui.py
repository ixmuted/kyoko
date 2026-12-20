"""Phone UI contracts: Claude-style shell, drawer wiring, add sheet, Android notification identity."""
import pathlib
import unittest

from kyoko.ui_css import UI_CSS
from kyoko.ui_mobile_js import MOBILE_UI_JS
from kyoko.ui_tokens import _render_mobile_bar

ROOT = pathlib.Path(__file__).resolve().parents[1]


class MobileNativeUiTests(unittest.TestCase):
    def test_phone_has_no_drawer_sidebar(self):
        # The hamburger + off-canvas drawer are gone on phones: navigation lives in the bottom dock.
        self.assertNotIn("data-mobile-sidebar", UI_CSS)
        self.assertNotIn("data-mobile-sidebar", MOBILE_UI_JS)
        self.assertIn(".sidebar, .scrim { display: none !important; }", UI_CSS)
        self.assertNotIn("mobileSbToggle", _render_mobile_bar("dashboard"))

    def test_no_gpu_heavy_effects_on_phone_layer(self):
        phone = UI_CSS.split("PHONE LAYER")[-1]
        self.assertNotIn("backdrop-filter", phone)
        self.assertNotIn("will-change: transform", phone)

    def test_page_entrance_animation_disabled_so_fixed_sheets_anchor_to_screen(self):
        self.assertIn("animation: none; transform: none; }", UI_CSS)

    def test_bar_actions_per_page(self):
        self.assertIn('id="mbNew"', _render_mobile_bar("dashboard"))
        self.assertIn('id="mbSearch"', _render_mobile_bar("dashboard"))
        self.assertIn('id="mbWsMenu"', _render_mobile_bar("dashboard"))
        self.assertIn('id="hSortBtn"', _render_mobile_bar("history"))
        self.assertIn('id="hClear"', _render_mobile_bar("history"))
        self.assertIn('id="mbBack"', _render_mobile_bar("settings"))
        self.assertIn('id="mbSetSearch"', _render_mobile_bar("settings"))
        self.assertIn('id="mbCreateTorrent"', _render_mobile_bar("upload"))
        self.assertNotIn('id="mbNew"', _render_mobile_bar("upload"))

    def test_mobile_js_contracts(self):
        for needle in ("initAddSheet", "pushLayer", "initMenus", "attachSheetDrag", "initCreateSheet", "mobile-set-detail", "add-sheet-open"):
            self.assertIn(needle, MOBILE_UI_JS)

    def test_android_notification_identity(self):
        svc = (ROOT / "android/app/src/main/java/com/kyoko/app/KyokoService.kt").read_text()
        self.assertIn("ACTION_IDLE_STOP", svc)
        self.assertIn("ACTION_CANCEL_DOWNLOADS", svc)
        self.assertIn("setProgress(100,", svc)
        self.assertIn("CATEGORY_PROGRESS", svc)
        self.assertIn("setOnlyAlertOnce(true)", svc)
        self.assertIn('"Cancel"', svc)
        self.assertIn("R.drawable.ic_stat_kyoko", svc)
        self.assertNotIn('setContentTitle("KYOKO")', svc)
        self.assertNotIn("Local workstation running", svc)
        self.assertNotIn("setLargeIcon", svc)
        main_act = (ROOT / "android/app/src/main/java/com/kyoko/app/MainActivity.kt").read_text()
        self.assertNotIn("setLargeIcon", main_act)
        self.assertIn("onTaskRemoved", svc)
        self.assertIn("onTrimMemory", svc)
        self.assertIn("onTrimMemory", main_act)
        self.assertNotIn("stat_sys_download_done", svc)
        self.assertNotIn("App (Claude style)", MOBILE_UI_JS)
        self.assertIn("initMobilePageNav", MOBILE_UI_JS)
        self.assertIn("attachInspectSheet", MOBILE_UI_JS)

    def test_font_propagates_across_all_surfaces(self):
        self.assertIn("font-family: var(--font-ui);", UI_CSS)
        self.assertIn('--m-font-display: var(--font-serif);', UI_CSS)
        self.assertIn('--m-font-display: var(--font-system);', UI_CSS)
        self.assertNotIn("body {\n  background: var(--bg-canvas);\n  color: var(--ink-primary);\n  font-family: var(--font-sans);", UI_CSS)

    def test_mobile_orange_circle_logo_and_kebab_rename(self):
        bar = _render_mobile_bar("dashboard")
        self.assertIn('data-qact="select_mode"', bar)
        self.assertIn('<span class="ky-item-label">Select</span>', bar)
        self.assertNotIn("Select transfers", bar)
        self.assertIn("/static/kyoko_mobile_logo.svg", bar)
        self.assertTrue((ROOT / "kyoko/static/kyoko_mobile_logo.svg").exists())
        stat_xml = (ROOT / "android/app/src/main/res/drawable/ic_stat_kyoko.xml").read_text()
        self.assertIn('android:fillColor="#FFFFFFFF"', stat_xml)
        self.assertNotIn("#141413", stat_xml)


if __name__ == "__main__":
    unittest.main()
