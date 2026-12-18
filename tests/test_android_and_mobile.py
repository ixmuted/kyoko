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
            self.assertIn(".mobile-dock", html)
            self.assertIn("--bg-canvas: #0B0B0B;", html)

    def test_real_qr_instant_theme_7_sources_and_android_release_setup(self):
        from pathlib import Path
        from kyoko.ui_js import CORE_JS
        from kyoko.web_ui import build_ui_html
        from kyoko.web_ui_js_drawers import DASH_JS_DRAWERS
        from kyoko.web_ui_js_inspect import DASH_JS_INSPECT
        from kyoko.ui_css_pages import UI_CSS_PAGES

        self.assertIn("makeRealQrSvg", CORE_JS)
        self.assertIn("classList.toggle('light', !dark)", CORE_JS)
        self.assertNotIn("h.slice(0, 18)", DASH_JS_DRAWERS)
        self.assertIn("insp-btn-grid", DASH_JS_INSPECT)
        self.assertIn("syncFilesBar", DASH_JS_INSPECT)
        self.assertIn(".page.settings-page", UI_CSS_PAGES)

        html = build_ui_html(6888, "tok")
        for src in ("apibay", "archive", "yts", "torrentscsv", "nyaa", "solidtorrents", "knaben"):
            self.assertIn(f"'{src}'", html)
        self.assertIn("sr-custom-card", html)

        gradle_txt = Path("android/app/build.gradle.kts").read_text(encoding="utf-8")
        for env_key in ("KEYSTORE_PATH", "KEYSTORE_PASSWORD", "KEY_ALIAS", "KEY_PASSWORD"):
            self.assertIn(env_key, gradle_txt)
        main_kt = Path("android/app/src/main/java/com/kyoko/app/MainActivity.kt").read_text(encoding="utf-8")
        self.assertIn("installSplashScreen()", main_kt)
        self.assertNotIn("Starting Kyoko", main_kt)


if __name__ == "__main__":
    unittest.main()
