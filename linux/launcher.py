import argparse
import os
import shutil
import subprocess
import sys
import threading
import webbrowser

_ROOT = sys._MEIPASS if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS") else os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

class _OverlayAppFinder:
    def __init__(self, root):
        self.root = root

    def find_spec(self, fullname, path=None, target=None):
        if fullname != "app" and not fullname.startswith("app."):
            return None
        from importlib.machinery import PathFinder
        return PathFinder.find_spec(fullname, list(path) if path is not None else [self.root], target)

def _bootstrap_app_overlay():
    if not getattr(sys, "frozen", False):
        return None, ""
    state_dir = (os.environ.get("KYOKO_STATE_DIR") or "").strip()
    if state_dir:
        ov_root = os.path.join(os.path.abspath(state_dir), "app_overlay")
    else:
        home = os.path.expanduser("~")
        xdg_state = os.environ.get("XDG_STATE_HOME") or os.path.join(home, ".local", "state")
        ov_root = os.path.join(xdg_state, "kyoko", "app_overlay")
    if not os.path.isfile(os.path.join(ov_root, "app", "__init__.py")):
        return None, ""
    try:
        exe = os.path.abspath(os.environ.get("APPIMAGE") or sys.executable)
        st = os.stat(exe)
        cur_fp = f"{st.st_mtime_ns}:{st.st_size}"
        fp_file = os.path.join(ov_root, ".kyoko_base_bin")
        saved_fp = ""
        if os.path.isfile(fp_file):
            with open(fp_file, "r", encoding="utf-8") as fh:
                saved_fp = fh.read().strip()
        if saved_fp and saved_fp != cur_fp:
            shutil.rmtree(ov_root, ignore_errors=True)
            return None, ""
    except OSError:
        return None, ""
    finder = _OverlayAppFinder(ov_root)
    sys.meta_path.insert(0, finder)
    os.environ["KYOKO_APP_OVERLAY"] = ov_root
    return finder, ov_root

_OV_FINDER, _OV_ROOT = _bootstrap_app_overlay()
try:
    from app import APP_NAME, APP_VERSION
    from app.desktop.launcher import DEFAULT_PORT, repo_root, run_desktop_app
except Exception:
    if _OV_FINDER is not None:
        if _OV_FINDER in sys.meta_path:
            sys.meta_path.remove(_OV_FINDER)
        for _k in [k for k in sys.modules if k == "app" or k.startswith("app.")]:
            sys.modules.pop(_k, None)
        os.environ.pop("KYOKO_APP_OVERLAY", None)
        if _OV_ROOT:
            shutil.rmtree(_OV_ROOT, ignore_errors=True)
        from app import APP_NAME, APP_VERSION
        from app.desktop.launcher import DEFAULT_PORT, repo_root, run_desktop_app
    else:
        raise

def default_dirs():
    home = os.path.expanduser("~")
    xdg_state = os.environ.get("XDG_STATE_HOME") or os.path.join(home, ".local", "state")
    xdg_dl = os.environ.get("XDG_DOWNLOAD_DIR") or os.path.join(home, "Downloads")
    return os.path.join(xdg_dl, "Kyoko"), os.path.join(xdg_state, "kyoko")

def find_chromium_browser():
    for name in ("chromium", "chromium-browser", "google-chrome", "brave-browser", "microsoft-edge"):
        found = shutil.which(name)
        if found:
            return found
    return ""

def find_icon_path():
    candidates = [
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.png"),
        os.path.join(repo_root(), "extension", "icons", "icon128.png"),
        os.path.expanduser("~/.local/share/icons/hicolor/128x128/apps/kyoko.png"),
    ]
    if getattr(sys, "frozen", False):
        candidates.insert(0, os.path.join(os.path.dirname(sys.executable), "app.png"))
    for path in candidates:
        if os.path.isfile(path):
            return path
    return ""

def send_notify(title, body="", kind="success"):
    t = str(title or APP_NAME).strip()[:120]
    b = str(body or "").strip()[:260]
    urgency = "critical" if str(kind).lower() == "error" else "normal"
    icon_path = find_icon_path()

    def _run():
        try:
            ns = shutil.which("notify-send")
            if ns:
                cmd = [ns, f"--app-name={APP_NAME}", f"--urgency={urgency}"]
                if icon_path:
                    cmd.append(f"--icon={icon_path}")
                cmd.extend([t, b])
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
                return
            gb = shutil.which("gdbus")
            if gb:
                subprocess.run(
                    [
                        gb,
                        "call",
                        "--session",
                        "--dest=org.freedesktop.Notifications",
                        "--object-path=/org/freedesktop/Notifications",
                        "--method=org.freedesktop.Notifications.Notify",
                        APP_NAME,
                        "0",
                        icon_path or "",
                        t,
                        b,
                        "[]",
                        "{}",
                        "5000",
                    ],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=5,
                )
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()

def create_shortcut():
    try:
        exec_cmd = f'"{sys.executable}" %u' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{os.path.abspath(__file__)}" %u'
        icon_val = find_icon_path() or "kyoko"
        entry = (
            f"[Desktop Entry]\nType=Application\nName={APP_NAME}\n"
            f"Comment=BitTorrent Workstation v{APP_VERSION}\n"
            f"Exec={exec_cmd}\nIcon={icon_val}\nTerminal=false\n"
            "Categories=Network;FileTransfer;P2P;\n"
            "MimeType=x-scheme-handler/magnet;application/x-bittorrent;\n"
        )
        apps_dir = os.path.expanduser("~/.local/share/applications")
        os.makedirs(apps_dir, exist_ok=True)
        app_file = os.path.join(apps_dir, "app.desktop")
        with open(app_file, "w", encoding="utf-8") as fh:
            fh.write(entry)
        os.chmod(app_file, 0o755)
        desk_dir = os.path.expanduser("~/Desktop")
        if os.path.isdir(desk_dir):
            desk_file = os.path.join(desk_dir, "app.desktop")
            with open(desk_file, "w", encoding="utf-8") as fh:
                fh.write(entry)
            os.chmod(desk_file, 0o755)
        if shutil.which("update-desktop-database"):
            subprocess.run(["update-desktop-database", apps_dir], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        if shutil.which("xdg-mime"):
            for mt in ("x-scheme-handler/magnet", "application/x-bittorrent"):
                subprocess.run(["xdg-mime", "default", "app.desktop", mt], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        return {"ok": True, "msg": "Desktop shortcut added"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:120]}

def open_url_fallback(url):
    if shutil.which("xdg-open"):
        subprocess.Popen(["xdg-open", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        webbrowser.open(url)

class DesktopBridge:
    def notify(self, title=APP_NAME, body="", kind="success"):
        send_notify(title, body, kind)
        return True

    def create_shortcut(self):
        return create_shortcut()

def main():
    default_work, default_state = default_dirs()
    parser = argparse.ArgumentParser(description=f"{APP_NAME} v{APP_VERSION} Linux Desktop")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--download-dir", default=default_work)
    parser.add_argument("--state-dir", default=default_state)
    parser.add_argument("--aria2-bin", default="")
    parser.add_argument("--no-gui", action="store_true")
    parser.add_argument("sources", nargs="*")
    args = parser.parse_args()
    return run_desktop_app(
        args,
        js_api=DesktopBridge(),
        gui_backend="gtk",
        exe_name="aria2c",
        browser_finder=find_chromium_browser,
        fallback_opener=open_url_fallback,
    )

if __name__ == "__main__":
    raise SystemExit(main())
