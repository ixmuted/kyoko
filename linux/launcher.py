import argparse
import hashlib
import html
import json
import os
import shutil
import stat
import subprocess
import sys
import threading
import urllib.parse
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

def _verify_overlay_manifest(ov_root):
    """Fail-closed SHA-256 verification of overlay_manifest.json and all files under ov_root/app."""
    manifest_path = os.path.join(ov_root, "overlay_manifest.json")
    if os.path.islink(manifest_path) or not os.path.isfile(manifest_path):
        return False
    try:
        with open(manifest_path, "r", encoding="utf-8") as fh:
            manifest = json.load(fh)
        files = manifest.get("files") if isinstance(manifest, dict) else None
        if not isinstance(files, dict) or not files:
            return False
        ov_real = os.path.realpath(ov_root)
        expected_map = {}
        for rel, expected in files.items():
            if not isinstance(rel, str) or not isinstance(expected, str):
                return False
            rel_norm = rel.replace("\\", "/").lstrip("/")
            if not rel_norm or ".." in rel_norm.split("/") or not rel_norm.startswith("app/"):
                return False
            fp = os.path.join(ov_root, *rel_norm.split("/"))
            if os.path.islink(fp) or not os.path.isfile(fp):
                return False
            if os.path.commonpath([ov_real, os.path.realpath(fp)]) != ov_real:
                return False
            h = hashlib.sha256()
            with open(fp, "rb") as rf:
                for chunk in iter(lambda: rf.read(65536), b""):
                    h.update(chunk)
            if h.hexdigest().lower() != expected.strip().lower():
                return False
            expected_map[rel_norm] = True
        # Reject any unlisted or symlinked files injected into ov_root/app
        ov_app = os.path.join(ov_root, "app")
        if os.path.islink(ov_app) or not os.path.isdir(ov_app):
            return False
        for root, dirs, names in os.walk(ov_app):
            for d in list(dirs):
                if os.path.islink(os.path.join(root, d)):
                    return False
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for name in names:
                fp = os.path.join(root, name)
                if os.path.islink(fp):
                    return False
                rel = os.path.relpath(fp, ov_root).replace("\\", "/")
                if rel not in expected_map:
                    return False
        return True
    except Exception:
        return False
def _bootstrap_app_overlay():
    if not getattr(sys, "frozen", False):
        return None, ""
    state_dir = (os.environ.get("KYOKO_STATE_DIR") or "").strip()
    if state_dir and os.path.isabs(state_dir):
        ov_root = os.path.join(os.path.abspath(state_dir), "app_overlay")
    else:
        home = os.path.expanduser("~")
        xdg_state = _safe_abs_env_dir("XDG_STATE_HOME", os.path.join(home, ".local", "state"))
        ov_root = os.path.join(xdg_state, "kyoko", "app_overlay")
    app_dir = os.path.join(ov_root, "app")
    init_py = os.path.join(app_dir, "__init__.py")
    if os.path.islink(ov_root) or os.path.islink(app_dir) or os.path.islink(init_py):
        return None, ""
    if not os.path.isfile(init_py):
        return None, ""
    try:
        st_ov = os.lstat(ov_root)
        st_app = os.lstat(app_dir)
        if not stat.S_ISDIR(st_ov.st_mode) or not stat.S_ISDIR(st_app.st_mode):
            return None, ""
        if hasattr(os, "getuid"):
            uid = os.getuid()
            if st_ov.st_uid != uid or st_app.st_uid != uid:
                return None, ""
            if (st_ov.st_mode & 0o022) or (st_app.st_mode & 0o022):
                return None, ""
        exe = os.path.abspath(os.environ.get("APPIMAGE") or sys.executable)
        st = os.stat(exe)
        cur_fp = f"{st.st_mtime_ns}:{st.st_size}"
        fp_file = os.path.join(ov_root, ".kyoko_base_bin")
        if os.path.islink(fp_file) or not os.path.isfile(fp_file):
            shutil.rmtree(ov_root, ignore_errors=True)
            return None, ""
        with open(fp_file, "r", encoding="utf-8") as fh:
            saved_fp = fh.read().strip()
        if not saved_fp or saved_fp != cur_fp:
            shutil.rmtree(ov_root, ignore_errors=True)
            return None, ""
        if not _verify_overlay_manifest(ov_root):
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
    xdg_state = _safe_abs_env_dir("XDG_STATE_HOME", os.path.join(home, ".local", "state"))
    xdg_dl = _safe_abs_env_dir("XDG_DOWNLOAD_DIR", os.path.join(home, "Downloads"))
    return os.path.join(xdg_dl, "Kyoko Downloads"), os.path.join(xdg_state, "kyoko")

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
        if os.path.isfile(path) and not os.path.islink(path):
            return path
    return ""

def _desktop_quote_arg(value):
    s = str(value or "").replace("\r", "").replace("\n", "")
    s = s.replace("\\", "\\\\").replace('"', '\\"').replace("`", "\\`").replace("$", "\\$").replace("%", "%%")
    return f'"{s}"'

def send_notify(title, body="", kind="success"):
    t = str(title or APP_NAME).replace("\x00", "").strip()[:120]
    b = html.escape(str(body or "").replace("\x00", "").strip()[:260], quote=False)
    urgency = "critical" if str(kind).lower() == "error" else "normal"
    icon_path = find_icon_path()

    def _run():
        try:
            ns = shutil.which("notify-send")
            if ns:
                cmd = [ns, f"--app-name={APP_NAME}", f"--urgency={urgency}"]
                if icon_path:
                    cmd.append(f"--icon={icon_path}")
                cmd.extend(["--", t, b])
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
                        "--",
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
        if getattr(sys, "frozen", False):
            exec_cmd = f"{_desktop_quote_arg(sys.executable)} -- %u"
        else:
            exec_cmd = f"{_desktop_quote_arg(sys.executable)} {_desktop_quote_arg(os.path.abspath(__file__))} -- %u"
        icon_val = (find_icon_path() or "kyoko").replace("\r", "").replace("\n", "")
        safe_name = str(APP_NAME).replace("\r", "").replace("\n", "")
        safe_ver = str(APP_VERSION).replace("\r", "").replace("\n", "")
        entry = (
            f"[Desktop Entry]\nType=Application\nName={safe_name}\n"
            f"Comment=BitTorrent Workstation v{safe_ver}\n"
            f"Exec={exec_cmd}\nIcon={icon_val}\nTerminal=false\n"
            "Categories=Network;FileTransfer;P2P;\n"
            "MimeType=x-scheme-handler/magnet;application/x-bittorrent;\n"
        )
        apps_dir = os.path.expanduser("~/.local/share/applications")
        os.makedirs(apps_dir, exist_ok=True)
        app_file = os.path.join(apps_dir, "kyoko.desktop")
        if os.path.islink(app_file):
            return {"ok": False, "error": "Refusing to overwrite symlink desktop file"}
        with open(app_file, "w", encoding="utf-8") as fh:
            fh.write(entry)
        os.chmod(app_file, 0o644)
        desk_dir = os.path.expanduser("~/Desktop")
        if os.path.isdir(desk_dir) and not os.path.islink(desk_dir):
            desk_file = os.path.join(desk_dir, "kyoko.desktop")
            if not os.path.islink(desk_file):
                with open(desk_file, "w", encoding="utf-8") as fh:
                    fh.write(entry)
                os.chmod(desk_file, 0o644)
        if shutil.which("update-desktop-database"):
            subprocess.run(["update-desktop-database", "--", apps_dir], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        if shutil.which("xdg-mime"):
            for mt in ("x-scheme-handler/magnet", "application/x-bittorrent"):
                subprocess.run(["xdg-mime", "default", "kyoko.desktop", mt], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5)
        return {"ok": True, "msg": "Desktop shortcut added"}
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:120]}

def open_url_fallback(url):
    raw = str(url or "").strip()
    if not raw or any(ord(ch) < 32 for ch in raw):
        return
    try:
        parsed = urllib.parse.urlparse(raw)
    except Exception:
        return
    if parsed.scheme.lower() not in ("http", "https"):
        return
    if shutil.which("xdg-open"):
        subprocess.Popen(["xdg-open", "--", raw], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        webbrowser.open(raw)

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
