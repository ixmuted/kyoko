"""Regression tests for the Claude-inspired Kyoko mobile UI/UX overhaul (v3)."""

import re
import unittest
from pathlib import Path

from kyoko import android_entry
from kyoko.ui_css import UI_CSS
from kyoko.ui_css_mobile_anim import UI_CSS_MOBILE_ANIM
from kyoko.ui_icons import ICONS
from kyoko.ui_pages import (
    render_help_page,
    render_history_page,
    render_info_page,
    render_privacy_page,
    render_security_page,
    render_settings_page,
    render_terms_page,
    render_upload_page,
)
from kyoko.web_ui import build_ui_html

ROOT = Path(__file__).resolve().parents[1]


class _DummyManager:
    settings = {"download_dir": "/tmp/dl", "ui_font": "serif", "categories": ["Default"]}
    jobs = {}
    history = []

    def get_settings(self):
        return dict(self.settings)


class TestMobileOverhaulV3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mgr = _DummyManager()
        cls.ws = build_ui_html(6888, "tok", settings=cls.mgr.settings)
        cls.up = render_upload_page(cls.mgr, 6888, "tok")
        cls.hi = render_history_page(cls.mgr, 6888, "tok")
        cls.st = render_settings_page(cls.mgr, 6888, "tok")
        cls.inf = render_info_page("help", cls.mgr.settings, 6888, "tok")
        cls.hp = render_help_page(cls.mgr.settings, 6888, "tok")
        cls.pr = render_privacy_page(cls.mgr.settings, 6888, "tok")
        cls.tm = render_terms_page(cls.mgr.settings, 6888, "tok")
        cls.sc = render_security_page(cls.mgr.settings, 6888, "tok")

    def test_dashboard_menu_and_curved_sheet(self):
        idx = self.ws.index('id="mbWsMenu"')
        menu_chunk = self.ws[idx : self.ws.index("</div></div>", idx)]
        self.assertNotIn("Queue order", menu_chunk)
        self.assertNotIn("data-sort=", menu_chunk)
        for act in ("pause_all", "resume_all"):
            self.assertIn(f'data-qact="{act}"', menu_chunk)
        self.assertIn('id="mbClearDone"', menu_chunk)
        self.assertIn("disabled", menu_chunk)
        self.assertIn('class="m-sheet-frame"', self.ws)
        self.assertIn("ws-is-empty", self.ws)
        self.assertIn("mb-capsule", self.ws)
        self.assertIn("mb-collapse-title", self.ws)

    def test_search_upload_and_library_mobile(self):
        self.assertIn("'Custom'", self.ws)
        self.assertIn("data-snap", self.ws)
        self.assertIn('maxlength="120"', self.up)
        self.assertIn('id="tnameCount"', self.up)
        self.assertIn('class="acc-inner"', self.up)
        self.assertIn("scrollIntoView", self.up)
        self.assertIn('data-hstatus="complete"', self.hi)
        self.assertIn('id="hSearchToggle"', self.hi)
        self.assertIn('id="hSearchBack"', self.hi)

    def test_settings_mobile_cards_and_updates_popup(self):
        st_html = re.sub(r"<script[^>]*>.*?</script>", "", self.st, flags=re.S | re.I)
        self.assertIn('class="m-radio-group"', st_html)
        self.assertIn('id="downloadDirDisplay"', st_html)
        self.assertIn('id="srcCard"', st_html)
        self.assertIn('id="catCard"', st_html)
        self.assertIn("m-sound-ctl", st_html)
        self.assertIn('id="modeToggleMobile"', st_html)
        self.assertNotIn("data-open-cookies", st_html)
        self.assertIn("openUpdatePopup", self.st)

    def test_unified_info_hub_and_no_back_or_cookie_clutter(self):
        for page in (self.inf, self.hp, self.pr, self.tm, self.sc):
            html_only = re.sub(r"<script[^>]*>.*?</script>", "", page, flags=re.S | re.I)
            self.assertIn('id="mInfoHub"', html_only)
            for tab in ("help", "privacy", "terms", "security"):
                self.assertIn(f'data-info-tab="{tab}"', html_only)
            self.assertNotIn("Back to Kyoko", html_only)
            self.assertNotIn("Manage Cookie Preferences", html_only)
            self.assertNotIn("onclick=", html_only.lower())

    def test_animations_icons_and_gpu_hygiene(self):
        keyframes = set(re.findall(r"@keyframes\s+([A-Za-z0-9_-]+)", UI_CSS_MOBILE_ANIM))
        self.assertGreaterEqual(len(keyframes), 39)
        phone_css = UI_CSS[UI_CSS.index("PHONE LAYER") :]
        self.assertNotIn("backdrop-filter", phone_css)
        self.assertNotIn("will-change", phone_css)
        self.assertIn("ico-up-arrow", ICONS["upload"])
        self.assertIn("ico-ws-t1", ICONS["workstation"])
        self.assertIn("ico-lib-lid1", ICONS["library"])

    def test_android_battery_lifecycle(self):
        status = android_entry.get_transfer_status()
        self.assertEqual(status, {"active": 0, "queued": 0, "total": 0})
        svc = (ROOT / "android/app/src/main/java/com/kyoko/app/KyokoService.kt").read_text(encoding="utf-8")
        act = (ROOT / "android/app/src/main/java/com/kyoko/app/MainActivity.kt").read_text(encoding="utf-8")
        self.assertIn("ServiceCompat.startForeground", svc)
        self.assertIn("ServiceCompat.stopForeground", svc)
        self.assertIn("IDLE_SHUTDOWN_MS", svc)
        self.assertIn("START_NOT_STICKY", svc)
        self.assertIn("Locally working", svc)
        self.assertIn("ACTION_APP_FOREGROUND", act)
        self.assertIn("ACTION_APP_BACKGROUND", act)
        self.assertNotIn("startForegroundService", act)


if __name__ == "__main__":
    unittest.main()
