import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import threading

_ROOT = sys._MEIPASS if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS") else os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

_XML_ILLEGAL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")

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
        local_app = os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local")
        ov_root = os.path.join(local_app, "Kyoko", "app_overlay")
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
        st = os.stat(os.path.abspath(sys.executable))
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
    return os.path.join(home, "Downloads", "Kyoko Downloads"), os.path.join(local_app_data, "Kyoko")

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

def _powershell_exe():
    sys_root = os.environ.get("SystemRoot") or r"C:\Windows"
    return os.path.join(sys_root, "System32", "WindowsPowerShell", "v1.0", "powershell.exe")

def xml_escape(text):
    clean = _XML_ILLEGAL_RE.sub("", str(text or ""))
    return (
        clean
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&apos;")
    )

_TOAST_PS = (
    "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null; "
    "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null; "
    "$t = [System.Security.SecurityElement]::Escape($env:KYOKO_TOAST_TITLE); "
    "$b = [System.Security.SecurityElement]::Escape($env:KYOKO_TOAST_BODY); "
    "$xml = New-Object Windows.Data.Xml.Dom.XmlDocument; "
    "$xml.LoadXml('<toast><visual><binding template=\"ToastGeneric\"><text>' + $t + '</text><text>' + $b + '</text></binding></visual></toast>'); "
    "$toast = New-Object Windows.UI.Notifications.ToastNotification $xml; "
    "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($env:KYOKO_APP_NAME).Show($toast)"
)

def send_toast(title, body="", kind="success"):
    if os.name != "nt":
        return
    t = _XML_ILLEGAL_RE.sub("", str(title or APP_NAME)).strip()[:120]
    b = _XML_ILLEGAL_RE.sub("", str(body or "")).strip()[:260]
    env = dict(os.environ)
    env["KYOKO_TOAST_TITLE"] = t
    env["KYOKO_TOAST_BODY"] = b
    env["KYOKO_APP_NAME"] = _XML_ILLEGAL_RE.sub("", str(APP_NAME))[:64]

    def _run():
        try:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            subprocess.run(
                [_powershell_exe(), "-NoProfile", "-WindowStyle", "Hidden", "-Command", _TOAST_PS],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
                timeout=8,
            )
        except Exception:
            pass

    threading.Thread(target=_run, daemon=True).start()

_SHORTCUT_PS = (
    "$ws = New-Object -ComObject WScript.Shell; "
    "$lnk = $ws.CreateShortcut((Join-Path ([Environment]::GetFolderPath('Desktop')) ($env:KYOKO_APP_NAME + '.lnk'))); "
    "$lnk.TargetPath = $env:KYOKO_LNK_TARGET; "
    "$lnk.Arguments = $env:KYOKO_LNK_ARGS; "
    "$lnk.WorkingDirectory = $env:KYOKO_LNK_WORKDIR; "
    "$lnk.IconLocation = ($env:KYOKO_LNK_TARGET + ',0'); "
    "$lnk.Save()"
)

def create_shortcut():
    if os.name != "nt":
        return {"ok": False, "error": "Windows only"}
    target = sys.executable
    args = "" if getattr(sys, "frozen", False) else f'"{os.path.abspath(__file__)}"'
    work_dir = os.path.dirname(target if getattr(sys, "frozen", False) else os.path.abspath(__file__))
    env = dict(os.environ)
    env["KYOKO_APP_NAME"] = str(APP_NAME).replace("\r", "").replace("\n", "")
    env["KYOKO_LNK_TARGET"] = str(target)
    env["KYOKO_LNK_ARGS"] = str(args)
    env["KYOKO_LNK_WORKDIR"] = str(work_dir)
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        res = subprocess.run(
            [_powershell_exe(), "-NoProfile", "-WindowStyle", "Hidden", "-Command", _SHORTCUT_PS],
            env=env,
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
    cmd = f'"{sys.executable}" -- "%1"' if getattr(sys, "frozen", False) else f'"{sys.executable}" "{os.path.abspath(__file__)}" -- "%1"'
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
