"""Update download, verification, extraction, and apply routines (split from app/core/updater.py)."""
from app.core.updater import *
import app.core.updater as _u
from app.core.updater import (
    _SHA256_RE, _SHA_RE, _TrustedUpdateRedirectHandler, _apply_staged_changes,
    _asset_match, _bundled_commit, _current_exe_path, _download_changed_files,
    _fmt_upd_size, _friendly_net_error, _handle_remove_readonly,
    _is_git_checkout, _is_safe_rel_path, _is_trusted_update_url,
    _partition_diff_files, _repo_root, _requires_full_binary_rebuild,
    _save_local_commit,
)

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
        _save_local_commit(_u._local_commit())
        if "already up to date" in (pull.stdout or "").lower():
            _set_prog("done", 1, 1, "Already up to date.")
            return {"ok": True, "restarting": False, "msg": "Already up to date." + stash_note}
        _u._schedule_process_restart(_u.detect_platform(), on_before_exit)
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
    diff = _u._fetch_compare_diff(local_sha, remote_ref)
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
        _u._schedule_process_restart("web", on_before_exit)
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
    slim_web = _u.detect_platform() == "web" and not getattr(sys, "frozen", False) and not _is_git_checkout()
    status = check_update(force=True)
    ref = "main" if status.get("update_channel") == "commit" else (str(status.get("tag") or "").strip() or "main")
    remote_sha = str(status.get("latest_commit_full") or "").strip().lower()
    local_sha = _u._local_commit()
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
        _u._schedule_process_restart("web", on_before_exit)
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
    local_sha = _u._local_commit()
    remote_sha = str((status or {}).get("latest_commit_full") or "").strip().lower()
    if not _SHA_RE.match(local_sha) or not _SHA_RE.match(remote_sha):
        return None
    if remote_sha.startswith(local_sha) or local_sha.startswith(remote_sha):
        _set_prog("done", 1, 1, "Already up to date.")
        return {"ok": True, "restarting": False, "delta": True, "files_updated": 0, "msg": "Already up to date."}

    diff = _u._fetch_compare_diff(local_sha, remote_sha)
    if diff is None or _requires_full_binary_rebuild(diff["files"], plat=plat):
        return None

    to_fetch, to_delete = _partition_diff_files(diff["files"], lambda fn: fn.startswith("app/"))
    if len(to_fetch) > DELTA_MAX_FILES:
        return None

    bundled = _u._bundled_app_dir()
    if not bundled:
        return None

    ov_root = _u._overlay_root(plat)
    ov_app = os.path.join(ov_root, "app")
    fp = _u._binary_fingerprint()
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
        _u._schedule_process_restart(plat, on_before_exit)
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
    plat = _u.detect_platform()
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
        elif (
            (plat == "linux" and os.path.splitext(os.path.basename(low))[1] in ("", ".appimage", ".bin"))
            or (plat == "windows" and low.endswith(".exe"))
        ):
            single_file_replace = True
        else:
            return {"ok": True, "manual": True, "open_url": asset_url, "msg": "Downloaded installer — opening release page…"}

        # Clear any old app_overlay so the newly downloaded full binary starts clean
        ov_root = _u._overlay_root(plat)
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
