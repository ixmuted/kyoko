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
        quick_start = readme.split("## Quick start by platform", 1)[1].split("\n## ", 1)[0]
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

    def test_upload_create_torrent_inline_and_shortcut_wired(self):
        mgr = _DummyManager()
        html = render_upload_page(mgr, 6888, "tok")
        self.assertIn('id="createTorrentCard"', html)
        self.assertNotIn('id="btnCreateTorrent"', html)
        self.assertNotIn('id="createTorrentSheet"', html)
        self.assertNotIn('id="createTorrentScrim"', html)
        self.assertIn("function focusCreateTorrent()", html)
        self.assertIn("action === 'create_torrent'", html)
        self.assertIn("usp.get('create') === '1'", html)
        self.assertIn("Seeding off", html)
        self.assertIn("data-up-seed=", html)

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

    def test_web_search_split_peer_sort_and_custom_url_row(self):
        html = build_ui_html(6888, "tok", settings=_DummyManager().settings)
        self.assertIn('id="sPeerSort"', html)
        self.assertIn('<option value="default" selected>Default</option>', html)
        self.assertIn('<option value="default">Default</option>', html)
        self.assertIn('<option value="seeders_asc">Fewest seeders</option>', html)
        self.assertIn('<option value="leechers">Most peers</option>', html)
        # Desktop .sr-filters row 2 splits left=#sPeerSort, right=#sUrlBtn (no full-span grid-column)
        self.assertNotIn(".sr-filters > .sr-tool-btn { grid-column: 1 / -1; }", html)
        self.assertLess(html.index('id="sPeerSort"'), html.index('id="sUrlBtn"'))
        # #sSort holds size/name sorts while #sPeerSort holds seeders/peers sorts
        ssort_block = html[html.index('id="sSort"'):html.index('id="sPeerSort"')]
        self.assertIn('value="size"', ssort_block)
        self.assertIn('value="size_asc"', ssort_block)
        self.assertIn('value="name"', ssort_block)
        self.assertNotIn('value="seeders"', ssort_block)
        # Mobile sheet sort menu remains untouched with all 6 options
        mobile_menu = html[html.index('id="sSortMenu"'):html.index('<div class="sr-filters">')]
        for v in ("seeders", "seeders_asc", "leechers", "size", "size_asc", "name"):
            self.assertIn(f'data-sort-val="{v}"', mobile_menu)

    def test_webrtc_guards_send_to_local_redesign_and_aria2_feature_guards(self):
        import tempfile
        from app.engine.factory import ParallelTorrentManager
        from app.ui.pages.settings import render_settings_page

        # 1. Rendered workstation HTML includes redesigned send-local icon, mode switch, and WebRTC search adapter
        html = build_ui_html(6888, "tok", settings=_DummyManager().settings)
        self.assertIn('"send-local":', html)
        self.assertIn("icon: 'send-local'", html)
        self.assertIn("Moved to local engine · Switched to Normal mode", html)
        self.assertIn("adaptWebRtcSearchResults", html)

        # 2. Settings HTML includes aria2 unsupported feature guards
        s_html = render_settings_page(_DummyManager(), 6888, "tok")
        self.assertIn("ARIA2_UNSUPPORTED_KEYS", s_html)
        self.assertIn("applyEngineBackendGuards", s_html)
        for k in ("enable_upnp", "enable_natpmp", "announce_to_all_trackers", "ip_blocklist_enabled"):
            self.assertIn(f"'{k}'", s_html)

        # 3. Backend manager guards: WebRTC mode queues adds in Waiting & blocks resume; aria2 blocks libtorrent-only toggles
        class _FakeEng:
            def rpc(self, method, params=None):
                if method == "aria2.addUri":
                    return "gid_wr_1"
                return "ok"

        with tempfile.TemporaryDirectory() as tmp:
            qfile = Path(tmp) / "queue.json"
            with mock.patch.dict(cfg.CONFIG, {"QUEUE_FILE": str(qfile), "STATE_DIR": tmp, "WORK_DIR": tmp}):
                s = dict(cfg.DEFAULT_SETTINGS)
                s["torrent_engine_mode"] = "webtorrent"
                mgr = ParallelTorrentManager(_FakeEng(), [], settings=s)
                try:
                    r_add = mgr.add_batch("magnet:?xt=urn:btih:" + "d" * 40)
                    self.assertTrue(r_add.get("ok"))
                    self.assertTrue(r_add.get("queued_paused_webrtc"))
                    jid = next(iter(mgr.jobs.keys()))
                    self.assertEqual(mgr.jobs[jid]["status"], "paused")

                    r_res = mgr.resume_job(jid)
                    self.assertFalse(r_res.get("ok"))
                    self.assertTrue(r_res.get("webrtc_blocked"))

                    r_all = mgr.resume_all()
                    self.assertFalse(r_all.get("ok"))
                    self.assertTrue(r_all.get("webrtc_blocked"))

                    r_bulk = mgr.bulk_action("resume", [jid])
                    self.assertFalse(r_bulk.get("ok"))
                    self.assertTrue(r_bulk.get("webrtc_blocked"))

                    # Aria2 unsupported feature guard
                    mgr.settings["engine_backend"] = "aria2"
                    r_upnp = mgr.update_settings({"enable_upnp": True})
                    self.assertFalse(r_upnp.get("ok"))
                    self.assertIn("libtorrent", r_upnp.get("error", "").lower())

                    # WebRTC + privacy/proxy conflict guard
                    r_conflict = mgr.update_settings({"anonymous_mode": True})
                    self.assertFalse(r_conflict.get("ok"))
                    self.assertIn("webrtc", r_conflict.get("error", "").lower())

                    # Libtorrent + aria2-only setting guard
                    mgr.settings["torrent_engine_mode"] = "normal"
                    mgr.settings["engine_backend"] = "libtorrent"
                    r_lt_only = mgr.update_settings({"file_allocation": "prealloc"})
                    self.assertFalse(r_lt_only.get("ok"))
                    self.assertIn("aria2c", r_lt_only.get("error", "").lower())

                    # Malware resume confirmation dialog guard (resume_job, resume_all, force_start_job)
                    mgr.jobs[jid]["malware_detected"] = True
                    mgr.jobs[jid]["malware_reason"] = "Executable or script extension (.exe)"
                    r_mw_res = mgr.resume_job(jid)
                    self.assertFalse(r_mw_res.get("ok"))
                    self.assertTrue(r_mw_res.get("needs_malware_confirm"))

                    r_mw_all = mgr.resume_all()
                    self.assertFalse(r_mw_all.get("ok"))
                    self.assertTrue(r_mw_all.get("needs_malware_confirm"))

                    r_mw_fs = mgr.force_start_job(jid)
                    self.assertFalse(r_mw_fs.get("ok"))
                    self.assertTrue(r_mw_fs.get("needs_malware_confirm"))

                    # Explicit confirmation allows resume
                    r_mw_ok = mgr.resume_job(jid, force_malware=True)
                    self.assertTrue(r_mw_ok.get("ok"))

                    # Inspector finding CSS + .torrent interception check
                    self.assertIn(".insp-finding {", html)
                    self.assertIn("insp-finding-file", html)
                    self.assertIn("needs_malware_confirm", html)
                    with open("extension/content/content.js", encoding="utf-8") as cf:
                        cjs = cf.read()
                    self.assertIn("isTorrentDownloadHref", cjs)
                finally:
                    mgr.shutdown()

    def test_endpoint_table_fixed_webrtc_greyed_guards_and_open_folder(self):
        import os
        import tempfile
        from app.engine.helpers import open_folder_target
        from app.ui.pages.settings import render_settings_page

        s_html = render_settings_page(_DummyManager(), 6888, "tok")
        # 1. Local endpoint table has locked column widths via ep-table + colgroup
        self.assertIn('class="set-table ep-table"', s_html)
        self.assertIn('<colgroup><col style="width:42%"><col style="width:20%"><col style="width:22%"><col style="width:16%"></colgroup>', s_html)
        self.assertIn(".set-table.ep-table { table-layout: fixed; }", s_html)
        # 2. Greyed-out disabled row styling & expanded WebRTC local-only/privacy guards
        self.assertIn("filter: grayscale(0.55);", s_html)
        self.assertIn("pointer-events: none; cursor: not-allowed;", s_html)
        for k in ("dl_limit", "ul_limit", "max_peers", "require_crypto", "seed_ratio", "sequential", "privacy_kill_switch", "tor_socks5_proxy"):
            self.assertIn(f"'{k}'", s_html)
        # 3. open_folder_target supports custom download_dir and parent fallback without Linux '--' flag
        with tempfile.TemporaryDirectory() as tmp:
            work_dir = os.path.join(tmp, "work")
            custom_dl = os.path.join(tmp, "custom_dl")
            os.makedirs(work_dir, exist_ok=True)
            os.makedirs(custom_dl, exist_ok=True)
            state_dir = os.path.join(tmp, "state")
            os.makedirs(state_dir, exist_ok=True)

            class _FakeMgr:
                lock = __import__("threading").Lock()
                jobs = {}
                history = [{"id": "h1", "save_path": os.path.join(custom_dl, "pending_sub")}]
                settings = {"download_dir": custom_dl}

            with mock.patch.dict(cfg.CONFIG, {"WORK_DIR": work_dir, "STATE_DIR": state_dir}):
                with mock.patch("app.engine.helpers.subprocess.Popen") as popen_mock:
                    res = open_folder_target(_FakeMgr(), job_id="h1")
                    self.assertTrue(res.get("ok"), res)
                    self.assertEqual(os.path.realpath(res["folder"]), os.path.realpath(custom_dl))
                    if popen_mock.called:
                        cmd = popen_mock.call_args[0][0]
                        if cmd and cmd[0] == "xdg-open":
                            self.assertNotIn("--", cmd)

        # 4. Battery rows stay rendered (data-battery-only) for browser getBattery() fallback on laptops, and Android has malware confirmation
        self.assertIn('data-setting-row="min_battery_percent"', s_html)
        self.assertIn('navigator.getBattery', s_html)
        kt = Path("android/app/src/main/java/com/kyoko/app/ui/KyokoAppRoot.kt").read_text(encoding="utf-8") + "\n" + Path("android/app/src/main/java/com/kyoko/app/ui/KyokoAppDialogs.kt").read_text(encoding="utf-8")
        self.assertIn("pendingMalwareConfirm", kt)
        self.assertIn("runWithMalwareConfirm", kt)
        self.assertIn('title = "Malware detected"', kt)

    def test_library_date_comma_dot_plural_and_aligned_columns(self):
        html = render_history_page(_DummyManager(), 6888, "tok")
        self.assertNotIn("el('libList').innerHTML = libSkelHtml", html)
        self.assertIn("syncSentinel(true);", html)
        self.assertIn("if (tab.dataset.libStatus === statusFilter) return;", html)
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

    def test_workstation_restores_unfinished_queue_across_restarts(self):
        import tempfile
        from app.engine.factory import ParallelTorrentManager

        with open("app/engine/factory.py", encoding="utf-8") as fh:
            fsrc = fh.read()
        self.assertIn("self._restore_queue()", fsrc)

        rpc_calls = []

        class _FakeEngine:
            def rpc(self, method, params=None):
                rpc_calls.append((method, params))
                if method == "aria2.addUri":
                    return f"gid_{len(rpc_calls)}"
                if method == "aria2.tellStatus":
                    gid = (params or [""])[0]
                    if gid == "gid_2":
                        return {"status": "paused", "completedLength": "250", "totalLength": "1000"}
                    return {"status": "active", "completedLength": "500", "totalLength": "1000"}
                return "ok"

        with tempfile.TemporaryDirectory() as tmp:
            qfile = Path(tmp) / "queue.json"
            qfile.write_text(json.dumps([
                {
                    "id": "j_dl",
                    "source_uri": "magnet:?xt=urn:btih:" + "a" * 40,
                    "name": "Active Download",
                    "status": "downloading",
                    "done_bytes": 500,
                    "total_bytes": 1000,
                    "pct": 50.0,
                    "job_dir": str(Path(tmp) / "job_dl"),
                },
                {
                    "id": "j_paused",
                    "source_uri": "magnet:?xt=urn:btih:" + "b" * 40,
                    "name": "Paused Download",
                    "status": "paused",
                    "done_bytes": 250,
                    "total_bytes": 1000,
                    "pct": 25.0,
                    "job_dir": str(Path(tmp) / "job_paused"),
                },
                {
                    "id": "j_done",
                    "source_uri": "magnet:?xt=urn:btih:" + "c" * 40,
                    "name": "Completed Transfer",
                    "status": "complete",
                    "job_dir": str(Path(tmp) / "job_done"),
                },
            ]), encoding="utf-8")
            with mock.patch.dict(cfg.CONFIG, {"QUEUE_FILE": str(qfile), "STATE_DIR": tmp, "WORK_DIR": tmp}):
                mgr = ParallelTorrentManager(_FakeEngine(), [], settings=dict(cfg.DEFAULT_SETTINGS))
                try:
                    self.assertIn("j_dl", mgr.jobs)
                    self.assertIn("j_paused", mgr.jobs)
                    self.assertNotIn("j_done", mgr.jobs)
                    self.assertEqual(mgr.jobs["j_paused"]["status"], "paused")
                    self.assertEqual(mgr.jobs["j_dl"]["name"], "Active Download")
                finally:
                    mgr.shutdown()


    def test_settings_alignment_path_input_and_session_recently_viewed(self):
        from app.ui.styles.base import UI_CSS_BASE
        from app.ui.styles.pages import UI_CSS_PAGES
        from app.ui.pages.settings import render_settings_page
        from app.ui.scripts.workstation import DASH_JS
        from app.ui.scripts.core import CORE_JS
        from app.ui.tokens import page_shell

        # 1. Category chip label aligns icon and text inline
        self.assertIn(".chip-lbl { display: inline-flex; align-items: center;", UI_CSS_BASE)

        # 2. Download path input shows path directly without separate duplicate text span
        html = render_settings_page(__import__("types").SimpleNamespace(settings={"download_dir": "/tmp/downloads", "max_parallel": 4}), 6888, "test-token")
        self.assertNotIn("downloadDirDisplay", html)
        self.assertIn('class="input mono dir-path-input"', html)
        self.assertIn('value="/tmp/downloads"', html)
        self.assertIn(".dir-path-input { flex: 1 1 0;", UI_CSS_PAGES)

        # 3. Equal-width Settings controls across select/num/time/text (240px)
        self.assertIn('.row-ctl > .kdd, .row-ctl > .input:not([type="time"]) { width: 240px !important;', UI_CSS_PAGES)
        self.assertIn('.row-ctl > .input[type="time"] { width: 132px !important;', UI_CSS_PAGES)
        self.assertIn('data-w="240px"', html)
        self.assertIn('type="number" style="width:240px"', html)
        self.assertIn("wrap.style.width = sel.dataset.w;", CORE_JS)

        # 4. Recently viewed is scoped to current sessionStorage + server sessionId
        shell = page_shell("Workstation", "hub", "<div></div>")
        self.assertIn('"sessionId":', shell)
        self.assertIn("kyoko_session_viewed_v1:", DASH_JS)
        self.assertIn("sessionStorage.getItem(SVIEW_KEY)", DASH_JS)
        self.assertIn("function recentViewed() {\n    return loadSessionViewed();\n  }", DASH_JS)

    def test_sidebar_removes_new_transfer_button(self):
        html = build_ui_html(6888, "tok", settings=dict(cfg.DEFAULT_SETTINGS))
        self.assertNotIn('id="sbNewTransfer"', html)
        self.assertNotIn('id="sbNewFab"', html)

    def test_advanced_engine_controls_not_toggle_and_gated_on_advanced_mode(self):
        html = build_ui_html(6888, "tok", settings=dict(cfg.DEFAULT_SETTINGS))
        self.assertNotIn('<details class="insp-act-card">', html)
        self.assertIn("kyoko-settings-mode", html)
        self.assertIn('data-adv-controls="true"', html)
        self.assertIn("I('force-start', 15)", html)
        self.assertIn("I('force-restart', 15)", html)
        self.assertNotIn("renderInsp();", html)
        self.assertIn("toggle_job_seed", html)

    def test_settings_has_distinct_row_icons_and_auto_stop_seeding_6h_default(self):
        mgr = _DummyManager()
        mgr.settings["seed_time"] = 360
        html = render_settings_page(mgr, 6888, "tok")
        self.assertIn('class="row-ico"', html)
        self.assertIn("Auto-stop seeding", html)
        self.assertIn('value="360" selected>6 hours (Default)', html)

    def test_toggle_job_seed_starts_and_stops_with_6h_default(self):
        import threading
        from app.engine.helpers import toggle_job_seed

        calls = []

        class DummyEngine:
            def rpc(self, method, params):
                calls.append((method, params))
                return "ok"

        class DummyMgr:
            def __init__(self):
                self.lock = threading.Lock()
                self.engine = DummyEngine()
                self.settings = {"seed_time": 360, "seed_ratio": 0.0}
                self.jobs = {
                    "j1": {
                        "id": "j1",
                        "gid": "g1",
                        "status": "complete",
                        "dedupe_key": "ih:abc",
                        "info_hash": "abc",
                        "ul_speed": 0,
                        "note": "",
                    }
                }
            def _persist_queue(self, force=False):
                pass

        mgr = DummyMgr()
        r1 = toggle_job_seed(mgr, "j1", enable=True)
        self.assertTrue(r1["ok"])
        self.assertTrue(r1["seeding"])
        self.assertEqual(r1["minutes"], 360)
        self.assertEqual(mgr.jobs["j1"]["status"], "seeding")
        self.assertTrue(mgr.jobs["j1"]["manual_seed_override"])
        self.assertEqual(calls[0][0], "aria2.changeOption")
        self.assertEqual(calls[1][0], "aria2.unpause")

        r2 = toggle_job_seed(mgr, "j1", enable=False)
        self.assertTrue(r2["ok"])
        self.assertFalse(r2["seeding"])
        self.assertEqual(mgr.jobs["j1"]["status"], "complete")
        self.assertFalse(mgr.jobs["j1"]["manual_seed_override"])
        self.assertEqual(calls[2][0], "aria2.forcePause")

    def test_desktop_sidebar_fonts_autosearch_recents_widget_and_ci(self):
        from pathlib import Path
        from types import SimpleNamespace
        from app.core.config import DEFAULT_SETTINGS
        from app.ui.pages.settings import render_settings_page
        from app.ui.pages.workstation import build_ui_html
        from app.ui.scripts.core import CORE_JS
        from app.ui.scripts.workstation import DASH_JS as WORKSTATION_JS

        # Auto-search off by default + setting toggle present
        self.assertFalse(DEFAULT_SETTINGS.get("auto_search_as_you_type"))
        self.assertIn("S.auto_search_as_you_type", WORKSTATION_JS)
        mgr = SimpleNamespace(settings=dict(DEFAULT_SETTINGS), download_dir="/tmp")
        s_html = render_settings_page(mgr, 6888, "tok")
        self.assertIn('data-setting-row="auto_search_as_you_type"', s_html)

        # Font dropdown shows names only (no parenthetical descriptions)
        self.assertIn(">Atelier</option>", s_html)
        self.assertIn(">Modern</option>", s_html)
        self.assertIn(">Classic Serif</option>", s_html)
        self.assertNotIn("Atelier (Fraunces + DM Sans)", s_html)
        self.assertNotIn("Modern (Bricolage + Jakarta)", s_html)

        # Clock inputs stay compact (132px) while other inputs are 240px
        self.assertIn('type="time" style="width:132px"', s_html)

        # Sidebar shows "Your Desktop" with monitor SVG instead of Local + green dot
        w_html = build_ui_html(6888, "tok", settings=dict(DEFAULT_SETTINGS))
        self.assertIn('<span id="sbStatusText">Your Desktop</span>', w_html)
        self.assertIn('class="sb-conn-ico" id="sbConnDot"', w_html)

        # History deletion refreshes sidebar recents
        self.assertIn("window.refreshSidebarRecents", CORE_JS)
        self.assertIn("delete_history", CORE_JS)

        # Android widget preview renamed to Example 1/2/3 & non-stretched layout
        repo_root = Path(__file__).resolve().parents[2]
        preview_xml = (repo_root / "android/app/src/main/res/layout/widget_kyoko_preview.xml").read_text(encoding="utf-8")
        self.assertIn('android:text="Example 1"', preview_xml)
        self.assertIn('android:text="Example 2"', preview_xml)
        self.assertIn('android:text="Example 3"', preview_xml)
        self.assertNotIn("Ubuntu 24.04", preview_xml)
        self.assertNotIn("Blender Open Movie", preview_xml)
        self.assertNotIn("Sintel", preview_xml)

        widget_xml = (repo_root / "android/app/src/main/res/layout/widget_kyoko_downloads.xml").read_text(encoding="utf-8")
        self.assertIn('widget_title_img', widget_xml)
        self.assertIn('widget_row_1_ring', widget_xml)
        self.assertIn('widget_add_circle_dark', widget_xml)
        self.assertNotIn('android:fontFamily="serif"', preview_xml)

        widget_text_kt = (repo_root / "android/app/src/main/java/com/kyoko/app/widget/WidgetText.kt").read_text(encoding="utf-8")
        self.assertIn('R.font.plus_jakarta_bold', widget_text_kt)
        self.assertIn('drawProgressRing(', widget_text_kt)

        colors_light = (repo_root / "android/app/src/main/res/values/colors.xml").read_text(encoding="utf-8")
        colors_dark = (repo_root / "android/app/src/main/res/values-night/colors.xml").read_text(encoding="utf-8")
        self.assertIn('<color name="widget_bg">#FFFFFFFF</color>', colors_light)
        self.assertIn('<color name="widget_bg">#FF000000</color>', colors_dark)

        widget_info_v26 = (repo_root / "android/app/src/main/res/xml/kyoko_widget_info.xml").read_text(encoding="utf-8")
        widget_info_v28 = (repo_root / "android/app/src/main/res/xml-v28/kyoko_widget_info.xml").read_text(encoding="utf-8")
        widget_info_v31 = (repo_root / "android/app/src/main/res/xml-v31/kyoko_widget_info.xml").read_text(encoding="utf-8")
        self.assertIn('KyokoWidgetConfigActivity', widget_info_v26)
        self.assertNotIn('widgetFeatures', widget_info_v26)
        self.assertIn('reconfigurable', widget_info_v28)
        self.assertIn('configuration_optional', widget_info_v31)

        # Custom notification sound layout, generous 5 MB limit, 10s cap & notification truncation
        self.assertIn('[data-setting-row="custom_sound"] #soundStatus', s_html)
        self.assertIn('text-overflow: ellipsis;', s_html)
        self.assertIn('MAX_SOUND_BYTES = 5 * 1024 * 1024', s_html)
        self.assertIn('audio.currentTime >= 10', s_html)
        self.assertIn('MAX_SOUND_MS = 10000', s_html)
        self.assertIn('window.truncateNotifText', s_html)

        notif_kt = (repo_root / "android/app/src/main/java/com/kyoko/app/service/NotificationHelper.kt").read_text(encoding="utf-8")
        self.assertIn('private fun truncateName(', notif_kt)
        self.assertIn('truncateName(activeJobs.first().name)', notif_kt)

        uniffi_rs = (repo_root / "android/rust/src/uniffi_api.rs").read_text(encoding="utf-8")
        self.assertIn('status: "uploaded".to_string()', uniffi_rs)

        # CI minimal browser/terminal ZIP job
        ci_yml = (repo_root / ".github/workflows/ci.yml").read_text(encoding="utf-8")
        self.assertIn("package-web-terminal:", ci_yml)
        self.assertIn("Kyoko-Web-Terminal.zip", ci_yml)


    def test_clear_workstation_setting_and_skeleton_only_when_loading(self):
        import tempfile, threading
        from types import SimpleNamespace
        from app.core.config import DEFAULT_SETTINGS
        from app.ui.pages.settings import SECTIONS, ROW_ICONS, render_settings_page
        from app.ui.pages.workstation import build_ui_html
        from app.engine.manager import JobsBatchMixin, MonitorMixin
        class _Mgr(JobsBatchMixin, MonitorMixin): pass

        # 1. Setting default OFF, placed directly below auto_search_as_you_type in General with SVG icon
        self.assertFalse(DEFAULT_SETTINGS.get("clear_workstation_on_complete"))
        gen_rows = [r[0] for r in SECTIONS[0]["rows"]]
        idx_auto = gen_rows.index("auto_search_as_you_type")
        self.assertEqual(gen_rows[idx_auto + 1], "clear_workstation_on_complete")
        self.assertEqual(ROW_ICONS.get("clear_workstation_on_complete"), "eraser")

        mgr_ui = SimpleNamespace(settings=dict(DEFAULT_SETTINGS), download_dir="/tmp")
        s_html = render_settings_page(mgr_ui, 6888, "tok")
        self.assertIn('data-setting-row="clear_workstation_on_complete"', s_html)
        i_auto = s_html.index('data-setting-row="auto_search_as_you_type"')
        i_clr = s_html.index('data-setting-row="clear_workstation_on_complete"')
        self.assertGreater(i_clr, i_auto)
        row_chunk = s_html[i_clr:i_clr + 600]
        self.assertIn("<svg", row_chunk)

        # 2. 1-hour auto-clear timer removed
        self.assertFalse(hasattr(JobsBatchMixin, "_prune_stale_completed"))

        # 3. Immediate clear on download complete when clear_workstation_on_complete=True
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "sample.bin"
            f.write_bytes(b"hello")
            mgr2 = _Mgr()
            mgr2.lock = threading.Lock()
            mgr2.settings = dict(DEFAULT_SETTINGS, clear_workstation_on_complete=True)
            mgr2.auto_drive = False
            mgr2.engine = SimpleNamespace(rpc=lambda *a, **k: None)
            hist_recorded = []
            mgr2._record_history = lambda snap, ev: hist_recorded.append((snap["id"], ev))
            mgr2._persist_queue = lambda force=False: None
            removed2 = []
            mgr2.remove_job = lambda jid, delete_files=False: (removed2.append((jid, delete_files)), mgr2.jobs.pop(jid, None), {"ok": True})[2]
            mgr2.jobs = {
                "j_done": {
                    "id": "j_done", "gid": "g1", "job_dir": td, "dedupe_key": "ih:abc",
                    "status": "downloading", "name": "sample", "files": [],
                }
            }
            mgr2._on_job_download_complete("j_done")
            self.assertEqual(hist_recorded, [("j_done", "complete")])
            self.assertEqual(removed2, [("j_done", False)])
            self.assertTrue(f.exists())

        # 4. Workstation shows empty state directly when no jobs exist, and skeleton only when jobs are loading
        empty_html = build_ui_html(6888, "tok", settings=dict(DEFAULT_SETTINGS), initial_job_count=0)
        q_empty = empty_html.split('id="queue"', 1)[1].split('id="qPager"', 1)[0]
        self.assertIn("Your workstation is clear", q_empty)
        self.assertIn("<svg", q_empty)
        self.assertNotIn("sr-skel", q_empty)

        loading_html = build_ui_html(6888, "tok", settings=dict(DEFAULT_SETTINGS), initial_job_count=2)
        q_loading = loading_html.split('id="queue"', 1)[1].split('id="qPager"', 1)[0]
        self.assertIn("sr-skel", q_loading)
        self.assertNotIn("Your workstation is clear", q_loading)

    def test_details_seeding_mobile_only_hide_check_updates_and_delayed_skeleton(self):
        from app.core.config import DEFAULT_SETTINGS
        from app.engine.factory import ParallelTorrentManager
        from app.engine.helpers import toggle_history_seed
        from app.ui.pages.workstation import build_ui_html
        from app.ui.pages.history import render_history_page
        from app.ui.scripts.workstation import DASH_JS
        from app.ui.scripts.details import DETAILS_MODAL_JS
        from app.ui.scripts.settings import SETTINGS_UPDATES_JS
        from app.ui.styles.components import CSS_COMPONENTS

        # 1. Transfer details seeding button is mobile-only on Workstation, Library, and Publish
        self.assertIn("((mob && (j.status === 'complete' || j.status === 'seeding'))", DASH_JS)
        self.assertIn("function __kyIsPhoneDet()", DETAILS_MODAL_JS)
        self.assertIn("isMob = __kyIsPhoneDet();", DETAILS_MODAL_JS)
        self.assertIn("isMob && srcL && (hasFiles || h.seeding) ?", DETAILS_MODAL_JS)
        self.assertIn("Add again", DETAILS_MODAL_JS)
        self.assertIn("I(h.seeding ? 'pause' : 'sprout', 15)", DETAILS_MODAL_JS)
        self.assertIn("I(u.seeding ? 'pause' : 'sprout', 15)", DETAILS_MODAL_JS)

        # 2. History seeding detection and toggle handle missing info_hash via magnet btih fallback
        ih = "a" * 40
        mgr = ParallelTorrentManager.__new__(ParallelTorrentManager)
        mgr.lock = __import__("threading").RLock()
        mgr.settings = dict(DEFAULT_SETTINGS)
        mgr.jobs = {
            "j1": {"id": "j1", "gid": "g1", "dedupe_key": f"seed:{ih}", "info_hash": ih, "status": "seeding"}
        }
        mgr.history = [
            {"id": "h1", "name": "Published Item", "magnet": f"magnet:?xt=urn:btih:{ih}", "status": "complete"}
        ]
        mgr._persist_queue = lambda force=False: None
        mgr.engine = type("E", (), {"rpc": lambda self, m, p=None: None})()
        hist_res = mgr.get_history(page=1)
        self.assertTrue(hist_res["items"][0]["seeding"])
        stop_res = toggle_history_seed(mgr, "h1", enable=False)
        self.assertTrue(stop_res["ok"])
        self.assertFalse(stop_res["seeding"])
        self.assertEqual(mgr.jobs, {})

        # 3. Check for updates & action buttons are hidden while updating/restarting (desktop + modal)
        self.assertIn("function setActionButtonsHidden(hidden)", SETTINGS_UPDATES_JS)
        self.assertIn("setActionButtonsHidden(true);", SETTINGS_UPDATES_JS)
        self.assertIn("if (restartingNow) return;", SETTINGS_UPDATES_JS)
        self.assertIn("btnMCheck.classList.toggle('hidden', btnCheck.classList.contains('hidden'))", SETTINGS_UPDATES_JS)

        # 4. Initial skeleton uses delayed reveal so fast local loads never flash on desktop; empty Library skips skeleton
        self.assertIn(".sr-skel-delayed", CSS_COMPONENTS)
        loading_html = build_ui_html(6888, "tok", settings=dict(DEFAULT_SETTINGS), initial_job_count=1)
        q_loading = loading_html.split('id="queue"', 1)[1].split('id="qPager"', 1)[0]
        self.assertIn("sr-skel-delayed", q_loading)

        dummy_mgr = type("M", (), {"settings": dict(DEFAULT_SETTINGS), "history": [], "lock": __import__("threading").RLock()})()
        empty_lib_html = render_history_page(dummy_mgr, 6888, "tok")
        lib_box = empty_lib_html.split('id="libList"', 1)[1].split('id="libSentinel"', 1)[0]
        self.assertNotIn("sr-skel", lib_box)
        self.assertIn("Your library is empty", lib_box)
        from app.ui.pages.history import HISTORY_JS
        self.assertNotIn("el('libList').innerHTML = libSkelHtml", HISTORY_JS)
        self.assertIn("s.innerHTML = libSkelHtml(2);", HISTORY_JS)

    def test_download_upload_throttle_strict_libtorrent_and_restarting_ui(self):
        from app.core.config import DEFAULT_SETTINGS
        from app.engine.factory import ParallelTorrentManager
        from app.engine.libtorrent import build_speed_settings_pack, LibtorrentEngine
        from app.ui.pages.shell import render_settings_page
        from app.ui.scripts.settings import SETTINGS_UPDATES_JS, SETTINGS_JS
        from app.ui.styles.pages import UI_CSS_PAGES

        # 1. Default dl_ul_limit is intentionally 64K to save user upload data during downloads
        self.assertEqual(DEFAULT_SETTINGS["dl_ul_limit"], "64K")

        # 2. High-throughput libtorrent rate limiting avoids ACK/uTP starvation under upload caps
        pack = build_speed_settings_pack(DEFAULT_SETTINGS)
        self.assertFalse(pack["rate_limit_ip_overhead"])
        self.assertFalse(pack["rate_limit_utp"])
        self.assertEqual(pack["mixed_mode_algorithm"], 0)
        self.assertFalse(pack["ignore_limits_on_local_network"])

        # 3. Handle-level upload cap applies exact bytes/sec or -1 for unlimited
        calls = []
        class _FakeHandle:
            def set_download_limit(self, v): calls.append(("dl", v))
            def set_upload_limit(self, v): calls.append(("ul", v))
            def set_sequential_download(self, v): calls.append(("seq", v))
        eng = LibtorrentEngine.__new__(LibtorrentEngine)
        eng._apply_opts_to_handle(_FakeHandle(), {"max-upload-limit": "64K"})
        eng._apply_opts_to_handle(_FakeHandle(), {"max-upload-limit": "0"})
        self.assertIn(("ul", 64 * 1024), calls)
        self.assertIn(("ul", -1), calls)

        # 4. Manager caps downloading jobs to dl_ul_limit, NOT publishing/seeding jobs
        mgr = ParallelTorrentManager.__new__(ParallelTorrentManager)
        mgr.settings = dict(DEFAULT_SETTINGS)
        mgr.settings["dl_ul_limit"] = "64K"
        self.assertEqual(mgr._effective_download_ul_limit({"status": "downloading", "ul_limit": "0"}), "64K")
        self.assertEqual(mgr._effective_download_ul_limit({"status": "seeding", "ul_limit": "0"}), "0")
        self.assertEqual(mgr._effective_download_ul_limit({"status": "downloading", "dedupe_key": "seed:abc", "ul_limit": "0"}), "0")
        self.assertEqual(mgr._effective_download_ul_limit({"status": "downloading", "ul_limit": "32K"}), "32K")

        # 5. Network settings renders equal-sized preset buttons (32K, 64K, 128K, 256K, Off)
        html = render_settings_page(_DummyManager(), 6888, "tok")
        self.assertIn('data-key="dl_ul_limit"', html)
        self.assertIn('data-speed-preset="64K"', html)
        self.assertIn('data-speed-preset="32K"', html)
        self.assertIn('data-speed-preset="0"', html)
        self.assertIn("flex-wrap: wrap;", UI_CSS_PAGES)
        self.assertIn("syncSpeedPresets", SETTINGS_JS)

        # 6. Updater hides buttons during restarting and shows pulsing progress bar
        self.assertIn(".upd-prog.is-restarting", UI_CSS_PAGES)
        self.assertIn("restartingNow = true;", SETTINGS_UPDATES_JS)
        self.assertIn("setActionButtonsHidden(true);", SETTINGS_UPDATES_JS)



    def test_all_settings_inputs_reject_invalid_and_revert(self):
        """Every settings input rejects invalid/random values on backend, web JS, and Android."""
        import tempfile
        from unittest.mock import patch
        from app.engine.manager import SettingsQueueMixin
        from app.ui.scripts.settings import SETTINGS_JS

        with tempfile.TemporaryDirectory() as tmp:
            with patch("app.engine.manager.save_settings"):
                mgr = SettingsQueueMixin.__new__(SettingsQueueMixin)
                import threading
                from app.core.config import DEFAULT_SETTINGS
                mgr.lock = threading.RLock()
                mgr.settings = dict(DEFAULT_SETTINGS)
                mgr.settings["download_dir"] = tmp
                mgr.max_parallel = 4
                mgr.speed_limit = "0"
                mgr.ul_limit = "0"
                mgr.alt_speed_enabled = False
                mgr.sequential = False
                mgr.auto_drive = False
                mgr._last_storage_scan = 0.0
                mgr._auto_peer_tier = None
                mgr.jobs = {}
                mgr.rpc = None

                bad_cases = [
                    {"download_dir": "randomletters"},
                    {"download_dir": "   "},
                    {"max_parallel": "abc"},
                    {"max_parallel": 99},
                    {"max_parallel": 0},
                    {"dl_limit": "abc"},
                    {"dl_limit": "0K"},
                    {"ul_limit": "11G"},
                    {"dl_ul_limit": "xyz"},
                    {"alt_dl_limit": "-5M"},
                    {"alt_ul_limit": "123"},
                    {"seed_ratio": "nope"},
                    {"seed_ratio": -1},
                    {"seed_ratio": 500},
                    {"bt_port": "port"},
                    {"bt_port": 80},
                    {"max_peers": "banana"},
                    {"max_peers": 5},
                    {"max_peers": 999},
                    {"proxy_url": "notaproxy"},
                    {"tor_socks5_proxy": "ftp://1.2.3.4:21"},
                    {"net_interface": "bad interface!"},
                    {"lan_allowed_ips": "not-an-ip"},
                    {"blocked_extensions": "hello world!"},
                    {"min_split_size": "abc"},
                    {"min_split_size": "5000M"},
                    {"bt_request_peer_speed_limit": "fast"},
                    {"alt_schedule_start": "99:99"},
                    {"alt_schedule_end": "abc"},
                    {"user_agent": "   "},
                    {"disk_cache_mb": "big"},
                    {"disk_cache_mb": 9999},
                    {"rss_poll_minutes": "often"},
                    {"rss_poll_minutes": 0},
                    {"categories": ["bad/name"]},
                    {"auto_cat_rules": [{"ext": "bad ext!!!", "category": "Videos"}]},
                ]
                for bad in bad_cases:
                    before = dict(mgr.settings)
                    res = mgr.update_settings(bad)
                    self.assertFalse(res.get("ok"), f"Expected rejection for {bad}, got {res}")
                    self.assertEqual(mgr.settings, before, f"Settings mutated on invalid {bad}")

        # Web JS checks: revertCtl + silent mobile revert (no toast when isMobileUi())
        self.assertIn("function isMobileUi()", SETTINGS_JS)
        self.assertIn("function revertCtl(c)", SETTINGS_JS)
        self.assertIn("function reportInvalidCtl(c, msg)", SETTINGS_JS)
        self.assertIn("if (isMobileUi()) {", SETTINGS_JS)

        # Android checks: SettingsValidators exists and invalid inputs revert without toast
        v_src = Path("android/app/src/main/java/com/kyoko/app/ui/screens/settings/SettingsValidators.kt").read_text(encoding="utf-8")
        self.assertIn("object SettingsValidators", v_src)
        net_src = Path("android/app/src/main/java/com/kyoko/app/ui/screens/settings/SettingsNetworkNotify.kt").read_text(encoding="utf-8")
        self.assertIn("SettingsValidators.normalizeSpeedLimit", net_src)
        self.assertIn("SettingsValidators.parsePort", net_src)
        self.assertIn("SettingsValidators.normalizeProxyUrl", net_src)
        dl_src = Path("android/app/src/main/java/com/kyoko/app/ui/screens/settings/SettingsDownloadsEngine.kt").read_text(encoding="utf-8")
        self.assertIn("SettingsValidators.parseParallelDownloads", dl_src)
        self.assertIn("SettingsValidators.parseSeedRatio", dl_src)
        self.assertIn("SettingsValidators.normalizeCategoryName", dl_src)
        self.assertNotIn('onNotifyToast("Category name must be', dl_src)

    def test_ext_pair_challenge_uses_post_and_syncs_engine_mode(self):
        routes_src = Path("app/server/routes.py").read_text(encoding="utf-8")
        sw_src = Path("extension/background/service_worker.js").read_text(encoding="utf-8")
        pop_src = Path("extension/popup/popup_search.js").read_text(encoding="utf-8") + "\n" + Path("extension/popup/popup.js").read_text(encoding="utf-8")

        self.assertIn('if step == "challenge":', routes_src)
        self.assertIn('body: JSON.stringify({ step: "challenge" })', sw_src)
        self.assertIn('normalizeEngineMode((bundle && bundle.torrent_engine_mode) || stored.engineMode)', sw_src)
        self.assertIn('const st = await HubAPI.poll();', pop_src)
        self.assertIn('function parseRpcEndpoint(raw)', pop_src)
        self.assertIn('manualToken: state.manualToken', pop_src)
        self.assertIn('normalizeRpcBaseUrl(', sw_src)
        html_src = Path("extension/popup/popup.html").read_text(encoding="utf-8")
        self.assertIn('data-ico="refresh-cw"', html_src)
        self.assertIn('data-ico="key"', html_src)
        self.assertIn('Save &amp; Connect', html_src)


    def test_session_dl_ul_kpis_and_persistence_notes(self):
        from app.ui.scripts.workstation import DASH_JS
        from app.ui.styles.pages import UI_CSS_PAGES, CSS_EXTRA, CSS_DOCS
        ws_page = Path("app/ui/pages/workstation.py").read_text(encoding="utf-8")
        ws_js = DASH_JS
        pages_css = UI_CSS_PAGES + "\n" + CSS_EXTRA + "\n" + CSS_DOCS
        mgr = "\n".join(p.read_text(encoding="utf-8") for p in sorted(Path("app/engine").glob("manager*.py")))
        lt = Path("app/engine/libtorrent.py").read_text(encoding="utf-8")
        fac = Path("app/engine/factory.py").read_text(encoding="utf-8")

        # Separate session download & upload KPIs on Web Workstation
        self.assertIn('id="kSessionDl"', ws_page)
        self.assertIn('id="kSessionUl"', ws_page)
        self.assertNotIn('id="kSession"', ws_page)
        self.assertIn("kSessionDl:", ws_js)
        self.assertIn("kSessionUl:", ws_js)

        # Persistence / verifying / resuming notes render in both jobRowHtml and patchJobRow
        self.assertIn("function visibleJobNote(j)", ws_js)
        self.assertIn("j.is_checking || /^(verifying|resuming|missing file|rechecking|resolving metadata)/i.test(n)", ws_js)
        self.assertIn(".job-note.warn", pages_css)
        self.assertIn(".job-note.info", pages_css)

        # Backend tracks true per-session download and upload bytes
        self.assertIn("self.session_dl_bytes = 0", fac)
        self.assertIn("self.session_ul_bytes = 0", fac)
        self.assertIn('"sessionDownloadLength":', lt)
        self.assertIn('"sessionUploadLength":', lt)
        self.assertIn('"session_dl_bytes": session_dl_bytes', mgr)
        self.assertIn('"session_ul_bytes": session_ul_bytes', mgr)
        self.assertIn('"is_checking": bool(j.get("is_checking", False))', mgr)

        # Android parity: StatsGrid session DL/UL + TransferRow persistence note
        models_kt = Path("android/app/src/main/java/com/kyoko/app/engine/EngineModels.kt").read_text(encoding="utf-8")
        repo_kt = Path("android/app/src/main/java/com/kyoko/app/engine/KyokoRepository.kt").read_text(encoding="utf-8") + "\n" + Path("android/app/src/main/java/com/kyoko/app/engine/KyokoRepositoryMappers.kt").read_text(encoding="utf-8")
        grid_kt = Path("android/app/src/main/java/com/kyoko/app/ui/screens/workstation/StatsGrid.kt").read_text(encoding="utf-8")
        row_kt = Path("android/app/src/main/java/com/kyoko/app/ui/screens/workstation/TransferRow.kt").read_text(encoding="utf-8")

        self.assertIn("val sessionDlBytes: Long = 0L", models_kt)
        self.assertIn("val sessionUlBytes: Long = 0L", models_kt)
        self.assertIn("sessionDlBytes = sessDl", repo_kt)
        self.assertIn("sessionUlBytes = sessUl", repo_kt)
        self.assertIn('subtitle = "Session ${Formatters.formatBytes(snapshot.sessionDlBytes)}"', grid_kt)
        self.assertIn('subtitle = "Session ${Formatters.formatBytes(snapshot.sessionUlBytes)}"', grid_kt)
        self.assertIn('noteLower.startsWith("verifying")', row_kt)
        self.assertIn('noteLower.startsWith("missing file")', row_kt)


    def test_library_columns_fixed_width_and_missing_file_recheck(self):
        from app.ui.styles.pages import UI_CSS_PAGES, CSS_EXTRA, CSS_DOCS
        pages_css = UI_CSS_PAGES + "\n" + CSS_EXTRA + "\n" + CSS_DOCS
        self.assertIn(".job-actions { display: flex; align-items: center; justify-content: flex-end; align-self: center; gap: 4px; flex: none; width: 98px;", pages_css)
        self.assertIn(".job-actions .icon-btn.sm { width: 30px; height: 30px; flex: none; }", pages_css)
        self.assertIn(".job-sel-size { flex: none; align-self: center; width: 84px;", pages_css)
        self.assertIn(".job-time { flex: none; align-self: center; width: 72px;", pages_css)

        # Functional test: deleting a downloaded file triggers handle.force_recheck()
        import tempfile, os
        from app.engine.libtorrent import LibtorrentEngine
        eng = object.__new__(LibtorrentEngine)
        eng.auto_recheck_missing = True
        eng._missing_recheck_gids = set()
        eng._last_missing_scan_ts = {}
        eng._last_recheck_ts = {}
        rechecked = []

        class _FakeHandle:
            def force_recheck(self):
                rechecked.append(True)

        with tempfile.TemporaryDirectory() as td:
            fpath = os.path.join(td, "episode01.mkv")
            with open(fpath, "wb") as fh:
                fh.write(b"x" * 1024)
            files = [{"path": fpath, "length": "1024", "completedLength": "1024", "selected": "true"}]
            self.assertFalse(eng._check_missing_files_and_recheck("gid1", _FakeHandle(), files, False, force=True))
            self.assertEqual(len(rechecked), 0)
            os.remove(fpath)
            self.assertTrue(eng._check_missing_files_and_recheck("gid1", _FakeHandle(), files, False, force=True))
            self.assertEqual(len(rechecked), 1)

        rs_sess = Path("android/rust/src/engine/session.rs").read_text(encoding="utf-8") + "\n" + Path("android/rust/src/engine/session_snapshot.rs").read_text(encoding="utf-8")
        rs_ops = Path("android/rust/src/engine/handle_ops.rs").read_text(encoding="utf-8")
        self.assertIn("missing_reverify_ids.push((jm.id.clone(), is_seed_job))", rs_sess)
        self.assertIn("prune_deleted_completed_ids.push(", rs_sess)
        self.assertIn("self.reverify_job_from_disk(", rs_sess)
        self.assertIn("sess.delete(tid.into(), false)", rs_ops)
        self.assertIn("overwrite: true,", rs_ops)


    def test_auto_recheck_missing_setting_and_behavior(self):
        # 1. Default ON on Python/Web backend and appears in Downloads settings
        self.assertTrue(cfg.DEFAULT_SETTINGS.get("auto_recheck_missing"))
        mgr = _DummyManager()
        mgr.settings["auto_recheck_missing"] = True
        html = render_settings_page(mgr, 6888, "tok")
        self.assertIn("Auto-recheck missing files", html)
        self.assertIn('data-key="auto_recheck_missing"', html)

        # 2. Functional test: disabled skips recheck; enabled clears error, rechecks, and tracks gid
        import tempfile, os
        from app.engine.libtorrent import LibtorrentEngine
        eng = object.__new__(LibtorrentEngine)
        eng.auto_recheck_missing = False
        eng._missing_recheck_gids = set()
        eng._last_missing_scan_ts = {}
        eng._last_recheck_ts = {}
        events = []

        class _FakeHandle:
            def clear_error(self):
                events.append("clear_error")
            def force_recheck(self):
                events.append("force_recheck")

        with tempfile.TemporaryDirectory() as td:
            fpath = os.path.join(td, "ep01.mkv")
            files = [{"path": fpath, "length": "4096", "completedLength": "1600", "selected": "true"}]
            # Setting OFF -> does nothing even when file is deleted
            self.assertFalse(eng._check_missing_files_and_recheck("g40", _FakeHandle(), files, False, force=True))
            self.assertEqual(events, [])
            # Setting ON -> clears error, calls force_recheck, and marks gid for persistent recheck status
            eng.auto_recheck_missing = True
            self.assertTrue(eng._check_missing_files_and_recheck("g40", _FakeHandle(), files, False, force=True))
            self.assertEqual(events, ["clear_error", "force_recheck"])
            self.assertIn("g40", eng._missing_recheck_gids)

        # 3. Manager live progress note during missing-file recheck
        mgr_src = "\n".join(p.read_text(encoding="utf-8") for p in sorted(Path("app/engine").glob("manager*.py")))
        self.assertIn("Missing file(s) detected — rechecking & re-downloading ({job['pct']:.0f}%)...", mgr_src)
        self.assertIn('if "auto_recheck_missing" in patch:', mgr_src)

        # 4. Android parity: Rust default true + session gate + Kotlin model/repo/Downloads UI
        rs_cfg = Path("android/rust/src/config/settings.rs").read_text(encoding="utf-8")
        rs_sess = Path("android/rust/src/engine/session.rs").read_text(encoding="utf-8") + "\n" + Path("android/rust/src/engine/session_snapshot.rs").read_text(encoding="utf-8")
        models_kt = Path("android/app/src/main/java/com/kyoko/app/engine/EngineModels.kt").read_text(encoding="utf-8")
        repo_kt = Path("android/app/src/main/java/com/kyoko/app/engine/KyokoRepository.kt").read_text(encoding="utf-8") + "\n" + Path("android/app/src/main/java/com/kyoko/app/engine/KyokoRepositoryMappers.kt").read_text(encoding="utf-8")
        dl_kt = Path("android/app/src/main/java/com/kyoko/app/ui/screens/settings/SettingsDownloadsEngine.kt").read_text(encoding="utf-8")

        self.assertIn("pub auto_recheck_missing: bool,", rs_cfg)
        self.assertIn("auto_recheck_missing: true,", rs_cfg)
        rs_sess_flat = " ".join(rs_sess.split())
        self.assertIn("if cfg.auto_recheck_missing && !is_initializing && done_bytes > 0", rs_sess_flat)
        self.assertIn("val autoRecheckMissing: Boolean = true,", models_kt)
        self.assertIn("autoRecheckMissing = autoRecheckMissing,", repo_kt)
        self.assertIn('title = "Auto-recheck missing files"', dl_kt)
        self.assertIn("settings.copy(autoRecheckMissing = it)", dl_kt)


if __name__ == "__main__":
    unittest.main()
