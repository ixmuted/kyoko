import io
import json
import os
import re
import tempfile
import unittest
import zipfile
from unittest import mock

from app import APP_VERSION
from app.core import updater
from app.server.http import KyokoHttpServer
from app.ui.pages.shell import render_settings_page
from app.ui.scripts.settings import SETTINGS_UPDATES_JS

class _DummyManager:
    def __init__(self, settings=None):
        self.settings = dict(settings or {"theme": "dark", "auto_update_check": False, "auto_update_install": True})
        self.history = []
        self.uploads = []

    def snapshot(self):
        return {"ok": True}

    def list_uploads(self):
        return []

class TestUpdater(unittest.TestCase):
    def setUp(self):
        self._old_plat = os.environ.get("KYOKO_PLATFORM")

    def tearDown(self):
        if self._old_plat is None:
            os.environ.pop("KYOKO_PLATFORM", None)
        else:
            os.environ["KYOKO_PLATFORM"] = self._old_plat

    def test_version_and_desktop_asset_matching(self):
        self.assertEqual(APP_VERSION, "1.2.0")
        self.assertEqual(updater.APP_VERSION, "1.2.0")
        self.assertGreater(updater.parse_version("v1.2.0"), updater.parse_version("1.0.0"))
        assets = [
            {"name": "Kyoko-Windows.zip", "browser_download_url": "https://github.com/ixmuted/kyoko/releases/download/v1.2.0/Kyoko-Windows.zip"},
            {"name": "Kyoko-Linux.tar.gz", "browser_download_url": "https://github.com/ixmuted/kyoko/releases/download/v1.2.0/Kyoko-Linux.tar.gz"},
        ]
        self.assertEqual(updater._asset_match(assets, "windows")["name"], "Kyoko-Windows.zip")
        self.assertEqual(updater._asset_match(assets, "linux")["name"], "Kyoko-Linux.tar.gz")
        self.assertIsNone(updater._asset_match(assets, "web"))
        self.assertIsNone(updater._asset_match(assets, "colab"))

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

    def test_updates_js_auto_install_and_up_to_date_branch(self):
        self.assertIn("pendingAutoInstall = true;", SETTINGS_UPDATES_JS)
        self.assertIn("if (pendingAutoInstall) { pendingAutoInstall = false; runInstall(); }", SETTINGS_UPDATES_JS)
        self.assertIn("else if (res && res.ok)", SETTINGS_UPDATES_JS)

    def test_zip_slip_blocked_in_updater(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("../evil.txt", "pwned")
        buf.seek(0)
        with tempfile.TemporaryDirectory() as td:
            with zipfile.ZipFile(buf, "r") as zf:
                with self.assertRaises(ValueError):
                    updater._safe_extract_zip(zf, td)

    def test_server_auth_lockout_blocks_bruteforce(self):
        with tempfile.TemporaryDirectory() as td:
            srv = KyokoHttpServer(td)
            ip = "192.168.1.55"
            for _ in range(10):
                srv._record_auth_failure(ip)
            ok, wait_s = srv._check_auth_lockout(ip)
            self.assertFalse(ok)
            self.assertGreater(wait_s, 0)

if __name__ == "__main__":
    unittest.main()
