# tests/test_history_and_colab_drive.py — Regression tests for history persistence,
# non-Colab Drive disabling, warm palette parity, and MV3 extension CSP.

import re
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from kyoko.config import DEFAULT_SETTINGS
from kyoko.engine_parts.dispatch import dispatch_api
from kyoko.engine_parts.drive_zip import DriveZipMixin
from kyoko.engine_parts.history_uploads import HistoryUploadsMixin
from kyoko.engine_parts.jobs_batch import JobsBatchMixin
from kyoko.engine_parts.monitor import MonitorMixin
from kyoko.engine_parts.settings_queue import SettingsQueueMixin
from kyoko.ui_css_base import UI_TOKENS_CSS
from kyoko.ui_pages import render_settings_page

ROOT = Path(__file__).resolve().parent.parent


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
            with mock.patch("kyoko.engine_parts.history_uploads.save_history", side_effect=lambda h: saved_batches.append(list(h))), \
                 mock.patch("kyoko.engine_parts.jobs_batch.load_history", return_value=[]), \
                 mock.patch.dict("kyoko.engine_parts.jobs_batch.CONFIG", {"WORK_DIR": tmp}):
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

                # Removing a completed job should preserve its "complete" status in history
                mgr.remove_job(jid, delete_files=False)
                self.assertEqual(mgr.history[0]["status"], "complete")

                # Removing an incomplete job should record "removed"
                magnet2 = "magnet:?xt=urn:btih:" + ("b" * 40) + "&dn=Fedora+41"
                mgr.add_batch(raw_text=magnet2)
                jid2 = next(iter(mgr.jobs.keys()))
                mgr.remove_job(jid2, delete_files=False)
                self.assertEqual(mgr.history[0]["status"], "removed")
                self.assertEqual(mgr.history[0]["info_hash"], "b" * 40)

    def test_drive_disabled_outside_colab(self):
        with tempfile.TemporaryDirectory() as tmp:
            mgr = _TestManager(tmp)
            with mock.patch("kyoko.engine_parts.settings_queue.save_settings"):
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
            self.assertIn("Colab only", html)
            self.assertIn("Disabled outside Google Colab.", html)
            self.assertNotIn('id="driveMount"', html)

    def test_warm_palette_and_extension_mv3_csp(self):
        self.assertIn("#221F1C", UI_TOKENS_CSS)
        self.assertIn("#F7F2E9", UI_TOKENS_CSS)
        self.assertIn("#CF643B", UI_TOKENS_CSS)
        self.assertIn("#C45832", UI_TOKENS_CSS)

        ext_css = (ROOT / "extension" / "popup.css").read_text(encoding="utf-8")
        for token in ("#221F1C", "#F7F2E9", "#CF643B", "#C45832"):
            self.assertIn(token, ext_css)

        ext_html = (ROOT / "extension" / "popup.html").read_text(encoding="utf-8")
        self.assertNotRegex(ext_html, r"\son[a-z]+\s*=")
        self.assertNotRegex(ext_html, r"<script(?![^>]*\bsrc=)[^>]*>")
        self.assertIn('<script src="icons.js"></script>', ext_html)
        self.assertIn('<script src="popup.js"></script>', ext_html)


if __name__ == "__main__":
    unittest.main()
