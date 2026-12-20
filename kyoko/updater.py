# kyoko/updater.py — Cross-platform GitHub Releases version checker and self-updater.

import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.request
import zipfile

APP_VERSION = "1.2.0"
GITHUB_REPO = "ixmuted/kyoko"
RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases/latest"
COMMITS_API = f"https://api.github.com/repos/{GITHUB_REPO}/commits/main"
COMMITS_URL = f"https://github.com/{GITHUB_REPO}/commits/main"
CACHE_TTL_SEC = 600

_cache_lock = threading.Lock()
_cache = {"ts": 0.0, "data": None}


def parse_version(tag):
    clean = re.sub(r"^[^0-9]*", "", str(tag or "").strip())
    parts = [int(p) for p in re.findall(r"\d+", clean)[:4]]
    return tuple(parts) if parts else (0,)


def detect_platform():
    env_p = (os.environ.get("KYOKO_PLATFORM") or "").strip().lower()
    if env_p in ("android", "windows", "linux", "colab", "web"):
        return env_p
    try:
        from kyoko.config import IN_COLAB
        if IN_COLAB:
            return "colab"
    except Exception:
        pass
    if os.environ.get("ANDROID_ROOT") or os.environ.get("ANDROID_DATA"):
        return "android"
    if getattr(sys, "frozen", False):
        if os.name == "nt":
            return "windows"
        if sys.platform.startswith("linux"):
            return "linux"
    return "web"


def _repo_root():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _is_git_checkout():
    if getattr(sys, "frozen", False):
        return False
    return os.path.isdir(os.path.join(_repo_root(), ".git")) and bool(shutil.which("git"))


def _commit_marker_path():
    return os.path.join(_repo_root(), ".kyoko_commit")


def _local_commit():
    if _is_git_checkout():
        try:
            r = subprocess.run(["git", "-C", _repo_root(), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5)
            if r.returncode == 0 and (r.stdout or "").strip():
                return r.stdout.strip().lower()
        except Exception:
            pass
    try:
        with open(_commit_marker_path(), "r", encoding="utf-8") as fh:
            return fh.read().strip().lower()
    except Exception:
        return ""


def _save_local_commit(sha):
    sha = str(sha or "").strip().lower()
    if not sha:
        return
    try:
        with open(_commit_marker_path(), "w", encoding="utf-8") as fh:
            fh.write(sha + "\n")
    except Exception:
        pass


def _asset_match(assets, plat):
    if plat == "windows":
        wanted = ("windows", ".zip", ".exe")
    elif plat == "linux":
        wanted = ("linux", ".tar.gz", ".appimage")
    elif plat == "android":
        wanted = ("android", ".apk")
    else:
        return None
    for a in assets or []:
        name = str(a.get("name") or "").lower()
        if plat == "android" and name.endswith(".apk"):
            return a
        if plat == "windows" and "windows" in name and (name.endswith(".zip") or name.endswith(".exe")):
            return a
        if plat == "linux" and "linux" in name and (name.endswith(".tar.gz") or name.endswith(".zip") or name.endswith(".appimage")):
            return a
    for a in assets or []:
        name = str(a.get("name") or "").lower()
        if any(w in name for w in wanted[1:]):
            return a
    return None


def _base_info(plat):
    frozen = bool(getattr(sys, "frozen", False))
    is_git = (plat != "colab") and _is_git_checkout()
    can_self = (plat in ("windows", "linux") and frozen) or (plat not in ("colab", "android") and not frozen)
    return {
        "ok": True,
        "current": APP_VERSION,
        "platform": plat,
        "frozen": frozen,
        "is_git": is_git,
        "can_self_update": can_self,
        "repo": GITHUB_REPO,
        "releases_url": RELEASES_URL,
    }


def check_update(force=False):
    plat = detect_platform()
    now = time.time()
    with _cache_lock:
        if not force and _cache["data"] and (now - _cache["ts"]) < CACHE_TTL_SEC:
            out = dict(_cache["data"])
            out["platform"] = plat
            return out

    info = _base_info(plat)
    hdrs = {"Accept": "application/vnd.github+json", "User-Agent": f"KYOKO/{APP_VERSION}"}
    if plat == "web" and not info["frozen"]:
        req = urllib.request.Request(COMMITS_API, headers=hdrs)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                cm = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            info.update({"ok": False, "error": f"Could not reach GitHub ({exc})", "latest": APP_VERSION, "has_update": False, "checked_at": int(now)})
            return info
        remote_sha = str(cm.get("sha") or "").strip().lower()
        local_sha = _local_commit()
        short_r = remote_sha[:7]
        short_l = local_sha[:7]
        msg = str(((cm.get("commit") or {}).get("message") or "")).strip()
        same = bool(local_sha and remote_sha and (remote_sha.startswith(local_sha) or local_sha.startswith(remote_sha)))
        has_upd = bool(remote_sha and not same)
        if not local_sha:
            try:
                rel_req = urllib.request.Request(RELEASES_API, headers=hdrs)
                with urllib.request.urlopen(rel_req, timeout=6) as rresp:
                    rel_data = json.loads(rresp.read().decode("utf-8"))
                rel_ver = str(rel_data.get("tag_name") or "").strip().lstrip("vV")
                if rel_ver and parse_version(rel_ver) <= parse_version(APP_VERSION):
                    has_upd = False
            except Exception:
                pass
        info.update({
            "latest": short_r or APP_VERSION,
            "tag": "main",
            "update_channel": "commit",
            "current_commit": short_l,
            "latest_commit": short_r,
            "latest_commit_full": remote_sha,
            "has_update": has_upd,
            "notes": msg[:2400],
            "published_at": str(((cm.get("commit") or {}).get("committer") or {}).get("date") or ""),
            "html_url": str(cm.get("html_url") or COMMITS_URL),
            "asset_name": "",
            "asset_url": "",
            "asset_size": 0,
            "checked_at": int(now),
        })
    else:
        req = urllib.request.Request(RELEASES_API, headers=hdrs)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                rel = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            info.update({
                "ok": False,
                "error": f"Could not reach GitHub Releases ({exc})",
                "latest": APP_VERSION,
                "has_update": False,
                "checked_at": int(now),
            })
            return info

        tag = str(rel.get("tag_name") or "").strip()
        latest = tag.lstrip("vV") or APP_VERSION
        asset = _asset_match(rel.get("assets") or [], plat)
        info.update({
            "latest": latest,
            "tag": tag or f"v{latest}",
            "has_update": parse_version(latest) > parse_version(APP_VERSION),
            "notes": str(rel.get("body") or "").strip()[:2400],
            "published_at": str(rel.get("published_at") or ""),
            "html_url": str(rel.get("html_url") or RELEASES_URL),
            "asset_name": str(asset.get("name") or "") if asset else "",
            "asset_url": str(asset.get("browser_download_url") or "") if asset else "",
            "asset_size": int(asset.get("size") or 0) if asset else 0,
            "checked_at": int(now),
        })
    with _cache_lock:
        _cache["ts"] = now
        _cache["data"] = dict(info)
    return info


_prog_lock = threading.Lock()
_progress = {"phase": "idle", "done": 0, "total": 0, "pct": 0, "msg": ""}


def _set_prog(phase, done=0, total=0, msg=""):
    pct = int(min(100, (done * 100) / total)) if total > 0 else (100 if phase in ("restarting", "done") else 0)
    with _prog_lock:
        _progress.update({"phase": phase, "done": int(done), "total": int(total), "pct": pct, "msg": str(msg or "")})


def get_update_progress():
    with _prog_lock:
        return {"ok": True, **dict(_progress)}


def _download_file(url, dest_path, total_hint=0):
    req = urllib.request.Request(url, headers={"User-Agent": f"KYOKO/{APP_VERSION}"})
    with urllib.request.urlopen(req, timeout=90) as resp, open(dest_path, "wb") as out:
        hdr_len = int(resp.headers.get("Content-Length") or 0)
        total = hdr_len or int(total_hint or 0)
        done = 0
        _set_prog("downloading", 0, total, "Downloading update…")
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            out.write(chunk)
            done += len(chunk)
            _set_prog("downloading", done, total, "Downloading update…")
    _set_prog("extracting", done, done or total, "Extracting files…")


def _safe_extract_zip(zf, dest_dir):
    base = os.path.realpath(dest_dir)
    for info in zf.infolist():
        if info.filename.startswith(("/", "\\")) or ".." in info.filename.replace("\\", "/").split("/"):
            raise ValueError(f"Unsafe zip member path: {info.filename}")
        target = os.path.realpath(os.path.join(base, info.filename))
        if target != base and not target.startswith(base + os.sep):
            raise ValueError(f"Zip slip blocked: {info.filename}")
    zf.extractall(dest_dir)


def _safe_extract_tar(tf, dest_dir):
    base = os.path.realpath(dest_dir)
    safe_members = []
    for m in tf.getmembers():
        if m.issym() or m.islnk() or m.isdev():
            continue
        if m.name.startswith(("/", "\\")) or ".." in m.name.replace("\\", "/").split("/"):
            raise ValueError(f"Unsafe tar member path: {m.name}")
        target = os.path.realpath(os.path.join(base, m.name))
        if target != base and not target.startswith(base + os.sep):
            raise ValueError(f"Tar slip blocked: {m.name}")
        safe_members.append(m)
    tf.extractall(dest_dir, members=safe_members)


def _find_extracted_root(extract_dir, marker):
    for root, dirs, files in os.walk(extract_dir):
        for f in files:
            if f.lower() == marker.lower():
                return root
        if len(dirs) == 1 and not files and root == extract_dir:
            continue
    return extract_dir


def _safe_before_exit(cb):
    if callable(cb):
        try:
            cb()
        except Exception:
            pass


def _apply_git_update(on_before_exit=None):
    root = _repo_root()
    stashed = False
    try:
        st = subprocess.run(["git", "-C", root, "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True, timeout=10)
        if st.returncode != 0:
            _set_prog("idle", 0, 0, "")
            return {"ok": False, "error": "Unable to inspect git status."}
        dirty_lines = [
            ln for ln in (st.stdout or "").splitlines()
            if ln.strip() and not ln.strip().endswith(".kyoko_commit")
        ]
        if dirty_lines:
            _set_prog("downloading", 0, 0, "Saving local edits to stash…")
            sp = subprocess.run(["git", "-C", root, "stash", "push", "-m", "kyoko-auto-update"], capture_output=True, text=True, timeout=20)
            if sp.returncode != 0:
                _set_prog("idle", 0, 0, "")
                return {"ok": False, "error": f"Could not save local edits before updating: {(sp.stderr or sp.stdout or 'git stash failed').strip()[:140]}"}
            stashed = "no local changes to save" not in (sp.stdout or "").lower()
        _set_prog("downloading", 0, 0, "Pulling latest commit…")
        pull = subprocess.run(["git", "-C", root, "pull", "--ff-only", "origin", "main"], capture_output=True, text=True, timeout=45)
        if pull.returncode != 0:
            pull = subprocess.run(["git", "-C", root, "pull", "--ff-only"], capture_output=True, text=True, timeout=45)
        if pull.returncode != 0:
            if stashed:
                subprocess.run(["git", "-C", root, "stash", "pop"], capture_output=True, text=True, timeout=20)
            _set_prog("idle", 0, 0, "")
            return {"ok": False, "error": f"Update failed: {(pull.stderr or pull.stdout or 'git pull failed').strip()[:160]}"}
        stash_note = ""
        if stashed:
            pop = subprocess.run(["git", "-C", root, "stash", "pop"], capture_output=True, text=True, timeout=20)
            if pop.returncode != 0:
                subprocess.run(["git", "-C", root, "reset", "--hard", "HEAD"], capture_output=True, text=True, timeout=20)
                stash_note = " Your local edits were saved in git stash."
        _save_local_commit(_local_commit())
        if "already up to date" in (pull.stdout or "").lower():
            _set_prog("done", 1, 1, "Already up to date.")
            return {"ok": True, "restarting": False, "msg": "Already up to date." + stash_note}
        _set_prog("restarting", 1, 1, "Restarting KYOKO…")
        def _reexec():
            _safe_before_exit(on_before_exit)
            try:
                os.execv(sys.executable, [sys.executable] + sys.argv)
            except Exception:
                os._exit(0)
        threading.Timer(0.8, _reexec).start()
        return {"ok": True, "restarting": True, "msg": "Updated via git pull. Restarting KYOKO…" + stash_note}
    except Exception as exc:
        if stashed:
            try: subprocess.run(["git", "-C", root, "stash", "pop"], capture_output=True, text=True, timeout=20)
            except Exception: pass
        _set_prog("idle", 0, 0, "")
        return {"ok": False, "error": f"Git update failed: {exc}"}


def _apply_source_zip_update(on_before_exit=None):
    root = _repo_root()
    skip = {".git", ".kyoko", "__pycache__", "venv", ".venv", "node_modules", ".env"}
    slim_web = detect_platform() == "web" and not getattr(sys, "frozen", False) and not _is_git_checkout()
    if slim_web: skip.update({"android", "windows", "linux"})
    status = check_update(force=True)
    ref = "main" if status.get("update_channel") == "commit" else (str(status.get("tag") or "").strip() or "main")
    label = status.get("latest_commit") or ref
    zip_url = f"https://api.github.com/repos/{GITHUB_REPO}/zipball/{ref}"
    try:
        tmp_dir = tempfile.mkdtemp(prefix="kyoko_src_upd_")
        zip_path = os.path.join(tmp_dir, "source.zip")
        _download_file(zip_url, zip_path)
        extract_dir = os.path.join(tmp_dir, "extracted")
        os.makedirs(extract_dir, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf: _safe_extract_zip(zf, extract_dir)
        entries = [os.path.join(extract_dir, d) for d in os.listdir(extract_dir) if os.path.isdir(os.path.join(extract_dir, d))]
        src_root = entries[0] if len(entries) == 1 else extract_dir
        for dirpath, dirnames, filenames in os.walk(src_root):
            dirnames[:] = [d for d in dirnames if d not in skip]
            rel = os.path.relpath(dirpath, src_root)
            dest_dir = root if rel == "." else os.path.join(root, rel)
            os.makedirs(dest_dir, exist_ok=True)
            for fname in filenames:
                if fname not in skip: shutil.copy2(os.path.join(dirpath, fname), os.path.join(dest_dir, fname))
        if slim_web:
            for unused in ("android", "windows", "linux"):
                p = os.path.join(root, unused)
                if os.path.isdir(p): shutil.rmtree(p, ignore_errors=True)
        shutil.rmtree(tmp_dir, ignore_errors=True)
        if status.get("latest_commit_full"): _save_local_commit(status["latest_commit_full"])
        _set_prog("restarting", 1, 1, "Restarting KYOKO…")
        def _reexec():
            _safe_before_exit(on_before_exit)
            try: os.execv(sys.executable, [sys.executable] + sys.argv)
            except Exception: os._exit(0)
        threading.Timer(0.8, _reexec).start()
        return {"ok": True, "restarting": True, "msg": f"Updated to {label}. Restarting KYOKO…"}
    except Exception as exc:
        _set_prog("idle", 0, 0, "")
        return {"ok": False, "error": f"Source ZIP update failed: {exc}", "open_url": status.get("html_url") or RELEASES_URL}


def apply_update(asset_url="", asset_name="", on_before_exit=None):
    _set_prog("idle", 0, 0, "")
    plat = detect_platform()
    if plat == "colab":
        return {"ok": False, "manual": True, "open_url": RELEASES_URL, "error": "In-app updates are disabled in Google Colab."}

    if not getattr(sys, "frozen", False) and plat != "android":
        return _apply_git_update(on_before_exit) if _is_git_checkout() else _apply_source_zip_update(on_before_exit)

    if not asset_url:
        status = check_update(force=True)
        asset_url = status.get("asset_url") or ""
        asset_name = status.get("asset_name") or ""
        if not asset_url:
            return {
                "ok": False,
                "manual": True,
                "open_url": status.get("html_url") or RELEASES_URL,
                "error": "No matching installer found for this platform.",
            }

    if plat == "android":
        return {"ok": True, "manual": True, "open_url": asset_url, "msg": "Opening APK download…"}

    if not getattr(sys, "frozen", False) or plat not in ("windows", "linux"):
        return {
            "ok": True,
            "manual": True,
            "open_url": asset_url,
            "msg": "Opening latest release download…",
        }

    if not asset_url.startswith(f"https://github.com/{GITHUB_REPO}/"):
        return {"ok": False, "error": "Refused untrusted update URL."}

    try:
        tmp_dir = tempfile.mkdtemp(prefix="kyoko_update_")
        archive_path = os.path.join(tmp_dir, os.path.basename(asset_name or "update.bin"))
        _download_file(asset_url, archive_path)
        extract_dir = os.path.join(tmp_dir, "extracted")
        os.makedirs(extract_dir, exist_ok=True)
        low = archive_path.lower()
        if low.endswith(".zip"):
            with zipfile.ZipFile(archive_path, "r") as zf:
                _safe_extract_zip(zf, extract_dir)
        elif low.endswith((".tar.gz", ".tgz")):
            with tarfile.open(archive_path, "r:gz") as tf:
                _safe_extract_tar(tf, extract_dir)
        else:
            return {"ok": True, "manual": True, "open_url": asset_url, "msg": "Downloaded installer — opening release page…"}

        exe_path = os.path.abspath(sys.executable)
        app_dir = os.path.dirname(exe_path)
        exe_name = os.path.basename(exe_path)
        src_dir = _find_extracted_root(extract_dir, exe_name)
        pid = os.getpid()

        if plat == "windows":
            bat = os.path.join(tmp_dir, "apply_update.bat")
            with open(bat, "w", encoding="utf-8") as fh:
                fh.write(
                    "@echo off\n"
                    f"set PID={pid}\n"
                    ":wait\n"
                    "tasklist /FI \"PID eq %PID%\" 2>NUL | find \"%PID%\" >NUL\n"
                    "if %ERRORLEVEL%==0 (timeout /t 1 /nobreak >NUL & goto wait)\n"
                    "taskkill /F /IM aria2c.exe >NUL 2>&1\n"
                    f'xcopy /E /Y /I "{src_dir}\\*" "{app_dir}\\" >NUL\n'
                    f'cd /d "{app_dir}"\n'
                    f'start "" "{exe_path}"\n'
                    f'rmdir /S /Q "{tmp_dir}"\n'
                )
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
            subprocess.Popen(["cmd.exe", "/c", bat], creationflags=flags, close_fds=True)
        else:
            sh = os.path.join(tmp_dir, "apply_update.sh")
            with open(sh, "w", encoding="utf-8") as fh:
                fh.write(
                    "#!/bin/sh\n"
                    f"while kill -0 {pid} 2>/dev/null; do sleep 0.5; done\n"
                    f'rm -f "{exe_path}" 2>/dev/null || true\n'
                    f'cp -rf --remove-destination "{src_dir}/." "{app_dir}/" 2>/dev/null || cp -rf "{src_dir}/." "{app_dir}/"\n'
                    f'chmod +x "{exe_path}" 2>/dev/null || true\n'
                    f'cd "{app_dir}" && nohup "{exe_path}" >/dev/null 2>&1 &\n'
                    f'rm -rf "{tmp_dir}"\n'
                )
            os.chmod(sh, 0o755)
            subprocess.Popen(["/bin/sh", sh], start_new_session=True, close_fds=True)

        _set_prog("restarting", 1, 1, "Restarting KYOKO…")

        def _finish_exit():
            _safe_before_exit(on_before_exit)
            os._exit(0)

        threading.Timer(0.8, _finish_exit).start()
        return {"ok": True, "restarting": True, "msg": "Update downloaded. Restarting KYOKO…"}
    except Exception as exc:
        _set_prog("idle", 0, 0, "")
        return {"ok": False, "error": f"Update failed: {exc}", "open_url": asset_url}
