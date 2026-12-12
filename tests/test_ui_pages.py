"""Render and validate all KYOKO UI pages, scripts, and Krix UI invariants."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any

from kyoko.ui.pages import (
    build_ui_html,
    render_help_page,
    render_history_page,
    render_home_page,
    render_not_found_page,
    render_privacy_page,
    render_settings_page,
    render_terms_page,
    render_upload_page,
)


class _DummyManager:
    def __init__(self) -> None:
        self.settings: dict[str, Any] = {
            "theme": "system",
            "time_format": "12h",
            "download_dir": "/tmp/kyoko-test",
            "sequential_default": False,
            "start_paused": False,
            "custom_search_urls": [],
            "custom_trackers": [],
            "rss_feeds": [],
        }

    def get_settings(self) -> dict[str, Any]:
        return dict(self.settings)

    def get_shortcuts(self) -> dict[str, str]:
        return {}

    def get_uploads(self) -> list[dict[str, Any]]:
        return []

    def get_search_history(self) -> list[dict[str, Any]]:
        return []


class TestUiPages(unittest.TestCase):
    def _render_all(self) -> dict[str, str]:
        mgr = _DummyManager()
        port = 8765
        token = "test-token-12345"
        return {
            "home": render_home_page(mgr, port, token),
            "hub": build_ui_html(port, token),
            "upload": render_upload_page(mgr, port, token),
            "history": render_history_page(port, token),
            "settings": render_settings_page(mgr, port, token),
            "help": render_help_page(),
            "privacy": render_privacy_page(),
            "terms": render_terms_page(),
            "not_found": render_not_found_page("/missing-page"),
        }

    def test_all_pages_render_html(self) -> None:
        pages = self._render_all()
        select_tag_re = re.compile(r"<select\b([^>]*)>", re.IGNORECASE)
        for name, html in pages.items():
            self.assertIn("<!doctype html>", html.lower(), f"{name} missing DOCTYPE")
            self.assertIn("</html>", html.lower(), f"{name} missing closing html")
            for m in select_tag_re.finditer(html):
                self.assertIn(
                    "krix-dropdown-native",
                    m.group(1),
                    f"{name} contains a visible native <select>: <select{m.group(1)}>",
                )

    def test_settings_has_theme_shortcuts_and_defaults(self) -> None:
        html = render_settings_page(_DummyManager(), 8765, "test-token-12345")
        self.assertIn("Sequential piece download by default", html)
        self.assertIn("Start paused by default", html)
        self.assertIn("Keyboard Shortcuts", html)
        self.assertIn("krix-custom-dropdown", html)

    def test_embedded_scripts_pass_node_syntax_check(self) -> None:
        node_bin = shutil.which("node")
        if not node_bin:
            self.skipTest("node binary not installed")
        pages = self._render_all()
        script_re = re.compile(r"<script[^>]*>(.*?)</script>", re.DOTALL | re.IGNORECASE)
        with tempfile.TemporaryDirectory() as tmpdir:
            for name, html in pages.items():
                scripts = script_re.findall(html)
                for idx, body in enumerate(scripts):
                    body = body.strip()
                    if not body:
                        continue
                    js_file = Path(tmpdir) / f"{name}_{idx}.js"
                    js_file.write_text(body, encoding="utf-8")
                    proc = subprocess.run(
                        [node_bin, "--check", str(js_file)],
                        capture_output=True,
                        text=True,
                        check=False,
                    )
                    self.assertEqual(
                        proc.returncode,
                        0,
                        f"JS syntax error in {name} script #{idx}: {proc.stderr}",
                    )


if __name__ == "__main__":
    unittest.main()
