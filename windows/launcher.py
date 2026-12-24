import argparse
import os
import shutil
import subprocess
import sys
import threading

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
        local_app = os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local")
        ov_root = os.path.join(local_app, "Kyoko", "app_overlay")
    if not os.path.isfile(os.path.join(ov_root, "app", "__init__.py")):
        return None, ""
    try:
        st = os.stat(os.path.abspath(sys.executable))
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
    from app.desktop.launcher import DEFAULT_PORT, run_desktop_app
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
        from app.desktop.launcher import DEFAULT_PORT, run_desktop_app
    else:
        raise

def default_dirs():
    home = os.path.expanduser("~")
    local_app_data = os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local")
    return os.path.join(home, "Downloads", "Kyoko"), os.path.join(local_app_data, "Kyoko")

def find_chromium_browser():
    bases = (
        os.environ.get("ProgramFiles(x86)", ""),
        os.environ.get("ProgramFiles", ""),
        os.environ.get("LOCALAPPDATA", ""),
    )
    rel_paths = (
        os.path.join("Microsoft", "Edge", "Application", "msedge.exe"),
        os.path.join("Google", "Chrome", "Application", "chrome.exe"),
        os.path.join("BraveSoftware", "Brave-Browser", "Application", "brave.exe"),
    )
    for base in bases:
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

def xml_escape(text):
    return (
        str(text or "")
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )

def send_toast(title, body="", kind="success"):
    if os.name != "nt":
        return
    t = xml_escape(str(title or APP_NAME).strip()[:120])
    b = xml_escape(str(body or "").strip()[:260])
    xml_doc = f'<toast><visual><binding template="ToastGeneric"><text>{t}</text><text>{b}</text></binding></visual></toast>'.replace("'", "''")
    ps = (
        "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null; "
        "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null; "
        f"$xml = New-Object Windows.Data.Xml.Dom.XmlDocument; $xml.LoadXml('{xml_doc}'); "
        "$toast = New-Object Windows.UI.Notifications.ToastNotification $xml; "
        f"[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('{APP_NAME}').Show($toast)"
    )

    def _run():
        try:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.run(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
                timeout=8,
            )
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()

def create_shortcut():
    if os.name != "nt":
        return {"ok": False, "error": "Windows only"}
    target = sys.executable
    args = "" if getattr(sys, "frozen", False) else f'"{os.path.abspath(__file__)}"'
    work_dir = os.path.dirname(target if getattr(sys, "frozen", False) else os.path.abspath(__file__))
    esc = lambda v: str(v or "").replace("'", "''")
    ps = (
        "$ws = New-Object -ComObject WScript.Shell; "
        f"$lnk = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) '{APP_NAME}.lnk')); "
        f"$lnk.TargetPath = '{esc(target)}'; $lnk.Arguments = '{esc(args)}'; "
        f"$lnk.WorkingDirectory = '{esc(work_dir)}'; $lnk.IconLocation = '{esc(target)},0'; $lnk.Save()"
    )
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps],
            capture_output=True,
            text=True,
            creationflags=flags,
            timeout=10,
        )
        if res.returncode == 0:
            return {"ok": True, "msg": "Desktop shortcut added"}
        return {"ok": False, "error": (res.stderr or "PowerShell error").strip()[:120]}
    except Exception as exc:
        return {"ok": False, "error": str(exc)[:120]}

def register_magnet_handler():
    try:
        import winreg
    except ImportError:
        print(f"[{APP_NAME}] winreg is only available on Windows.", file=sys.stderr)
        return 1
    cmd = f'"{sys.executable}" "%1"' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{os.path.abspath(__file__)}" "%1"'
    try:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\magnet") as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, "URL:Magnet Link")
            winreg.SetValueEx(key, "URL Protocol", 0, winreg.REG_SZ, "")
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Classes\magnet\shell\open\command") as key:
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, cmd)
        print(f"[{APP_NAME}] Registered magnet: protocol handler -> {cmd}")
        return 0
    except OSError as exc:
        print(f"[{APP_NAME}] Failed to register magnet: handler ({exc})", file=sys.stderr)
        return 1

class DesktopBridge:
    def notify(self, title=APP_NAME, body="", kind="success"):
        send_toast(title, body, kind)
        return True

    def create_shortcut(self):
        return create_shortcut()

def main():
    default_work, default_state = default_dirs()
    parser = argparse.ArgumentParser(description=f"{APP_NAME} v{APP_VERSION} Windows Desktop")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--download-dir", default=default_work)
    parser.add_argument("--state-dir", default=default_state)
    parser.add_argument("--aria2-bin", default="")
    parser.add_argument("--no-gui", action="store_true")
    parser.add_argument("--register-magnet", action="store_true")
    parser.add_argument("sources", nargs="*")
    args = parser.parse_args()
    if args.register_magnet:
        return register_magnet_handler()
    return run_desktop_app(
        args,
        js_api=DesktopBridge(),
        gui_backend="edgechromium" if os.name == "nt" else None,
        exe_name="aria2c.exe",
        browser_finder=find_chromium_browser,
    )

if __name__ == "__main__":
    raise SystemExit(main())
