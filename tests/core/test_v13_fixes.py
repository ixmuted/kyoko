import os
import tempfile
import time
import unittest
import zipfile

from app.core.security import scan_path_security
from app.engine import search as search_mod
from app.engine.libtorrent import LibtorrentEngine, build_speed_settings_pack


class TestV13Fixes(unittest.TestCase):
    def test_zip_central_directory_catches_hidden_exe(self):
        with tempfile.TemporaryDirectory() as td:
            zp = os.path.join(td, "photos.zip")
            with zipfile.ZipFile(zp, "w") as zf:
                zf.writestr("vacation.jpg", b"not-a-real-jpg")
                zf.writestr("nested/payload.exe", b"MZ\x90\x00")
            res = scan_path_security(zp, magic_scan=True, strict=False, include_hash=False)
            self.assertTrue(res["ok"])
            self.assertEqual(res["risk"], "high")
            self.assertFalse(res["safe"])
            self.assertTrue(any("payload.exe" in f["file"] for f in res["findings"]))

    def test_apk_central_directory_catches_classes_dex_in_normal_mode(self):
        with tempfile.TemporaryDirectory() as td:
            apk = os.path.join(td, "sample.apk")
            with zipfile.ZipFile(apk, "w") as zf:
                zf.writestr("AndroidManifest.xml", b"<manifest/>")
                zf.writestr("classes.dex", b"dex\n035\x00")
            res = scan_path_security(apk, magic_scan=True, strict=False, include_hash=False)
            self.assertTrue(res["ok"])
            self.assertEqual(res["risk"], "high")
            self.assertFalse(res["safe"])
            self.assertTrue(any("classes.dex" in f["file"] for f in res["findings"]))

    def test_clean_zip_stays_clean(self):
        with tempfile.TemporaryDirectory() as td:
            zp = os.path.join(td, "docs.zip")
            with zipfile.ZipFile(zp, "w") as zf:
                zf.writestr("notes.txt", b"hello world")
                zf.writestr("cover.jpg", b"\xff\xd8\xff\xe0")
            res = scan_path_security(zp, magic_scan=True, strict=False, include_hash=False)
            self.assertTrue(res["ok"])
            self.assertEqual(res["risk"], "clean")
            self.assertTrue(res["safe"])

    def test_race_mirrors_records_timeout_failure_and_reuses_pool(self):
        search_mod._clear_host_health()
        p1 = search_mod._get_mirror_pool()
        p2 = search_mod._get_mirror_pool()
        self.assertIs(p1, p2)

        def hang_a():
            time.sleep(0.5)
            return [{"name": "late"}]

        def hang_b():
            time.sleep(0.5)
            return [{"name": "late2"}]

        res = search_mod._race_mirrors(
            [("hang-a.example", hang_a), ("hang-b.example", hang_b)],
            timeout=0.08,
        )
        self.assertEqual(res, [])
        with search_mod._HOST_HEALTH_LOCK:
            self.assertIn("hang-a.example", search_mod._HOST_HEALTH)
            self.assertIn("hang-b.example", search_mod._HOST_HEALTH)
        search_mod._clear_host_health()

    def test_libtorrent_upload_cap_never_throttles_download(self):
        pack = build_speed_settings_pack({"dl_limit": "0", "ul_limit": "32K"})
        self.assertFalse(pack["rate_limit_ip_overhead"])
        self.assertFalse(pack["rate_limit_utp"])
        self.assertEqual(pack["mixed_mode_algorithm"], 0)
        self.assertEqual(pack["choking_algorithm"], 0)

        applied = []

        class _FakeSession:
            def apply_settings(self, patch):
                applied.append(dict(patch))

        eng = LibtorrentEngine.__new__(LibtorrentEngine)
        eng.session = _FakeSession()
        eng._lock = __import__("threading").Lock()
        eng._http_fallback = None
        eng._settings = {}
        eng._lt = None
        eng.rpc("aria2.changeGlobalOption", [{"max-overall-upload-limit": "32K"}])
        self.assertEqual(len(applied), 1)
        self.assertFalse(applied[0]["rate_limit_ip_overhead"])
        self.assertFalse(applied[0]["rate_limit_utp"])
        self.assertEqual(applied[0]["mixed_mode_algorithm"], 0)
        self.assertEqual(applied[0]["choking_algorithm"], 0)

    def test_state_layout_subfolders_and_migration(self):
        from app.core import config as cfg_mod
        with tempfile.TemporaryDirectory() as tmp:
            # Simulate a legacy flat .kyoko/ directory
            legacy_files = {
                "settings.json": '{"theme": "dark"}',
                "shortcuts.json": '[]',
                "queue.json": '[{"gid": "1"}]',
                "history.json": '[]',
                "daily_usage.json": '{}',
                "search_history.json": '[]',
                "aria2.session": "session-data",
                "lt_session.state": "lt-state",
                "auth_token": "secret-token",
                "security.log": "log-line\n",
                "aria2.log": "aria2-line\n",
            }
            for name, body in legacy_files.items():
                with open(os.path.join(tmp, name), "w", encoding="utf-8") as fh:
                    fh.write(body)
            os.makedirs(os.path.join(tmp, "fastresume"), exist_ok=True)
            with open(os.path.join(tmp, "fastresume", "abc.fastresume"), "wb") as fh:
                fh.write(b"fr")

            cfg_mod.migrate_legacy_state_layout(tmp)
            paths = cfg_mod._build_state_paths(tmp)

            # Root files stay at root
            self.assertTrue(os.path.isfile(os.path.join(tmp, "settings.json")))
            self.assertTrue(os.path.isfile(os.path.join(tmp, "shortcuts.json")))
            # Nested files migrated into organized subfolders
            self.assertTrue(os.path.isfile(paths["QUEUE_FILE"]))
            self.assertTrue(os.path.isfile(paths["HISTORY_FILE"]))
            self.assertTrue(os.path.isfile(paths["DAILY_USAGE_FILE"]))
            self.assertTrue(os.path.isfile(paths["SEARCH_HISTORY_FILE"]))
            self.assertTrue(os.path.isfile(paths["SESSION_FILE"]))
            self.assertTrue(os.path.isfile(paths["LT_SESSION_FILE"]))
            self.assertTrue(os.path.isfile(paths["AUTH_TOKEN_FILE"]))
            self.assertTrue(os.path.isfile(paths["SECURITY_LOG_FILE"]))
            self.assertTrue(os.path.isfile(paths["ARIA2_LOG_FILE"]))
            self.assertTrue(os.path.isfile(os.path.join(paths["FASTRESUME_DIR"], "abc.fastresume")))
            # Legacy flat copies are moved, not left behind
            self.assertFalse(os.path.exists(os.path.join(tmp, "queue.json")))
            self.assertFalse(os.path.exists(os.path.join(tmp, "auth_token")))
            self.assertFalse(os.path.exists(os.path.join(tmp, "aria2.session")))


if __name__ == "__main__":
    unittest.main()
