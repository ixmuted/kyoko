import threading
import argparse
import os
import time
import urllib.parse
import webbrowser

from app import APP_NAME, APP_VERSION
from app.core.config import (
    CONFIG,
    HTML,
    IN_COLAB,
    JSON,
    colab_output,
    display,
    ensure_requirements_installed,
    fetch_live_trackers,
    load_settings,
    save_settings,
)
from app.engine.factory import ParallelTorrentManager, create_engine, dispatch_api
from app.server.http import KyokoHttpServer
from app.ui.pages.shell import (
    render_help_page,
    render_history_page,
    render_home_page,
    render_info_page,
    render_not_found_page,
    render_privacy_page,
    render_security_page,
    render_settings_page,
    render_terms_page,
    render_upload_page,
)
from app.ui.pages.workstation import build_ui_html
from app.cli.tui import run_terminal_tui

_ACTIVE_SERVICES = {}

def stop_active_services():
    for key, method in (("manager", "shutdown"), ("engine", "stop"), ("http", "stop")):
        obj = _ACTIVE_SERVICES.pop(key, None)
        if obj is not None:
            try:
                getattr(obj, method)()
            except Exception:
                pass

def build_page_provider(manager, http_srv, desktop_mode=False):
    def page_provider(route):
        st = dict(manager.settings)
        port_val, tok_val = http_srv.port, http_srv.token
        if str(st.get("torrent_engine_mode") or "auto").lower() == "webtorrent":
            job_cnt = 0
        else:
            try:
                with manager.lock:
                    job_cnt = len(manager.jobs)
            except Exception:
                job_cnt = len(getattr(manager, "jobs", None) or ())
        if desktop_mode and route in ("/", "/home", "/workstation", "/dashboard"):
            return build_ui_html(port_val, tok_val, settings=st, initial_job_count=job_cnt)
        if route in ("/", "/home"):
            return render_home_page(manager, port_val, tok_val)
        if route in ("/dashboard", "/workstation"):
            return build_ui_html(port_val, tok_val, settings=st, initial_job_count=job_cnt)
        if route == "/upload":
            return render_upload_page(manager, port_val, tok_val)
        if route == "/history":
            return render_history_page(manager, port_val, tok_val)
        if route == "/settings":
            return render_settings_page(manager, port_val, tok_val)
        if route == "/help":
            return render_help_page(st, port_val, tok_val)
        if route in ("/privacy", "/cookies"):
            return render_privacy_page(st, port_val, tok_val)
        if route == "/terms":
            return render_terms_page(st, port_val, tok_val)
        if route == "/security":
            return render_security_page(st, port_val, tok_val)
        if route == "/info":
            return render_info_page(st, port_val, tok_val)
        if route.startswith("__404__:"):
            return render_not_found_page(route[len("__404__:"):], st)
        return build_ui_html(port_val, tok_val, standalone=True, settings=st, initial_job_count=job_cnt)

    return page_provider

def bootstrap_services(
    max_parallel=None,
    speed_limit=None,
    standalone_web=False,
    port=None,
    token=None,
    log_fn=None,
):
    stop_active_services()
    settings = load_settings()
    if max_parallel is not None:
        settings["max_parallel"] = max(1, min(16, int(max_parallel)))
    if speed_limit is not None:
        settings["dl_limit"] = str(speed_limit)
    settings["download_dir"] = CONFIG["WORK_DIR"]
    save_settings(settings)

    ensure_requirements_installed(include_rich=(not IN_COLAB), silent=False, log_fn=log_fn)
    engine = create_engine(settings, log_fn=log_fn)
    engine.start(settings=settings, log_fn=log_fn)
    manager = ParallelTorrentManager(engine, list(CONFIG.get("FALLBACK_TRACKERS") or []), settings=settings)

    def _load_live_trackers():
        try:
            live = fetch_live_trackers(settings=settings)
            if live:
                manager.trackers = live
        except Exception:
            pass

    threading.Thread(target=_load_live_trackers, daemon=True).start()

    effective_port = port if port is not None else int(settings.get("lan_port") or CONFIG["DEFAULT_PORT"])
    http_srv = KyokoHttpServer(
        CONFIG["WORK_DIR"],
        api_handler=(lambda ep, pl: dispatch_api(manager, ep, pl)) if standalone_web else None,
        page_provider=None,
        port=effective_port,
        token=token,
        settings_provider=lambda: manager.settings,
    )
    if standalone_web:
        http_srv.page_provider = build_page_provider(manager, http_srv, desktop_mode=False)
    http_srv.start()

    _ACTIVE_SERVICES["engine"] = engine
    _ACTIVE_SERVICES["manager"] = manager
    _ACTIVE_SERVICES["http"] = http_srv
    return engine, manager, http_srv

def run_colab():
    _, manager, http_srv = bootstrap_services(standalone_web=False)
    for ep in ("poll", "add", "action", "settings"):
        colab_output.register_callback(
            f"kyoko.{ep}",
            lambda payload=None, _ep=ep: JSON(dispatch_api(manager, _ep, payload or {})),
        )
    colab_output.register_callback(
        "kyoko.security_logs",
        lambda payload=None: JSON({"ok": True, "logs": http_srv.get_security_logs(), "entries": http_srv.get_security_logs()}),
    )
    colab_output.register_callback(
        "kyoko.security_info",
        lambda payload=None: JSON({
            "ok": True,
            "token_length": len(http_srv.token),
            "token_preview": http_srv.token[:8] + "..." + http_srv.token[-8:],
            "bind_host": http_srv.bind_host,
            "port": http_srv.port,
            "lan_enabled": False,
            "search_rate_limit": int(manager.settings.get("search_rate_limit", 1000)),
            "api_rate_limit": int(manager.settings.get("api_rate_limit", 5000)),
            "crypto": http_srv.crypto.get_public_info(),
        }),
    )
    colab_output.register_callback(
        "kyoko.rotate_token",
        lambda payload=None: JSON({"ok": True, "token": http_srv.rotate_token()}),
    )
    colab_output.register_callback(
        "kyoko.rotate_rsa",
        lambda payload=None: JSON({"ok": True, "crypto": http_srv.rotate_rsa()}),
    )

    def _colab_dl(payload=None):
        try:
            from google.colab import files as colab_files

            pth = str((payload or {}).get("path") or "").strip()
            if not pth or os.path.islink(pth):
                return JSON({"ok": False, "error": "Invalid or disallowed file path."})
            work_real = os.path.realpath(os.path.abspath(CONFIG["WORK_DIR"]))
            state_real = os.path.realpath(os.path.abspath(CONFIG["STATE_DIR"]))
            target_real = os.path.realpath(os.path.abspath(pth))
            if os.path.commonpath([state_real, target_real]) == state_real:
                return JSON({"ok": False, "error": "Access denied."})
            if os.path.commonpath([work_real, target_real]) != work_real:
                return JSON({"ok": False, "error": "File outside allowed workspace."})
            if os.path.isfile(target_real):
                colab_files.download(target_real)
                return JSON({"ok": True})
            return JSON({"ok": False, "error": "File not found."})
        except Exception as exc:
            return JSON({"ok": False, "error": str(exc)})

    colab_output.register_callback("kyoko.colab_download", _colab_dl)
    display(HTML(build_ui_html(http_srv.port, http_srv.token, standalone=False, settings=dict(manager.settings), initial_job_count=len(getattr(manager, "jobs", None) or ()))))

def parse_cli_args(saved_settings):
    parser = argparse.ArgumentParser(
        prog="kyoko",
        description=f"{APP_NAME} v{APP_VERSION} — BitTorrent Workstation (Web, PC & Colab)",
    )
    parser.add_argument("sources", nargs="*", help="Magnet URIs, info hashes, .torrent URLs, or .torrent files")
    parser.add_argument("--dir", "-d", default=saved_settings.get("download_dir", CONFIG["WORK_DIR"]))
    parser.add_argument("--parallel", "-p", type=int, default=None)
    parser.add_argument("--limit", "-l", default=None)
    parser.add_argument("--port", type=int, default=None)
    parser.add_argument("--token", default=None)
    parser.add_argument("--web", action="store_true")
    parser.add_argument("--daemon", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--prune-web", action="store_true", help="Remove platform/dev files in web/terminal mode (enabled by default)")
    parser.add_argument("--no-prune", action="store_true", help="Keep platform/dev files (android, windows, linux, .git) when launching")
    parser.add_argument("--show-token", action="store_true", help="Print the full API token to stdout")
    return parser.parse_args()

def main_cli():
    args = parse_cli_args(load_settings())
    if not args.no_prune:
        try:
            from app.core.updater import prune_non_web_files
            prune_non_web_files()
        except Exception:
            pass
    CONFIG["WORK_DIR"] = os.path.abspath(os.path.expanduser(args.dir))
    os.makedirs(CONFIG["WORK_DIR"], exist_ok=True)

    engine, manager, http_srv = bootstrap_services(
        max_parallel=args.parallel,
        speed_limit=args.limit,
        standalone_web=True,
        port=args.port,
        token=args.token,
    )
    web_url = f"http://127.0.0.1:{http_srv.port}/"
    if args.sources:
        manager.add_batch(raw_text="\n".join(args.sources))

    from app.cli.tui import open_web_url_safely
    try:
        if args.web or args.daemon:
            mode_label = "Headless Extension Daemon" if args.daemon else "Web Workstation"
            tok = str(http_srv.token or "")
            tok_display = tok if args.show_token else (f"{tok[:6]}...{tok[-6:]} (saved in {CONFIG['AUTH_TOKEN_FILE']})" if len(tok) > 12 else "(hidden)")
            print(f"\n  * {APP_NAME} v{APP_VERSION} — {mode_label}", flush=True)
            print(f"    Bind:        {http_srv.bind_host}:{http_srv.port}", flush=True)
            print(f"    Home:        {web_url}", flush=True)
            print(f"    Workstation: {web_url}workstation", flush=True)
            print(f"    Ext Token:   {tok_display}", flush=True)
            print(f"    Directory:   {CONFIG['WORK_DIR']}", flush=True)
            auth_web_url = f"{web_url}?token={urllib.parse.quote(tok, safe='')}" if tok else web_url
            if args.web and not args.no_browser:
                opened, msg = open_web_url_safely(auth_web_url)
                if not opened:
                    print(f"    Browser:     {msg}", flush=True)
            print("    Press Ctrl+C to stop.\n", flush=True)
            while True:
                time.sleep(1)
        else:
            tok_tui = str(http_srv.token or '')
            tui_web_url = f"{web_url}?token={urllib.parse.quote(tok_tui, safe='')}" if tok_tui else web_url
            run_terminal_tui(manager, web_url=tui_web_url, api_port=http_srv.port, api_token=http_srv.token)
    except KeyboardInterrupt:
        print(f"\n  Shutting down {APP_NAME}...", flush=True)
    finally:
        stop_active_services()

def run():
    if IN_COLAB:
        run_colab()
    else:
        main_cli()
