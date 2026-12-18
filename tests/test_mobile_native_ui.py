"""Phone UI contracts: Claude-style shell, bottom sheets, flush dock, Android notification identity."""
import pathlib
import unittest

from kyoko.ui_css import UI_CSS
from kyoko.ui_mobile_js import MOBILE_UI_JS
from kyoko.ui_tokens import _render_mobile_bar

ROOT = pathlib.Path(__file__).resolve().parents[1]


class MobileNativeUiTests(unittest.TestCase):
    def test_no_sidebar_or_hamburger_in_phone_layer(self):
        phone = UI_CSS.split("PHONE LAYER")[-1]
        self.assertNotIn("data-mobile-sidebar", phone)
        self.assertNotIn(".mobile-open .sidebar", phone)
        self.assertNotIn("mobileSbToggle", _render_mobile_bar("dashboard"))

    def test_no_gpu_heavy_effects_on_phone_layer(self):
        phone = UI_CSS.split("PHONE LAYER")[-1]
        self.assertNotIn("backdrop-filter", phone)
        self.assertNotIn("will-change: transform", phone)

    def test_page_entrance_animation_disabled_so_fixed_sheets_anchor_to_screen(self):
        self.assertIn("animation: none; transform: none;", UI_CSS)

    def test_bar_actions_per_page(self):
        self.assertIn('id="mbNew"', _render_mobile_bar("dashboard"))
        self.assertIn('id="mbSearch"', _render_mobile_bar("dashboard"))
        self.assertIn('id="mbWsMenu"', _render_mobile_bar("dashboard"))
        self.assertIn('id="hSearch"', _render_mobile_bar("history"))
        self.assertIn('id="hClear"', _render_mobile_bar("history"))
        self.assertIn('id="mbBack"', _render_mobile_bar("settings"))
        self.assertIn('id="mbCreateTorrent"', _render_mobile_bar("upload"))
        self.assertNotIn('id="mbNew"', _render_mobile_bar("upload"))

    def test_mobile_js_contracts(self):
        for needle in ("initAddSheet", "pushLayer", "animateSheet", "attachSheetDrag", "initMenus", "mobile-set-detail", "add-sheet-open"):
            self.assertIn(needle, MOBILE_UI_JS)

    def test_android_notification_identity(self):
        svc = (ROOT / "android/app/src/main/java/com/kyoko/app/KyokoService.kt").read_text()
        self.assertIn("Locally working", svc)
        self.assertNotIn("Local hub running", svc)
        self.assertNotIn("setLargeIcon", svc)
        self.assertIn("R.drawable.ic_stat_kyoko", svc)
        self.assertNotIn("stat_sys_download_done", svc)


if __name__ == "__main__":
    unittest.main()
