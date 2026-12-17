import os
import tempfile
import unittest

from kyoko import android_entry
from kyoko.config import CONFIG, configure_paths, resolve_aria2_binary, load_settings
from kyoko.ui_pages import (
    render_home_page,
    render_upload_page,
    render_history_page,
    render_settings_page,
    render_help_page,
    render_privacy_page,
    render_security_page,
    render_terms_page,
)
from kyoko.web_ui import build_ui_html


class _DummyManager:
    def __init__(self):
        self.settings = load_settings()
        self.trackers = []

    def snapshot(self):
        return {"jobs": [], "stats": {}, "settings": dict(self.settings)}

    def get_history(self):
        return []

    def list_uploads(self):
        return []


class TestAndroidAndMobileSupport(unittest.TestCase):
    def test_android_entry_exports(self):
        self.assertTrue(callable(android_entry.start_server))
        self.assertTrue(callable(android_entry.stop_server))
        self.assertTrue(callable(android_entry.is_running))
        self.assertFalse(android_entry.is_running())

    def test_configure_paths_and_aria2_override(self):
        orig_work = CONFIG["WORK_DIR"]
        orig_state = CONFIG["STATE_DIR"]
        orig_env = os.environ.get("KYOKO_ARIA2_BIN")
        try:
            with tempfile.TemporaryDirectory() as tmp:
                w = os.path.join(tmp, "dl")
                s = os.path.join(tmp, "state")
                configure_paths(w, s)
                self.assertEqual(CONFIG["WORK_DIR"], os.path.abspath(w))
                self.assertEqual(CONFIG["STATE_DIR"], os.path.abspath(s))
                self.assertTrue(CONFIG["HISTORY_FILE"].startswith(os.path.abspath(s)))

                fake_bin = os.path.join(tmp, "libaria2c.so")
                with open(fake_bin, "w", encoding="utf-8") as fh:
                    fh.write("#!/bin/sh\n")
                os.chmod(fake_bin, 0o755)
                os.environ["KYOKO_ARIA2_BIN"] = fake_bin
                self.assertEqual(resolve_aria2_binary(), fake_bin)
        finally:
            configure_paths(orig_work, orig_state)
            if orig_env is None:
                os.environ.pop("KYOKO_ARIA2_BIN", None)
            else:
                os.environ["KYOKO_ARIA2_BIN"] = orig_env

    def test_all_pages_include_mobile_viewport_and_responsive_css(self):
        mgr = _DummyManager()
        st = mgr.settings
        pages = [
            render_home_page(mgr, 6888, "tok"),
            build_ui_html(6888, "tok", standalone=True, settings=st),
            render_upload_page(mgr, 6888, "tok"),
            render_history_page(mgr, 6888, "tok"),
            render_settings_page(mgr, 6888, "tok"),
            render_help_page(st, 6888, "tok"),
            render_privacy_page(st, 6888, "tok"),
            render_terms_page(st, 6888, "tok"),
            render_security_page(st, 6888, "tok"),
        ]
        for html in pages:
            self.assertIn("viewport-fit=cover", html)
            self.assertIn("mobile-web-app-capable", html)
            self.assertIn("env(safe-area-inset-top", html)
            self.assertIn(".set-table { display: block;", html)
            self.assertIn(".doc-nav { order: 3;", html)


if __name__ == "__main__":
    unittest.main()
