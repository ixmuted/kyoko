import threading
import unittest
from unittest.mock import patch

from app.core.config import DEFAULT_SETTINGS
from app.engine.factory import ParallelTorrentManager


class _FakeEngine:
    def __init__(self):
        self.calls = []
        self._seq = 0

    def rpc(self, method, params=None):
        params = list(params or [])
        self.calls.append((method, params))
        if method in ("aria2.addUri", "aria2.addTorrent"):
            self._seq += 1
            return f"gid_{self._seq}"
        return "OK"


def _make_manager(min_battery_percent=5):
    mgr = ParallelTorrentManager.__new__(ParallelTorrentManager)
    mgr.lock = threading.Lock()
    mgr.settings = dict(DEFAULT_SETTINGS)
    mgr.settings["min_battery_percent"] = min_battery_percent
    mgr.settings["dedupe_downloads"] = False
    mgr.engine = _FakeEngine()
    mgr.jobs = {}
    mgr.sequential = False
    mgr.alt_speed_enabled = False
    mgr.trackers_csv = ""
    mgr.io_pool = None
    mgr._low_battery_paused = False
    mgr._battery_saver_throttled = False
    mgr._persist_queue = lambda force=False: None
    mgr._wake_monitor = lambda: None
    mgr._record_history = lambda *a, **kw: None
    mgr._log = lambda *a, **kw: None
    mgr._apply_active_speed_limits = lambda: None
    return mgr


class TestLowBatteryGuard(unittest.TestCase):
    def test_add_queues_paused_and_auto_resumes_on_charge(self):
        mgr = _make_manager(min_battery_percent=5)
        low_bat = {"has_battery": True, "percent": 4, "charging": False, "on_battery": True}
        charging = {"has_battery": True, "percent": 4, "charging": True, "on_battery": False}

        with patch("app.engine.helpers.get_system_battery_status", return_value=low_bat):
            res = mgr.add_batch(raw_text="magnet:?xt=urn:btih:" + "a" * 40)
            self.assertTrue(res["ok"])
            self.assertTrue(res["queued_paused_low_battery"])
            jid, job = next(iter(mgr.jobs.items()))
            self.assertEqual(job["status"], "paused")
            self.assertTrue(job["paused_by_battery"])
            # Adding passed pause=true to engine
            add_call = [c for c in mgr.engine.calls if c[0] == "aria2.addUri"][0]
            self.assertEqual(add_call[1][1].get("pause"), "true")

            # Add a user-paused job; charging must NOT auto-resume it.
            res2 = mgr.add_batch(raw_text="magnet:?xt=urn:btih:" + "b" * 40, start_paused=True)
            self.assertTrue(res2["ok"])
            user_jid = [k for k in mgr.jobs if k != jid][0]
            self.assertFalse(mgr.jobs[user_jid]["paused_by_battery"])

        with patch("app.engine.helpers.get_system_battery_status", return_value=charging):
            self.assertFalse(mgr._check_battery_power_guard(force=True))
            self.assertEqual(mgr.jobs[jid]["status"], "downloading")
            self.assertFalse(mgr.jobs[jid]["paused_by_battery"])
            self.assertEqual(mgr.jobs[user_jid]["status"], "paused")

    def test_manual_resume_requires_confirm_and_overrides_repause(self):
        mgr = _make_manager(min_battery_percent=10)
        low_bat = {"has_battery": True, "percent": 4, "charging": False, "on_battery": True}
        mgr.jobs["j1"] = {
            "id": "j1",
            "gid": "g1",
            "source_uri": "",
            "job_dir": "/tmp",
            "status": "paused",
            "paused_by_battery": True,
            "battery_override": False,
            "dl_speed": 0,
            "ul_speed": 0,
        }
        with patch("app.engine.helpers.get_system_battery_status", return_value=low_bat):
            # Unconfirmed resume/all/bulk/force_start all ask for confirmation
            for res in (
                mgr.resume_job("j1"),
                mgr.resume_all(),
                mgr.bulk_action("resume", ["j1"]),
                mgr.force_start_job("j1"),
            ):
                self.assertFalse(res["ok"])
                self.assertTrue(res["needs_battery_confirm"])
                self.assertEqual(res["battery_percent"], 4)
                self.assertEqual(res["min_battery_percent"], 10)

            # Confirmed resume sets battery_override so guard does not immediately re-pause it
            ok_res = mgr.resume_job("j1", force_battery=True)
            self.assertTrue(ok_res["ok"])
            self.assertEqual(mgr.jobs["j1"]["status"], "downloading")
            self.assertTrue(mgr.jobs["j1"]["battery_override"])
            mgr._check_battery_power_guard(force=True)
            self.assertEqual(mgr.jobs["j1"]["status"], "downloading")


if __name__ == "__main__":
    unittest.main()
