# tests/test_updater_and_mobile.py — Unit tests for updater fixes, Android logo/splash,
# and Claude-style mobile UI contracts.

import json
import os
import re
import tempfile
import unittest
from unittest import mock

from kyoko import updater
from kyoko.ui_css import UI_CSS
from kyoko.ui_js import CORE_JS
from kyoko.ui_pages import render_history_page, render_settings_page, render_upload_page
from kyoko.ui_settings_updates_js import SETTINGS_UPDATES_JS
from kyoko.web_ui import build_ui_html


class _DummyManager:
    def __init__(self, settings=None):
        self.settings = dict(settings or {"theme": "dark", "auto_update_check": False, "auto_update_install": True})
        self.history = []
        self.uploads = []

    def snapshot(self):
        return {"ok": True}

    def list_uploads(self):
        return []


class TestUpdaterAndMobileFixes(unittest.TestCase):
    def setUp(self):
        self._old_plat = os.environ.get("KYOKO_PLATFORM")

    def tearDown(self):
        if self._old_plat is None:
            os.environ.pop("KYOKO_PLATFORM", None)
        else:
            os.environ["KYOKO_PLATFORM"] = self._old_plat

    def test_parse_version_and_asset_matching(self):
        self.assertGreater(updater.parse_version("v1.2.0"), updater.parse_version("1.0.0"))
        assets = [
            {"name": "Kyoko-Windows.zip", "browser_download_url": "https://github.com/ixmuted/kyoko/releases/download/v1.0.0/Kyoko-Windows.zip"},
            {"name": "Kyoko-Linux.tar.gz", "browser_download_url": "https://github.com/ixmuted/kyoko/releases/download/v1.0.0/Kyoko-Linux.tar.gz"},
            {"name": "Kyoko.apk", "browser_download_url": "https://github.com/ixmuted/kyoko/releases/download/v1.0.0/Kyoko.apk"},
        ]
        self.assertEqual(updater._asset_match(assets, "windows")["name"], "Kyoko-Windows.zip")
        self.assertEqual(updater._asset_match(assets, "linux")["name"], "Kyoko-Linux.tar.gz")
        self.assertEqual(updater._asset_match(assets, "android")["name"], "Kyoko.apk")
        self.assertIsNone(updater._asset_match(assets, "web"))

    def test_find_extracted_root_windows_and_linux(self):
        with tempfile.TemporaryDirectory() as td:
            open(os.path.join(td, "Kyoko.exe"), "w").close()
            self.assertEqual(updater._find_extracted_root(td, "Kyoko.exe"), td)
        with tempfile.TemporaryDirectory() as td:
            sub = os.path.join(td, "kyoko")
            os.makedirs(sub)
            open(os.path.join(sub, "kyoko"), "w").close()
            self.assertEqual(updater._find_extracted_root(td, "kyoko"), sub)

    def test_git_update_up_to_date_and_progress_reset(self):
        with mock.patch("subprocess.run") as mrun:
            mrun.side_effect = [
                mock.Mock(returncode=0, stdout="", stderr=""),
                mock.Mock(returncode=0, stdout="Already up to date.\n", stderr=""),
            ]
            res = updater._apply_git_update()
            self.assertTrue(res["ok"])
            self.assertFalse(res["restarting"])
            self.assertEqual(updater.get_update_progress()["phase"], "done")

    def test_untrusted_url_rejected_and_progress_idle(self):
        os.environ["KYOKO_PLATFORM"] = "windows"
        with mock.patch.object(updater.sys, "frozen", True, create=True):
            res = updater.apply_update("https://evil.example/Kyoko-Windows.zip", "Kyoko-Windows.zip")
            self.assertFalse(res["ok"])
            self.assertEqual(updater.get_update_progress()["phase"], "idle")

    def test_page_shell_bootstraps_auto_update_settings(self):
        mgr = _DummyManager({"theme": "dark", "auto_update_check": False, "auto_update_install": True})
        html = render_settings_page(mgr, 6888, "tok")
        m = re.search(r"window\.KYOKO=(\{.*?\});window\.ICONS=", html)
        self.assertIsNotNone(m)
        cfg = json.loads(m.group(1))
        self.assertIs(cfg["settings"]["auto_update_check"], False)
        self.assertIs(cfg["settings"]["auto_update_install"], True)

    def test_updates_js_fixes_auto_install_busy_and_up_to_date_branch(self):
        self.assertIn("pendingAutoInstall = true;", SETTINGS_UPDATES_JS)
        self.assertIn("if (pendingAutoInstall) { pendingAutoInstall = false; runInstall(); }", SETTINGS_UPDATES_JS)
        self.assertIn("else if (res && res.ok)", SETTINGS_UPDATES_JS)

    def test_plus_icon_only_on_dashboard_mobile_bar(self):
        mgr = _DummyManager()
        dash_html = build_ui_html(6888, "tok", settings=mgr.settings)
        up_html = render_upload_page(mgr, 6888, "tok")
        hist_html = render_history_page(mgr, 6888, "tok")
        set_html = render_settings_page(mgr, 6888, "tok")
        self.assertIn('id="mbNew"', dash_html)
        self.assertNotIn('id="mbNew"', up_html)
        self.assertNotIn('id="mbNew"', hist_html)
        self.assertNotIn('id="mbNew"', set_html)

    def test_mobile_claude_theme_cookie_native_suppression_and_android_logo(self):
        self.assertIn("--bg-canvas: #0D0D0D;", UI_CSS)
        self.assertIn("mobile-set-detail", UI_CSS)
        self.assertIn("initRecentSearchToggle", CORE_JS)
        self.assertIn("KyokoAndroid", CORE_JS)
        repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        self.assertFalse(os.path.exists(os.path.join(repo_root, "android/app/src/main/res/drawable/ic_launcher_foreground.xml")))
        self.assertTrue(os.path.isfile(os.path.join(repo_root, "android/app/src/main/res/drawable-nodpi/ic_launcher_foreground.png")))



    def test_zip_slip_blocked_in_updater(self):
        import io, zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("../evil.txt", "pwned")
        buf.seek(0)
        with tempfile.TemporaryDirectory() as td:
            with zipfile.ZipFile(buf, "r") as zf:
                with self.assertRaises(ValueError):
                    updater._safe_extract_zip(zf, td)

    def test_server_auth_lockout_blocks_bruteforce(self):
        from kyoko.server import KyokoHttpServer
        with tempfile.TemporaryDirectory() as td:
            srv = KyokoHttpServer(td)
            ip = "192.168.1.55"
            for _ in range(10):
                srv._record_auth_failure(ip)
            ok, wait_s = srv._check_auth_lockout(ip)
            self.assertFalse(ok)
            self.assertGreater(wait_s, 0)

    def test_mobile_dock_native_clipboard_and_keyboard_guard(self):
        mgr = _DummyManager()
        dash_html = build_ui_html(6888, "tok", settings=mgr.settings)
        self.assertIn('id="mobileDock"', dash_html)
        self.assertIn('class="icon-btn sb-mobile-settings-btn"', dash_html)
        self.assertIn("readClipboardText", CORE_JS)
        self.assertIn("safeFocus", CORE_JS)
        self.assertIn("KyokoNative.pickFolder", CORE_JS)


if __name__ == "__main__":
    unittest.main()
