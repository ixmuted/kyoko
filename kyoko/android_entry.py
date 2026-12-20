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
    try:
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
    except ImportError:
        def _native_only(_route):
            return "<!doctype html><title>KYOKO</title><p>KYOKO native Android API server.</p>"
        return _native_only

    def page_provider(route):
        st = dict(manager.settings)
        port_, tok_ = http_srv.port, http_srv.token
        if route == "/m":
            from kyoko.ui_mobile_shell import render_mobile_shell
            return render_mobile_shell(st)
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
                "url": f"http://127.0.0.1:{srv.port}/m",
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
        custom_dir = str(settings.get("download_dir") or "").strip()
        keep_custom = False
        if custom_dir and os.path.abspath(custom_dir) != os.path.abspath(CONFIG["WORK_DIR"]):
            try:
                os.makedirs(custom_dir, exist_ok=True)
                keep_custom = os.path.isdir(custom_dir) and os.access(custom_dir, os.W_OK)
            except OSError:
                keep_custom = False
        if not keep_custom:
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
            "url": f"http://127.0.0.1:{http_srv.port}/m",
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
    """Return active download/seeding status and background preference for Android foreground service."""
    mgr = _STATE.get("manager")
    keep_bg = True
    try:
        if mgr is not None and hasattr(mgr, "settings"):
            keep_bg = bool(mgr.settings.get("keep_running_in_background", True))
    except Exception:
        keep_bg = True
    empty = {
        "active": False, "active_cnt": 0, "seeding_cnt": 0, "keep_bg": keep_bg,
        "title": "", "progress": 0, "indeterminate": True,
        "dl_speed": 0, "ul_speed": 0, "completed": 0, "total": 0, "eta": -1,
    }
    if mgr is None:
        return empty
    try:
        dl_states = ("resolving", "downloading", "syncing_drive", "packaging", "queued")
        if hasattr(mgr, "lock") and hasattr(mgr, "jobs"):
            with mgr.lock:
                all_jobs = [dict(j) for j in mgr.jobs.values()]
        else:
            all_jobs = list((mgr.snapshot() or {}).get("jobs") or [])
        dl_jobs = [j for j in all_jobs if str(j.get("status", "")).lower() in dl_states]
        seed_jobs = [j for j in all_jobs if str(j.get("status", "")).lower() == "seeding"]
        active_jobs = dl_jobs if dl_jobs else (seed_jobs if keep_bg else [])
        if not active_jobs:
            return empty
        dl_speed = sum(int(j.get("dl_speed") or j.get("download_speed") or 0) for j in dl_jobs)
        ul_speed = sum(int(j.get("ul_speed") or j.get("upload_speed") or 0) for j in all_jobs)
        if dl_jobs:
            completed = sum(int(j.get("done_bytes") or j.get("completed") or 0) for j in dl_jobs)
            total = sum(int(j.get("total_bytes") or j.get("total") or 0) for j in dl_jobs)
            if total > 0:
                pct = max(0, min(100, int(round((completed * 100.0) / total))))
                indeterminate = False
            else:
                raw_pcts = [float(j.get("pct") or j.get("progress") or 0.0) for j in dl_jobs]
                avg = sum(raw_pcts) / len(raw_pcts) if raw_pcts else 0.0
                pct = max(0, min(100, int(round(avg))))
                indeterminate = pct <= 0
            eta = int((total - completed) / dl_speed) if (dl_speed > 0 and total > completed) else -1
            if len(dl_jobs) == 1:
                raw_name = str(dl_jobs[0].get("name") or "").strip()
                title = raw_name if (raw_name and raw_name.lower() != "magnet link") else "Fetching metadata…"
            else:
                title = f"Downloading {len(dl_jobs)} transfers"
        else:
            completed = sum(int(j.get("total_bytes") or 0) for j in seed_jobs)
            total = completed
            pct = 100
            indeterminate = False
            eta = -1
            title = (str(seed_jobs[0].get("name") or "Seeding").strip() if len(seed_jobs) == 1 else f"Seeding {len(seed_jobs)} torrents")
        return {
            "active": True,
            "active_cnt": len(active_jobs),
            "seeding_cnt": len(seed_jobs),
            "keep_bg": keep_bg,
            "title": title[:64],
            "progress": pct,
            "indeterminate": indeterminate,
            "dl_speed": dl_speed,
            "ul_speed": ul_speed,
            "completed": completed,
            "total": total,
            "eta": eta,
        }
    except Exception:
        return empty


_PUBLISHED_MEDIA_JOBS = set()
_PUBLISHED_LOADED = False
_MEDIA_EXTS = {
    ".jpg", ".jpeg", ".png", ".webp", ".gif", ".heic", ".heif", ".bmp",
    ".mp4", ".mkv", ".webm", ".mov", ".m4v", ".avi", ".3gp",
    ".mp3", ".m4a", ".flac", ".wav", ".ogg", ".opus", ".aac",
}


def _published_jobs_file():
    state_dir = os.environ.get("KYOKO_STATE_DIR") or ""
    return os.path.join(state_dir, "published_media_jobs.json") if state_dir else ""


def _load_published_jobs():
    global _PUBLISHED_LOADED
    if _PUBLISHED_LOADED:
        return
    _PUBLISHED_LOADED = True
    path = _published_jobs_file()
    if not path or not os.path.isfile(path):
        return
    try:
        import json
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            _PUBLISHED_MEDIA_JOBS.update(str(x) for x in data if x)
    except Exception:
        pass


def _save_published_jobs():
    path = _published_jobs_file()
    if not path:
        return
    try:
        import json
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(sorted(_PUBLISHED_MEDIA_JOBS)[-500:], f)
    except Exception:
        pass


def pop_completed_media_files():
    """Return newly completed image/video/audio file paths so Android publishes them to Gallery/MediaStore."""
    mgr = _STATE.get("manager")
    if mgr is None:
        return []
    _load_published_jobs()
    out = []
    dirty = False
    try:
        done_states = ("complete", "seeding", "finished")
        with mgr.lock:
            jobs = [dict(j) for j in mgr.jobs.values()]
        for j in jobs:
            jid = str(j.get("id") or "")
            st = str(j.get("status") or "").lower()
            if not jid or jid in _PUBLISHED_MEDIA_JOBS or st not in done_states:
                continue
            jdir = str(j.get("job_dir") or "")
            if not jdir or not os.path.isdir(jdir):
                continue
            job_files = []
            for root, _dirs, files in os.walk(jdir):
                for fn in files:
                    ext = os.path.splitext(fn)[1].lower()
                    if ext in _MEDIA_EXTS:
                        fp = os.path.join(root, fn)
                        if os.path.isfile(fp) and os.path.getsize(fp) > 0:
                            job_files.append(fp)
            out.extend(job_files)
            _PUBLISHED_MEDIA_JOBS.add(jid)
            dirty = True
            if len(out) >= 200:
                break
        if dirty:
            _save_published_jobs()
    except Exception:
        pass
    return out


def trim_memory():
    """Release unused Python memory on Android onTrimMemory callbacks."""
    import gc
    try:
        gc.collect()
        return True
    except Exception:
        return False


def apply_android_power_profile(power_save=False, metered=False):
    """Dynamically tune aria2c global options for Android Battery Saver / metered data."""
    eng = _STATE.get("engine")
    if eng is None:
        return False
    try:
        opts = {}
        if power_save:
            opts["max-concurrent-downloads"] = "1"
            opts["bt-max-peers"] = "40"
            opts["bt-request-peer-speed-limit"] = "500K"
        elif metered:
            opts["max-concurrent-downloads"] = "2"
            opts["bt-max-peers"] = "55"
            opts["bt-request-peer-speed-limit"] = "750K"
        else:
            mgr = _STATE.get("manager")
            cfg = getattr(mgr, "settings", {}) if mgr else {}
            opts["max-concurrent-downloads"] = str(max(1, min(6, int(cfg.get("max_parallel", 3) or 3))))
            raw_mp = str(cfg.get("max_peers", "auto") or "auto").strip().lower()
            mp = 90 if raw_mp == "auto" else max(10, min(140, int(raw_mp)))
            opts["bt-max-peers"] = str(mp)
            psl = str(cfg.get("bt_request_peer_speed_limit", "auto") or "auto").strip()
            opts["bt-request-peer-speed-limit"] = "1M" if psl.lower() == "auto" else psl.upper()
        eng.rpc("aria2.changeGlobalOption", [opts])
        return True
    except Exception:
        return False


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
