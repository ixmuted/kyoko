# kyoko/android_entry.py — Standalone Android runtime entrypoint (invoked via Chaquopy).
# Configures writable Android storage paths + bundled libaria2c.so, then runs the local
# KYOKO HTTP server & BitTorrent manager on 127.0.0.1 for the Android WebView.

import os
import threading

_LOCK = threading.Lock()
_STATE = {
    "engine": None,
    "manager": None,
    "http": None,
    "aria2_ok": False,
    "error": "",
}


def _build_page_provider(manager, http_srv):
    from kyoko.web_ui import build_ui_html
    from kyoko.ui_pages import (
        render_home_page,
        render_upload_page,
        render_history_page,
        render_settings_page,
        render_help_page,
        render_privacy_page,
        render_security_page,
        render_terms_page,
        render_info_page,
        render_not_found_page,
    )

    def page_provider(route):
        st = dict(manager.settings)
        port_, tok_ = http_srv.port, http_srv.token
        if route in ("/", "/home", "/workstation", "/dashboard"):
            return build_ui_html(port_, tok_, settings=st)
        if route == "/upload":
            return render_upload_page(manager, port_, tok_)
        if route == "/history":
            return render_history_page(manager, port_, tok_)
        if route == "/settings":
            return render_settings_page(manager, port_, tok_)
        if route == "/help":
            return render_help_page(st, port_, tok_)
        if route in ("/privacy", "/cookies"):
            return render_privacy_page(st, port_, tok_)
        if route == "/terms":
            return render_terms_page(st, port_, tok_)
        if route == "/security":
            return render_security_page(st, port_, tok_)
        if route == "/info":
            return render_info_page(st, port_, tok_)
        if route.startswith("__404__:"):
            return render_not_found_page(route[len("__404__:"):], st)
        return build_ui_html(port_, tok_, standalone=True, settings=st)

    return page_provider


def start_server(work_dir, state_dir, aria2_bin="", port=6888, token=None):
    """Boot KYOKO locally inside Android and return connection metadata as a dict."""
    with _LOCK:
        if _STATE["http"] is not None:
            srv = _STATE["http"]
            return {
                "ok": True,
                "port": srv.port,
                "token": srv.token,
                "url": f"http://127.0.0.1:{srv.port}/workstation",
                "aria2_ok": _STATE["aria2_ok"],
                "error": _STATE["error"],
            }

        os.makedirs(work_dir, exist_ok=True)
        os.makedirs(state_dir, exist_ok=True)
        os.environ["KYOKO_WORK_DIR"] = work_dir
        os.environ["KYOKO_STATE_DIR"] = state_dir
        if aria2_bin:
            os.environ["KYOKO_ARIA2_BIN"] = aria2_bin

        from kyoko.config import (
            CONFIG,
            configure_paths,
            fetch_live_trackers,
            load_settings,
            save_settings,
        )
        from kyoko.engine import Aria2Engine, ParallelTorrentManager, dispatch_api
        from kyoko.server import KyokoHttpServer

        configure_paths(work_dir, state_dir)

        settings = load_settings()
        settings["download_dir"] = CONFIG["WORK_DIR"]
        settings["auto_drive"] = False
        save_settings(settings)

        engine = Aria2Engine()
        engine._last_settings = dict(settings)
        aria2_ok = False
        err_msg = ""
        try:
            engine.start(settings=settings)
            aria2_ok = True
        except Exception as exc:
            err_msg = str(exc)

        initial_trackers = list(CONFIG.get("FALLBACK_TRACKERS") or [])
        manager = ParallelTorrentManager(engine, initial_trackers, settings=settings)

        def _load_trackers_async():
            try:
                live = fetch_live_trackers()
                if live:
                    manager.trackers = live
                    csv = manager.trackers_csv
                    if csv:
                        with manager.lock:
                            gids = [
                                j.get("gid") for j in manager.jobs.values()
                                if j.get("gid") and j.get("status") in ("resolving", "downloading", "queued")
                            ]
                        for gid in gids:
                            try:
                                engine.rpc("aria2.changeOption", [gid, {"bt-tracker": csv}])
                            except Exception:
                                pass
            except Exception:
                pass

        threading.Thread(target=_load_trackers_async, daemon=True).start()

        http_srv = None
        http_srv = KyokoHttpServer(
            CONFIG["WORK_DIR"],
            api_handler=lambda ep, pl: dispatch_api(manager, ep, pl),
            page_provider=None,
            port=int(port or CONFIG["DEFAULT_PORT"]),
            token=token,
            settings_provider=lambda: manager.settings,
        )
        http_srv.page_provider = _build_page_provider(manager, http_srv)
        http_srv.start()

        _STATE.update({
            "engine": engine,
            "manager": manager,
            "http": http_srv,
            "aria2_ok": aria2_ok,
            "error": err_msg,
        })
        return {
            "ok": True,
            "port": http_srv.port,
            "token": http_srv.token,
            "url": f"http://127.0.0.1:{http_srv.port}/workstation",
            "aria2_ok": aria2_ok,
            "error": err_msg,
        }


def stop_server():
    """Gracefully shut down the Android KYOKO server, manager, and aria2c daemon."""
    with _LOCK:
        for key, method in (("manager", "shutdown"), ("engine", "stop"), ("http", "stop")):
            obj = _STATE.get(key)
            if obj is not None:
                try:
                    getattr(obj, method)()
                except Exception:
                    pass
                _STATE[key] = None
        _STATE["aria2_ok"] = False
        _STATE["error"] = ""
    return True


def is_running():
    with _LOCK:
        return _STATE["http"] is not None


def get_active_transfer_status():
    """Return active download progress, title, speed, and ETA so Android shows a Material 3 progress notification ONLY while downloading."""
    empty = {
        "active": False, "active_cnt": 0, "title": "", "progress": 0,
        "indeterminate": True, "dl_speed": 0, "completed": 0, "total": 0, "eta": -1,
    }
    mgr = _STATE.get("manager")
    if mgr is None:
        return empty
    try:
        active_states = ("resolving", "downloading", "syncing_drive", "packaging", "queued")
        if hasattr(mgr, "lock") and hasattr(mgr, "jobs"):
            with mgr.lock:
                active_jobs = [
                    dict(j) for j in mgr.jobs.values()
                    if str(j.get("status", "")).lower() in active_states
                ]
        else:
            snap = mgr.snapshot()
            jobs = snap.get("jobs") or []
            active_jobs = [j for j in jobs if str(j.get("status", "")).lower() in active_states]
        if not active_jobs:
            return empty
        dl_speed = sum(int(j.get("dl_speed") or j.get("download_speed") or 0) for j in active_jobs)
        completed = sum(int(j.get("done_bytes") or j.get("completed") or 0) for j in active_jobs)
        total = sum(int(j.get("total_bytes") or j.get("total") or 0) for j in active_jobs)
        if total > 0:
            pct = max(0, min(100, int(round((completed * 100.0) / total))))
            indeterminate = False
        else:
            raw_pcts = [float(j.get("pct") or j.get("progress") or 0.0) for j in active_jobs]
            avg = sum(raw_pcts) / len(raw_pcts) if raw_pcts else 0.0
            pct = max(0, min(100, int(round(avg))))
            indeterminate = pct <= 0
        eta = int((total - completed) / dl_speed) if (dl_speed > 0 and total > completed) else -1
        if len(active_jobs) == 1:
            raw_name = str(active_jobs[0].get("name") or "").strip()
            title = raw_name if (raw_name and raw_name.lower() != "magnet link") else "Fetching metadata…"
        else:
            title = f"Downloading {len(active_jobs)} transfers"
        return {
            "active": True,
            "active_cnt": len(active_jobs),
            "title": title[:64],
            "progress": pct,
            "indeterminate": indeterminate,
            "dl_speed": dl_speed,
            "completed": completed,
            "total": total,
            "eta": eta,
        }
    except Exception:
        return empty


def cancel_active_downloads():
    """Pause/cancel all currently active downloads from the Android notification Cancel button without killing the local server."""
    mgr = _STATE.get("manager")
    if mgr is None:
        return False
    try:
        mgr.pause_all()
        return True
    except Exception:
        return False
