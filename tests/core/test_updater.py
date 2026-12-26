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

    def test_safe_rel_path_blocks_traversal(self):
        self.assertTrue(updater._is_safe_rel_path("app/core/updater.py"))
        self.assertTrue(updater._is_safe_rel_path("main.py"))
        self.assertFalse(updater._is_safe_rel_path("../secret.txt"))
        self.assertFalse(updater._is_safe_rel_path("app/../../evil.py"))
        self.assertFalse(updater._is_safe_rel_path("/etc/passwd"))
        self.assertFalse(updater._is_safe_rel_path("C:/Windows/win.ini"))
        self.assertFalse(updater._is_safe_rel_path("app/foo\x00bar.py"))

    def test_slim_web_delta_updates_only_changed_web_files(self):
        base_sha = "1111111111111111111111111111111111111111"
        head_sha = "2222222222222222222222222222222222222222"
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "app", "core"), exist_ok=True)
            with open(os.path.join(td, "app", "core", "old.py"), "w", encoding="utf-8") as fh:
                fh.write("old")
            with open(os.path.join(td, ".kyoko_commit"), "w", encoding="utf-8") as fh:
                fh.write(base_sha + "\n")

            fake_diff = {
                "status": "ahead",
                "head_sha": head_sha,
                "ahead_by": 1,
                "behind_by": 0,
                "files": [
                    {"filename": "app/core/new_mod.py", "status": "added"},
                    {"filename": "app/core/old.py", "status": "removed"},
                    {"filename": "android/rust/src/lib.rs", "status": "modified"},
                ],
            }
            fetched_urls = []

            class _FakeResp:
                def __init__(self, body):
                    self._bio = io.BytesIO(body)
                def __enter__(self):
                    return self
                def __exit__(self, *a):
                    return False
                def read(self, n=-1):
                    return self._bio.read(n)

            def _fake_urlopen(req, timeout=30):
                url = req.full_url if hasattr(req, "full_url") else str(req)
                fetched_urls.append(url)
                return _FakeResp(b"# updated content\n")

            with mock.patch.object(updater, "_fetch_compare_diff", return_value=fake_diff),                  mock.patch("urllib.request.build_opener", return_value=mock.Mock(open=mock.Mock(side_effect=_fake_urlopen))),                  mock.patch.object(updater, "_schedule_process_restart") as mrestart:
                res = updater._try_source_delta_update(td, base_sha, head_sha, slim_web=True, label="2222222")
                self.assertTrue(res["ok"])
                self.assertTrue(res["delta"])
                self.assertTrue(res["restarting"])
                self.assertEqual(res["files_updated"], 2)
                self.assertEqual(len(fetched_urls), 1)
                self.assertIn("app/core/new_mod.py", fetched_urls[0])
                self.assertTrue(os.path.isfile(os.path.join(td, "app", "core", "new_mod.py")))
                self.assertFalse(os.path.exists(os.path.join(td, "app", "core", "old.py")))
                with open(os.path.join(td, ".kyoko_commit"), encoding="utf-8") as fh:
                    self.assertEqual(fh.read().strip(), head_sha)
                mrestart.assert_called_once()

    def test_slim_web_delta_noop_when_only_non_web_files_changed(self):
        base_sha = "1111111111111111111111111111111111111111"
        head_sha = "3333333333333333333333333333333333333333"
        with tempfile.TemporaryDirectory() as td:
            fake_diff = {
                "status": "ahead",
                "head_sha": head_sha,
                "ahead_by": 1,
                "behind_by": 0,
                "files": [{"filename": "android/app/build.gradle.kts", "status": "modified"}],
            }
            with mock.patch.object(updater, "_fetch_compare_diff", return_value=fake_diff),                  mock.patch("urllib.request.build_opener") as mopen:
                res = updater._try_source_delta_update(td, base_sha, head_sha, slim_web=True, label="3333333")
                self.assertTrue(res["ok"])
                self.assertTrue(res["delta"])
                self.assertFalse(res["restarting"])
                self.assertEqual(res["files_updated"], 0)
                mopen.assert_not_called()
                with open(os.path.join(td, ".kyoko_commit"), encoding="utf-8") as fh:
                    self.assertEqual(fh.read().strip(), head_sha)

    def test_frozen_overlay_delta_seeds_and_patches_app_only(self):
        base_sha = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        head_sha = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        with tempfile.TemporaryDirectory() as td:
            bundled = os.path.join(td, "bundled_app")
            os.makedirs(os.path.join(bundled, "engine"), exist_ok=True)
            with open(os.path.join(bundled, "__init__.py"), "w", encoding="utf-8") as fh:
                fh.write("APP_VERSION = '1.2.0'\n")
            with open(os.path.join(bundled, "engine", "manager.py"), "w", encoding="utf-8") as fh:
                fh.write("OLD = 1\n")
            ov_root = os.path.join(td, "overlay")
            fake_diff = {
                "status": "ahead",
                "head_sha": head_sha,
                "ahead_by": 1,
                "behind_by": 0,
                "files": [{"filename": "app/engine/manager.py", "status": "modified"}],
            }

            class _FakeResp:
                def __init__(self, body):
                    self._bio = io.BytesIO(body)
                def __enter__(self):
                    return self
                def __exit__(self, *a):
                    return False
                def read(self, n=-1):
                    return self._bio.read(n)

            with mock.patch.object(updater, "_local_commit", return_value=base_sha),                  mock.patch.object(updater, "_bundled_app_dir", return_value=bundled),                  mock.patch.object(updater, "_overlay_root", return_value=ov_root),                  mock.patch.object(updater, "_binary_fingerprint", return_value="12345:999"),                  mock.patch.object(updater, "_fetch_compare_diff", return_value=fake_diff),                  mock.patch("urllib.request.build_opener", return_value=mock.Mock(open=mock.Mock(return_value=_FakeResp(b"NEW = 2\n")))),                  mock.patch.object(updater, "_schedule_process_restart") as mrestart:
                res = updater._try_overlay_delta_update("linux", {"latest_commit_full": head_sha})
                self.assertIsNotNone(res)
                self.assertTrue(res["ok"])
                self.assertTrue(res["delta"])
                self.assertTrue(res["restarting"])
                with open(os.path.join(ov_root, "app", "engine", "manager.py"), encoding="utf-8") as fh:
                    self.assertEqual(fh.read(), "NEW = 2\n")
                with open(os.path.join(ov_root, ".kyoko_commit"), encoding="utf-8") as fh:
                    self.assertEqual(fh.read().strip(), head_sha)
                with open(os.path.join(ov_root, ".kyoko_base_bin"), encoding="utf-8") as fh:
                    self.assertEqual(fh.read().strip(), "12345:999")
                mrestart.assert_called_once()

    def test_frozen_overlay_falls_back_to_full_when_runtime_deps_change(self):
        base_sha = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        head_sha = "cccccccccccccccccccccccccccccccccccccccc"
        fake_diff = {
            "status": "ahead",
            "head_sha": head_sha,
            "ahead_by": 1,
            "behind_by": 0,
            "files": [
                {"filename": "app/engine/manager.py", "status": "modified"},
                {"filename": "windows/requirements.txt", "status": "modified"},
            ],
        }
        with mock.patch.object(updater, "_local_commit", return_value=base_sha),              mock.patch.object(updater, "_fetch_compare_diff", return_value=fake_diff):
            res = updater._try_overlay_delta_update("windows", {"latest_commit_full": head_sha})
            self.assertIsNone(res)


    def test_platform_scoped_update_detection_and_extension_delta(self):
        win_files = [{"filename": "windows/launcher.py", "status": "modified"}]
        lin_files = [{"filename": "linux/launcher.py", "status": "modified"}]
        self.assertTrue(updater._requires_full_binary_rebuild(win_files, plat="windows"))
        self.assertFalse(updater._requires_full_binary_rebuild(win_files, plat="linux"))
        self.assertTrue(updater._requires_full_binary_rebuild(lin_files, plat="linux"))
        self.assertFalse(updater._requires_full_binary_rebuild(lin_files, plat="windows"))

        base_sha = "1111111111111111111111111111111111111111"
        head_sha = "2222222222222222222222222222222222222222"
        os.environ["KYOKO_PLATFORM"] = "web"

        class _FakeResp:
            def __init__(self, payload):
                self._b = json.dumps(payload).encode("utf-8")
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self): return self._b

        cm_payload = {"sha": head_sha, "commit": {"message": "android only", "committer": {"date": "2026-12-26T00:00:00Z"}}}
        with mock.patch.object(updater, "_local_commit", return_value=base_sha), \
             mock.patch("urllib.request.urlopen", return_value=_FakeResp(cm_payload)), \
             mock.patch.object(updater, "_fetch_compare_diff", return_value={"files": [{"filename": "android/app/Main.kt", "status": "modified"}]}):
            res_android = updater.check_update(force=True)
            self.assertTrue(res_android["ok"])
            self.assertFalse(res_android["has_update"])
            self.assertEqual(res_android["delta_files"], 0)

        with mock.patch.object(updater, "_local_commit", return_value=base_sha), \
             mock.patch("urllib.request.urlopen", return_value=_FakeResp(cm_payload)), \
             mock.patch.object(updater, "_fetch_compare_diff", return_value={"files": [{"filename": "extension/content/content.js", "status": "modified"}]}):
            res_ext = updater.check_update(force=True)
            self.assertTrue(res_ext["ok"])
            self.assertTrue(res_ext["has_update"])
            self.assertEqual(res_ext["delta_files"], 1)

        os.environ["KYOKO_PLATFORM"] = "linux"
        rel_payload = {"tag_name": "v9.9.9", "assets": [{"name": "Kyoko-Android.apk", "browser_download_url": "https://github.com/ixmuted/kyoko/releases/download/v9.9.9/Kyoko-Android.apk"}]}
        with mock.patch.object(updater.sys, "frozen", True, create=True), \
             mock.patch.object(updater, "_local_commit", return_value=""), \
             mock.patch("urllib.request.urlopen", return_value=_FakeResp(rel_payload)):
            res_lin = updater.check_update(force=True)
            self.assertTrue(res_lin["ok"])
            self.assertFalse(res_lin["has_update"])

        with open("extension/manifest.json", encoding="utf-8") as mf:
            self.assertIn("https://api.github.com/*", json.load(mf).get("host_permissions", []))
        with open("extension/background/service_worker.js", encoding="utf-8") as sf:
            sw = sf.read()
            self.assertIn("commits?path=extension&per_page=1", sw)
            self.assertIn("CHECK_EXT_UPDATE", sw)
            self.assertIn("APPLY_EXT_UPDATE", sw)


if __name__ == "__main__":
    unittest.main()
