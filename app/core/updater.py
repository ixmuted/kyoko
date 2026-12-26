import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile

APP_VERSION = "1.2.0"
GITHUB_REPO = "ixmuted/kyoko"
RELEASES_API = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_URL = f"https://github.com/{GITHUB_REPO}/releases"
COMMITS_API = f"https://api.github.com/repos/{GITHUB_REPO}/commits/main"
COMMITS_URL = f"https://github.com/{GITHUB_REPO}/commits/main"
COMPARE_API = f"https://api.github.com/repos/{GITHUB_REPO}/compare/{{base}}...{{head}}"
RAW_FILE_URL = f"https://raw.githubusercontent.com/{GITHUB_REPO}/{{ref}}/{{path}}"
CACHE_TTL_SEC = 600
DELTA_MAX_FILES = 80
MAX_BINARY_DOWNLOAD_BYTES = 250 * 1024 * 1024
MAX_DELTA_FILE_BYTES = 10 * 1024 * 1024
MAX_EXTRACT_BYTES = 500 * 1024 * 1024
_ALLOWED_UPDATE_HOSTS = frozenset({
    "github.com",
    "api.github.com",
    "objects.githubusercontent.com",
    "raw.githubusercontent.com",
    "codeload.github.com",
})
SLIM_WEB_KEEP_TOP = frozenset({"main.py", "requirements.txt", "app", "extension"})
SLIM_WEB_PRESERVE_RUNTIME = frozenset({
    ".kyoko_commit", ".kyoko", ".venv", "venv", ".env",
    "__pycache__", "downloads", "kyoko_downloads",
})
RUNTIME_REBUILD_PATHS = frozenset({
    "windows/requirements.txt",
    "linux/requirements.txt",
    "windows/launcher.py",
    "linux/launcher.py",
    "windows/build.bat",
    "linux/build.sh",
    "pyproject.toml",
})
_SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

_cache_lock = threading.Lock()
_cache = {"ts": 0.0, "data": None}

def _is_trusted_update_url(url):
    try:
        p = urllib.parse.urlparse(str(url or ""))
        return p.scheme.lower() == "https" and (p.hostname or "").lower() in _ALLOWED_UPDATE_HOSTS
    except Exception:
        return False

class _TrustedUpdateRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, hdrs, newurl):
        resolved = urllib.parse.urljoin(req.full_url, newurl)
        if not _is_trusted_update_url(resolved):
            raise urllib.error.URLError(f"Refused redirect to untrusted update host: {resolved}")
        return super().redirect_request(req, fp, code, msg, hdrs, resolved)

def parse_version(tag):
    clean = re.sub(r"^[^0-9]*", "", str(tag or "").strip())
    parts = [int(p) for p in re.findall(r"\d+", clean)[:4]]
    return tuple(parts) if parts else (0,)

def detect_platform():
    env_p = (os.environ.get("KYOKO_PLATFORM") or "").strip().lower()
    if env_p in ("windows", "linux", "colab", "web"):
        return env_p
    try:
        from app.core.config import IN_COLAB
        if IN_COLAB:
            return "colab"
    except Exception:
        pass
    if getattr(sys, "frozen", False):
        if os.name == "nt":
            return "windows"
        if sys.platform.startswith("linux"):
            return "linux"
    return "web"

def _repo_root():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

def _current_exe_path():
    if detect_platform() == "linux" and os.environ.get("APPIMAGE"):
        return os.path.abspath(os.environ["APPIMAGE"])
    return os.path.abspath(sys.executable)

def _binary_fingerprint(exe_path=None):
    target = exe_path or _current_exe_path()
    try:
        st = os.stat(target)
        return f"{st.st_mtime_ns}:{st.st_size}"
    except OSError:
        return ""

def _overlay_root(plat=None):
    env_ov = (os.environ.get("KYOKO_APP_OVERLAY") or "").strip()
    if env_ov:
        return os.path.abspath(env_ov)
    state_dir = (os.environ.get("KYOKO_STATE_DIR") or "").strip()
    if state_dir:
        return os.path.join(os.path.abspath(state_dir), "app_overlay")
    p = plat or detect_platform()
    home = os.path.expanduser("~")
    if p == "windows" or os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local")
        return os.path.join(local_app, "Kyoko", "app_overlay")
    xdg_state = os.environ.get("XDG_STATE_HOME") or os.path.join(home, ".local", "state")
    return os.path.join(xdg_state, "kyoko", "app_overlay")

def _bundled_app_dir():
    meipass = getattr(sys, "_MEIPASS", "")
    if meipass:
        cand = os.path.join(meipass, "app")
        if os.path.isdir(cand):
            return cand
    cand = os.path.join(_repo_root(), "app")
    return cand if os.path.isdir(cand) else ""

def _bundled_commit():
    bdir = _bundled_app_dir()
    if not bdir:
        return ""
    try:
        with open(os.path.join(bdir, ".kyoko_commit"), "r", encoding="utf-8") as fh:
            return fh.read().strip().lower()
    except Exception:
        return ""

def _is_git_checkout():
    if getattr(sys, "frozen", False):
        return False
    return os.path.isdir(os.path.join(_repo_root(), ".git")) and bool(shutil.which("git"))

def _commit_marker_path():
    return os.path.join(_repo_root(), ".kyoko_commit")

def _local_commit():
    if getattr(sys, "frozen", False):
        ov_marker = os.path.join(_overlay_root(), ".kyoko_commit")
        try:
            with open(ov_marker, "r", encoding="utf-8") as fh:
                val = fh.read().strip().lower()
                if val:
                    return val
        except Exception:
            pass
        return _bundled_commit()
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

def _save_local_commit(sha, target_dir=None):
    sha = str(sha or "").strip().lower()
    if not sha:
        return
    marker = os.path.join(target_dir, ".kyoko_commit") if target_dir else _commit_marker_path()
    try:
        with open(marker, "w", encoding="utf-8") as fh:
            fh.write(sha + "\n")
    except Exception:
        pass

def _local_commit_at(root):
    if os.path.isdir(os.path.join(root, ".git")) and shutil.which("git"):
        try:
            r = subprocess.run(["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True, timeout=5)
            if r.returncode == 0 and (r.stdout or "").strip():
                return r.stdout.strip().lower()
        except Exception:
            pass
    try:
        with open(os.path.join(root, ".kyoko_commit"), "r", encoding="utf-8") as fh:
            return fh.read().strip().lower()
    except Exception:
        return ""

def _handle_remove_readonly(func, path, _exc_info):
    try:
        os.chmod(path, 0o700)
        func(path)
    except Exception:
        pass

def _is_safe_rel_path(rel_path):
    raw = str(rel_path or "").replace("\\", "/")
    if not raw or "\x00" in raw or raw.startswith("/") or re.match(r"^[A-Za-z]:", raw):
        return False
    parts = raw.split("/")
    if any(p in ("", ".", "..") for p in parts):
        return False
    return True

def _fetch_compare_diff(base_sha, head_ref):
    base = str(base_sha or "").strip().lower()
    head = str(head_ref or "").strip()
    if not _SHA_RE.match(base) or not head:
        return None
    url = COMPARE_API.format(
        base=urllib.parse.quote(base, safe=""),
        head=urllib.parse.quote(head, safe=""),
    )
    hdrs = {"Accept": "application/vnd.github+json", "User-Agent": f"KYOKO/{APP_VERSION}"}
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    if data.get("status") == "diverged":
        return None
    files = data.get("files")
    if not isinstance(files, list) or len(files) >= 250:
        return None
    commits = data.get("commits") or []
    head_sha = ""
    if commits and isinstance(commits[-1], dict):
        head_sha = str(commits[-1].get("sha") or "").strip().lower()
    return {
        "status": str(data.get("status") or ""),
        "files": files,
        "head_sha": head_sha,
        "ahead_by": int(data.get("ahead_by") or 0),
        "behind_by": int(data.get("behind_by") or 0),
    }

def _requires_full_binary_rebuild(diff_files, plat=None):
    p = str(plat or "").strip().lower()
    if p == "windows":
        watch = {x for x in RUNTIME_REBUILD_PATHS if not x.startswith("linux/")}
    elif p == "linux":
        watch = {x for x in RUNTIME_REBUILD_PATHS if not x.startswith("windows/")}
    else:
        watch = RUNTIME_REBUILD_PATHS
    for entry in diff_files or []:
        if not isinstance(entry, dict):
            continue
        for key in ("filename", "previous_filename"):
            fn = str(entry.get(key) or "").replace("\\", "/").strip()
            if fn in watch:
                return True
    return False

def _partition_diff_files(diff_files, allowed_fn):
    to_fetch = []
    to_delete = []
    seen_fetch = set()
    seen_del = set()
    for entry in diff_files or []:
        if not isinstance(entry, dict):
            continue
        st = str(entry.get("status") or "").lower()
        fn = str(entry.get("filename") or "").replace("\\", "/").strip()
        prev = str(entry.get("previous_filename") or "").replace("\\", "/").strip()
        if st == "removed":
            if fn and _is_safe_rel_path(fn) and allowed_fn(fn) and fn not in seen_del:
                seen_del.add(fn)
                to_delete.append(fn)
        elif st in ("added", "modified", "renamed", "changed"):
            if st == "renamed" and prev and _is_safe_rel_path(prev) and allowed_fn(prev) and prev != fn and prev not in seen_del:
                seen_del.add(prev)
                to_delete.append(prev)
            if fn and _is_safe_rel_path(fn) and allowed_fn(fn) and fn not in seen_fetch:
                seen_fetch.add(fn)
                to_fetch.append(fn)
    return to_fetch, to_delete

def _fmt_upd_size(n):
    b = max(0, int(n or 0))
    if b < 1024:
        return f"{b} B"
    if b < 1048576:
        return f"{b / 1024:.1f} KB"
    return f"{b / 1048576:.1f} MB"


def _download_changed_files(head_ref, rel_paths, staging_dir, expected_shas=None):
    import hashlib
    total = len(rel_paths)
    cum_bytes = 0
    _set_prog("downloading", 0, max(1, total), f"Downloading {total} updated file{'s' if total != 1 else ''}…", unit="files", bytes_done=0)
    base_real = os.path.realpath(staging_dir)
    for idx, rel in enumerate(rel_paths, 1):
        if not _is_safe_rel_path(rel):
            raise ValueError(f"Unsafe delta file path: {rel}")
        dest = os.path.realpath(os.path.join(base_real, *rel.split("/")))
        if dest != base_real and not dest.startswith(base_real + os.sep):
            raise ValueError(f"Delta path escape blocked: {rel}")
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        enc_path = "/".join(urllib.parse.quote(seg, safe="") for seg in rel.split("/"))
        url = RAW_FILE_URL.format(ref=urllib.parse.quote(str(head_ref), safe=""), path=enc_path)
        req = urllib.request.Request(url, headers={"User-Agent": f"KYOKO/{APP_VERSION}"})
        exp_sha = str((expected_shas or {}).get(rel) or "").strip().lower()
        chunks = [] if exp_sha else None
        last_tick = 0.0
        _set_prog("downloading", max(0, idx - 1), max(1, total), f"Downloading file {idx}/{total} ({_fmt_upd_size(cum_bytes)})…", unit="files", bytes_done=cum_bytes)
        opener = urllib.request.build_opener(_TrustedUpdateRedirectHandler())
        with opener.open(req, timeout=30) as resp, open(dest, "wb") as out:
            geturl = getattr(resp, "geturl", None)
            if callable(geturl):
                final_url = geturl()
                if final_url and not _is_trusted_update_url(final_url):
                    raise ValueError(f"Refused redirect to untrusted update host: {final_url}")
            written = 0
            while True:
                chunk = resp.read(65536)
                if not chunk:
                    break
                written += len(chunk)
                if written > MAX_DELTA_FILE_BYTES:
                    raise ValueError(f"Delta file exceeds size limit: {rel}")
                out.write(chunk)
                cum_bytes += len(chunk)
                if chunks is not None:
                    chunks.append(chunk)
                now = time.monotonic()
                if now - last_tick >= 0.12:
                    last_tick = now
                    _set_prog("downloading", max(0, idx - 1), max(1, total), f"Downloading file {idx}/{total} ({_fmt_upd_size(cum_bytes)})…", unit="files", bytes_done=cum_bytes)
        if exp_sha:
            raw_bytes = b"".join(chunks)
            blob_sha = hashlib.sha1(f"blob {len(raw_bytes)}\0".encode("ascii") + raw_bytes).hexdigest()
            if blob_sha != exp_sha:
                try:
                    os.unlink(dest)
                except OSError:
                    pass
                raise ValueError(f"Delta file SHA-1 mismatch for {rel}")
        _set_prog("downloading", idx, max(1, total), f"Updated {idx}/{total} files ({_fmt_upd_size(cum_bytes)})…", unit="files", bytes_done=cum_bytes)

def _apply_staged_changes(staging_dir, dest_root, fetched_paths, delete_paths):
    dest_real = os.path.realpath(dest_root)
    _set_prog("extracting", 1, 1, "Applying updated files…")
    for rel in fetched_paths:
        src = os.path.join(staging_dir, *rel.split("/"))
        dst = os.path.realpath(os.path.join(dest_real, *rel.split("/")))
        if dst != dest_real and not dst.startswith(dest_real + os.sep):
            raise ValueError(f"Destination path escape blocked: {rel}")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    for rel in delete_paths:
        if rel in fetched_paths:
            continue
        dst = os.path.realpath(os.path.join(dest_real, *rel.split("/")))
        if dst == dest_real or not dst.startswith(dest_real + os.sep):
            continue
        try:
            if os.path.isfile(dst) or os.path.islink(dst):
                os.unlink(dst)
                parent = os.path.dirname(dst)
                while parent != dest_real and parent.startswith(dest_real + os.sep):
                    try:
                        os.rmdir(parent)
                        parent = os.path.dirname(parent)
                    except OSError:
                        break
        except OSError:
            pass

def prune_non_web_files(root=None, silent=False):
    """Remove non-web/terminal/extension files when launched in --web mode from a full clone.

    Preserves main.py, requirements.txt, app/, extension/, and runtime directories/files
    (.kyoko_commit, .kyoko, .venv, venv, .env, __pycache__, downloads, kyoko_downloads).
    Saves the current git HEAD SHA into .kyoko_commit before removing .git so in-app
    slim ZIP updates continue tracking commits cleanly.
    """
    explicit_root = root is not None
    if not explicit_root:
        if getattr(sys, "frozen", False):
            return []
        if detect_platform() == "colab":
            return []
        if os.environ.get("KYOKO_NO_PRUNE") == "1":
            return []
        if "unittest" in sys.modules or "pytest" in sys.modules:
            return []
        base = _repo_root()
    else:
        base = os.path.abspath(str(root))

    if not (os.path.isfile(os.path.join(base, "main.py")) and os.path.isdir(os.path.join(base, "app"))):
        return []

    keep = SLIM_WEB_KEEP_TOP | SLIM_WEB_PRESERVE_RUNTIME
    entries = []
    try:
        entries = sorted(os.listdir(base))
    except OSError:
        return []

    to_remove = [name for name in entries if name not in keep]
    if not to_remove:
        return []

    # Persist commit SHA before deleting .git so slim ZIP updater still tracks exact commit
    sha = _local_commit_at(base)
    if sha:
        try:
            with open(os.path.join(base, ".kyoko_commit"), "w", encoding="utf-8") as fh:
                fh.write(sha + "\n")
        except Exception:
            pass

    removed = []
    for name in to_remove:
        target = os.path.join(base, name)
        try:
            if os.path.islink(target) or os.path.isfile(target):
                os.unlink(target)
                removed.append(name)
            elif os.path.isdir(target):
                shutil.rmtree(target, onerror=_handle_remove_readonly)
                removed.append(name)
        except Exception:
            continue

    if removed and not silent:
        print(
            "[KYOKO] Slim web mode: removed platform/dev files not needed for web, terminal, or extension.",
            flush=True,
        )
    return removed

def _asset_match(assets, plat):
    if plat == "windows":
        wanted = ("windows", ".zip", ".exe")
    elif plat == "linux":
        wanted = ("linux", ".tar.gz", ".appimage")
    else:
        return None
    for a in assets or []:
        name = str(a.get("name") or "").lower()
        if plat == "windows" and "windows" in name and (name.endswith(".zip") or name.endswith(".exe")):
            return a
        if plat == "linux" and "linux" in name and (name.endswith(".tar.gz") or name.endswith(".zip") or name.endswith(".appimage")):
            return a
    excluded = ("web-slim", "android", ".apk", "linux" if plat == "windows" else "windows")
    for a in assets or []:
        name = str(a.get("name") or "").lower()
        if any(ex in name for ex in excluded):
            continue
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

def _friendly_net_error(exc):
    raw = str(exc or "").lower()
    if "timed out" in raw or "timeout" in raw:
        return "GitHub request timed out — please try again."
    if any(k in raw for k in ("getaddrinfo", "name or service", "nodename", "temporary failure", "network is unreachable", "urlopen error", "connection refused", "connection reset", "dns")):
        return "No internet connection — cannot check for updates right now."
    return "Could not reach GitHub right now — please try again."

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
    if (plat == "web" and not info["frozen"]) or plat == "colab":
        req = urllib.request.Request(COMMITS_API, headers=hdrs)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                cm = json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            info.update({"ok": False, "error": _friendly_net_error(exc), "latest": APP_VERSION, "has_update": False, "checked_at": int(now)})
            return info
        remote_sha = str(cm.get("sha") or "").strip().lower()
        local_sha = _local_commit()
        valid_local = bool(_SHA_RE.match(local_sha))
        short_r = remote_sha[:7]
        short_l = local_sha[:7] if valid_local else ""
        msg = str(((cm.get("commit") or {}).get("message") or "")).strip()
        same = bool(valid_local and _SHA_RE.match(remote_sha) and (remote_sha.startswith(local_sha) or local_sha.startswith(remote_sha)))
        has_upd = bool(remote_sha and not same)
        delta_count = 0
        if has_upd and valid_local:
            try:
                diff = _fetch_compare_diff(local_sha, remote_sha)
                if diff is not None:
                    to_fetch, to_delete = _partition_diff_files(
                        diff["files"],
                        lambda fn: fn.startswith(("app/", "extension/")) or fn in ("main.py", "requirements.txt"),
                    )
                    delta_count = len(to_fetch) + len(to_delete)
                    if delta_count == 0:
                        has_upd = False
            except Exception:
                pass
        info.update({
            "latest": short_r or APP_VERSION,
            "tag": "main",
            "update_channel": "commit",
            "update_mode": "git" if info["is_git"] else ("delta" if valid_local else "full"),
            "delta_files": delta_count,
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
            "asset_sha256": "",
            "asset_sha256_url": "",
            "colab_cmd": "!git -C /content/kyoko pull --ff-only" if plat == "colab" else "",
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
                "error": _friendly_net_error(exc),
                "latest": APP_VERSION,
                "has_update": False,
                "checked_at": int(now),
            })
            return info

        tag = str(rel.get("tag_name") or "").strip()
        latest = tag.lstrip("vV") or APP_VERSION
        assets = rel.get("assets") or []
        asset = _asset_match(assets, plat)
        asset_sha256 = ""
        asset_sha256_url = ""
        if asset:
            raw_digest = str(asset.get("digest") or "").strip().lower()
            if raw_digest.startswith("sha256:") and _SHA256_RE.match(raw_digest[7:]):
                asset_sha256 = raw_digest[7:]
            else:
                want_sum = str(asset.get("name") or "").lower() + ".sha256"
                for ca in assets:
                    if str(ca.get("name") or "").lower() == want_sum:
                        asset_sha256_url = str(ca.get("browser_download_url") or "")
                        break
        rel_has_upd = (parse_version(latest) > parse_version(APP_VERSION)) and bool(asset)
        info.update({
            "latest": latest,
            "tag": tag or f"v{latest}",
            "update_mode": "full",
            "has_update": rel_has_upd,
            "notes": str(rel.get("body") or "").strip()[:2400],
            "published_at": str(rel.get("published_at") or ""),
            "html_url": str(rel.get("html_url") or RELEASES_URL),
            "asset_name": str(asset.get("name") or "") if asset else "",
            "asset_url": str(asset.get("browser_download_url") or "") if asset else "",
            "asset_size": int(asset.get("size") or 0) if asset else 0,
            "asset_sha256": asset_sha256,
            "asset_sha256_url": asset_sha256_url,
            "checked_at": int(now),
        })

        # On frozen Windows/Linux builds with a recorded build/overlay commit, check if a
        # changed-files-only app/ overlay delta update is available.
        if info["frozen"] and plat in ("windows", "linux"):
            local_sha = _local_commit()
            if _SHA_RE.match(local_sha):
                try:
                    cm_req = urllib.request.Request(COMMITS_API, headers=hdrs)
                    with urllib.request.urlopen(cm_req, timeout=8) as cm_resp:
                        cm = json.loads(cm_resp.read().decode("utf-8"))
                    remote_sha = str(cm.get("sha") or "").strip().lower()
                    same = bool(remote_sha and (remote_sha.startswith(local_sha) or local_sha.startswith(remote_sha)))
                    if remote_sha and not same:
                        diff = _fetch_compare_diff(local_sha, remote_sha)
                        if diff is not None and not _requires_full_binary_rebuild(diff["files"], plat=plat):
                            to_fetch, to_delete = _partition_diff_files(
                                diff["files"],
                                lambda fn: fn.startswith("app/"),
                            )
                            total_delta = len(to_fetch) + len(to_delete)
                            if total_delta == 0:
                                info["has_update"] = False
                            elif 0 < len(to_fetch) <= DELTA_MAX_FILES or (len(to_fetch) == 0 and len(to_delete) > 0):
                                info.update({
                                    "update_mode": "delta",
                                    "delta_files": total_delta,
                                    "current_commit": local_sha[:7],
                                    "latest_commit": remote_sha[:7],
                                    "latest_commit_full": remote_sha,
                                    "has_update": True,
                                })
                                if not rel_has_upd:
                                    cm_msg = str(((cm.get("commit") or {}).get("message") or "")).strip()
                                    if cm_msg:
                                        info["notes"] = cm_msg[:2400]
                except Exception:
                    pass
    with _cache_lock:
        _cache["ts"] = now
        _cache["data"] = dict(info)
    return info

_prog_lock = threading.Lock()
_progress = {"phase": "idle", "done": 0, "total": 0, "pct": 0, "unit": "bytes", "bytes_done": 0, "msg": ""}

def _set_prog(phase, done=0, total=0, msg="", unit="bytes", bytes_done=None):
    pct = int(min(100, (done * 100) / total)) if total > 0 else (100 if phase in ("restarting", "done") else 0)
    b_done = int(bytes_done) if bytes_done is not None else (0 if unit == "files" else int(done))
    with _prog_lock:
        _progress.update({
            "phase": phase,
            "done": int(done),
            "total": int(total),
            "pct": pct,
            "unit": str(unit or "bytes"),
            "bytes_done": b_done,
            "msg": str(msg or ""),
        })

def get_update_progress():
    with _prog_lock:
        return {"ok": True, **dict(_progress)}

def _download_file(url, dest_path, total_hint=0, max_bytes=MAX_BINARY_DOWNLOAD_BYTES):
    if not _is_trusted_update_url(url):
        raise ValueError("Refused untrusted update download URL.")
    opener = urllib.request.build_opener(_TrustedUpdateRedirectHandler())
    req = urllib.request.Request(url, headers={"User-Agent": f"KYOKO/{APP_VERSION}"})
    with opener.open(req, timeout=90) as resp, open(dest_path, "wb") as out:
        raw_hdr_len = resp.headers.get("Content-Length") if getattr(resp, "headers", None) else None
        try:
            hdr_len = int(raw_hdr_len or 0)
        except (ValueError, TypeError):
            hdr_len = 0
        if hdr_len > max_bytes:
            raise ValueError("Update download exceeds maximum allowed size.")
        total = max(0, hdr_len or int(total_hint or 0))
        done = 0
        last_tick = 0.0
        _set_prog("downloading", 0, total, "Downloading update…", unit="bytes", bytes_done=0)
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            done += len(chunk)
            if done > max_bytes:
                raise ValueError("Update download exceeded maximum allowed size.")
            out.write(chunk)
            now = time.monotonic()
            if now - last_tick >= 0.12 or (total > 0 and done >= total):
                last_tick = now
                _set_prog("downloading", done, total, f"Downloading {_fmt_upd_size(done)}…", unit="bytes", bytes_done=done)
    _set_prog("extracting", done, done or total, "Extracting files…", unit="bytes", bytes_done=done)

def _verify_sha256_file(path, expected_hex):
    want = str(expected_hex or "").strip().lower()
    if not _SHA256_RE.match(want):
        return False
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower() == want

def _fetch_expected_sha256(status):
    digest = str((status or {}).get("asset_sha256") or "").strip().lower()
    if _SHA256_RE.match(digest):
        return digest
    sum_url = str((status or {}).get("asset_sha256_url") or "").strip()
    if not sum_url or not _is_trusted_update_url(sum_url):
        return ""
    try:
        opener = urllib.request.build_opener(_TrustedUpdateRedirectHandler())
        req = urllib.request.Request(sum_url, headers={"User-Agent": f"KYOKO/{APP_VERSION}"})
        with opener.open(req, timeout=15) as resp:
            text = resp.read(4096).decode("utf-8", errors="ignore").strip()
        m = re.search(r"\b([0-9a-fA-F]{64})\b", text)
        return m.group(1).lower() if m else ""
    except Exception:
        return ""

def _safe_extract_zip(zf, dest_dir, max_total_bytes=MAX_EXTRACT_BYTES):
    base = os.path.realpath(dest_dir)
    total_size = 0
    safe_members = []
    for info in zf.infolist():
        mode = (info.external_attr >> 16) & 0o170000
        if mode == 0o120000:
            continue
        name = info.filename
        if "\x00" in name or name.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", name):
            raise ValueError(f"Unsafe zip member path: {name}")
        if ".." in name.replace("\\", "/").split("/"):
            raise ValueError(f"Unsafe zip member path: {name}")
        target = os.path.realpath(os.path.join(base, name))
        if target != base and not target.startswith(base + os.sep):
            raise ValueError(f"Zip slip blocked: {name}")
        total_size += max(0, int(info.file_size or 0))
        if total_size > max_total_bytes:
            raise ValueError("Update archive exceeds maximum extracted size limit.")
        safe_members.append(info)
    for info in safe_members:
        zf.extract(info, dest_dir)

def _safe_extract_tar(tf, dest_dir, max_total_bytes=MAX_EXTRACT_BYTES):
    base = os.path.realpath(dest_dir)
    total_size = 0
    safe_members = []
    for m in tf.getmembers():
        if m.issym() or m.islnk() or m.isdev() or m.isfifo():
            continue
        name = m.name
        if "\x00" in name or name.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", name):
            raise ValueError(f"Unsafe tar member path: {name}")
        if ".." in name.replace("\\", "/").split("/"):
            raise ValueError(f"Unsafe tar member path: {name}")
        target = os.path.realpath(os.path.join(base, name))
        if target != base and not target.startswith(base + os.sep):
            raise ValueError(f"Tar slip blocked: {name}")
        total_size += max(0, int(m.size or 0))
        if total_size > max_total_bytes:
            raise ValueError("Update archive exceeds maximum extracted size limit.")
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

def _schedule_process_restart(plat, on_before_exit=None):
    _set_prog("restarting", 1, 1, "Restarting KYOKO…")
    if getattr(sys, "frozen", False) and plat == "windows":
        exe_path = _current_exe_path()
        app_dir = os.path.dirname(exe_path)
        pid = str(os.getpid())
        tmp_dir = tempfile.mkdtemp(prefix="kyoko_restart_")
        bat = os.path.join(tmp_dir, "restart_kyoko.bat")
        with open(bat, "w", encoding="utf-8") as fh:
            fh.write(
                "@echo off\n"
                ":wait\n"
                'tasklist /FI "PID eq %KYOKO_PID%" 2>NUL | find "%KYOKO_PID%" >NUL\n'
                "if %ERRORLEVEL%==0 (timeout /t 1 /nobreak >NUL & goto wait)\n"
                'cd /d "%KYOKO_APP_DIR%"\n'
                'start "" "%KYOKO_EXE_PATH%"\n'
                'rmdir /S /Q "%KYOKO_TMP_DIR%"\n'
            )
        env = dict(os.environ)
        env["KYOKO_PID"] = pid
        env["KYOKO_APP_DIR"] = app_dir
        env["KYOKO_EXE_PATH"] = exe_path
        env["KYOKO_TMP_DIR"] = tmp_dir
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
        subprocess.Popen(["cmd.exe", "/c", bat], env=env, creationflags=flags, close_fds=True)

        def _finish_win():
            _safe_before_exit(on_before_exit)
            os._exit(0)

        threading.Timer(0.8, _finish_win).start()
        return

    def _reexec():
        _safe_before_exit(on_before_exit)
        try:
            exe = _current_exe_path() if getattr(sys, "frozen", False) else sys.executable
            argv = [exe] + sys.argv[1:] if getattr(sys, "frozen", False) else [sys.executable] + sys.argv
            os.execv(exe, argv)
        except Exception:
            os._exit(0)

    threading.Timer(0.8, _reexec).start()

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
                stash_note = " Local edits had conflicts during stash pop; please inspect `git status` and `git stash list`."
        _save_local_commit(_local_commit())
        if "already up to date" in (pull.stdout or "").lower():
            _set_prog("done", 1, 1, "Already up to date.")
            return {"ok": True, "restarting": False, "msg": "Already up to date." + stash_note}
        _schedule_process_restart(detect_platform(), on_before_exit)
        return {"ok": True, "restarting": True, "msg": "Updated via git pull. Restarting KYOKO…" + stash_note}
    except Exception as exc:
        if stashed:
            try: subprocess.run(["git", "-C", root, "stash", "pop"], capture_output=True, text=True, timeout=20)
            except Exception: pass
        _set_prog("idle", 0, 0, "")
        return {"ok": False, "error": f"Git update failed: {exc}"}

def _try_source_delta_update(root, local_sha, remote_ref, slim_web, label, on_before_exit=None):
    """Attempt changed-files-only update for Slim Web / non-git source installs.

    Returns a result dict if delta update handled the update (or confirmed no relevant
    files changed), or None to fall back to the full source ZIP.
    """
    skip = {".git", ".kyoko", "__pycache__", "venv", ".venv", "node_modules", ".env"}
    diff = _fetch_compare_diff(local_sha, remote_ref)
    if diff is None:
        return None

    def _allowed(fn):
        top = fn.split("/", 1)[0]
        if top in skip:
            return False
        if slim_web and top not in SLIM_WEB_KEEP_TOP:
            return False
        return True

    to_fetch, to_delete = _partition_diff_files(diff["files"], _allowed)
    if len(to_fetch) > DELTA_MAX_FILES:
        return None

    final_sha = diff.get("head_sha") or (remote_ref if _SHA_RE.match(str(remote_ref or "")) else "")
    if not to_fetch and not to_delete:
        if final_sha:
            _save_local_commit(final_sha, target_dir=root)
        _set_prog("done", 1, 1, "Already up to date.")
        return {
            "ok": True,
            "restarting": False,
            "delta": True,
            "files_updated": 0,
            "msg": "Already up to date (no web files changed).",
        }

    tmp_dir = tempfile.mkdtemp(prefix="kyoko_delta_")
    try:
        if to_fetch:
            exp_shas = {
                str(e.get("filename") or "").replace("\\", "/").strip(): str(e.get("sha") or "").strip().lower()
                for e in (diff.get("files") or [])
                if isinstance(e, dict) and e.get("sha")
            }
            _download_changed_files(final_sha or remote_ref, to_fetch, tmp_dir, expected_shas=exp_shas)
        _apply_staged_changes(tmp_dir, root, to_fetch, to_delete)
        if final_sha:
            _save_local_commit(final_sha, target_dir=root)
        _schedule_process_restart("web", on_before_exit)
        n = len(to_fetch) + len(to_delete)
        ext_updated = any(p.startswith("extension/") for p in (to_fetch + to_delete))
        ext_note = " Reload KYOKO in chrome://extensions to apply extension updates." if ext_updated else ""
        return {
            "ok": True,
            "restarting": True,
            "delta": True,
            "files_updated": n,
            "extension_updated": ext_updated,
            "msg": f"Updated {n} changed file{'s' if n != 1 else ''} ({label}). Restarting KYOKO…{ext_note}",
        }
    except Exception:
        return None
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

def _apply_source_zip_update(on_before_exit=None):
    root = _repo_root()
    root_real = os.path.realpath(root)
    skip = {".git", ".kyoko", "__pycache__", "venv", ".venv", "node_modules", ".env"}
    slim_web = detect_platform() == "web" and not getattr(sys, "frozen", False) and not _is_git_checkout()
    status = check_update(force=True)
    ref = "main" if status.get("update_channel") == "commit" else (str(status.get("tag") or "").strip() or "main")
    remote_sha = str(status.get("latest_commit_full") or "").strip().lower()
    local_sha = _local_commit()
    label = status.get("latest_commit") or ref

    if _SHA_RE.match(local_sha) and _SHA_RE.match(remote_sha) and (remote_sha.startswith(local_sha) or local_sha.startswith(remote_sha)):
        _set_prog("done", 1, 1, "Already up to date.")
        return {"ok": True, "restarting": False, "delta": True, "files_updated": 0, "msg": "Already up to date."}

    if _SHA_RE.match(local_sha):
        delta_res = _try_source_delta_update(
            root,
            local_sha,
            remote_sha or ref,
            slim_web=slim_web,
            label=label,
            on_before_exit=on_before_exit,
        )
        if delta_res is not None:
            return delta_res

    zip_url = f"https://api.github.com/repos/{GITHUB_REPO}/zipball/{urllib.parse.quote(ref, safe='')}"
    tmp_dir = None
    try:
        tmp_dir = tempfile.mkdtemp(prefix="kyoko_src_upd_")
        zip_path = os.path.join(tmp_dir, "source.zip")
        _download_file(zip_url, zip_path)
        extract_dir = os.path.join(tmp_dir, "extracted")
        os.makedirs(extract_dir, exist_ok=True)
        with zipfile.ZipFile(zip_path, "r") as zf:
            _safe_extract_zip(zf, extract_dir)
        entries = [os.path.join(extract_dir, d) for d in os.listdir(extract_dir) if os.path.isdir(os.path.join(extract_dir, d))]
        src_root = entries[0] if len(entries) == 1 else extract_dir
        for dirpath, dirnames, filenames in os.walk(src_root, followlinks=False):
            rel = os.path.relpath(dirpath, src_root)
            if rel == ".":
                if slim_web:
                    dirnames[:] = [d for d in dirnames if d in SLIM_WEB_KEEP_TOP and d not in skip and not os.path.islink(os.path.join(dirpath, d))]
                else:
                    dirnames[:] = [d for d in dirnames if d not in skip and not os.path.islink(os.path.join(dirpath, d))]
            else:
                dirnames[:] = [d for d in dirnames if d not in skip and not os.path.islink(os.path.join(dirpath, d))]
            dest_dir = root_real if rel == "." else os.path.realpath(os.path.join(root_real, rel))
            if dest_dir != root_real and not dest_dir.startswith(root_real + os.sep):
                raise ValueError(f"Update destination escape blocked: {rel}")
            os.makedirs(dest_dir, exist_ok=True)
            for fname in filenames:
                if rel == "." and slim_web and fname not in SLIM_WEB_KEEP_TOP:
                    continue
                if fname not in skip:
                    src_f = os.path.join(dirpath, fname)
                    if os.path.islink(src_f):
                        continue
                    dst_f = os.path.realpath(os.path.join(dest_dir, fname))
                    if dst_f != root_real and not dst_f.startswith(root_real + os.sep):
                        raise ValueError(f"Update file escape blocked: {fname}")
                    shutil.copy2(src_f, dst_f)
        if slim_web:
            prune_non_web_files(root=root, silent=True)
        if status.get("latest_commit_full"):
            _save_local_commit(status["latest_commit_full"])
        _schedule_process_restart("web", on_before_exit)
        return {"ok": True, "restarting": True, "delta": False, "msg": f"Updated to {label}. Restarting KYOKO…"}
    except Exception as exc:
        _set_prog("idle", 0, 0, "")
        return {"ok": False, "error": f"Source ZIP update failed: {exc}", "open_url": status.get("html_url") or RELEASES_URL}
    finally:
        if tmp_dir:
            shutil.rmtree(tmp_dir, ignore_errors=True)


def _write_overlay_manifest(ov_root, commit_sha=""):
    """Write SHA-256 manifest of all files under ov_root/app for fail-closed launcher verification."""
    ov_app = os.path.join(ov_root, "app")
    ov_real = os.path.realpath(ov_root)
    files = {}
    for root, dirs, names in os.walk(ov_app):
        dirs[:] = [d for d in sorted(dirs) if d != "__pycache__" and not os.path.islink(os.path.join(root, d))]
        for name in sorted(names):
            fp = os.path.join(root, name)
            if os.path.islink(fp) or not os.path.isfile(fp):
                continue
            if os.path.commonpath([ov_real, os.path.realpath(fp)]) != ov_real:
                continue
            rel = os.path.relpath(fp, ov_root).replace("\\", "/")
            h = hashlib.sha256()
            with open(fp, "rb") as rf:
                for chunk in iter(lambda: rf.read(65536), b""):
                    h.update(chunk)
            files[rel] = h.hexdigest().lower()
    payload = {"version": 1, "commit": str(commit_sha or ""), "files": files}
    manifest_path = os.path.join(ov_root, "overlay_manifest.json")
    tmp_path = manifest_path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, sort_keys=True)
    try:
        os.chmod(tmp_path, 0o600)
    except OSError:
        pass
    os.replace(tmp_path, manifest_path)
    return manifest_path

def _try_overlay_delta_update(plat, status, on_before_exit=None):
    """Apply changed-files-only app/ overlay update for frozen Windows/Linux binaries.

    Returns a result dict if handled via overlay delta, or None to fall back to a
    full binary download (e.g., when native dependencies or launcher files changed).
    """
    local_sha = _local_commit()
    remote_sha = str((status or {}).get("latest_commit_full") or "").strip().lower()
    if not _SHA_RE.match(local_sha) or not _SHA_RE.match(remote_sha):
        return None
    if remote_sha.startswith(local_sha) or local_sha.startswith(remote_sha):
        _set_prog("done", 1, 1, "Already up to date.")
        return {"ok": True, "restarting": False, "delta": True, "files_updated": 0, "msg": "Already up to date."}

    diff = _fetch_compare_diff(local_sha, remote_sha)
    if diff is None or _requires_full_binary_rebuild(diff["files"], plat=plat):
        return None

    to_fetch, to_delete = _partition_diff_files(diff["files"], lambda fn: fn.startswith("app/"))
    if len(to_fetch) > DELTA_MAX_FILES:
        return None

    bundled = _bundled_app_dir()
    if not bundled:
        return None

    ov_root = _overlay_root(plat)
    ov_app = os.path.join(ov_root, "app")
    fp = _binary_fingerprint()
    final_sha = diff.get("head_sha") or remote_sha

    if not to_fetch and not to_delete:
        if os.path.isdir(ov_app):
            _save_local_commit(final_sha, target_dir=ov_root)
        _set_prog("done", 1, 1, "Already up to date.")
        return {
            "ok": True,
            "restarting": False,
            "delta": True,
            "files_updated": 0,
            "msg": "Already up to date (no app files changed).",
        }

    tmp_dir = tempfile.mkdtemp(prefix="kyoko_ov_delta_")
    try:
        if to_fetch:
            exp_shas = {
                str(e.get("filename") or "").replace("\\", "/").strip(): str(e.get("sha") or "").strip().lower()
                for e in (diff.get("files") or [])
                if isinstance(e, dict) and e.get("sha")
            }
            _download_changed_files(final_sha, to_fetch, tmp_dir, expected_shas=exp_shas)
        os.makedirs(ov_root, exist_ok=True)
        # Seed overlay from bundled app/ on first delta update (or if binary changed)
        need_seed = not os.path.isfile(os.path.join(ov_app, "__init__.py"))
        fp_path = os.path.join(ov_root, ".kyoko_base_bin")
        if not need_seed and fp:
            try:
                with open(fp_path, "r", encoding="utf-8") as fh:
                    old_fp = fh.read().strip()
                if old_fp and old_fp != fp:
                    need_seed = True
            except OSError:
                need_seed = True
        if need_seed:
            if os.path.isdir(ov_app):
                shutil.rmtree(ov_app, onerror=_handle_remove_readonly)
            shutil.copytree(bundled, ov_app)
        _apply_staged_changes(tmp_dir, ov_root, to_fetch, to_delete)
        _write_overlay_manifest(ov_root, final_sha)
        _save_local_commit(final_sha, target_dir=ov_root)
        if fp:
            try:
                with open(fp_path, "w", encoding="utf-8") as fh:
                    fh.write(fp + "\n")
            except OSError:
                pass
        _schedule_process_restart(plat, on_before_exit)
        n = len(to_fetch) + len(to_delete)
        return {
            "ok": True,
            "restarting": True,
            "delta": True,
            "files_updated": n,
            "msg": f"Updated {n} changed file{'s' if n != 1 else ''} ({final_sha[:7]}). Restarting KYOKO…",
        }
    except Exception:
        return None
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

def apply_update(asset_url="", asset_name="", on_before_exit=None):
    _set_prog("idle", 0, 0, "")
    plat = detect_platform()
    if plat == "colab":
        return {"ok": False, "manual": True, "open_url": COMMITS_URL, "colab_cmd": "!git -C /content/kyoko pull --ff-only", "error": "In-app updates are disabled in Google Colab. Run !git -C /content/kyoko pull --ff-only or restart your runtime."}

    if not getattr(sys, "frozen", False) and plat != "android":
        return _apply_git_update(on_before_exit) if _is_git_checkout() else _apply_source_zip_update(on_before_exit)

    if asset_url and not asset_url.startswith(f"https://github.com/{GITHUB_REPO}/"):
        return {"ok": False, "error": "Refused untrusted update URL."}

    status = None
    if plat in ("windows", "linux") and getattr(sys, "frozen", False):
        status = check_update(force=True)
        if status.get("update_mode") == "delta":
            delta_res = _try_overlay_delta_update(plat, status, on_before_exit=on_before_exit)
            if delta_res is not None:
                return delta_res

    if not asset_url:
        status = status or check_update(force=True)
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
        expected_sha256 = _fetch_expected_sha256(status)
        if not expected_sha256:
            shutil.rmtree(tmp_dir, ignore_errors=True)
            _set_prog("idle", 0, 0, "")
            return {"ok": False, "error": "Update refused: missing SHA-256 checksum for this release asset.", "open_url": asset_url}
        if not _verify_sha256_file(archive_path, expected_sha256):
            shutil.rmtree(tmp_dir, ignore_errors=True)
            _set_prog("idle", 0, 0, "")
            return {"ok": False, "error": "Update checksum (SHA-256) verification failed.", "open_url": asset_url}
        extract_dir = os.path.join(tmp_dir, "extracted")
        os.makedirs(extract_dir, exist_ok=True)
        low = archive_path.lower()
        single_file_replace = False
        if low.endswith(".zip"):
            with zipfile.ZipFile(archive_path, "r") as zf:
                _safe_extract_zip(zf, extract_dir)
        elif low.endswith((".tar.gz", ".tgz")):
            with tarfile.open(archive_path, "r:gz") as tf:
                _safe_extract_tar(tf, extract_dir)
        elif (plat == "linux" and low.endswith(".appimage")) or (plat == "windows" and low.endswith(".exe")):
            single_file_replace = True
        else:
            return {"ok": True, "manual": True, "open_url": asset_url, "msg": "Downloaded installer — opening release page…"}

        # Clear any old app_overlay so the newly downloaded full binary starts clean
        ov_root = _overlay_root(plat)
        if os.path.isdir(ov_root):
            shutil.rmtree(ov_root, onerror=_handle_remove_readonly)

        exe_path = _current_exe_path()
        app_dir = os.path.dirname(exe_path)
        exe_name = os.path.basename(exe_path)
        src_dir = _find_extracted_root(extract_dir, exe_name) if not single_file_replace else tmp_dir
        pid = os.getpid()

        if plat == "windows":
            bat = os.path.join(tmp_dir, "apply_update.bat")
            win_copy = (
                'copy /Y "%KYOKO_ARCHIVE_PATH%" "%KYOKO_EXE_PATH%" >NUL\n'
                if single_file_replace
                else 'xcopy /E /Y /I "%KYOKO_SRC_DIR%\\*" "%KYOKO_APP_DIR%\\" >NUL\n'
            )
            with open(bat, "w", encoding="utf-8") as fh:
                fh.write(
                    "@echo off\n"
                    ":wait\n"
                    'tasklist /FI "PID eq %KYOKO_PID%" 2>NUL | find "%KYOKO_PID%" >NUL\n'
                    "if %ERRORLEVEL%==0 (timeout /t 1 /nobreak >NUL & goto wait)\n"
                    "taskkill /F /IM aria2c.exe >NUL 2>&1\n"
                    + win_copy
                    + 'cd /d "%KYOKO_APP_DIR%"\n'
                    + 'start "" "%KYOKO_EXE_PATH%"\n'
                    + 'rmdir /S /Q "%KYOKO_TMP_DIR%"\n'
                )
            env = dict(os.environ)
            env["KYOKO_PID"] = str(pid)
            env["KYOKO_APP_DIR"] = app_dir
            env["KYOKO_EXE_PATH"] = exe_path
            env["KYOKO_ARCHIVE_PATH"] = archive_path
            env["KYOKO_SRC_DIR"] = src_dir
            env["KYOKO_TMP_DIR"] = tmp_dir
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
            subprocess.Popen(["cmd.exe", "/c", bat], env=env, creationflags=flags, close_fds=True)
        else:
            sh = os.path.join(tmp_dir, "apply_update.sh")
            q_exe = shlex.quote(exe_path)
            q_app = shlex.quote(app_dir)
            q_arc = shlex.quote(archive_path)
            q_src = shlex.quote(src_dir)
            q_tmp = shlex.quote(tmp_dir)
            lin_copy = (
                f"cp -f {q_arc} {q_exe}\n"
                if single_file_replace
                else f"cp -rf --remove-destination {q_src}/. {q_app}/ 2>/dev/null || cp -rf {q_src}/. {q_app}/\n"
            )
            with open(sh, "w", encoding="utf-8") as fh:
                fh.write(
                    "#!/bin/sh\n"
                    f"while kill -0 {int(pid)} 2>/dev/null; do sleep 0.5; done\n"
                    f"rm -f {q_exe} 2>/dev/null || true\n"
                    + lin_copy
                    + f"chmod +x {q_exe} 2>/dev/null || true\n"
                    + f"cd {q_app} && nohup {q_exe} >/dev/null 2>&1 &\n"
                    + f"rm -rf {q_tmp}\n"
                )
            os.chmod(sh, 0o700)
            subprocess.Popen(["/bin/sh", sh], start_new_session=True, close_fds=True)

        _set_prog("restarting", 1, 1, "Restarting KYOKO…")

        def _finish_exit():
            _safe_before_exit(on_before_exit)
            os._exit(0)

        threading.Timer(0.8, _finish_exit).start()
        return {"ok": True, "restarting": True, "delta": False, "msg": "Update downloaded. Restarting KYOKO…"}
    except Exception as exc:
        _set_prog("idle", 0, 0, "")
        return {"ok": False, "error": f"Update failed: {exc}", "open_url": asset_url}
