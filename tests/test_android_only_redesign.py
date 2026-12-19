# tests/test_android_only_redesign.py — Verifies strict Android-only isolation:
# 1) Web app stays completely intact when Android mode is inactive.
# 2) Android app gets the full Claude-style redesign, native bridge, battery, GPU, and security fixes.

import os
import re
import unittest
from pathlib import Path

from kyoko.android_mode import clear_android_request, is_android_mode, set_android_request
from kyoko.config import DEFAULT_SETTINGS
from kyoko.ui_css_android import UI_CSS_ANDROID
from kyoko.ui_js_android import ANDROID_UI_JS
from kyoko.ui_pages import (
    render_help_page,
    render_history_page,
    render_privacy_page,
    render_security_page,
    render_settings_page,
    render_terms_page,
    render_upload_page,
)
from kyoko.web_ui import build_ui_html


class _DummyManager:
    def __init__(self):
        self.settings = dict(DEFAULT_SETTINGS)
        self.trackers = ["udp://tracker.example:1337/announce"]

    def snapshot(self):
        return {"jobs": [], "stats": {}, "settings": dict(self.settings)}

    def get_history(self):
        return []

    def list_uploads(self):
        return []


class TestAndroidOnlyRedesign(unittest.TestCase):
    def setUp(self):
        self.mgr = _DummyManager()
        self.tok = "tok-test"
        self._old_env = os.environ.pop("KYOKO_ANDROID", None)
        clear_android_request()

    def tearDown(self):
        clear_android_request()
        if self._old_env is None:
            os.environ.pop("KYOKO_ANDROID", None)
        else:
            os.environ["KYOKO_ANDROID"] = self._old_env

    def test_web_app_stays_completely_untouched(self):
        self.assertFalse(is_android_mode())
        self.assertIn("Movies", DEFAULT_SETTINGS["categories"])
        self.assertEqual(len(DEFAULT_SETTINGS["categories"]), 7)

        ws = build_ui_html(6888, self.tok, settings=self.mgr.settings)
        st = render_settings_page(self.mgr, 6888, self.tok)
        priv = render_privacy_page(self.mgr.settings, 6888, self.tok)
        hlp = render_help_page(self.mgr.settings, 6888, self.tok)

        self.assertIn('id="appSidebar"', ws)
        html_tag = re.search(r"<html\b[^>]*>", ws).group(0)
        self.assertNotIn("is-android-app", html_tag)
        self.assertIn('id="modeBtn"', st)
        self.assertIn('class="legal-back"', priv)
        self.assertIn("Open Workstation", hlp)

    def test_android_mode_applies_full_redesign_and_removes_sidebar(self):
        set_android_request(True)
        self.assertTrue(is_android_mode())

        ws = build_ui_html(6888, self.tok, settings=self.mgr.settings)
        up = render_upload_page(self.mgr, 6888, self.tok)
        hi = render_history_page(self.mgr, 6888, self.tok)
        st = render_settings_page(self.mgr, 6888, self.tok)

        for label, html in (("ws", ws), ("up", up), ("hi", hi), ("st", st)):
            self.assertIn("is-android-app", html, label)
            self.assertIn('data-font="serif"', html, label)
            self.assertNotIn('id="appSidebar"', html, label)
            self.assertNotIn('id="mobileSbToggle"', html, label)
            self.assertIn("ico-fill", html, label)

        # Workstation top bar: joined search + add + kebab
        for needle in ('id="mbSearch"', 'id="mbNew"', 'id="mbWsMenu"', "data-ws-sort="):
            self.assertIn(needle, ws)

        # Upload top bar: create torrent button
        self.assertIn('id="mbCreateTorrent"', up)

        # History top bar: Claude Chats search + sort + disabled clear
        for needle in ('id="hSearch"', 'id="hSortBtn"', 'id="hClear" disabled'):
            self.assertIn(needle, hi)

        # Settings: no #modeBtn, Typography picker, Battery toggles, Cookie Choices, Danger Zone switch, Legal links
        self.assertNotIn('id="modeBtn"', st)
        for needle in (
            'data-font-choice="serif"',
            'data-font-choice="sans"',
            'data-key="android_auto_close_idle"',
            'data-key="android_pause_low_battery"',
            'data-key="android_wifi_only"',
            'data-sec="cookies"',
            'id="advModeSwitch"',
            'class="claude-group set-legal-group"',
            'href="/help"',
            'href="/terms"',
            'href="/privacy"',
            'href="/security"',
        ):
            self.assertIn(needle, st)

    def test_android_docs_remove_legacy_buttons_and_use_cards(self):
        set_android_request(True)
        for fn in (render_privacy_page, render_terms_page, render_security_page):
            html = fn(self.mgr.settings, 6888, self.tok)
            self.assertNotIn("Open Workstation", html)
            body_html = html.split("<body", 1)[1]
            self.assertNotIn("legal-back", body_html)
            self.assertIn("doc-hero-card", html)
            self.assertIn("doc-toc-card", html)
            self.assertIn("doc-section-card", html)
            self.assertIn('id="docBackBtn"', html)
            self.assertIn('id="docSwitchBtn"', html)

    def test_android_css_gpu_safety_and_scoping(self):
        self.assertNotIn("backdrop-filter", UI_CSS_ANDROID)
        self.assertNotIn("will-change: transform", UI_CSS_ANDROID)
        self.assertIn("html.is-android-app", UI_CSS_ANDROID)
        self.assertIn("html.is-android-app.is-low-end", UI_CSS_ANDROID)
        self.assertIn("--safe-bottom: 0px;", UI_CSS_ANDROID)
        self.assertIn("#2F7CF6", UI_CSS_ANDROID)

    def test_android_js_runtime_contracts(self):
        for sym in (
            "initKyokoAndroid",
            "animateSheet",
            "attachSheetDrag",
            "initMenus",
            "SEARCH_CACHE_KEY",
            "kyoko_search_cache_v1",
            "syncClearHistoryState",
            "wireHistoryLongPress",
            "__onNativeSaveResult",
            "__onBatteryStatus",
            "advModeSwitch",
        ):
            self.assertIn(sym, ANDROID_UI_JS)

    def test_native_android_files_hardened(self):
        root = Path(__file__).resolve().parent.parent
        manifest = (root / "android/app/src/main/AndroidManifest.xml").read_text(encoding="utf-8")
        nsc = (root / "android/app/src/main/res/xml/network_security_config.xml").read_text(encoding="utf-8")
        svc = (root / "android/app/src/main/java/com/kyoko/app/KyokoService.kt").read_text(encoding="utf-8")
        main_kt = (root / "android/app/src/main/java/com/kyoko/app/MainActivity.kt").read_text(encoding="utf-8")

        self.assertIn('android:hardwareAccelerated="true"', manifest)
        self.assertIn('cleartextTrafficPermitted="false"', nsc)
        self.assertIn("127.0.0.1", nsc)

        self.assertIn("Locally working", svc)
        self.assertIn("START_NOT_STICKY", svc)
        self.assertNotIn("setLargeIcon", svc)
        self.assertIn("PARTIAL_WAKE_LOCK", svc)
        self.assertIn(".sandbox", svc)
        self.assertIn(".nomedia", svc)

        self.assertIn("is-android-app", main_kt)
        self.assertIn("--safe-bottom", main_kt)
        self.assertIn("is-low-end", main_kt)
        self.assertIn("MediaStore.Downloads", main_kt)
        self.assertNotIn("DownloadManager", main_kt)
        self.assertIn("isTrustedLoopbackOrigin", main_kt)
        self.assertIn("LAYER_TYPE_NONE", main_kt)
        self.assertIn("onPause()", main_kt)
        self.assertIn("onResume()", main_kt)
        self.assertIn("ACTION_BATTERY_CHANGED", main_kt)

    def test_android_entry_sets_env_and_exports_active_count(self):
        from kyoko import android_entry
        self.assertTrue(callable(android_entry.get_active_transfer_count))
        self.assertEqual(android_entry.get_active_transfer_count(), 0)


if __name__ == "__main__":
    unittest.main()
