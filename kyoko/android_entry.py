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
        render_not_found_page,
    )

    def page_provider(route):
        st = dict(manager.settings)
        port_, tok_ = http_srv.port, http_srv.token
        if route in ("/", "/home", "/workstation", "/dashboard"):
            return build_ui_html(port_, tok_, settings=st)
        if route == "/dashboard":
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
        os.environ["KYOKO_ANDROID"] = "1"
        sandbox_dir = os.path.join(work_dir, ".sandbox")
        os.makedirs(sandbox_dir, exist_ok=True)
        nomedia = os.path.join(sandbox_dir, ".nomedia")
        if not os.path.exists(nomedia):
            open(nomedia, "ab").close()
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
        # Apply Android-only defaults cleanly without altering web app defaults
        if "ui_font" not in settings or settings.get("ui_font") not in ("serif", "sans", "system"):
            settings["ui_font"] = "serif"
        if not settings.get("categories") or settings.get("categories") == [
            "Default", "Movies", "TV", "Anime", "Software", "Games", "Music"
        ]:
            settings["categories"] = ["Default"]
        settings.setdefault("android_auto_close_idle", True)
        settings.setdefault("android_pause_low_battery", True)
        settings.setdefault("android_wifi_only", False)
        save_settings(settings)

        engine = Aria2Engine()
        aria2_ok = False
        err_msg = ""
        try:
            engine.start(settings=settings)
            aria2_ok = True
        except Exception as exc:
            err_msg = str(exc)

        manager = ParallelTorrentManager(engine, [], settings=settings)

        def _load_trackers_async():
            try:
                live = fetch_live_trackers()
                if live:
                    manager.trackers = live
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


def get_active_transfer_count():
    """Return count of actively downloading/seeding/resolving transfers on Android."""
    with _LOCK:
        mgr = _STATE.get("manager")
    if mgr is None:
        return 0
    try:
        snap = mgr.snapshot()
        jobs = (snap or {}).get("jobs") or []
        return sum(1 for j in jobs if j.get("status") in ("active", "downloading", "resolving", "seeding", "checking"))
    except Exception:
        return 0
