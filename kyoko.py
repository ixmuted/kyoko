# @title KYOKO
# Google Colab (2 lines):
#   !rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko
#   %run kyoko/kyoko.py
# Terminal:     python3 kyoko.py [magnet_or_torrent ...] [--web] [--daemon] [--port 6888] [--token TOKEN] [--dir PATH]

import os
import time
import argparse
import webbrowser

from kyoko.config import (
    IN_COLAB, CONFIG, display, HTML, JSON, colab_output, fetch_live_trackers,
    load_settings, save_settings, bootstrap_local_venv, is_externally_managed,
)
from kyoko.server import KyokoHttpServer
from kyoko.engine import Aria2Engine, ParallelTorrentManager, dispatch_api
from kyoko.web_ui import build_ui_html
from kyoko.ui_pages import (
    render_home_page,
    render_upload_page,
    render_history_page,
    render_settings_page,
    render_help_page,
    render_privacy_page,
    render_terms_page,
    render_not_found_page,
)
from kyoko.tui import run_terminal_tui


def _bootstrap_services(max_parallel=None, speed_limit=None, standalone_web=False, port=None, token=None, log_fn=None):
    for gname, smethod in (
        ("_KYOKO_MANAGER", "shutdown"),
        ("_KYOKO_ENGINE", "stop"),
        ("_KYOKO_HTTP", "stop"),
    ):
        if gname in globals() and globals()[gname] is not None:
            try:
                getattr(globals()[gname], smethod)()
            except Exception:
                pass

    settings = load_settings()
    if max_parallel is not None:
        settings["max_parallel"] = max(1, min(16, int(max_parallel)))
    if speed_limit is not None:
        settings["dl_limit"] = str(speed_limit)
    settings["download_dir"] = CONFIG["WORK_DIR"]
    save_settings(settings)

    engine = Aria2Engine()
    engine.start(settings=settings, log_fn=log_fn)
    trackers = fetch_live_trackers()
    manager = ParallelTorrentManager(engine, trackers, settings=settings)

    http_srv = None

    def page_provider(route):
        st = dict(manager.settings)
        port_, tok_ = http_srv.port, http_srv.token
        if route in ("/", "/home"):
            return render_home_page(manager, port_, tok_)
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
        if route == "/privacy":
            return render_privacy_page(st, port_, tok_)
        if route == "/terms":
            return render_terms_page(st, port_, tok_)
        if route == "/security":
            return render_privacy_page(st, port_, tok_)
        if route.startswith("__404__:"):
            return render_not_found_page(route[len("__404__:"):], st)
        return build_ui_html(port_, tok_, standalone=True, settings=st)

    effective_port = port if port is not None else int(settings.get("lan_port") or CONFIG["DEFAULT_PORT"])
    http_srv = KyokoHttpServer(
        CONFIG["WORK_DIR"],
        api_handler=(lambda ep, pl: dispatch_api(manager, ep, pl)) if standalone_web else None,
        page_provider=page_provider if standalone_web else None,
        port=effective_port,
        token=token,
        settings_provider=lambda: manager.settings,
    )
    http_srv.start()

    globals()["_KYOKO_ENGINE"] = engine
    globals()["_KYOKO_MANAGER"] = manager
    globals()["_KYOKO_HTTP"] = http_srv
    return engine, manager, http_srv


def main_colab():
    _, manager, http_srv = _bootstrap_services(standalone_web=False)
    colab_output.register_callback("kyoko.poll", lambda payload=None: JSON(dispatch_api(manager, "poll", payload or {})))
    colab_output.register_callback("kyoko.add", lambda payload: JSON(dispatch_api(manager, "add", payload)))
    colab_output.register_callback("kyoko.action", lambda payload: JSON(dispatch_api(manager, "action", payload)))
    colab_output.register_callback("kyoko.settings", lambda payload: JSON(dispatch_api(manager, "settings", payload)))
    def _colab_dl(payload=None):
        try:
            from google.colab import files as colab_files  # type: ignore
            pth = str((payload or {}).get("path") or "").strip()
            if pth and os.path.isfile(pth):
                colab_files.download(pth)
                return JSON({"ok": True})
            return JSON({"ok": False, "error": "File not found."})
        except Exception as exc:
            return JSON({"ok": False, "error": str(exc)})
    colab_output.register_callback("kyoko.colab_download", _colab_dl)
    display(HTML(build_ui_html(http_srv.port, http_srv.token, standalone=False, settings=dict(manager.settings))))


def main_cli():
    saved = load_settings()
    parser = argparse.ArgumentParser(
        prog="kyoko",
        description="KYOKO — Local-First BitTorrent Workspace (Terminal TUI, Web UI & Browser Extension)",
    )
    parser.add_argument("sources", nargs="*", help="Magnet URIs, info hashes, .torrent URLs, or .torrent files")
    parser.add_argument("--dir", "-d", default=saved.get("download_dir", CONFIG["WORK_DIR"]), help="Download directory")
    parser.add_argument("--parallel", "-p", type=int, default=None, help="Concurrent downloads (1-16)")
    parser.add_argument("--limit", "-l", default=None, help="Global download speed limit (e.g., 0, 5M, 10M)")
    parser.add_argument("--port", type=int, default=None, help="Preferred local HTTP/API port (default: 6888)")
    parser.add_argument("--token", default=None, help="Fixed API auth token (for persistent Browser Extension pairing)")
    parser.add_argument("--web", action="store_true", help="Launch KYOKO Web Workspace in your browser")
    parser.add_argument("--daemon", action="store_true", help="Run headless background server for the Browser Extension")
    parser.add_argument("--no-browser", action="store_true", help="With --web, do not auto-open browser")
    parser.add_argument("--install-deps", action="store_true", help="Install optional TUI dependencies safely into .venv")
    args = parser.parse_args()

    if args.install_deps:
        if is_externally_managed():
            bootstrap_local_venv()
            return
        bootstrap_local_venv()
        return

    CONFIG["WORK_DIR"] = os.path.abspath(os.path.expanduser(args.dir))
    os.makedirs(CONFIG["WORK_DIR"], exist_ok=True)

    engine, manager, http_srv = _bootstrap_services(
        max_parallel=args.parallel,
        speed_limit=args.limit,
        standalone_web=True,
        port=args.port,
        token=args.token,
    )
    web_url = f"http://127.0.0.1:{http_srv.port}/"

    if args.sources:
        manager.add_batch(raw_text="\n".join(args.sources))

    try:
        if args.web or args.daemon:
            mode_label = "Headless Extension Daemon" if args.daemon else "Web Workspace"
            print(f"\n  * KYOKO — {mode_label}")
            print(f"    Bind:      {http_srv.bind_host}:{http_srv.port}")
            print(f"    Home:      {web_url}")
            print(f"    Hub:       {web_url}dashboard")
            print(f"    Upload:    {web_url}upload")
            print(f"    History:   {web_url}history")
            print(f"    Settings:  {web_url}settings")
            print(f"    Ext Token: {http_srv.token}")
            print(f"    Directory: {CONFIG['WORK_DIR']}")
            print("    Press Ctrl+C to stop.\n")
            if args.web and not args.no_browser:
                webbrowser.open(web_url)
            while True:
                time.sleep(1)
        else:
            run_terminal_tui(manager, web_url=web_url, api_port=http_srv.port, api_token=http_srv.token)
    except KeyboardInterrupt:
        pass
    finally:
        manager.shutdown()
        engine.stop()
        http_srv.stop()


if IN_COLAB:
    main_colab()
elif __name__ == "__main__":
    main_cli()
