import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from app.core import config, updater
from app.engine.manager import MonitorMixin


REPO_ROOT = Path(__file__).resolve().parents[2]


class DummyEngine:
    def start(self, *a, **kw):
        return True

    def stop(self):
        pass

    def get_active(self):
        return []

    def get_waiting(self):
        return []

    def get_stopped(self):
        return []

    def get_global_stat(self):
        return {}


class TestWebSlimAndFixes(unittest.TestCase):
    def test_prune_non_web_files_on_temp_repo_copy(self):
        with tempfile.TemporaryDirectory(prefix="kyoko_prune_test_") as td:
            tmp_root = Path(td) / "kyoko"
            tmp_root.mkdir()
            # Copy essential runtime files/dirs
            shutil.copy2(REPO_ROOT / "main.py", tmp_root / "main.py")
            shutil.copy2(REPO_ROOT / "requirements.txt", tmp_root / "requirements.txt")
            shutil.copytree(REPO_ROOT / "app", tmp_root / "app")
            shutil.copytree(REPO_ROOT / "extension", tmp_root / "extension")
            # Create non-web platform/dev dirs & files that should be pruned
            for d in ("android", "windows", "linux", "docs", "tests", ".github"):
                (tmp_root / d).mkdir()
                (tmp_root / d / "dummy.txt").write_text("x", encoding="utf-8")
            for f in ("README.md", "LICENSE", "pyproject.toml", ".env.example", ".gitignore"):
                (tmp_root / f).write_text("x", encoding="utf-8")
            # Create runtime dirs/files that MUST be preserved
            (tmp_root / ".venv").mkdir()
            (tmp_root / ".venv" / "marker").write_text("ok", encoding="utf-8")
            (tmp_root / ".kyoko").mkdir()
            (tmp_root / ".kyoko" / "settings.json").write_text("{}", encoding="utf-8")
            (tmp_root / ".env").write_text("KYOKO_TEST=1\n", encoding="utf-8")
            # Initialize a tiny git repo to verify commit SHA is saved before .git removal
            subprocess.run(["git", "-C", str(tmp_root), "init", "-q"], check=True)
            subprocess.run(["git", "-C", str(tmp_root), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(tmp_root), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(tmp_root), "add", "main.py"], check=True)
            subprocess.run(["git", "-C", str(tmp_root), "commit", "-q", "-m", "init"], check=True)
            expected_sha = subprocess.check_output(
                ["git", "-C", str(tmp_root), "rev-parse", "HEAD"], text=True
            ).strip().lower()

            removed = updater.prune_non_web_files(root=str(tmp_root), silent=True)
            self.assertIn("android", removed)
            self.assertIn("windows", removed)
            self.assertIn("linux", removed)
            self.assertIn("docs", removed)
            self.assertIn("tests", removed)
            self.assertIn(".git", removed)
            self.assertIn("README.md", removed)

            remaining = set(os.listdir(tmp_root))
            self.assertTrue({"main.py", "requirements.txt", "app", "extension", ".kyoko_commit", ".venv", ".kyoko", ".env"}.issubset(remaining))
            for forbidden in ("android", "windows", "linux", "docs", "tests", ".github", ".git", "README.md", "LICENSE", "pyproject.toml"):
                self.assertNotIn(forbidden, remaining)

            # Verify commit SHA was saved
            saved_sha = (tmp_root / ".kyoko_commit").read_text(encoding="utf-8").strip().lower()
            self.assertEqual(saved_sha, expected_sha)

            # Verify pruned copy can still execute main.py --help cleanly
            env = dict(os.environ, KYOKO_SKIP_AUTO_INSTALL="1")
            res = subprocess.run(
                [sys.executable, str(tmp_root / "main.py"), "--help"],
                cwd=str(tmp_root),
                capture_output=True,
                text=True,
                env=env,
                timeout=15,
            )
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            self.assertIn("--web", res.stdout)
            self.assertIn("--no-prune", res.stdout)

    def test_storage_used_ignores_unrelated_files_in_shared_downloads(self):
        with tempfile.TemporaryDirectory(prefix="kyoko_dl_test_") as td:
            shared_dl = Path(td) / "Downloads"
            shared_dl.mkdir()
            # Unrelated 5 MB file in ~/Downloads
            (shared_dl / "unrelated_movie.mkv").write_bytes(b"0" * 50000)
            # Tracked KYOKO file of 1234 bytes
            kyoko_file = shared_dl / "tracked_ubuntu.iso"
            kyoko_file.write_bytes(b"1" * 1234)

            orig_work = config.CONFIG["WORK_DIR"]
            try:
                config.CONFIG["WORK_DIR"] = str(shared_dl)
                mgr = MonitorMixin.__new__(MonitorMixin)
                mgr.lock = __import__("threading").RLock()
                mgr.jobs = {}
                mgr.history = []
                mgr._last_storage_scan = 0.0
                mgr._storage_used = 0

                # With 0 KYOKO jobs & 0 history -> must report 0, NOT 51234!
                self.assertEqual(mgr._compute_storage_used(), 0)

                # With 1 tracked history entry -> must report exact 1234 bytes
                mgr._last_storage_scan = 0.0
                mgr.history = [{"id": "h1", "save_path": str(kyoko_file)}]
                self.assertEqual(mgr._compute_storage_used(), 1234)
            finally:
                config.CONFIG["WORK_DIR"] = orig_work

    def test_storage_used_drops_when_file_deleted_or_moved(self):
        import shutil, time
        with tempfile.TemporaryDirectory(prefix="kyoko_move_test_") as td:
            # Dedicated KYOKO folder (like default ~/Downloads/KYOKO)
            kyoko_root = Path(td) / "KYOKO"
            job_dir = kyoko_root / "job_abc123"
            job_dir.mkdir(parents=True)
            dl_file = job_dir / "movie.mkv"
            dl_file.write_bytes(b"x" * 4096)

            # In-progress download with large pre-allocated file on disk (10000 bytes)
            # where only 1500 bytes have actually been downloaded so far
            active_dir = kyoko_root / "job_dl7gb"
            active_dir.mkdir(parents=True)
            active_file = active_dir / "big_7gb.iso"
            active_file.write_bytes(b"a" * 10000)

            # Pre-existing user file published via Upload (should not count)
            pub_file = Path(td) / "my_upload.zip"
            pub_file.write_bytes(b"u" * 9999)

            orig_work = config.CONFIG["WORK_DIR"]
            try:
                config.CONFIG["WORK_DIR"] = str(kyoko_root)
                mgr = MonitorMixin.__new__(MonitorMixin)
                mgr.lock = __import__("threading").RLock()
                mgr.jobs = {
                    "abc123": {"id": "abc123", "status": "complete", "job_dir": str(job_dir), "files": [{"full": str(dl_file), "size": 4096}]},
                    "dl7gb": {"id": "dl7gb", "status": "downloading", "done_bytes": 1500, "job_dir": str(active_dir), "files": []},
                    "seed1": {"id": "seed1", "status": "seeding", "dedupe_key": "seed:deadbeef", "job_dir": str(pub_file.parent), "files": [{"full": str(pub_file)}]},
                }
                mgr.history = [
                    {"id": "abc123", "status": "complete", "save_path": str(job_dir)},
                    {"id": "dl7gb", "status": "added", "save_path": str(active_dir)},
                    {"id": "up1", "status": "uploaded", "save_path": str(pub_file)},
                ]
                mgr._last_storage_scan = 0.0
                mgr._storage_used = 0

                # Counts 4096 (completed) + 1500 (currently downloaded, NOT 10000 pre-allocated), ignores uploaded 9999
                self.assertEqual(mgr._compute_storage_used(), 5596)

                # Progress updates live within 60s cache window without re-scanning disk
                mgr.jobs["dl7gb"]["done_bytes"] = 3200
                self.assertEqual(mgr._compute_storage_used(), 4096 + 3200)

                # Move completed file to another folder inside KYOKO root -> cached until 60s or force=True
                moved_inside = kyoko_root / "Watched"
                moved_inside.mkdir()
                shutil.move(str(dl_file), str(moved_inside / "movie.mkv"))
                self.assertEqual(mgr._compute_storage_used(), 4096 + 3200)  # still within 60s cache
                self.assertEqual(mgr._compute_storage_used(force=True), 3200)  # immediate on focus/force

                # Move file back, delete after 60s TTL -> drops to 0 completed + active
                shutil.move(str(moved_inside / "movie.mkv"), str(dl_file))
                self.assertEqual(mgr._compute_storage_used(force=True), 4096 + 3200)

                dl_file.unlink()
                mgr._last_storage_scan = time.time() - 61.0
                self.assertEqual(mgr._compute_storage_used(), 3200)

                # Paused download whose file was deleted on disk drops to 0 on force refresh
                mgr.jobs["dl7gb"]["status"] = "paused"
                active_file.unlink()
                self.assertEqual(mgr._compute_storage_used(force=True), 0)
            finally:
                config.CONFIG["WORK_DIR"] = orig_work

    def test_asset_match_never_picks_web_slim_for_desktop(self):
        assets = [
            {"name": "kyoko-web-slim.zip", "browser_download_url": "https://github.com/ixmuted/kyoko/releases/download/v1.2.0/kyoko-web-slim.zip"},
            {"name": "Kyoko-android.apk", "browser_download_url": "https://github.com/ixmuted/kyoko/releases/download/v1.2.0/Kyoko-android.apk"},
        ]
        self.assertIsNone(updater._asset_match(assets, "windows"))
        self.assertIsNone(updater._asset_match(assets, "linux"))

        assets_full = assets + [
            {"name": "kyoko-windows-x64.zip", "browser_download_url": "https://github.com/ixmuted/kyoko/releases/download/v1.2.0/kyoko-windows-x64.zip"},
            {"name": "kyoko-linux-x64.tar.gz", "browser_download_url": "https://github.com/ixmuted/kyoko/releases/download/v1.2.0/kyoko-linux-x64.tar.gz"},
        ]
        self.assertEqual(updater._asset_match(assets_full, "windows")["name"], "kyoko-windows-x64.zip")
        self.assertEqual(updater._asset_match(assets_full, "linux")["name"], "kyoko-linux-x64.tar.gz")

    def test_colab_update_check_and_apply(self):
        fake_commit = json.dumps({
            "sha": "abcdef1234567890abcdef1234567890abcdef12",
            "html_url": "https://github.com/ixmuted/kyoko/commit/abcdef1",
            "commit": {"message": "Latest fix", "committer": {"date": "2026-12-24T00:00:00Z"}},
        }).encode("utf-8")

        class _Resp:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return fake_commit

        with mock.patch.object(updater, "detect_platform", return_value="colab"), \
             mock.patch("urllib.request.urlopen", return_value=_Resp()):
            info = updater.check_update(force=True)
            self.assertTrue(info["ok"])
            self.assertEqual(info["platform"], "colab")
            self.assertEqual(info["update_channel"], "commit")
            self.assertIn("git -C /content/kyoko pull", info["colab_cmd"])
            self.assertFalse(info["can_self_update"])

            res = updater.apply_update()
            self.assertFalse(res["ok"])
            self.assertTrue(res["manual"])
            self.assertIn("colab_cmd", res)

    def test_pep668_installer_uses_break_system_packages(self):
        tried = []

        def fake_run(cmd, **kw):
            tried.append(cmd)
            raise subprocess.CalledProcessError(1, cmd)

        with mock.patch.dict(os.environ, {"KYOKO_SKIP_AUTO_INSTALL": "0"}), \
             mock.patch.object(config, "is_externally_managed", return_value=True), \
             mock.patch("subprocess.run", side_effect=fake_run):
            ok = config.ensure_package_installed("nonexistent_kyoko_pkg_xyz", silent=True)
            self.assertFalse(ok)
            self.assertTrue(any("--break-system-packages" in c for c in tried))

    def test_ui_update_fallback_category_x_and_sidebar_scroll(self):
        from app.ui.scripts.settings import SETTINGS_GUARDS_JS, SETTINGS_JS, SETTINGS_UPDATES_JS
        settings_js = SETTINGS_GUARDS_JS + "\n" + SETTINGS_UPDATES_JS + "\n" + SETTINGS_JS
        self.assertIn("fetch('/health'", settings_js)
        self.assertNotIn("fetch('/api/state'", settings_js)
        self.assertIn("window.close()", settings_js)
        self.assertIn("Update installed — please refresh this page.", settings_js)
        self.assertIn("var icoSz = phone ? 17 : 15;", settings_js)

        from app.ui.styles.base import UI_CSS_BASE
        base_css = UI_CSS_BASE
        self.assertIn(".chip .x { display: inline-grid; place-items: center; width: 22px; height: 22px;", base_css)
        self.assertIn(".chip .x svg, .chip .x .ico { width: 15px; height: 15px; }", base_css)

        from app.ui.scripts.core import CORE_JS
        core_js = CORE_JS
        self.assertIn("window.scrollToRecentRow", core_js)
        self.assertIn("alreadyAtTop", core_js)

        from app.ui.scripts.workstation import DASH_JS
        ws_js = DASH_JS
        self.assertIn("window.__kyFocusWorkstationRecent", ws_js)

        hist_js = (REPO_ROOT / "app/ui/pages/history.py").read_text(encoding="utf-8")
        self.assertIn("window.__kyFocusHistoryRecent", hist_js)

        setup_md = (REPO_ROOT / "docs/SETUP.md").read_text(encoding="utf-8")
        self.assertNotIn("google.com/search", setup_md)
        self.assertIn("https://github.com/ixmuted/kyoko/releases/latest", setup_md)


if __name__ == "__main__":
    unittest.main()
