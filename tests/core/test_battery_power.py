"""Tests for desktop/laptop battery optimization, low-battery auto-pause, and AES-256-GCM at-rest settings."""
import json
import os
import tempfile
import unittest
from unittest.mock import MagicMock, patch

from app.core.config import CONFIG, DEFAULT_SETTINGS, load_settings, save_settings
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
        mgr._log = lambda level, msg: mgr.logs.append((level, msg))
        return mgr

    def test_defaults_off_for_web(self):
        self.assertEqual(DEFAULT_SETTINGS["min_battery_percent"], 0)
        self.assertFalse(DEFAULT_SETTINGS["battery_saver_on_battery"])

    @patch("app.engine.helpers.get_system_battery_status")
    def test_low_battery_pauses_active_and_blocks_resume(self, mock_bat):
        mock_bat.return_value = {"has_battery": True, "percent": 4, "charging": False, "on_battery": True}
        mgr = self._make_mgr()
        mgr.settings["min_battery_percent"] = 5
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
        mgr.settings["min_battery_percent"] = 5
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

    def test_sensitive_settings_encrypted_at_rest(self):
        try:
            import cryptography  # noqa: F401
        except ImportError:
            self.skipTest("cryptography not installed in test env")
        with tempfile.TemporaryDirectory() as td:
            old_state = CONFIG["STATE_DIR"]
            old_file = CONFIG["SETTINGS_FILE"]
            try:
                CONFIG["STATE_DIR"] = td
                CONFIG["SETTINGS_FILE"] = os.path.join(td, "settings.json")
                sample = dict(DEFAULT_SETTINGS)
                sample["proxy_url"] = "socks5://user:secret@127.0.0.1:9050"
                save_settings(sample)
                with open(CONFIG["SETTINGS_FILE"], encoding="utf-8") as fh:
                    raw_text = fh.read()
                raw = json.loads(raw_text)
                self.assertNotIn("secret", raw_text)
                self.assertEqual(raw.get("_kyoko_enc"), 1)
                self.assertEqual(raw.get("alg"), "AES-256-GCM")
                loaded = load_settings()
                self.assertEqual(loaded["proxy_url"], "socks5://user:secret@127.0.0.1:9050")
            finally:
                CONFIG["STATE_DIR"] = old_state
                CONFIG["SETTINGS_FILE"] = old_file


if __name__ == "__main__":
    unittest.main()
