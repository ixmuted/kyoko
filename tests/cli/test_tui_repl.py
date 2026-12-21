import io
import os
import unittest
from contextlib import redirect_stdout
from unittest import mock

from app.cli import tui


class _FakeMgr:
    def __init__(self):
        self.sequential = False
        self.settings = {"torrent_engine_mode": "auto", "alt_speed_enabled": False}
        self.jobs = []

    def snapshot(self):
        return {
            "jobs": list(self.jobs),
            "agg_dl": 0,
            "agg_ul": 0,
            "active_cnt": 0,
            "done_cnt": 0,
            "queued_cnt": 0,
            "vm_free": 1000,
            "storage_used": 0,
            "session_bytes": 0,
            "sparkline": [],
            "peak_dl": 0,
            "max_parallel": 4,
            "speed_limit": "0",
            "tracker_count": 0,
            "alt_speed_enabled": False,
            "settings": dict(self.settings),
        }

    def pause_all(self):
        return {"ok": True}

    def resume_all(self):
        return {"ok": True}

    def toggle_alt_speed(self):
        self.settings["alt_speed_enabled"] = not self.settings["alt_speed_enabled"]
        return {"ok": True, "settings": dict(self.settings)}

    def clear_finished(self):
        return {"ok": True, "removed": 0}


class TestTerminalTuiAndWebLaunch(unittest.TestCase):
    def test_open_web_url_skips_cli_browsers_and_headless(self):
        with mock.patch.dict(os.environ, {"BROWSER": "w3m"}, clear=False):
            ok, msg = tui.open_web_url_safely("http://127.0.0.1:6888/")
            self.assertFalse(ok)
            self.assertIn("http://127.0.0.1:6888/", msg)

        with mock.patch("platform.system", return_value="Linux"), \
             mock.patch("shutil.which", return_value=None), \
             mock.patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": "", "BROWSER": ""}, clear=False):
            ok, msg = tui.open_web_url_safely("http://127.0.0.1:6888/")
            self.assertFalse(ok)
            self.assertIn("Headless shell", msg)
            self.assertIn("http://127.0.0.1:6888/", msg)

    def test_open_web_url_spawns_detached_xdg_open_when_display_present(self):
        with mock.patch("platform.system", return_value="Linux"), \
             mock.patch("shutil.which", side_effect=lambda b: "/usr/bin/xdg-open" if b == "xdg-open" else None), \
             mock.patch("subprocess.Popen") as popen_mock, \
             mock.patch.dict(os.environ, {"DISPLAY": ":0", "BROWSER": ""}, clear=False):
            ok, msg = tui.open_web_url_safely("http://127.0.0.1:6888/")
            self.assertTrue(ok)
            self.assertIn("127.0.0.1:6888", msg)
            popen_mock.assert_called_once()
            _, kwargs = popen_mock.call_args
            self.assertTrue(kwargs.get("start_new_session"))

    def test_plain_repl_web_command_and_single_ctrl_c_does_not_exit(self):
        mgr = _FakeMgr()
        # First Ctrl+C clears input and stays alive, then /web runs, then /quit exits cleanly.
        inputs = [KeyboardInterrupt(), "/web", "w", "/status", "/quit"]

        def fake_input(_prompt=""):
            nxt = inputs.pop(0)
            if isinstance(nxt, BaseException):
                raise nxt
            return nxt

        buf = io.StringIO()
        with mock.patch("builtins.input", side_effect=fake_input), \
             mock.patch.object(tui, "open_web_url_safely", return_value=(True, "Opened KYOKO Web at http://127.0.0.1:6888/")) as web_mock, \
             redirect_stdout(buf):
            tui._run_plain_repl(mgr, 6888, "tok123", web_url="http://127.0.0.1:6888/")

        out = buf.getvalue()
        self.assertEqual(inputs, [])
        self.assertEqual(web_mock.call_count, 2)
        self.assertIn("Press Ctrl+C again", out)
        self.assertIn("http://127.0.0.1:6888/workstation", out)
        self.assertIn("Opened KYOKO Web", out)

    def test_plain_repl_double_ctrl_c_exits(self):
        mgr = _FakeMgr()
        inputs = [KeyboardInterrupt(), KeyboardInterrupt(), "/should_not_run"]

        def fake_input(_prompt=""):
            nxt = inputs.pop(0)
            if isinstance(nxt, BaseException):
                raise nxt
            return nxt

        buf = io.StringIO()
        with mock.patch("builtins.input", side_effect=fake_input), redirect_stdout(buf):
            tui._run_plain_repl(mgr, 6888, "tok123", web_url="http://127.0.0.1:6888/")

        self.assertEqual(inputs, ["/should_not_run"])
        self.assertIn("Shutting down KYOKO", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
