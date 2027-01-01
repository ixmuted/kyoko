import base64
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser

from app import APP_NAME
from app.cli.entrypoint import build_page_provider
from app.core.config import (
    CONFIG,
    configure_paths,
    fetch_live_trackers,
    load_settings,
    save_settings,
)
from app.core.guards import MAX_TORRENT_FILE_BYTES
from app.engine.factory import ParallelTorrentManager, create_engine, dispatch_api
from app.server.http import KyokoHttpServer

DARK_BG = "#262624"
LIGHT_BG = "#FAF9F5"
DEFAULT_PORT = 6888

def repo_root():
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

def theme_bg(settings):
    mode = str((settings or {}).get("theme") or "system").strip().lower()
    return LIGHT_BG if mode == "light" else DARK_BG

def find_aria2_bin(explicit="", exe_name="aria2c"):
    if os.name == "nt" and exe_name == "aria2c":
        exe_name = "aria2c.exe"
    if explicit and os.path.isfile(explicit):
        return explicit
    meipass = getattr(sys, "_MEIPASS", "")
    candidates = [
        os.path.join(meipass, exe_name) if meipass else "",
        os.path.join(repo_root(), exe_name),
        os.path.join(os.path.dirname(sys.executable), exe_name),
    ]
    for path in candidates:
        if not path:
            continue
        if os.path.isfile(path) and (os.name == "nt" or os.access(path, os.X_OK)):
            return path
    return shutil.which("aria2c") or ""

def pick_free_port(preferred):
    for port in (preferred, 0):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return sock.getsockname()[1]
            except OSError:
                continue
    return preferred

def _chmod_safe(path, mode):
    try:
        os.chmod(path, mode)
    except OSError:
        pass

def acquire_instance_lock(state_dir):
    os.makedirs(state_dir, mode=0o700, exist_ok=True)
    _chmod_safe(state_dir, 0o700)
    lock_path = os.path.join(state_dir, "app.lock")
    fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o600)
    _chmod_safe(lock_path, 0o600)
    fh = os.fdopen(fd, "a+")
    try:
        if os.name == "nt":
            import msvcrt

            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fh
    except OSError:
        fh.close()
        return None

def read_active_url(state_dir):
    try:
        with open(os.path.join(state_dir, "active_url.txt"), "r", encoding="utf-8") as fh:
            return fh.read().strip()
    except OSError:
        return ""

def write_active_url(state_dir, url):
    try:
        os.makedirs(state_dir, mode=0o700, exist_ok=True)
        path = os.path.join(state_dir, "active_url.txt")
        fd = os.open(path, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
        _chmod_safe(path, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(url)
    except OSError:
        pass

def clear_active_url(state_dir):
    try:
        os.remove(os.path.join(state_dir, "active_url.txt"))
    except OSError:
        pass

def _is_valid_loopback_url(url):
    try:
        parsed = urllib.parse.urlparse(str(url or "").strip())
        return (
            parsed.scheme.lower() == "http"
            and (parsed.hostname or "").lower() == "127.0.0.1"
            and parsed.port is not None
            and 1 <= int(parsed.port) <= 65535
            and not parsed.username
            and not parsed.password
        )
    except Exception:
        return False

def forward_uris(state_dir, existing_url, uris, token=""):
    if not existing_url or not uris:
        return False
    if not _is_valid_loopback_url(existing_url):
        print(f"[{APP_NAME}] Refused forwarding token to non-loopback URL.", file=sys.stderr)
        return False
    tok = (token or "").strip()
    if not tok:
        try:
            with open(os.path.join(state_dir, "auth_token"), "r", encoding="utf-8") as fh:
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
        elif os.path.isfile(item) and not os.path.islink(item) and item.lower().endswith(".torrent"):
            try:
                if os.path.getsize(item) > MAX_TORRENT_FILE_BYTES:
                    print(f"[{APP_NAME}] Skipped oversized .torrent file: {os.path.basename(item)}", file=sys.stderr)
                    continue
                with open(item, "rb") as tf:
                    raw_bytes = tf.read(MAX_TORRENT_FILE_BYTES + 1)
                if len(raw_bytes) > MAX_TORRENT_FILE_BYTES:
                    continue
                files.append(
                    {
                        "name": os.path.basename(item),
                        "b64": base64.b64encode(raw_bytes).decode("ascii"),
                    }
                )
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
        from app.core.security import sanitize_log_text; print(f"[{APP_NAME}] Could not forward link to running instance: {sanitize_log_text(exc)}", file=sys.stderr)
        return False

def start_desktop_backend(work_dir, state_dir, aria2_bin="", port=DEFAULT_PORT, exe_name="aria2c"):
    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(state_dir, mode=0o700, exist_ok=True)
    _chmod_safe(state_dir, 0o700)
    os.environ["KYOKO_WORK_DIR"] = work_dir
    os.environ["KYOKO_STATE_DIR"] = state_dir
    resolved_aria2 = find_aria2_bin(aria2_bin, exe_name=exe_name)
    if resolved_aria2:
        os.environ["KYOKO_ARIA2_BIN"] = resolved_aria2

    configure_paths(work_dir, state_dir)
    settings = load_settings()
    settings["download_dir"] = CONFIG["WORK_DIR"]
    settings["auto_drive"] = False
    save_settings(settings)

    engine = create_engine(settings)
    try:
        engine.start(settings=settings)
    except Exception as exc:
        from app.core.security import sanitize_log_text; print(f"[{APP_NAME}] Engine startup warning: {sanitize_log_text(exc)}", file=sys.stderr)

    manager = ParallelTorrentManager(engine, [], settings=settings)

    def _load_trackers():
        try:
            live = fetch_live_trackers(settings=settings)
            if live:
                manager.trackers = live
        except Exception:
            pass

    threading.Thread(target=_load_trackers, daemon=True).start()

    target_port = pick_free_port(int(port or CONFIG["DEFAULT_PORT"]))
    http_srv = KyokoHttpServer(
        CONFIG["WORK_DIR"],
        api_handler=lambda ep, pl: dispatch_api(manager, ep, pl),
        page_provider=None,
        port=target_port,
        settings_provider=lambda: manager.settings,
    )
    http_srv.page_provider = build_page_provider(manager, http_srv, desktop_mode=True)
    http_srv.start()
    tok_q = urllib.parse.quote(str(http_srv.token or ""), safe="")
    return engine, manager, http_srv, f"http://127.0.0.1:{http_srv.port}/workstation?token={tok_q}"

def shutdown_desktop_backend(engine, manager, http_srv, state_dir):
    clear_active_url(state_dir)
    for obj, method in ((manager, "shutdown"), (engine, "stop"), (http_srv, "stop")):
        if obj is not None:
            try:
                getattr(obj, method)()
            except Exception:
                pass

def open_desktop_window(url, on_close_event, bg_color=DARK_BG, gui_backend=None, js_api=None, browser_finder=None, fallback_opener=None):
    try:
        import webview

        win = webview.create_window(
            APP_NAME,
            url,
            width=1280,
            height=820,
            min_size=(900, 620),
            background_color=bg_color,
            text_select=True,
            js_api=js_api,
        )
        win.events.closed += lambda: on_close_event.set()
        webview.start(gui=gui_backend)
        on_close_event.set()
        return
    except Exception:
        pass

    browser = browser_finder() if browser_finder else ""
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

    if fallback_opener:
        fallback_opener(url)
    else:
        from app.cli.tui import open_web_url_safely
        open_web_url_safely(url)
    try:
        while not on_close_event.is_set():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass

def run_desktop_app(args, js_api, gui_backend, exe_name, browser_finder, fallback_opener=None):
    lock_fh = acquire_instance_lock(args.state_dir)
    if lock_fh is None:
        existing_url = read_active_url(args.state_dir)
        forwarded = bool(args.sources and existing_url and forward_uris(args.state_dir, existing_url, args.sources))
        if existing_url and not args.no_gui and not forwarded:
            if fallback_opener:
                fallback_opener(existing_url)
            else:
                from app.cli.tui import open_web_url_safely
                open_web_url_safely(existing_url)
        elif forwarded:
            print(f"[{APP_NAME}] Forwarded {len(args.sources)} item(s) to running instance.")
        else:
            print(f"[{APP_NAME}] Already running{': ' + existing_url if existing_url else ''}.")
        return 0

    stop_event = threading.Event()
    engine = manager = http_srv = None

    for sig_name in ("SIGINT", "SIGTERM"):
        sig = getattr(signal, sig_name, None)
        if sig is not None:
            signal.signal(sig, lambda _s, _f: stop_event.set())

    try:
        engine, manager, http_srv, url = start_desktop_backend(
            args.download_dir,
            args.state_dir,
            aria2_bin=args.aria2_bin,
            port=args.port,
            exe_name=exe_name,
        )
        write_active_url(args.state_dir, url)
        print(f"[{APP_NAME}] Workstation ready at {url}")
        if args.sources:
            forward_uris(args.state_dir, url, args.sources, token=getattr(http_srv, "token", ""))
        if args.no_gui:
            while not stop_event.is_set():
                time.sleep(0.5)
        else:
            open_desktop_window(
                url,
                stop_event,
                bg_color=theme_bg(manager.settings),
                gui_backend=gui_backend,
                js_api=js_api,
                browser_finder=browser_finder,
                fallback_opener=fallback_opener,
            )
    finally:
        shutdown_desktop_backend(engine, manager, http_srv, args.state_dir)
        try:
            lock_fh.close()
        except OSError:
            pass
    return 0
