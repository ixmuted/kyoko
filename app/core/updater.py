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

APP_VERSION = "1.4.0"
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


def _updater_resolve_proxy():
    """Return effective proxy URL for updater requests, or raise if blocked by Privacy Kill-Switch/Anonymous Mode."""
    st = {}
    try:
        from app.core.settings import load_settings
        st = load_settings() or {}
    except Exception:
        st = {}
    anon = bool(st.get("anonymous_mode") or st.get("privacy_mask_ip"))
    ks = bool(st.get("privacy_kill_switch"))
    eff_proxy = str(st.get("proxy_url") or "").strip()
    if not eff_proxy and anon:
        eff_proxy = str(st.get("tor_socks5_proxy") or "").strip()
    if (ks or anon) and not eff_proxy:
        raise RuntimeError("Update request blocked by Privacy Kill-Switch / Anonymous Mode (no proxy configured).")
    if eff_proxy and anon and eff_proxy.lower().startswith("socks5://"):
        eff_proxy = "socks5h://" + eff_proxy[len("socks5://"):]
    return eff_proxy

def _updater_open_trusted(url, headers, timeout=30):
    """Open a trusted GitHub update URL respecting proxy/Tor and Privacy Kill-Switch."""
    eff_proxy = _updater_resolve_proxy()
    if eff_proxy:
        from app.core.security_net import open_safe_external_url
        return open_safe_external_url(url, headers=headers, timeout=timeout, proxy=eff_proxy)
    req = urllib.request.Request(url, headers=headers)
    opener = urllib.request.build_opener(_TrustedUpdateRedirectHandler())
    return opener.open(req, timeout=timeout)

def _updater_fetch_json(url, headers, timeout=10):
    """Fetch GitHub update metadata respecting KYOKO proxy/Tor and Privacy Kill-Switch."""
    eff_proxy = _updater_resolve_proxy()
    if eff_proxy:
        from app.core.security_net import open_safe_external_url
        with open_safe_external_url(url, headers=headers, timeout=timeout, proxy=eff_proxy) as resp:
            return json.loads(resp.read(2 * 1024 * 1024).decode("utf-8"))
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))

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
    try:
        data = _updater_fetch_json(url, hdrs, timeout=15)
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
        hdrs_dl = {"User-Agent": f"KYOKO/{APP_VERSION}"}
        exp_sha = str((expected_shas or {}).get(rel) or "").strip().lower()
        chunks = [] if exp_sha else None
        last_tick = 0.0
        _set_prog("downloading", max(0, idx - 1), max(1, total), f"Downloading file {idx}/{total} ({_fmt_upd_size(cum_bytes)})…", unit="files", bytes_done=cum_bytes)
        with _updater_open_trusted(url, hdrs_dl, timeout=30) as resp, open(dest, "wb") as out:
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
        if plat == "linux" and "linux" in name and not name.endswith((".sha256", ".sig", ".asc", ".txt", ".md", ".apk", ".aab", ".exe")):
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
        try:
            cm = _updater_fetch_json(COMMITS_API, hdrs, timeout=10)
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
        try:
            rel = _updater_fetch_json(RELEASES_API, hdrs, timeout=10)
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
                    cm = _updater_fetch_json(COMMITS_API, hdrs, timeout=8)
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


from app.core.updater_apply import (  # noqa: E402, F401
    _apply_git_update,
    _apply_source_zip_update,
    _download_file,
    _fetch_expected_sha256,
    _find_extracted_root,
    _safe_before_exit,
    _safe_extract_tar,
    _safe_extract_zip,
    _schedule_process_restart,
    _set_prog,
    _try_overlay_delta_update,
    _try_source_delta_update,
    _verify_sha256_file,
    _write_overlay_manifest,
    apply_update,
    get_update_progress,
)
