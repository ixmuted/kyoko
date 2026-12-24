import json
import unittest
import urllib.request
from pathlib import Path
from unittest import mock

from app.core import config as cfg
from app.server.http import KyokoHttpServer
from app.ui.pages.settings import render_row, render_widget
from app.ui.pages.shell import (
    render_history_page,
    render_settings_page,
    render_upload_page,
)
from app.ui.pages.workstation import build_ui_html
from app.ui.styles.components import UI_CSS_COMPONENTS
from app.ui.styles.pages import UI_CSS_PAGES


class _DummyManager:
    def __init__(self):
        self.settings = dict(cfg.DEFAULT_SETTINGS)
        self.trackers = list(cfg.CONFIG["FALLBACK_TRACKERS"][:4])


class TestUiAndBootstrapFixes(unittest.TestCase):
    def test_readme_quick_start_avoids_pep668_pip_error(self):
        readme = Path("README.md").read_text(encoding="utf-8")
        quick_start = readme.split("## Quick Start", 1)[1].split("## ", 1)[0]
        first_code_block = quick_start.split("```bash", 1)[1].split("```", 1)[0]
        self.assertIn("python3 main.py --web", first_code_block)
        self.assertNotIn("pip install -r requirements.txt", first_code_block)

    def test_auto_installer_uses_break_system_packages_on_pep668(self):
        called_cmds = []

        def fake_run(cmd, **kwargs):
            called_cmds.append(cmd)
            if "--break-system-packages" in cmd:
                return mock.Mock(returncode=0)
            raise RuntimeError("PEP 668")

        import_calls = {"n": 0}

        def fake_import(name):
            import_calls["n"] += 1
            if import_calls["n"] == 1:
                raise ImportError(name)
            return object()

        with (
            mock.patch.dict("os.environ", {"KYOKO_SKIP_AUTO_INSTALL": "0"}),
            mock.patch.object(cfg, "is_externally_managed", return_value=True),
            mock.patch("subprocess.run", side_effect=fake_run),
            mock.patch("importlib.import_module", side_effect=fake_import),
        ):
            ok = cfg.ensure_package_installed("fake_pkg", pip_spec="fake_pkg>=1.0", silent=True)
        self.assertTrue(ok)
        self.assertTrue(any("--break-system-packages" in c for c in called_cmds))

    def test_workstation_starts_polling_and_recents_without_ellipsis(self):
        html = build_ui_html(6888, "tok", settings=dict(cfg.DEFAULT_SETTINGS))
        self.assertIn("placeholder=\"Filter recents\"", html)
        self.assertNotIn("Filter recents…", html)
        self.assertIn("poll();\n  var _wsPollTimer = setInterval", html)
        self.assertIn("[data-sb-job]", html)
        self.assertIn("sbRecentSearchClear", html)

    def test_upload_create_torrent_sheet_and_shortcut_wired(self):
        mgr = _DummyManager()
        html = render_upload_page(mgr, 6888, "tok")
        self.assertIn("function openCreateSheet()", html)
        self.assertIn("function closeCreateSheet()", html)
        self.assertIn("el('btnCreateTorrent').addEventListener('click', openCreateSheet)", html)
        self.assertIn("action === 'create_torrent'", html)
        self.assertIn("usp.get('create') === '1'", html)
        self.assertIn('data-kbd="C"', html)
        self.assertNotIn(".modal-scrim.open .modal-close", html)

    def test_updates_page_redesigned_without_duplicate_blocks(self):
        mgr = _DummyManager()
        html = render_settings_page(mgr, 6888, "tok")
        self.assertIn('class="upd-panel"', html)
        self.assertIn('class="upd-meta-grid"', html)
        self.assertNotIn("upd-mobile-trigger-card", html)
        self.assertNotIn("upd-modal-scrim", html)
        self.assertIn(".upd-panel {", UI_CSS_PAGES)

    def test_platform_unsupported_settings_are_hidden_not_disabled(self):
        with mock.patch("app.ui.pages.settings.IN_COLAB", False):
            self.assertEqual(render_row("general", "auto_drive", "switch", "Auto Drive", "", {}, False), "")
            self.assertEqual(render_widget("drive", {}), "")
            self.assertEqual(render_row("notifications", "notify_badge", "switch", "Badge", "", {}, False), "")
        with mock.patch("app.ui.pages.settings.IN_COLAB", True):
            self.assertEqual(render_row("network", "bt_port", "num", "Port", "", {}, 6881), "")
            self.assertEqual(render_row("general", "keep_running_in_background", "switch", "Bg", "", {}, False), "")

    def test_modal_scrollbar_inside_and_global_truncation_css(self):
        self.assertIn(".modal-card { display: flex; flex-direction: column;", UI_CSS_COMPONENTS)
        self.assertIn("overflow: hidden;", UI_CSS_COMPONENTS)
        self.assertIn(".modal-head-bar .modal-title { flex: 1; min-width: 0;", UI_CSS_COMPONENTS)
        self.assertIn(".modal-inner { flex: 1; min-height: 0; min-width: 0; overflow-y: auto; overflow-x: hidden;", UI_CSS_COMPONENTS)
        self.assertIn(".insp-row > :last-child { min-width: 0; max-width: 68%;", UI_CSS_COMPONENTS)
        self.assertIn(".lib-det-sheet { display: flex; flex-direction: column; gap: 2px; min-width: 0; max-width: 100%; overflow-x: hidden; }", UI_CSS_PAGES)

    def test_live_http_routes_and_empty_poll(self):
        mgr = _DummyManager()

        def api_handler(ep, payload):
            if ep.lstrip("/").replace("api/", "") == "poll":
                return {"ok": True, "jobs": [], "agg_dl": 0, "agg_ul": 0, "sparkline": [0, 0]}
            if ep.lstrip("/").replace("api/", "") == "action" and payload.get("action") == "get_history":
                return {"ok": True, "items": [], "total": 0, "total_pages": 1}
            if ep.lstrip("/").replace("api/", "") == "action" and payload.get("action") == "get_uploads":
                return {"ok": True, "items": [], "total": 0, "total_pages": 1}
            return {"ok": True}

        def page_provider(route):
            if route == "/upload":
                return render_upload_page(mgr, srv.port, srv.token)
            if route == "/history":
                return render_history_page(mgr, srv.port, srv.token)
            if route == "/settings":
                return render_settings_page(mgr, srv.port, srv.token)
            return build_ui_html(srv.port, srv.token, settings=mgr.settings)

        srv = KyokoHttpServer(
            cfg.CONFIG["WORK_DIR"],
            api_handler=api_handler,
            page_provider=page_provider,
            port=0,
            settings_provider=lambda: mgr.settings,
        )
        srv.start()
        try:
            for path in ("/workstation", "/upload", "/history", "/settings"):
                with urllib.request.urlopen(f"http://127.0.0.1:{srv.port}{path}", timeout=5) as resp:
                    self.assertEqual(resp.status, 200)
                    body = resp.read().decode("utf-8")
                    self.assertIn("<!doctype html>", body.lower())

            req = urllib.request.Request(
                f"http://127.0.0.1:{srv.port}/api/poll",
                data=b"{}",
                headers={"Content-Type": "application/json", "X-Kyoko-Token": srv.token},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=5) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(data["ok"])
                self.assertEqual(data["jobs"], [])
        finally:
            srv.stop()



    def test_search_four_equal_filter_buttons_and_claude_cache_bar(self):
        html = build_ui_html(6888, "tok", settings=_DummyManager().settings)
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr))", html)
        self.assertIn('id="sStatusBar"', html)
        self.assertIn('id="sCachePill"', html)
        self.assertIn('id="sRefreshCacheBtn"', html)
        self.assertIn("sMemPages", html)
        self.assertIn("getMemPage", html)
        self.assertIn("putMemPage", html)

    def test_library_date_comma_dot_plural_and_aligned_columns(self):
        html = render_history_page(_DummyManager(), 6888, "tok")
        self.assertIn("return wk + ', ' + d.getDate() + ' ' + mo + yr;", html)
        self.assertIn("group-dot", html)
        self.assertIn("n === 1 ? ' item' : ' items'", html)
        self.assertNotIn('<span class="pill ' + "' + st[1]", html)
        self.assertIn(".job-sel-size", html)
        self.assertIn(".job.lib-row { align-items: center; }", html)

    def test_fast_page_switching_nonblocking_fonts_and_nodelay(self):
        from app.server.middleware import KyokoHandlerBase
        html = build_ui_html(6888, "tok", settings=_DummyManager().settings)
        self.assertNotIn('<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Bricolage', html.split("<noscript>")[0])
        self.assertTrue(getattr(KyokoHandlerBase, "disable_nagle_algorithm", False))

    def test_workstation_current_session_only(self):
        with open("app/engine/factory.py", encoding="utf-8") as fh:
            fsrc = fh.read()
        self.assertNotIn("self._restore_queue()", fsrc)

if __name__ == "__main__":
    unittest.main()
