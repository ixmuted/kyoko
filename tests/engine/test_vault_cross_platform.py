import os
import tempfile
import threading
import unittest
from unittest.mock import patch

from app.core import security
from app.engine.manager_rss import RssSecurityMixin


class _DummyManager(RssSecurityMixin):
    def __init__(self):
        self.lock = threading.Lock()
        self.settings = {"theme": "system"}
        self.history = []

    def update_settings(self, next_settings):
        self.settings.update(next_settings)


class TestVaultCrossPlatform(unittest.TestCase):
    def test_android_vault_imports_cleanly_on_web_with_field_mapping(self):
        mgr = _DummyManager()
        saved_history = []
        saved_uploads = []
        android_bundle = {
            "version": "1.4.0",
            "exported_at": 1735324000,
            "settings": {"theme": "light"},
            "history": [
                {
                    "id": "bm_android_1",
                    "name": "Ubuntu 26.04 ISO",
                    "category": "Linux",
                    "status": "bookmarked",
                    "total_bytes": 2048,
                    "done_bytes": 0,
                    "info_hash": "a" * 40,
                    "magnet": "magnet:?xt=urn:btih:" + "a" * 40,
                    "job_dir": "/storage/emulated/0/Download/Kyoko",
                    "added_at": 1735324000,
                    "finished_at": 0,
                    "note": "Nyaa, Verified",
                },
                {
                    "id": "up_1",
                    "name": "MyUpload",
                    "category": "Uploads",
                    "status": "uploaded",
                    "total_bytes": 4096,
                    "done_bytes": 4096,
                    "job_dir": "/storage/emulated/0/Download/MyUpload",
                    "added_at": 100,
                    "finished_at": 200,
                    "note": "Published",
                },
                "skip-non-dict",
            ],
            "uploads": [
                {
                    "id": "up_1",
                    "name": "MyUpload",
                    "info_hash": "b" * 40,
                    "magnet": "magnet:?xt=urn:btih:" + "b" * 40,
                    "torrent_path": "/etc/passwd",
                    "target_path": "/storage/emulated/0/Download/MyUpload",
                    "total_size": 4096,
                    "created_at": 1735324100,
                    "private": True,
                }
            ],
        }
        passphrase = "strong-cross-platform-pass"
        vault = security.encrypt_e2ee_vault(android_bundle, passphrase)
        self.assertTrue(vault["ok"])

        with tempfile.TemporaryDirectory() as tmp:
            with patch("app.engine.manager_rss.save_history", side_effect=lambda h: saved_history.extend(h)), \
                 patch("app.engine.manager_rss.save_uploads", side_effect=lambda u: saved_uploads.extend(u)), \
                 patch.dict(os.environ, {"KYOKO_STATE_DIR": tmp}, clear=False):
                res = mgr.import_e2ee_backup(vault, passphrase)

        self.assertTrue(res["ok"])
        self.assertEqual(mgr.settings["theme"], "light")
        self.assertEqual(len(saved_history), 2)
        bm = saved_history[0]
        self.assertEqual(bm["size"], 2048)
        self.assertTrue(bm["size_h"])
        self.assertEqual(bm["save_path"], "/storage/emulated/0/Download/Kyoko")
        self.assertEqual(bm["source_uri"], bm["magnet"])
        self.assertEqual(bm["tags"], ["Nyaa", "Verified"])
        self.assertEqual(bm["finished_at"], 1735324000.0)
        self.assertEqual(bm["ts"], 1735324000.0)

        up_hist = saved_history[1]
        self.assertEqual(up_hist["tags"], [])
        self.assertEqual(up_hist["size"], 4096)

        self.assertEqual(len(saved_uploads), 1)
        up = saved_uploads[0]
        self.assertEqual(up["size"], 4096)
        self.assertTrue(up["size_h"])
        self.assertEqual(up["source_path"], "/storage/emulated/0/Download/MyUpload")
        self.assertEqual(up["torrent_path"], "")  # stripped unsafe path outside state dir
        self.assertEqual(up["created_at"], 1735324100.0)

    def test_web_vault_roundtrip_and_bad_values(self):
        mgr = _DummyManager()
        saved_history = []
        web_bundle = {
            "version": "1.4.0",
            "exported_at": 1735324000.5,
            "settings": {"theme": "dark"},
            "history": [
                {
                    "id": "bm_web_1",
                    "name": "Debian",
                    "status": "bookmarked",
                    "size": 1024,
                    "size_h": "1.0 KB",
                    "save_path": "/tmp/debian",
                    "tags": ["Linux"],
                    "added_at": 100.5,
                    "finished_at": 100.5,
                    "ts": 100.5,
                },
                {
                    "id": "bad_nums",
                    "name": "Bad",
                    "status": "complete",
                    "size": -99,
                    "total_bytes": "not-a-num",
                    "added_at": float("nan"),
                    "finished_at": "oops",
                },
            ],
            "uploads": [],
        }
        passphrase = "another-strong-passphrase"
        # Use direct mock for decrypt since JSON rejects literal NaN
        with patch("app.engine.manager_rss.decrypt_e2ee_vault", return_value={"ok": True, "data": web_bundle}), \
             patch("app.engine.manager_rss.save_history", side_effect=lambda h: saved_history.extend(h)), \
             patch("app.engine.manager_rss.save_uploads"):
            res = mgr.import_e2ee_backup({}, passphrase)
        self.assertTrue(res["ok"])
        self.assertEqual(saved_history[0]["tags"], ["Linux"])
        self.assertEqual(saved_history[0]["size_h"], "1.0 KB")
        self.assertEqual(saved_history[1]["size"], 0)
        self.assertEqual(saved_history[1]["added_at"], 0.0)
        self.assertEqual(saved_history[1]["finished_at"], 0.0)

    def test_wrong_passphrase_does_not_mutate_state(self):
        mgr = _DummyManager()
        mgr.history = [{"id": "keep"}]
        vault = security.encrypt_e2ee_vault({"settings": {"theme": "light"}, "history": []}, "correct-passphrase-123")
        res = mgr.import_e2ee_backup(vault, "wrong-passphrase-999")
        self.assertFalse(res["ok"])
        self.assertEqual(mgr.history, [{"id": "keep"}])
        self.assertEqual(mgr.settings["theme"], "system")
