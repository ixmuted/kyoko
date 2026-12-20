# linux/kyoko_linux.py — Standalone Linux desktop launcher for KYOKO.
# Runs the full KYOKO web app locally on 127.0.0.1 and opens straight to /workstation
# (skipping the marketing homepage). Prefers a native WebKitGTK window (pywebview),
# falling back to Chromium/Chrome/Brave --app= mode or xdg-open.

import argparse
import fcntl
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import webbrowser

APP_NAME = "KYOKO"
DARK_BG = "#262624"
LIGHT_BG = "#FAF9F5"
DEFAULT_PORT = 6888


def _repo_root():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _ensure_import_path():
    root = _repo_root()
    if root not in sys.path:
        sys.path.insert(0, root)


def _default_dirs():
    home = os.path.expanduser("~")
    xdg_state = os.environ.get("XDG_STATE_HOME") or os.path.join(home, ".local", "state")
    xdg_dl = os.environ.get("XDG_DOWNLOAD_DIR") or os.path.join(home, "Downloads")
    return os.path.join(xdg_dl, "Kyoko"), os.path.join(xdg_state, "kyoko")


def _theme_bg(settings):
    mode = str((settings or {}).get("theme") or "dark").strip().lower()
    return LIGHT_BG if mode == "light" else DARK_BG


def _find_aria2_bin(explicit=""):
    if explicit and os.path.isfile(explicit):
        return explicit
    candidates = [
        os.path.join(_repo_root(), "aria2c"),
        os.path.join(os.path.dirname(sys.executable), "aria2c"),
    ]
    for path in candidates:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    return shutil.which("aria2c") or ""


def _pick_free_port(preferred):
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return sock.getsockname()[1]
            except OSError:
                continue
    return preferred


def _build_page_provider(manager, http_srv):
    from kyoko.web_ui import build_ui_html
    from kyoko.ui_pages import (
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


def _acquire_instance_lock(state_dir):
    """Return an open lock file handle, or None if another instance holds it."""
    os.makedirs(state_dir, exist_ok=True)
    lock_path = os.path.join(state_dir, "kyoko.lock")
    fh = open(lock_path, "a+")
    try:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fh
    except OSError:
        fh.close()
        return None


def _read_active_url(state_dir):
    try:
        with open(os.path.join(state_dir, "active_url.txt"), "r", encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""


def _write_active_url(state_dir, url):
    try:
        with open(os.path.join(state_dir, "active_url.txt"), "w", encoding="utf-8") as fh:
            fh.write(url)
    except OSError:
        pass


def _clear_active_url(state_dir):
    try:
        os.remove(os.path.join(state_dir, "active_url.txt"))
    except OSError:
        pass


def _find_chromium_app_browser():
    for name in ("chromium", "chromium-browser", "google-chrome", "brave-browser", "microsoft-edge"):
        found = shutil.which(name)
        if found:
            return found
    return ""


def _find_icon_path():
    candidates = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "kyoko.png"),
        os.path.join(_repo_root(), "extension", "icons", "icon128.png"),
        os.path.expanduser("~/.local/share/icons/hicolor/128x128/apps/kyoko.png"),
    ]
    if getattr(sys, "frozen", False):
        candidates.insert(0, os.path.join(os.path.dirname(sys.executable), "kyoko.png"))
    for p in candidates:
        if os.path.isfile(p):
            return p
    return ""


def _send_linux_notify(title, body="", kind="success"):
    t = str(title or APP_NAME).strip()[:120]
    b = str(body or "").strip()[:260]
    urgency = "critical" if str(kind).lower() == "error" else "normal"
    icon_path = _find_icon_path()

    def _run():
        try:
            ns = shutil.which("notify-send")
            if ns:
                cmd = [ns, "--app-name=KYOKO", f"--urgency={urgency}"]
                if icon_path:
                    cmd.append(f"--icon={icon_path}")
                cmd.extend([t, b])
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
                return
            gb = shutil.which("gdbus")
            if gb:
                subprocess.run(
                    [
                        gb, "call", "--session",
                        "--dest=org.freedesktop.Notifications",
                        "--object-path=/org/freedesktop/Notifications",
                        "--method=org.freedesktop.Notifications.Notify",
                        "KYOKO", "0", icon_path or "", t, b, "[]", "{}", "5000",
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                )
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()


def _create_linux_shortcut():
    try:
        base = os.path.dirname(sys.executable if getattr(sys, "frozen", False) else os.path.abspath(__file__))
        exec_cmd = f'"{sys.executable}" %u' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{os.path.abspath(__file__)}" %u'
        icon_val = "kyoko"
        for cand in (os.path.join(base, "kyoko.png"), os.path.join(base, "assets", "logo.png"), os.path.join(base, "..", "assets", "logo.png")):
            if os.path.isfile(cand):
                icon_val = os.path.abspath(cand)
                break
        entry = (
            "[Desktop Entry]\nType=Application\nName=KYOKO\n"
            "Comment=Parallel BitTorrent Client\n"
            f"Exec={exec_cmd}\nIcon={icon_val}\nTerminal=false\n"
            "Categories=Network;FileTransfer;P2P;\n"
            "MimeType=x-scheme-handler/magnet;application/x-bittorrent;\n"
        )
        apps_dir = os.path.expanduser("~/.local/share/applications")
        os.makedirs(apps_dir, exist_ok=True)
        app_file = os.path.join(apps_dir, "kyoko.desktop")
        with open(app_file, "w", encoding="utf-8") as fh:
            fh.write(entry)
        os.chmod(app_file, 0o755)
        desk_dir = os.path.expanduser("~/Desktop")
        if os.path.isdir(desk_dir):
            desk_file = os.path.join(desk_dir, "kyoko.desktop")
            with open(desk_file, "w", encoding="utf-8") as fh:
                fh.write(entry)
            os.chmod(desk_file, 0o755)
        if shutil.which("update-desktop-database"):
            subprocess.run(["update-desktop-database", apps_dir], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        if shutil.which("xdg-mime"):
            for mt in ("x-scheme-handler/magnet", "application/x-bittorrent"):
                subprocess.run(["xdg-mime", "default", "kyoko.desktop", mt], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        return {"ok": True, "msg": "Desktop shortcut added"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:120]}


class _DesktopApi:
    def notify(self, title="KYOKO", body="", kind="success"):
        _send_linux_notify(title, body, kind)
        return True

    def create_shortcut(self):
        return _create_linux_shortcut()


def _open_app_window(url, on_close_event, bg_color=DARK_BG):
    """Open native WebKitGTK window if pywebview is installed, else Chromium --app=."""
    try:
        import webview  # type: ignore

        win = webview.create_window(
            APP_NAME,
            url,
            width=1280,
            height=820,
            min_size=(900, 620),
            background_color=bg_color,
            text_select=True,
            js_api=_DesktopApi(),
        )
        win.events.closed += lambda: on_close_event.set()
        webview.start(gui="gtk")
        on_close_event.set()
        return
    except Exception:
        pass

    browser = _find_chromium_app_browser()
    if browser:
        try:
            proc = subprocess.Popen(
                [browser, f"--app={url}", "--new-window"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            while not on_close_event.is_set() and proc.poll() is None:
                time.sleep(0.5)
            return
        except OSError:
            pass

    if shutil.which("xdg-open"):
        subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        webbrowser.open(url)
    try:
        while not on_close_event.is_set():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass


def start_backend(work_dir, state_dir, aria2_bin="", port=DEFAULT_PORT):
    _ensure_import_path()
    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(state_dir, exist_ok=True)
    os.environ["KYOKO_WORK_DIR"] = work_dir
    os.environ["KYOKO_STATE_DIR"] = state_dir
    resolved_aria2 = _find_aria2_bin(aria2_bin)
    if resolved_aria2:
        os.environ["KYOKO_ARIA2_BIN"] = resolved_aria2

    from kyoko.config import (
        CONFIG,
        configure_paths,
        fetch_live_trackers,
        load_settings,
        save_settings,
    )
    from kyoko.engine import create_engine, ParallelTorrentManager, dispatch_api
    from kyoko.server import KyokoHttpServer

    configure_paths(work_dir, state_dir)

    settings = load_settings()
    settings["download_dir"] = CONFIG["WORK_DIR"]
    settings["auto_drive"] = False
    save_settings(settings)

    engine = create_engine(settings)
    try:
        engine.start(settings=settings)
    except Exception as exc:
        print(f"[KYOKO] Warning: aria2c failed to start ({exc})", file=sys.stderr)

    manager = ParallelTorrentManager(engine, [], settings=settings)

    def _load_trackers():
        try:
            live = fetch_live_trackers()
            if live:
                manager.trackers = live
        except Exception:
            pass

    threading.Thread(target=_load_trackers, daemon=True).start()

    target_port = _pick_free_port(int(port or CONFIG["DEFAULT_PORT"]))
    http_srv = KyokoHttpServer(
        CONFIG["WORK_DIR"],
        api_handler=lambda ep, pl: dispatch_api(manager, ep, pl),
        page_provider=None,
        port=target_port,
        settings_provider=lambda: manager.settings,
    )
    http_srv.page_provider = _build_page_provider(manager, http_srv)
    http_srv.start()
    url = f"http://127.0.0.1:{http_srv.port}/workstation"
    return engine, manager, http_srv, url


def _shutdown(engine, manager, http_srv, state_dir):
    _clear_active_url(state_dir)
    for obj, method in ((manager, "shutdown"), (engine, "stop"), (http_srv, "stop")):
        if obj is not None:
            try:
                getattr(obj, method)()
            except Exception:
                pass


def _forward_uris_to_running(state_dir, existing_url, uris, token=""):
    if not existing_url or not uris:
        return False
    import base64
    import json
    import urllib.request

    tok = (token or "").strip()
    if not tok:
        try:
            with open(os.path.join(state_dir, "api_token"), "r", encoding="utf-8") as fh:
                tok = fh.read().strip()
        except OSError:
            tok = ""

    texts, files = [], []
    for raw in uris:
        item = (raw or "").strip()
        if not item:
            continue
        if item.lower().startswith("magnet:"):
            texts.append(item)
        elif os.path.isfile(item) and item.lower().endswith(".torrent"):
            try:
                with open(item, "rb") as tf:
                    files.append({
                        "name": os.path.basename(item),
                        "data": base64.b64encode(tf.read()).decode("ascii"),
                    })
            except OSError:
                continue
        else:
            texts.append(item)
    if not texts and not files:
        return False

    base = existing_url.rsplit("/workstation", 1)[0].rstrip("/")
    payload = json.dumps({"text": "\n".join(texts), "files": files}).encode("utf-8")
    headers = {"Content-Type": "application/json"}
    if tok:
        headers["X-Kyoko-Token"] = tok
    req = urllib.request.Request(f"{base}/api/add", data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            return 200 <= resp.status < 300
    except Exception as exc:
        print(f"[KYOKO] Could not forward link to running instance: {exc}", file=sys.stderr)
        return False


def main():
    default_work, default_state = _default_dirs()
    parser = argparse.ArgumentParser(description="KYOKO Linux Desktop App")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Local HTTP port")
    parser.add_argument("--download-dir", default=default_work, help="Downloads directory")
    parser.add_argument("--state-dir", default=default_state, help="App state directory")
    parser.add_argument("--aria2-bin", default="", help="Path to aria2c binary")
    parser.add_argument("--no-gui", action="store_true", help="Run backend server only")
    parser.add_argument("sources", nargs="*", help="Optional magnet: links or .torrent files to add")
    args = parser.parse_args()

    lock_fh = _acquire_instance_lock(args.state_dir)
    if lock_fh is None:
        existing_url = _read_active_url(args.state_dir)
        forwarded = False
        if args.sources and existing_url:
            forwarded = _forward_uris_to_running(args.state_dir, existing_url, args.sources)
        if existing_url and not args.no_gui and not forwarded:
            if shutil.which("xdg-open"):
                subprocess.Popen(["xdg-open", existing_url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                webbrowser.open(existing_url)
        elif forwarded:
            print(f"[KYOKO] Forwarded {len(args.sources)} item(s) to running instance.")
        else:
            print(f"[KYOKO] Already running{': ' + existing_url if existing_url else ''}.")
        return 0

    stop_event = threading.Event()
    engine = manager = http_srv = None

    def _handle_signal(_sig, _frame):
        stop_event.set()

    for sig_name in ("SIGINT", "SIGTERM"):
        sig = getattr(signal, sig_name, None)
        if sig is not None:
            signal.signal(sig, _handle_signal)

    try:
        engine, manager, http_srv, url = start_backend(
            args.download_dir,
            args.state_dir,
            aria2_bin=args.aria2_bin,
            port=args.port,
        )
        _write_active_url(args.state_dir, url)
        print(f"[KYOKO] Workstation ready at {url}")
        if args.sources:
            _forward_uris_to_running(
                args.state_dir,
                url,
                args.sources,
                token=getattr(http_srv, "token", ""),
            )

        if args.no_gui:
            while not stop_event.is_set():
                time.sleep(0.5)
        else:
            bg = _theme_bg(manager.settings)
            _open_app_window(url, stop_event, bg_color=bg)
    finally:
        _shutdown(engine, manager, http_srv, args.state_dir)
        try:
            lock_fh.close()
        except OSError:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
