import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from app.core.config import DEFAULT_SETTINGS
from app.engine.dispatch import dispatch_api
from app.engine.helpers import DriveZipMixin
from app.engine.manager import HistoryUploadsMixin
from app.engine.manager import JobsBatchMixin
from app.engine.manager import MonitorMixin
from app.engine.manager import SettingsQueueMixin
from app.ui.styles.base import UI_TOKENS_CSS
from app.ui.pages.shell import render_settings_page

ROOT = Path(__file__).resolve().parents[2]

class _FakeEngine:
    def rpc(self, method, params=None):
        if method in ("aria2.addUri", "aria2.addTorrent"):
            return "gid_test_001"
        return "OK"

class _TestManager(HistoryUploadsMixin, JobsBatchMixin, MonitorMixin, SettingsQueueMixin, DriveZipMixin):
    def __init__(self, tmp_dir):
        self.lock = threading.RLock()
        self.engine = _FakeEngine()
        self.jobs = {}
        self.history = []
        self.logs = []
        self.trackers = []
        self.trackers_csv = ""
        self.settings = dict(DEFAULT_SETTINGS)
        self.max_parallel = 4
        self.speed_limit = "0"
        self.ul_limit = "0"
        self.alt_speed_enabled = False
        self.sequential = False
        self.auto_drive = False
        self._last_queue_save = 0.0
        self._tmp = tmp_dir

    def _persist_queue(self, force=False):
        return None

    def _auto_category_for(self, name, requested):
        return requested or "Default"

    def snapshot(self):
        return {"ok": True, "jobs": list(self.jobs.values()), "in_colab": False, "auto_drive": self.auto_drive}

class TestHistoryAndColabDrive(unittest.TestCase):
    def test_history_records_added_complete_and_removed(self):
        saved_batches = []
        with tempfile.TemporaryDirectory() as tmp:
            mgr = _TestManager(tmp)
            magnet = "magnet:?xt=urn:btih:" + ("a" * 40) + "&dn=Ubuntu+24.04"
            with mock.patch("app.engine.manager.save_history", side_effect=lambda h: saved_batches.append(list(h))), \
                 mock.patch("app.engine.manager.load_history", return_value=[]), \
                 mock.patch.dict("app.engine.manager.CONFIG", {"WORK_DIR": tmp}):
                res = mgr.add_batch(raw_text=magnet)
                self.assertTrue(res["ok"])
                self.assertEqual(len(mgr.history), 1)
                self.assertEqual(mgr.history[0]["status"], "added")
                self.assertEqual(mgr.history[0]["info_hash"], "a" * 40)
                self.assertEqual(mgr.history[0]["magnet"], magnet)
                self.assertTrue(saved_batches)

                jid = next(iter(mgr.jobs.keys()))
                job_dir = Path(mgr.jobs[jid]["job_dir"])
                job_dir.mkdir(parents=True, exist_ok=True)
                (job_dir / "ubuntu.iso").write_bytes(b"0" * 1024)

                mgr._on_job_download_complete(jid)
                self.assertEqual(mgr.history[0]["status"], "complete")
                self.assertEqual(mgr.history[0]["size"], 1024)
                self.assertGreater(mgr.history[0]["finished_at"], 0)

                mgr.remove_job(jid, delete_files=False)
                self.assertEqual(mgr.history[0]["status"], "complete")

                magnet2 = "magnet:?xt=urn:btih:" + ("b" * 40) + "&dn=Fedora+41"
                mgr.add_batch(raw_text=magnet2)
                jid2 = next(iter(mgr.jobs.keys()))
                mgr.remove_job(jid2, delete_files=False)
                self.assertEqual(mgr.history[0]["status"], "removed")
                self.assertEqual(mgr.history[0]["info_hash"], "b" * 40)

    def test_drive_disabled_outside_colab(self):
        with tempfile.TemporaryDirectory() as tmp:
            mgr = _TestManager(tmp)
            with mock.patch("app.engine.manager.save_settings"):
                r1 = mgr.update_settings({"auto_drive": True})
                self.assertTrue(r1["ok"])
                self.assertFalse(mgr.settings["auto_drive"])
                self.assertFalse(mgr.auto_drive)

            self.assertFalse(mgr.set_auto_drive(True)["ok"])
            self.assertFalse(mgr.sync_all_unsynced()["ok"])
            for act in ("set_auto_drive", "mount_drive", "sync_drive", "sync_all_drive"):
                out = dispatch_api(mgr, "action", {"action": act, "enabled": True})
                self.assertFalse(out["ok"], f"{act} should fail outside Colab")

            html = render_settings_page(mgr, 6888, "tok")
            self.assertNotIn('data-key="auto_drive"', html)
            self.assertNotIn('id="driveMount"', html)

    def test_original_palette_and_extension_mv3_csp(self):
        for token in ("#262624", "#FAF9F5", "#C6613F", "#D97757"):
            self.assertIn(token, UI_TOKENS_CSS)

        ext_css = (ROOT / "extension" / "popup" / "popup.css").read_text(encoding="utf-8")
        for token in ("#262624", "#FAF9F5", "#C6613F", "#D97757"):
            self.assertIn(token, ext_css)

        ext_html = (ROOT / "extension" / "popup" / "popup.html").read_text(encoding="utf-8")
        self.assertNotRegex(ext_html, r"\son[a-z]+\s*=")
        self.assertNotRegex(ext_html, r"<script(?![^>]*\bsrc=)[^>]*>")
        self.assertIn('<script src="../lib/icons.js"></script>', ext_html)
        self.assertIn('<script src="popup.js"></script>', ext_html)

if __name__ == "__main__":
    unittest.main()
