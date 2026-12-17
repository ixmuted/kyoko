# windows/kyoko_windows.py — Standalone Windows desktop launcher for KYOKO.
# Runs the full KYOKO web app locally on 127.0.0.1 and opens straight to /workstation
# (skipping the marketing homepage). Prefers a native Edge WebView2 window (pywebview),
# falling back to Edge/Chrome --app= mode or the default browser.

import argparse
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
    local_app_data = os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local")
    work_dir = os.path.join(home, "Downloads", "Kyoko")
    state_dir = os.path.join(local_app_data, "Kyoko")
    return work_dir, state_dir


def _theme_bg(settings):
    mode = str((settings or {}).get("theme") or "dark").strip().lower()
    return LIGHT_BG if mode == "light" else DARK_BG


def _find_aria2_bin(explicit=""):
    if explicit and os.path.isfile(explicit):
        return explicit
    candidates = [
        os.path.join(_repo_root(), "aria2c.exe"),
        os.path.join(os.path.dirname(sys.executable), "aria2c.exe"),
    ]
    for path in candidates:
        if os.path.isfile(path):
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
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fh
    except OSError:
        fh.close()
        return None


def _read_active_url(state_dir):
    url_file = os.path.join(state_dir, "active_url.txt")
    try:
        with open(url_file, "r", encoding="utf-8") as fh:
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
    program_files = [
        os.environ.get("ProgramFiles(x86)", ""),
        os.environ.get("ProgramFiles", ""),
        os.environ.get("LOCALAPPDATA", ""),
    ]
    rel_paths = [
        os.path.join("Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join("Google", "Chrome", "Application", "chrome.exe"),
        os.path.join("BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
    ]
    for base in program_files:
        if not base:
            continue
        for rel in rel_paths:
            full = os.path.join(base, rel)
            if os.path.isfile(full):
                return full
    for name in ("msedge", "chrome", "brave"):
        found = shutil.which(name)
        if found:
            return found
    return ""


def _xml_escape(text):
    return str(text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;").replace("'", "&apos;")


def _send_windows_toast(title, body="", kind="success"):
    if os.name != "nt":
        return
    t, b = _xml_escape(str(title or APP_NAME).strip()[:120]), _xml_escape(str(body or "").strip()[:260])
    xml_doc = f'<toast><visual><binding template="ToastGeneric"><text>{t}</text><text>{b}</text></binding></visual></toast>'.replace("'", "''")
    ps = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null; "
        "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null; "
        f"$xml = New-Object Windows.Data.Xml.Dom.XmlDocument; $xml.LoadXml('{xml_doc}'); "
        "$toast = New-Object Windows.UI.Notifications.ToastNotification $xml; "
        "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('KYOKO').Show($toast)"
    )

    def _run():
        try:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.run(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags, timeout=8)
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()


def _create_windows_shortcut():
    if os.name != "nt":
        return {"ok": False, "error": "Windows only"}
    target = sys.executable
    args = "" if getattr(sys, "frozen", False) else f'"{os.path.abspath(__file__)}"'
    work_dir = os.path.dirname(target if getattr(sys, "frozen", False) else os.path.abspath(__file__))
    esc = lambda v: str(v or "").replace("'", "''")
    ps = (
        "$ws = New-Object -ComObject WScript.Shell; "
        "$lnk = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) 'KYOKO.lnk')); "
        f"$lnk.TargetPath = '{esc(target)}'; $lnk.Arguments = '{esc(args)}'; "
        f"$lnk.WorkingDirectory = '{esc(work_dir)}'; $lnk.IconLocation = '{esc(target)},0'; $lnk.Save()"
    )
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps], capture_output=True, text=True, creationflags=flags, timeout=10)
        return {"ok": True, "msg": "Desktop shortcut added"} if res.returncode == 0 else {"ok": False, "error": (res.stderr or "PowerShell error").strip()[:120]}
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:120]}


class _DesktopApi:
    def notify(self, title="KYOKO", body="", kind="success"):
        _send_windows_toast(title, body, kind)
        return True

    def create_shortcut(self):
        return _create_windows_shortcut()


def _open_app_window(url, on_close_event, bg_color=DARK_BG):
    """Open native WebView window if pywebview is installed, else Edge/Chrome --app=."""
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
        webview.start(gui="edgechromium" if os.name == "nt" else None)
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
    from kyoko.engine import Aria2Engine, ParallelTorrentManager, dispatch_api
    from kyoko.server import KyokoHttpServer

    configure_paths(work_dir, state_dir)

    settings = load_settings()
    settings["download_dir"] = CONFIG["WORK_DIR"]
    settings["auto_drive"] = False
    save_settings(settings)

    engine = Aria2Engine()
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


def _register_windows_magnet():
    try:
        import winreg
    except ImportError:
        print("[KYOKO] winreg is only available on Windows.", file=sys.stderr)
        return 1

    if getattr(sys, "frozen", False):
        cmd = f'"{sys.executable}" "%1"'
    else:
        cmd = f'"{sys.executable}" "{os.path.abspath(__file__)}" "%1"'

    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\magnet") as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, "URL:Magnet Link")
            winreg.SetValueEx(key, "URL Protocol", 0, winreg.REG_SZ, "")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\magnet\shell\open\command") as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, cmd)
        print(f"[KYOKO] Registered magnet: protocol handler -> {cmd}")
        return 0
    except OSError as exc:
        print(f"[KYOKO] Failed to register magnet: handler ({exc})", file=sys.stderr)
        return 1


def main():
    default_work, default_state = _default_dirs()
    parser = argparse.ArgumentParser(description="KYOKO Windows Desktop App")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Local HTTP port")
    parser.add_argument("--download-dir", default=default_work, help="Downloads directory")
    parser.add_argument("--state-dir", default=default_state, help="App state directory")
    parser.add_argument("--aria2-bin", default="", help="Path to aria2c.exe")
    parser.add_argument("--no-gui", action="store_true", help="Run backend server only")
    parser.add_argument(
        "--register-magnet",
        action="store_true",
        help="Register KYOKO as the current user's magnet: link handler",
    )
    parser.add_argument("sources", nargs="*", help="Optional magnet: links or .torrent files to add")
    args = parser.parse_args()

    if args.register_magnet:
        return _register_windows_magnet()

    lock_fh = _acquire_instance_lock(args.state_dir)
    if lock_fh is None:
        existing_url = _read_active_url(args.state_dir)
        forwarded = False
        if args.sources and existing_url:
            forwarded = _forward_uris_to_running(args.state_dir, existing_url, args.sources)
        if existing_url and not args.no_gui and not forwarded:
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
