"""Phone UI contracts: Claude-style shell, drawer wiring, add sheet, Android notification identity."""
import pathlib
import unittest

from kyoko.ui_css import UI_CSS
from kyoko.ui_mobile_js import MOBILE_UI_JS
from kyoko.ui_tokens import _render_mobile_bar

ROOT = pathlib.Path(__file__).resolve().parents[1]


class MobileNativeUiTests(unittest.TestCase):
    def test_drawer_uses_the_attribute_the_js_sets(self):
        # Regression: CSS once listened for .mobile-open while JS set data-mobile-sidebar, so the drawer never opened.
        self.assertIn('.app-shell[data-mobile-sidebar="open"] .sidebar', UI_CSS)
        self.assertNotIn(".mobile-open .sidebar", UI_CSS.split("PHONE LAYER")[-1])

    def test_no_gpu_heavy_effects_on_phone_layer(self):
        phone = UI_CSS.split("PHONE LAYER")[-1]
        self.assertNotIn("backdrop-filter", phone)
        self.assertNotIn("will-change: transform", phone)

    def test_page_entrance_animation_disabled_so_fixed_sheets_anchor_to_screen(self):
        self.assertIn("animation: none; transform: none; }", UI_CSS)

    def test_bar_actions_per_page(self):
        self.assertIn('id="mbNew"', _render_mobile_bar("dashboard"))
        self.assertIn('id="mbSearch"', _render_mobile_bar("dashboard"))
        self.assertIn('data-proxy="#hSelectMode"', _render_mobile_bar("history"))
        self.assertIn('id="mbBack"', _render_mobile_bar("settings"))
        self.assertNotIn('id="mbNew"', _render_mobile_bar("upload"))

    def test_mobile_js_contracts(self):
        for needle in ("initAddSheet", "pushLayer", "initRecentSearchToggle", "mobile-set-detail", "add-sheet-open"):
            self.assertIn(needle, MOBILE_UI_JS)

    def test_android_notification_identity(self):
        svc = (ROOT / "android/app/src/main/java/com/kyoko/app/KyokoService.kt").read_text()
        self.assertIn("Local workstation running", svc)
        self.assertNotIn("Local hub running", svc)
        self.assertIn("R.drawable.ic_stat_kyoko", svc)
        self.assertNotIn("stat_sys_download_done", svc)


if __name__ == "__main__":
    unittest.main()
