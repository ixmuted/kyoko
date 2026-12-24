"""Tests for desktop/laptop battery optimization and low-battery auto-pause."""
import unittest
from unittest.mock import MagicMock, patch

from app.core.config import DEFAULT_SETTINGS
from app.engine.manager import JobsBatchMixin, JobsControlMixin, MonitorMixin


class _DummyManager(JobsBatchMixin, JobsControlMixin, MonitorMixin):
    pass


class BatteryPowerOptimizationTests(unittest.TestCase):
    def _make_mgr(self):
        mgr = object.__new__(_DummyManager)
        mgr.lock = __import__("threading").RLock()
        mgr.settings = dict(DEFAULT_SETTINGS)
        mgr.alt_speed_enabled = False
        mgr.jobs = {
            "j1": {"id": "j1", "gid": "g1", "status": "downloading", "dl_speed": 1000, "ul_speed": 50}
        }
        mgr.engine = MagicMock()
        mgr.logs = []
        mgr.log = lambda msg, level="info": mgr.logs.append((level, msg))
        return mgr

    def test_defaults_exist(self):
        self.assertEqual(DEFAULT_SETTINGS["min_battery_percent"], 5)
        self.assertFalse(DEFAULT_SETTINGS["battery_saver_on_battery"])

    @patch("app.engine.helpers.get_system_battery_status")
    def test_low_battery_pauses_active_and_blocks_resume(self, mock_bat):
        mock_bat.return_value = {"has_battery": True, "percent": 4, "charging": False, "on_battery": True}
        mgr = self._make_mgr()
        blocked = mgr._check_battery_power_guard(force=True)
        self.assertTrue(blocked)
        self.assertTrue(mgr._low_battery_paused)
        self.assertEqual(mgr.jobs["j1"]["status"], "paused")
        res = mgr.resume_job("j1")
        self.assertFalse(res["ok"])
        self.assertIn("Low battery", res["error"])

    @patch("app.engine.helpers.get_system_battery_status")
    def test_charging_or_desktop_does_not_pause(self, mock_bat):
        mock_bat.return_value = {"has_battery": True, "percent": 3, "charging": True, "on_battery": False}
        mgr = self._make_mgr()
        self.assertFalse(mgr._check_battery_power_guard(force=True))
        self.assertEqual(mgr.jobs["j1"]["status"], "downloading")

        mock_bat.return_value = {"has_battery": False, "percent": None, "charging": True, "on_battery": False}
        self.assertFalse(mgr._check_battery_power_guard(force=True))
        self.assertEqual(mgr.jobs["j1"]["status"], "downloading")

    @patch("app.engine.helpers.get_system_battery_status")
    def test_battery_saver_throttles_on_battery_and_restores_on_ac(self, mock_bat):
        mgr = self._make_mgr()
        mgr.settings["battery_saver_on_battery"] = True
        mgr.settings["alt_dl_limit"] = "2M"
        mgr.settings["alt_ul_limit"] = "256K"

        mock_bat.return_value = {"has_battery": True, "percent": 45, "charging": False, "on_battery": True}
        self.assertFalse(mgr._check_battery_power_guard(force=True))
        self.assertTrue(mgr._battery_saver_throttled)
        mgr.engine.rpc.assert_called_with(
            "aria2.changeGlobalOption",
            [{"max-overall-download-limit": "2M", "max-overall-upload-limit": "256K"}],
        )

        mock_bat.return_value = {"has_battery": True, "percent": 46, "charging": True, "on_battery": False}
        self.assertFalse(mgr._check_battery_power_guard(force=True))
        self.assertFalse(mgr._battery_saver_throttled)
        mgr.engine.rpc.assert_called_with(
            "aria2.changeGlobalOption",
            [{"max-overall-download-limit": "0", "max-overall-upload-limit": "0"}],
        )


if __name__ == "__main__":
    unittest.main()
