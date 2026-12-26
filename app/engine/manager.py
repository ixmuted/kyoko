import os
import re
import math
import json
import time
import uuid
import shutil
import base64
import hashlib
import zipfile
import threading
import subprocess
import urllib.parse
import urllib.request
import http.client
import urllib.error
import xml.etree.ElementTree as ET
from collections import deque, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from pathlib import Path
from app.core.security import (
    scan_path_security, create_safe_zip, get_crypto,
    encrypt_e2ee_vault, decrypt_e2ee_vault,
    validate_safe_external_url, open_safe_external_url, panic_wipe_traces,
)
from app.core.config import (
    DEFAULT_SETTINGS, DEFAULT_SHORTCUTS, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
    IN_COLAB, CONFIG, colab_drive, fmt_bytes, sanitize_filename,
    get_free_space, is_drive_mounted, find_free_port,
    parse_batch_text_inputs, canonical_uri_key, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from app.core.guards import (
    MAX_BATCH_FILES,
    MAX_CUSTOM_SEARCH_URLS,
    MAX_TORRENT_FILE_BYTES,
    MAX_UPLOAD_BYTES,
    atomic_write_json,
    filter_tracker_urls,
    filter_web_seeds,
    has_symlink_component,
    is_safe_http_url,
    is_within_dir,
    sanitize_display_name,
    strip_control_chars,
)
from app.engine.helpers import (
    ENGINE_RESTART_KEYS,
    SERVER_RESTART_KEYS,
    _regex_or_words,
    _plain_query,
    effective_proxy_url,
    redact_proxy_url,
)

_MAX_RSS_SEEN = 2000
_MAX_RSS_FEEDS = 100
_SECRET_FILENAMES = frozenset({"auth_token", "settings.json", ".kyoko_aes256.key", "rsa_2048_private.pem", "rsa_2048_public.pem"})
_SECRET_SUFFIXES = (".pem", ".key", ".p12", ".pfx")

_WIN_RESERVED_NAMES = frozenset({
    "CON", "PRN", "AUX", "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
})


def _chmod_private(path):
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def _is_blocked_system_dir(path):
    """Return True if canonical path points inside a protected OS/credential directory."""
    if not path:
        return True
    real = os.path.realpath(os.path.abspath(os.path.expanduser(str(path))))
    if os.name == "nt":
        low = real.lower()
        sys_root = os.path.realpath(os.environ.get("SystemRoot") or r"C:\Windows").lower()
        pf = os.path.realpath(os.environ.get("ProgramFiles") or r"C:\Program Files").lower()
        pf86 = os.path.realpath(os.environ.get("ProgramFiles(x86)") or r"C:\Program Files (x86)").lower()
        pdata = os.path.realpath(os.environ.get("ProgramData") or r"C:\ProgramData").lower()
        for base in (sys_root, pf, pf86, pdata):
            if low == base or low.startswith(base + os.sep):
                return True
        return False
    home_ssh = os.path.realpath(os.path.join(os.path.expanduser("~"), ".ssh"))
    blocked = ("/proc", "/sys", "/dev", "/etc", "/root", "/boot", home_ssh)
    for b in blocked:
        try:
            if os.path.commonpath([b, real]) == b:
                return True
        except ValueError:
            continue
    return False


def _is_unsafe_clear_dir(real_dir, state_real=""):
    """Reject filesystem roots, home dir, OS system dirs, or anything overlapping STATE_DIR."""
    if not real_dir:
        return True
    if real_dir == os.path.dirname(real_dir):
        return True
    try:
        home_real = os.path.realpath(str(Path.home()))
        if real_dir == home_real:
            return True
    except Exception:
        pass
    if state_real:
        try:
            if os.path.commonpath([real_dir, state_real]) in (real_dir, state_real):
                return True
        except ValueError:
            pass
    if _is_blocked_system_dir(real_dir):
        return True
    return False


def _is_strict_child(path, parent_dir):
    """Return True iff realpath(path) is strictly inside realpath(parent_dir)."""
    if not path or not parent_dir:
        return False
    try:
        real_parent = os.path.realpath(os.path.abspath(str(parent_dir)))
        real_path = os.path.realpath(os.path.abspath(str(path)))
        return real_path != real_parent and os.path.commonpath([real_parent, real_path]) == real_parent
    except Exception:
        return False


def _is_safe_torrent_store_path(path):
    """Return True only if path is a non-symlink file strictly inside STATE_DIR/{created,created_torrents,torrents}."""
    if not path or os.path.islink(path):
        return False
    state_real = os.path.realpath(CONFIG["STATE_DIR"])
    for sub in ("created", "created_torrents", "torrents"):
        base = os.path.realpath(os.path.join(state_real, sub))
        if _is_strict_child(path, base):
            return True
    return False


def _is_state_secret_or_dotfile(path, root_dirs=None):
    """Return True if path resolves inside STATE_DIR, is a secret file, or contains hidden dot-segments."""
    if not path:
        return True
    real_p = os.path.realpath(path)
    state_real = os.path.realpath(CONFIG["STATE_DIR"])
    if is_within_dir(real_p, state_real):
        return True
    base = os.path.basename(real_p).lower()
    if base in _SECRET_FILENAMES or base.endswith(_SECRET_SUFFIXES):
        return True
    for r in (root_dirs or ()):
        if not r:
            continue
        rr = os.path.realpath(r)
        if is_within_dir(real_p, rr):
            try:
                rel = os.path.relpath(real_p, rr)
                if rel != "." and any(part.startswith(".") for part in rel.split(os.sep)):
                    return True
            except ValueError:
                pass
    return False


def _validate_category_name(raw):
    cs = str(raw if raw is not None else "").strip()
    if not cs:
        return "Default", None
    if len(cs) > 32 or "/" in cs or "\\" in cs or ".." in cs or any(ord(ch) < 32 for ch in cs):
        return "", "Category names cannot contain slashes, '..' or control characters (max 32 chars)."
    return cs, None


def _redact_settings_for_view(settings):
    out = dict(settings or {})
    if out.get("proxy_url"):
        out["proxy_url"] = redact_proxy_url(out["proxy_url"])
    if out.get("tor_socks5_proxy"):
        out["tor_socks5_proxy"] = redact_proxy_url(out["tor_socks5_proxy"])
    return out


def _sanitize_imported_records(records, is_upload=False):
    """Strip unsafe or traversal paths from imported history/upload records."""
    clean = []
    state_real = os.path.realpath(CONFIG["STATE_DIR"])
    for item in (records or []):
        if not isinstance(item, dict):
            continue
        rec = dict(item)
        tp = rec.get("torrent_path")
        if tp and not _is_safe_torrent_store_path(str(tp)):
            rec["torrent_path"] = ""
        for pkey in ("save_path", "source_path"):
            pv = rec.get(pkey)
            if not pv:
                continue
            ps = str(pv)
            if os.path.islink(ps):
                rec[pkey] = ""
                continue
            real_pv = os.path.realpath(ps)
            up_real = os.path.realpath(CONFIG.get("UPLOADS_DIR") or os.path.join(state_real, "uploads"))
            if (is_within_dir(real_pv, state_real) and not is_within_dir(real_pv, up_real)) or _is_blocked_system_dir(real_pv):
                rec[pkey] = ""
        clean.append(rec)
    return clean


def _parse_batch_inputs_safe(raw_text, allow_local_paths=False):
    """Delegate to parse_batch_text_inputs while rejecting local filesystem .torrent paths for API callers."""
    if not raw_text:
        return [], []
    if allow_local_paths:
        return parse_batch_text_inputs(raw_text)
    # Filter out any local file paths before calling parse_batch_text_inputs so files are never read off disk.
    raw_chunks = re.split(
        r"[\r\n]+|,(?=\s*(?:magnet:|https?://|[A-Fa-f0-9]{40}\b|[A-Za-z2-7]{32}\b|[A-Fa-f0-9]{64}\b))",
        raw_text or "",
    )
    allowed_tokens = []
    blocked = []
    for chunk in raw_chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
        if chunk.lower().startswith(("magnet:?", "http://", "https://")):
            allowed_tokens.append(chunk)
        else:
            for sub in re.split(r"[\s,]+", chunk):
                sub = sub.strip().strip('"').strip("'")
                if not sub:
                    continue
                if (
                    re.fullmatch(r"[A-Fa-f0-9]{40}", sub)
                    or re.fullmatch(r"[A-Za-z2-7]{32}", sub)
                    or re.fullmatch(r"[A-Fa-f0-9]{64}", sub)
                ):
                    allowed_tokens.append(sub)
                else:
                    blocked.append(sub[:48])
    valid, invalid = parse_batch_text_inputs("\n".join(allowed_tokens)) if allowed_tokens else ([], [])
    return valid, blocked + invalid


def _make_torrent_job_dir(base_dir, label, job_id):
    """Create a human-readable, collision-safe folder name for a torrent download."""
    os.makedirs(base_dir, exist_ok=True)
    raw = str(label or "").strip()
    if raw.lower().startswith("magnet:?"):
        raw = ""
    cleaned = re.sub(r'[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069<>:"/\\|?*]+', " ", raw)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" .")
    if len(cleaned) > 96:
        cleaned = cleaned[:96].rstrip(" .")
    if not cleaned or cleaned.upper() in _WIN_RESERVED_NAMES or cleaned in (".", ".."):
        cleaned = f"Torrent_{job_id}"
    candidate = os.path.join(base_dir, cleaned)
    if not os.path.exists(candidate):
        return candidate
    for idx in range(2, 1000):
        alt = os.path.join(base_dir, f"{cleaned} ({idx})")
        if not os.path.exists(alt):
            return alt
    return os.path.join(base_dir, f"{cleaned}_{job_id}")


def _harden_downloaded_files(job_dir):
    """Neutralize downloaded files so they cannot auto-execute on the host OS."""
    if not job_dir or not os.path.isdir(job_dir):
        return
    base_real = os.path.realpath(job_dir)
    for root, dirs, files in os.walk(base_real, followlinks=False):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root, d))]
        for fn in files:
            fp = os.path.join(root, fn)
            if os.path.islink(fp):
                continue
            try:
                if os.name == "nt":
                    ads = fp + ":Zone.Identifier"
                    with open(ads, "w", encoding="ascii", errors="ignore") as zf:
                        zf.write("[ZoneTransfer]\r\nZoneId=3\r\n")
                else:
                    mode = os.stat(fp, follow_symlinks=False).st_mode
                    safe_mode = mode & ~0o111
                    if safe_mode != mode:
                        os.chmod(fp, safe_mode)
            except OSError:
                pass


class SettingsQueueMixin:
    def _persist_queue(self, force=False):
        if self.settings.get("ephemeral_mode", False):
            return
        now = time.time()
        if not force and (now - self._last_queue_save) < 4.0:
            return
        self._last_queue_save = now
        try:
            os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
            with self.lock:
                data = []
                for j in self.jobs.values():
                    data.append({
                        "id": j["id"],
                        "source_uri": j.get("source_uri") or "",
                        "torrent_path": j.get("torrent_path") or "",
                        "dedupe_key": j.get("dedupe_key") or "",
                        "job_dir": j.get("job_dir") or "",
                        "owns_job_dir": bool(j.get("owns_job_dir", False)),
                        "name": j.get("name") or "",
                        "category": j.get("category") or "Default",
                        "tags": list(j.get("tags") or []),
                        "status": j.get("status") or "queued",
                        "done_bytes": int(j.get("done_bytes") or 0),
                        "total_bytes": int(j.get("total_bytes") or 0),
                        "pct": float(j.get("pct") or 0.0),
                        "manual_seed_override": bool(j.get("manual_seed_override", False)),
                        "malware_detected": bool(j.get("malware_detected", False)),
                        "malware_reason": str(j.get("malware_reason") or ""),
                        "dl_limit": j.get("dl_limit") or "0",
                        "ul_limit": j.get("ul_limit") or "0",
                        "sequential": bool(j.get("sequential", False)),
                        "drive_path": j.get("drive_path"),
                        "zip_path": j.get("zip_path"),
                        "created_at": j.get("created_at", now),
                    })
            atomic_write_json(CONFIG["QUEUE_FILE"], data)
            _chmod_private(CONFIG["QUEUE_FILE"])
        except Exception:
            pass

    def _restore_queue(self):
        if self.settings.get("ephemeral_mode", False):
            return
        if not os.path.isfile(CONFIG["QUEUE_FILE"]):
            return
        try:
            with open(CONFIG["QUEUE_FILE"], "r", encoding="utf-8") as fh:
                saved = json.load(fh)
            if not isinstance(saved, list):
                return
        except Exception:
            return

        from app.engine.helpers import check_proxy_kill_switch, curated_trackers_csv
        ks_err = check_proxy_kill_switch(self.settings)
        https_only = bool(self.settings.get("https_trackers_only", False))
        work_real = os.path.realpath(CONFIG["WORK_DIR"])

        for rec in saved:
            if not isinstance(rec, dict):
                continue
            jid = str(rec.get("id") or uuid.uuid4().hex[:8])
            owns_dir = bool(rec.get("owns_job_dir", False))
            raw_jdir = rec.get("job_dir") or os.path.join(CONFIG["WORK_DIR"], f"job_{jid}")
            if os.path.islink(raw_jdir) or not _is_strict_child(raw_jdir, work_real):
                if owns_dir:
                    jdir = os.path.join(CONFIG["WORK_DIR"], f"job_{re.sub(r'[^a-zA-Z0-9_-]', '', jid) or uuid.uuid4().hex[:8]}")
                else:
                    continue
            else:
                jdir = raw_jdir
            st = rec.get("status", "complete")
            src_uri = str(rec.get("source_uri") or "")
            torrent_path = str(rec.get("torrent_path") or "")
            has_torrent_file = bool(torrent_path and os.path.isfile(torrent_path) and _is_safe_torrent_store_path(torrent_path))
            if not has_torrent_file:
                torrent_path = ""
            cat = rec.get("category") or "Default"
            tags = list(rec.get("tags") or [])

            if st == "complete":
                continue
            elif st in ("resolving", "downloading", "queued", "paused") and (src_uri or has_torrent_file):
                os.makedirs(jdir, exist_ok=True)
                opts = {"dir": jdir, "bt-tracker": curated_trackers_csv(self.trackers_csv, https_only=https_only)}
                if rec.get("sequential"):
                    opts["bt-prioritize-piece"] = "head=5M,tail=5M"
                if rec.get("dl_limit") and rec["dl_limit"] != "0":
                    opts["max-download-limit"] = rec["dl_limit"]
                _eff_ul = rec.get("ul_limit") if (rec.get("ul_limit") and rec["ul_limit"] != "0") else self._effective_download_ul_limit(rec)
                if _eff_ul and _eff_ul != "0":
                    opts["max-upload-limit"] = _eff_ul
                force_paused = (st == "paused") or bool(ks_err) or bool(rec.get("malware_detected", False))
                if force_paused:
                    opts["pause"] = "true"
                try:
                    if src_uri:
                        if src_uri.lower().startswith(("http://", "https://")):
                            ok_u, clean_u, _ = validate_safe_external_url(src_uri)
                            if not ok_u:
                                continue
                            src_uri = clean_u
                        gid = self.engine.rpc("aria2.addUri", [[src_uri], opts])
                    else:
                        with open(torrent_path, "rb") as _tf:
                            b64 = base64.b64encode(_tf.read(MAX_TORRENT_FILE_BYTES)).decode("ascii")
                        gid = self.engine.rpc("aria2.addTorrent", [b64, [], opts])
                except Exception:
                    continue
                saved_done = max(0, int(rec.get("done_bytes") or 0))
                saved_tot = max(0, int(rec.get("total_bytes") or 0))
                saved_pct = max(0.0, min(100.0, float(rec.get("pct") or 0.0)))
                mw_flag = bool(rec.get("malware_detected", False))
                mw_reason = str(rec.get("malware_reason") or "")
                with self.lock:
                    self.jobs[jid] = {
                        "id": jid,
                        "gid": gid,
                        "source_uri": src_uri,
                        "torrent_path": torrent_path,
                        "dedupe_key": rec.get("dedupe_key") or f"restored:{jid}",
                        "job_dir": jdir,
                        "owns_job_dir": owns_dir,
                        "name": sanitize_display_name(rec.get("name") or "Restored Torrent"),
                        "category": cat,
                        "tags": tags,
                        "status": "paused" if force_paused else "resolving",
                        "done_bytes": saved_done,
                        "total_bytes": saved_tot,
                        "pct": saved_pct,
                        "dl_speed": 0,
                        "ul_speed": 0,
                        "dl_limit": rec.get("dl_limit", "0"),
                        "ul_limit": rec.get("ul_limit", "0"),
                        "sequential": bool(rec.get("sequential", False)),
                        "manual_seed_override": bool(rec.get("manual_seed_override", False)),
                        "malware_detected": mw_flag,
                        "malware_reason": mw_reason,
                        "peers": 0,
                        "seeders": 0,
                        "ratio": 0.0,
                        "eta": None,
                        "indeterminate": not force_paused and saved_tot <= 0,
                        "disk_checked": False,
                        "files": [],
                        "zip_path": None,
                        "zip_just_ready": False,
                        "drive_path": None,
                        "note": (mw_reason if mw_flag else (ks_err.get("error") if ks_err and st != "paused" else "Resuming from saved session...")),
                        "note_level": "err" if (mw_flag or (ks_err and st != "paused")) else "info",
                        "io_cancel": threading.Event(),
                        "created_at": rec.get("created_at", time.time()),
                    }

    def _effective_download_ul_limit(self, job=None):
        if job is not None:
            dk = str(job.get("dedupe_key") or "")
            if dk.startswith("seed:") or bool(job.get("manual_seed_override")) or str(job.get("category") or "").lower() == "uploads" or str(job.get("status") or "").lower() in ("seeding", "complete"):
                return str(job.get("ul_limit") or "0")
            custom_ul = str(job.get("ul_limit") or "0").strip().upper()
            if custom_ul and custom_ul != "0":
                return custom_ul
        return str(self.settings.get("dl_ul_limit", "64K") or "0").strip().upper() or "0"

    def _apply_download_ul_limits(self):
        targets = []
        with self.lock:
            for j in self.jobs.values():
                gid = j.get("gid")
                if not gid:
                    continue
                st = str(j.get("status") or "").lower()
                dk = str(j.get("dedupe_key") or "")
                if st in ("resolving", "downloading", "queued", "paused") and not dk.startswith("seed:") and not j.get("manual_seed_override"):
                    targets.append((gid, self._effective_download_ul_limit(j)))
        for gid, ul_val in targets:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {"max-upload-limit": ul_val}])
            except Exception:
                pass

    def _apply_active_speed_limits(self):
        dl = self.settings["alt_dl_limit"] if self.alt_speed_enabled else self.settings["dl_limit"]
        ul = self.settings["alt_ul_limit"] if self.alt_speed_enabled else self.settings["ul_limit"]
        try:
            self.engine.rpc("aria2.changeGlobalOption", [{
                "max-overall-download-limit": str(dl or "0"),
                "max-overall-upload-limit": str(ul or "0"),
            }])
        except Exception:
            pass
        self._apply_download_ul_limits()

    @staticmethod
    def _parse_strict_int(val, lo, hi, label):
        if isinstance(val, bool) or val is None:
            raise ValueError(f"Enter a whole number between {lo} and {hi} for {label}.")
        if isinstance(val, int):
            num = val
        elif isinstance(val, float):
            if not math.isfinite(val) or not val.is_integer():
                raise ValueError(f"Enter a whole number between {lo} and {hi} for {label}.")
            num = int(val)
        else:
            raw = str(val).strip()
            if not re.fullmatch(r"-?\d+", raw):
                raise ValueError(f"Enter a whole number between {lo} and {hi} for {label}.")
            num = int(raw)
        if num < lo or num > hi:
            raise ValueError(f"Enter a value between {lo} and {hi} for {label}.")
        return num

    @staticmethod
    def _validate_proxy_url(raw, label):
        val = str(raw if raw is not None else "").strip()
        if not val:
            return ""
        if any(ch.isspace() for ch in val):
            raise ValueError(f"Invalid {label}: spaces are not allowed.")
        parsed = urllib.parse.urlparse(val)
        if parsed.scheme.lower() not in ("http", "https", "socks4", "socks4a", "socks5", "socks5h"):
            raise ValueError(f"Invalid {label}: use http://, https://, or socks5://host:port.")
        if not parsed.hostname:
            raise ValueError(f"Invalid {label}: missing host name.")
        try:
            port = parsed.port
        except ValueError:
            raise ValueError(f"Invalid {label}: port must be between 1 and 65535.")
        if port is not None and not (1 <= port <= 65535):
            raise ValueError(f"Invalid {label}: port must be between 1 and 65535.")
        return val

    def update_settings(self, patch):
        """Validate, persist, and live-apply settings from /settings."""
        if not isinstance(patch, dict):
            return {"ok": False, "error": "Invalid settings payload."}

        import ipaddress
        restart_needed = False
        with self.lock:
            s = dict(self.settings)

            if "download_dir" in patch:
                raw_dir = str(patch["download_dir"] if patch["download_dir"] is not None else "").strip()
                if not raw_dir or any(c in raw_dir for c in ("\x00", "\r", "\n")):
                    return {"ok": False, "error": "Download folder cannot be empty."}
                if not re.match(r"^(/|~|[A-Za-z]:[\\/]|\\\\)", raw_dir):
                    return {"ok": False, "error": "Enter a valid folder path (for example /path/to/downloads or C:\\Downloads)."}
                check_part = re.sub(r"^[A-Za-z]:", "", raw_dir)
                if re.search(r'[<>"|?*]', check_part):
                    return {"ok": False, "error": "Download folder contains invalid path characters."}
                expanded_dir = os.path.abspath(os.path.expanduser(raw_dir))
                real_dir = os.path.realpath(expanded_dir)
                state_real = os.path.realpath(CONFIG["STATE_DIR"]) if CONFIG.get("STATE_DIR") else ""
                if os.path.islink(expanded_dir) or _is_unsafe_clear_dir(real_dir, state_real):
                    return {"ok": False, "error": "Download folder cannot be a root, home, app state, or system directory."}
                try:
                    os.makedirs(expanded_dir, exist_ok=True)
                except OSError:
                    return {"ok": False, "error": "Could not access or create that download folder."}
                s["download_dir"] = expanded_dir
                CONFIG["WORK_DIR"] = expanded_dir
                self._last_storage_scan = 0.0

            if "max_parallel" in patch:
                try:
                    s["max_parallel"] = self._parse_strict_int(patch["max_parallel"], 1, 16, "Parallel downloads")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
                self.max_parallel = s["max_parallel"]

            from app.engine.helpers import normalize_size_limit
            for qkey, qlabel in (("max_storage_limit", "Maximum storage limit"), ("daily_data_limit", "Daily data limit")):
                if qkey in patch:
                    try:
                        s[qkey] = normalize_size_limit(patch[qkey], qlabel)
                    except ValueError as exc:
                        return {"ok": False, "error": str(exc)}
            if "min_battery_percent" in patch:
                try:
                    s["min_battery_percent"] = self._parse_strict_int(patch["min_battery_percent"], 0, 20, "Battery pause threshold")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
            if "battery_saver_on_battery" in patch:
                s["battery_saver_on_battery"] = bool(patch["battery_saver_on_battery"])
            for pkey in ("anonymous_mode", "privacy_mask_ip", "privacy_kill_switch", "disable_dht_anon", "disable_lpd_pex_anon", "doh_enabled", "ip_blocklist_enabled"):
                if pkey in patch:
                    nv = bool(patch[pkey])
                    if nv != s.get(pkey):
                        s[pkey] = nv
                        if pkey in ("anonymous_mode", "privacy_mask_ip", "disable_dht_anon", "disable_lpd_pex_anon", "ip_blocklist_enabled"):
                            restart_needed = True
            for key in ("dl_limit", "ul_limit", "dl_ul_limit", "alt_dl_limit", "alt_ul_limit"):
                if key in patch:
                    val = str(patch[key] if patch[key] is not None else "").strip().upper()
                    if not re.fullmatch(r"(0|[1-9]\d*[KM])", val):
                        return {"ok": False, "error": f"Invalid speed value for {key}: use 0, 64K, 512K, 2M, 10M."}
                    s[key] = val

            if "alt_speed_enabled" in patch:
                s["alt_speed_enabled"] = bool(patch["alt_speed_enabled"])
            if "sequential" in patch:
                s["sequential"] = bool(patch["sequential"])
            if "first_last_piece" in patch:
                s["first_last_piece"] = bool(patch["first_last_piece"])
            if "auto_recheck_missing" in patch:
                s["auto_recheck_missing"] = bool(patch["auto_recheck_missing"])
            if "auto_drive" in patch:
                s["auto_drive"] = bool(patch["auto_drive"]) if IN_COLAB else False
            if "seed_ratio" in patch:
                try:
                    raw_sr = patch["seed_ratio"]
                    if isinstance(raw_sr, bool) or raw_sr is None or str(raw_sr).strip() == "":
                        raise ValueError()
                    sr = float(raw_sr)
                    if not math.isfinite(sr) or sr < 0.0 or sr > 100.0:
                        raise ValueError()
                except (TypeError, ValueError):
                    return {"ok": False, "error": "Enter a seed ratio between 0 and 100."}
                s["seed_ratio"] = sr
                restart_needed = True
            if "seed_time" in patch:
                try:
                    s["seed_time"] = self._parse_strict_int(patch["seed_time"], 0, 525600, "Auto-stop seeding")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
                restart_needed = True
            if "bt_port" in patch:
                try:
                    new_port = self._parse_strict_int(patch["bt_port"], 1024, 65535, "BitTorrent port")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
                if new_port != s.get("bt_port"):
                    s["bt_port"] = new_port
                    restart_needed = True
            if "max_peers" in patch:
                raw_mp = str(patch["max_peers"] if patch["max_peers"] is not None else "").strip().lower()
                if raw_mp == "auto":
                    s["max_peers"] = "auto"
                else:
                    try:
                        s["max_peers"] = self._parse_strict_int(raw_mp, 10, 500, "Max peers")
                    except ValueError:
                        return {"ok": False, "error": "Max peers must be auto or a number between 10 and 500."}
            for bkey in ("enable_dht", "enable_pex", "enable_lpd", "require_crypto"):
                if bkey in patch:
                    nv = bool(patch[bkey])
                    if nv != s.get(bkey):
                        s[bkey] = nv
                        restart_needed = True
            if "proxy_url" in patch:
                try:
                    np = self._validate_proxy_url(patch["proxy_url"], "Proxy URL")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
                if np != s.get("proxy_url", ""):
                    s["proxy_url"] = np
                    restart_needed = True
            if "tor_socks5_proxy" in patch:
                try:
                    nt = self._validate_proxy_url(patch["tor_socks5_proxy"], "SOCKS5 proxy")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
                if nt != s.get("tor_socks5_proxy", ""):
                    s["tor_socks5_proxy"] = nt
                    restart_needed = True
            if "net_interface" in patch:
                ni = str(patch["net_interface"] if patch["net_interface"] is not None else "").strip()
                if ni and not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._:@-]{0,63}", ni):
                    return {"ok": False, "error": "Invalid network interface name (for example eth0, wlan0, wg0)."}
                if ni != s.get("net_interface", ""):
                    s["net_interface"] = ni
                    restart_needed = True
            if "categories" in patch and isinstance(patch["categories"], list):
                cats = []
                for c in patch["categories"]:
                    cs, cerr = _validate_category_name(c)
                    if cerr:
                        return {"ok": False, "error": cerr}
                    cats.append(cs)
                if "Default" not in cats:
                    cats.insert(0, "Default")
                s["categories"] = list(dict.fromkeys(cats))
            if "rss_feeds" in patch:
                if not isinstance(patch["rss_feeds"], list):
                    return {"ok": False, "error": "Invalid RSS feeds list."}
                clean_feeds = []
                for fitem in patch["rss_feeds"][:_MAX_RSS_FEEDS]:
                    if not isinstance(fitem, dict):
                        return {"ok": False, "error": "Invalid RSS feed entry."}
                    furl = str(fitem.get("url") or "").strip()
                    if not is_safe_http_url(furl, allow_schemes=frozenset({"http", "https"}), block_private=True):
                        return {"ok": False, "error": "RSS feed URL must be a valid public http:// or https:// URL."}
                    fcat, fcat_err = _validate_category_name(fitem.get("category", "Default"))
                    if fcat_err:
                        return {"ok": False, "error": fcat_err}
                    fpat = strip_control_chars(fitem.get("pattern", ""), max_len=200).strip()
                    if fpat:
                        try:
                            re.compile(fpat)
                        except re.error:
                            return {"ok": False, "error": "Invalid regex pattern in RSS feed."}
                    clean_feeds.append({
                        "id": re.sub(r"[^a-zA-Z0-9_-]", "", str(fitem.get("id") or ""))[:16] or uuid.uuid4().hex[:8],
                        "name": strip_control_chars(fitem.get("name") or furl, max_len=60).strip() or "Feed",
                        "url": furl,
                        "pattern": fpat,
                        "category": fcat,
                        "enabled": bool(fitem.get("enabled", True)),
                        "last_checked": int(fitem.get("last_checked") or 0),
                        "matched": max(0, int(fitem.get("matched") or 0)),
                    })
                s["rss_feeds"] = clean_feeds
            if "custom_search_urls" in patch:
                if not isinstance(patch["custom_search_urls"], list):
                    return {"ok": False, "error": "Invalid custom search URLs list."}
                clean_cs = []
                for citem in patch["custom_search_urls"][:MAX_CUSTOM_SEARCH_URLS]:
                    if not isinstance(citem, dict):
                        return {"ok": False, "error": "Invalid custom search URL entry."}
                    cu = str(citem.get("url") or "").strip()
                    cn = strip_control_chars(citem.get("name") or "", max_len=60).strip()
                    if not cn or not cu or ("{query}" not in cu and "{q}" not in cu):
                        return {"ok": False, "error": "Each custom search URL needs a name and an http(s) URL containing {query}."}
                    probe_u = cu.replace("{query}", "test").replace("{q}", "test")
                    if not is_safe_http_url(probe_u, allow_schemes=frozenset({"http", "https"}), block_private=True):
                        return {"ok": False, "error": "Custom search URL must be a valid public http:// or https:// URL."}
                    clean_cs.append({
                        "id": re.sub(r"[^a-zA-Z0-9_-]", "", str(citem.get("id") or ""))[:16] or uuid.uuid4().hex[:8],
                        "name": cn,
                        "url": cu,
                    })
                s["custom_search_urls"] = clean_cs
            if "rss_poll_minutes" in patch:
                try:
                    s["rss_poll_minutes"] = self._parse_strict_int(patch["rss_poll_minutes"], 1, 1440, "RSS check interval")
                except ValueError as exc:
                    return {"ok": False, "error": str(exc)}
            if "theme" in patch:
                if patch["theme"] not in ("dark", "light", "system"):
                    return {"ok": False, "error": "Invalid theme."}
                s["theme"] = patch["theme"]

            handled = {
                "download_dir", "max_parallel", "max_storage_limit", "daily_data_limit",
                "min_battery_percent", "battery_saver_on_battery",
                "anonymous_mode", "privacy_mask_ip", "privacy_kill_switch",
                "disable_dht_anon", "disable_lpd_pex_anon", "doh_enabled", "ip_blocklist_enabled",
                "dl_limit", "ul_limit", "dl_ul_limit", "alt_dl_limit", "alt_ul_limit",
                "alt_speed_enabled", "sequential", "first_last_piece", "auto_recheck_missing", "auto_drive",
                "seed_ratio", "seed_time", "bt_port", "max_peers",
                "enable_dht", "enable_pex", "enable_lpd", "require_crypto",
                "proxy_url", "tor_socks5_proxy", "net_interface",
                "categories", "rss_feeds", "rss_poll_minutes", "custom_search_urls", "theme",
            }
            choices = {
                "file_allocation": ("none", "prealloc", "trunc", "falloc"),
                "time_format": ("12h", "24h"),
                "card_detail_level": ("minimal", "balanced", "detailed"),
                "security_protection_level": ("off", "normal", "strict"),
                "save_device_zip_mode": ("multi_only", "always_zip", "never_zip"),
                "zip_compression_level": ("store", "fast", "balanced", "max"),
                "show_save_to_device_btn": ("auto", "always", "never"),
                "default_sort": ("added_desc", "added_asc", "name", "size", "progress"),
                "ui_font": ("editorial", "serif", "sans", "system", "app"),
                "engine_backend": ("libtorrent", "aria2", "auto"),
            }
            ranges = {
                "disk_cache_mb": (16, 256), "max_connections_per_server": (1, 16), "split_count": (1, 64),
                "bt_max_open_files": (16, 2048), "piece_retry_wait": (0, 60), "max_tries": (0, 30),
                "connect_timeout": (3, 120), "tracker_timeout": (3, 120), "lan_port": (1024, 65535),
                "search_rate_limit": (0, 100000), "api_rate_limit": (0, 1000000), "min_seeders_default": (0, 100000),
            }
            eff_backend = str(patch.get("engine_backend") if "engine_backend" in patch else s.get("engine_backend") or "libtorrent").strip().lower()
            eff_mode = str(patch.get("torrent_engine_mode") if "torrent_engine_mode" in patch else s.get("torrent_engine_mode") or "auto").strip().lower()
            eff_anon = bool(patch["anonymous_mode"]) if "anonymous_mode" in patch else bool(s.get("anonymous_mode", False))
            eff_mask = bool(patch["privacy_mask_ip"]) if "privacy_mask_ip" in patch else bool(s.get("privacy_mask_ip", False))
            eff_proxy = str(patch["proxy_url"] if "proxy_url" in patch else s.get("proxy_url", "") or "").strip()
            if eff_mode == "webtorrent" and (eff_anon or eff_mask or eff_proxy):
                return {"ok": False, "error": "WebRTC mode cannot be used with Anonymous mode, IP masking, or a Proxy URL (browsers bypass proxies for WebRTC). Disable privacy/proxy masking or use Normal/Auto mode."}
            if eff_backend == "aria2":
                _aria2_unsupported = ("enable_upnp", "enable_natpmp", "announce_to_all_trackers", "ip_blocklist_enabled")
                for _uk in _aria2_unsupported:
                    if _uk in patch and bool(patch[_uk]):
                        return {"ok": False, "error": f"{_uk.replace('_', ' ').title()} is only supported by libtorrent (not aria2c)."}
            elif eff_backend == "libtorrent":
                _lt_unsupported = (
                    "file_allocation", "max_connections_per_server", "split_count", "min_split_size",
                    "bt_request_peer_speed_limit", "max_tries", "piece_retry_wait", "tracker_timeout",
                    "optimize_concurrent_downloads", "save_metadata", "check_integrity", "allow_overwrite", "reuse_uri",
                )
                for _uk in _lt_unsupported:
                    if _uk in patch and patch[_uk] != s.get(_uk):
                        return {"ok": False, "error": f"{_uk.replace('_', ' ').title()} is only supported by aria2c (not libtorrent)."}
            for key, val in patch.items():
                if key in handled or key not in DEFAULT_SETTINGS:
                    continue
                dv = DEFAULT_SETTINGS[key]
                try:
                    if key in choices:
                        nv = str(val)
                        if nv not in choices[key]:
                            return {"ok": False, "error": f"Invalid value for {key}."}
                        if key == "security_protection_level":
                            if nv == "off":
                                s["malware_guard"] = False
                            elif nv == "strict":
                                s["malware_guard"] = True
                                s["malware_magic_scan"] = True
                            else:
                                s["malware_guard"] = True
                    elif key in ranges:
                        lo, hi = ranges[key]
                        nv = self._parse_strict_int(val, lo, hi, key.replace("_", " "))
                    elif key in ("min_split_size", "bt_request_peer_speed_limit", "alt_schedule_start", "alt_schedule_end"):
                        nv = str(val if val is not None else "").strip().upper() if key not in ("alt_schedule_start", "alt_schedule_end") else str(val if val is not None else "").strip()
                        if key.startswith("alt_schedule"):
                            m_t = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", nv)
                            if not m_t:
                                return {"ok": False, "error": "Use a valid 24-hour time (HH:MM) for schedule times."}
                            nv = f"{int(m_t.group(1)):02d}:{m_t.group(2)}"
                        elif key == "min_split_size":
                            if not re.fullmatch(r"[1-9]\d{0,3}M", nv) or not 1 <= int(nv[:-1]) <= 1024:
                                return {"ok": False, "error": "Minimum split size must be between 1M and 1024M."}
                        elif key == "bt_request_peer_speed_limit" and nv.lower() == "auto":
                            nv = "auto"
                        elif not re.fullmatch(r"[1-9]\d*[KM]", nv):
                            return {"ok": False, "error": f"Invalid size for {key}: use auto, 200K, 15M, 50M."}
                    elif key == "lan_allowed_ips":
                        raw_ips = str(val if val is not None else "").strip()
                        if not raw_ips:
                            nv = ""
                        else:
                            clean_ips = []
                            for tok in raw_ips.split(","):
                                t = tok.strip()
                                if not t:
                                    return {"ok": False, "error": "Enter comma-separated IP addresses or CIDRs (e.g. 192.168.1.0/24)."}
                                ipaddress.ip_network(t, strict=False)
                                clean_ips.append(t)
                            nv = ",".join(clean_ips)
                    elif key == "blocked_extensions":
                        raw_ext = str(val if val is not None else "").strip()
                        if not raw_ext:
                            nv = ""
                        else:
                            clean_exts = []
                            for tok in raw_ext.split(","):
                                t = tok.strip().lower()
                                if not re.fullmatch(r"\.?[a-z0-9]{1,15}", t):
                                    return {"ok": False, "error": "Flagged extensions must be comma-separated file extensions (e.g. .exe,.bat)."}
                                clean_exts.append(t if t.startswith(".") else "." + t)
                            nv = ",".join(dict.fromkeys(clean_exts))
                    elif key == "auto_cat_rules":
                        if not isinstance(val, list):
                            return {"ok": False, "error": "Invalid automatic category rules."}
                        clean_rules = []
                        for item in val:
                            if not isinstance(item, dict):
                                return {"ok": False, "error": "Invalid automatic category rule."}
                            ext_raw = str(item.get("ext") or "").strip()
                            cat_raw, cat_err = _validate_category_name(item.get("category") or "Default")
                            if cat_err:
                                return {"ok": False, "error": cat_err}
                            if not ext_raw:
                                continue
                            toks = []
                            for tok in ext_raw.split(","):
                                t = tok.strip().lstrip(".").lower()
                                if not re.fullmatch(r"[a-z0-9]{1,15}", t):
                                    return {"ok": False, "error": "Rule extensions must be comma-separated alphanumeric extensions (e.g. mkv,mp4)."}
                                toks.append(t)
                            clean_rules.append({"ext": ",".join(dict.fromkeys(toks)), "category": cat_raw})
                        nv = clean_rules
                    elif key == "user_agent":
                        raw_ua = str(val if val is not None else "")
                        if any(ord(ch) < 32 for ch in raw_ua):
                            return {"ok": False, "error": "User agent cannot contain control characters."}
                        nv = raw_ua.strip()
                        if not nv or len(nv) > 120 or not re.search(r"[A-Za-z0-9]", nv):
                            return {"ok": False, "error": "Enter a valid user agent (e.g. KYOKO/2.0)."}
                    elif isinstance(dv, bool):
                        nv = bool(val)
                    elif isinstance(dv, int):
                        nv = int(val)
                    elif isinstance(dv, float):
                        nv = float(val)
                    elif isinstance(dv, str):
                        nv = str(val if val is not None else "")
                    elif isinstance(dv, list):
                        if not isinstance(val, list):
                            continue
                        nv = val
                    else:
                        continue
                except (TypeError, ValueError) as exc:
                    return {"ok": False, "error": str(exc) or f"Invalid value for {key}."}
                if nv != s.get(key):
                    s[key] = nv
                    if key in ENGINE_RESTART_KEYS or key in SERVER_RESTART_KEYS:
                        restart_needed = True

            self.settings = s
            self.speed_limit = s["dl_limit"]
            self.ul_limit = s["ul_limit"]
            self.alt_speed_enabled = s["alt_speed_enabled"]
            self.sequential = s["sequential"]
            self.auto_drive = bool(s["auto_drive"]) if IN_COLAB else False
            save_settings(s)
        try:
            from app.engine.search import configure_search_network
            configure_search_network(s)
        except Exception:
            pass

        default_mp = "200"
        default_psl = "2M"
        mp_val = self.settings.get("max_peers", "auto")
        psl_val = str(self.settings.get("bt_request_peer_speed_limit", "auto") or "auto").strip()
        self._auto_peer_tier = None
        if str(mp_val).lower() == "auto":
            mp_str = default_mp
        else:
            try:
                mp_str = str(max(10, min(350, int(mp_val))))
            except (TypeError, ValueError):
                mp_str = default_mp
        global_opts = {
            "max-concurrent-downloads": str(self.max_parallel),
            "bt-max-peers": mp_str,
            "bt-request-peer-speed-limit": default_psl if psl_val.lower() == "auto" else psl_val.upper(),
            "all-proxy": effective_proxy_url(self.settings),
        }
        try:
            self.engine.rpc("aria2.changeGlobalOption", [global_opts])
        except Exception:
            pass
        if hasattr(self.engine, "auto_recheck_missing"):
            self.engine.auto_recheck_missing = bool(self.settings.get("auto_recheck_missing", True))
        self._apply_active_speed_limits()
        try:
            self._check_battery_power_guard(force=True)
        except Exception:
            pass
        return {"ok": True, "settings": _redact_settings_for_view(self.settings), "restart_needed": restart_needed}

    def set_max_parallel(self, count):
        return self.update_settings({"max_parallel": int(count)})

    def set_speed_limit(self, limit_str):
        return self.update_settings({"dl_limit": str(limit_str or "0")})

    def set_ul_limit(self, limit_str):
        return self.update_settings({"ul_limit": str(limit_str or "0")})

    def toggle_alt_speed(self, enabled=None):
        nxt = (not self.alt_speed_enabled) if enabled is None else bool(enabled)
        return self.update_settings({"alt_speed_enabled": nxt})

    def set_sequential(self, enabled):
        return self.update_settings({"sequential": bool(enabled)})

    def set_auto_drive(self, enabled):
        if not IN_COLAB:
            return {"ok": False, "error": "Google Drive integration is only available in Google Colab.", "synced": 0}
        enabled = bool(enabled)
        res = self.update_settings({"auto_drive": enabled})
        synced = 0
        if enabled and is_drive_mounted():
            synced = self.sync_all_unsynced()["started"]
        res["synced"] = synced
        return res

    def export_settings_json(self):
        return {"ok": True, "config": _redact_settings_for_view(self.settings)}

    def import_settings_json(self, data):
        if not isinstance(data, dict):
            return {"ok": False, "error": "Expected a JSON settings object."}
        res = self.update_settings(data)
        self._log("info", "Imported settings JSON")
        return res

    def _check_bandwidth_schedule(self):
        now = time.time()
        if (now - self._last_sched_check) < 20.0:
            return
        self._last_sched_check = now
        if not self.settings.get("alt_schedule_enabled"):
            return
        start_s = str(self.settings.get("alt_schedule_start") or "09:00")
        end_s = str(self.settings.get("alt_schedule_end") or "23:00")
        try:
            sh, sm = (int(x) for x in start_s.split(":")[:2])
            eh, em = (int(x) for x in end_s.split(":")[:2])
            lt = time.localtime()
            cur = lt.tm_hour * 60 + lt.tm_min
            s_min = sh * 60 + sm
            e_min = eh * 60 + em
            in_window = (s_min <= cur < e_min) if s_min <= e_min else (cur >= s_min or cur < e_min)
            if in_window != self.alt_speed_enabled:
                self.toggle_alt_speed(in_window)
                self._log("info", f"Bandwidth scheduler switched Alt-Speed {'ON' if in_window else 'OFF'}")
        except Exception:
            pass

    def reset_settings(self):
        fresh = reset_settings_to_defaults()
        res = self.update_settings(fresh)
        self._log("info", "Reset settings to defaults")
        return res

import os
import re
import json
import time
import uuid
import shutil
import base64
import hashlib
import zipfile
import threading
import subprocess
import urllib.parse
import urllib.request
import http.client
import urllib.error
import xml.etree.ElementTree as ET
from collections import deque, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from app.core.security import (
    scan_path_security, create_safe_zip, get_crypto,
    encrypt_e2ee_vault, decrypt_e2ee_vault,
    validate_safe_external_url, panic_wipe_traces,
)
from app.core.config import (
    DEFAULT_SETTINGS, DEFAULT_SHORTCUTS, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
    IN_COLAB, CONFIG, colab_drive, fmt_bytes, sanitize_filename,
    get_free_space, is_drive_mounted, find_free_port,
    parse_batch_text_inputs, canonical_uri_key, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from app.engine.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words, _plain_query,
)

class JobsControlMixin:
    def force_start_job(self, job_id, force_battery=False, force_malware=False):
        """Force-start a queued or paused torrent, bypassing max_parallel."""
        from app.engine.helpers import check_proxy_kill_switch
        ks_err = check_proxy_kill_switch(self.settings)
        if ks_err:
            return ks_err
        low_bat, pct, min_bat = self._low_battery_state()
        if low_bat and not force_battery:
            return {
                "ok": False,
                "needs_battery_confirm": True,
                "battery_percent": pct,
                "min_battery_percent": min_bat,
                "error": f"Low battery ({pct}% <= {min_bat}%) — confirm to start anyway.",
            }
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            if job.get("malware_detected") and not force_malware:
                _mw_reason = job.get("malware_reason") or "Suspicious or executable file detected"
                return {
                    "ok": False,
                    "needs_malware_confirm": True,
                    "malware_reason": _mw_reason,
                    "job_name": job.get("name") or job_id,
                    "error": f"Malware detected ({_mw_reason}) — confirm to start anyway.",
                }
            gid = job.get("gid")
            jname = job.get("name", job_id)
            job["force_started"] = True
            job["paused_by_battery"] = False
            if low_bat:
                job["battery_override"] = True
        if gid:
            try:
                self.engine.rpc("aria2.unpause", [gid])
                self.engine.rpc("aria2.changePosition", [gid, 0, "POS_SET"])
            except Exception as e:
                return {"ok": False, "error": str(e)}
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["status"] = "downloading"
                    self.jobs[job_id]["note"] = "Force started"
            self._log("info", f"Force started {jname}")
            self._persist_queue(force=True)
            return {"ok": True}
        return {"ok": False, "error": "No active engine handle to force start."}

    def rename_job(self, job_id, new_name):
        clean = sanitize_display_name(new_name)
        if not clean:
            return {"ok": False, "error": "Name cannot be empty."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            old = job["name"]
            job["name"] = clean
            job["custom_name"] = True
        self._log("info", f"Renamed '{old}' -> '{clean[:80]}'")
        self._persist_queue(force=True)
        return {"ok": True, "name": clean}

    def toggle_job_sequential(self, job_id, enabled=None):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            val = (not bool(job.get("sequential"))) if enabled is None else bool(enabled)
            job["sequential"] = val
            gid = job.get("gid")
        if gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {"bt-prioritize-piece": "head=2M,tail=2M" if val else ""}])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True, "sequential": val}

    def set_job_share_limits(self, job_id, seed_ratio=0.0, seed_time=0):
        try:
            ratio = max(0.0, float(seed_ratio or 0.0))
            stime = max(0, int(seed_time or 0))
        except Exception:
            return {"ok": False, "error": "Invalid share limit values."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            job["seed_ratio"] = ratio
            job["seed_time"] = stime
            gid = job.get("gid")
        if gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {
                    "seed-ratio": f"{ratio:.2f}",
                    "seed-time": str(stime),
                }])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True, "seed_ratio": ratio, "seed_time": stime}

    def recheck_job(self, job_id):
        """Re-verify local downloaded files against torrent piece hashes."""
        from app.engine.helpers import check_proxy_kill_switch, curated_trackers_csv
        ks_err = check_proxy_kill_switch(self.settings)
        if ks_err:
            return ks_err
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            if job.get("malware_detected"):
                return {"ok": False, "error": "Blocked: malware was detected in this transfer."}
            src = job.get("source_uri") or ""
            jdir = job.get("job_dir") or ""
            old_gid = job.get("gid")
            jname = job.get("name", job_id)
            job_snap = dict(job)
            if not src:
                return {"ok": False, "error": "Cannot recheck without original magnet/URI."}
        if src.lower().startswith(("http://", "https://")):
            ok_u, clean_u, err_u = validate_safe_external_url(src)
            if not ok_u:
                return {"ok": False, "error": err_u or "Blocked external URL."}
            src = clean_u
        if old_gid:
            try:
                self.engine.rpc("aria2.forceRemove", [old_gid])
                self.engine.rpc("aria2.removeDownloadResult", [old_gid])
            except Exception:
                pass
        try:
            https_only = bool(self.settings.get("https_trackers_only", False))
            opts = {
                "dir": jdir,
                "check-integrity": "true",
                "continue": "true",
                "bt-tracker": curated_trackers_csv(self.trackers_csv, https_only=https_only),
            }
            _eff_ul = self._effective_download_ul_limit(job_snap)
            if _eff_ul and _eff_ul != "0":
                opts["max-upload-limit"] = _eff_ul
            new_gid = self.engine.rpc("aria2.addUri", [[src], opts])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["gid"] = new_gid
                    self.jobs[job_id]["status"] = "downloading"
                    self.jobs[job_id]["note"] = "Verifying piece integrity..."
                    self.jobs[job_id]["note_level"] = "info"
            self._log("info", f"Started integrity recheck for {jname}")
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def move_job_location(self, job_id, new_dir):
        raw = str(new_dir or "").strip()
        if not raw or any(c in raw for c in ("\x00", "\r", "\n")):
            return {"ok": False, "error": "Destination directory is required."}
        expanded = os.path.abspath(os.path.expanduser(raw))
        if os.path.islink(expanded):
            return {"ok": False, "error": "Symlink destination is not allowed."}
        target = os.path.realpath(expanded)
        state_real = os.path.realpath(CONFIG["STATE_DIR"]) if CONFIG.get("STATE_DIR") else ""
        work_real = os.path.realpath(CONFIG["WORK_DIR"])
        if _is_unsafe_clear_dir(target, state_real) or _is_blocked_system_dir(target):
            return {"ok": False, "error": "Destination directory is protected."}
        if not is_within_dir(target, work_real):
            return {"ok": False, "error": "Destination must be inside the download workspace."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            if job["status"] not in ("complete", "paused", "error"):
                return {"ok": False, "error": "Pause or wait for completion before moving files."}
            old_dir = job.get("job_dir") or ""
            jname = job.get("name", job_id)
            if not old_dir or os.path.islink(old_dir) or not os.path.isdir(old_dir):
                return {"ok": False, "error": "Source directory does not exist on disk."}
            if not bool(job.get("owns_job_dir")) or not _is_strict_child(old_dir, work_real):
                return {"ok": False, "error": "Cannot move external or shared directory."}
        try:
            os.makedirs(target, exist_ok=True)
            dest_job_dir = os.path.join(target, os.path.basename(old_dir.rstrip(os.sep)))
            if not _is_strict_child(dest_job_dir, work_real):
                return {"ok": False, "error": "Destination escapes download workspace."}
            if os.path.realpath(dest_job_dir) == os.path.realpath(old_dir):
                return {"ok": True, "job_dir": old_dir}
            shutil.move(old_dir, dest_job_dir)
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id]["job_dir"] = dest_job_dir
                    self.jobs[job_id]["files"] = list_job_files(dest_job_dir)
                self._last_storage_scan = 0.0
            self._log("info", f"Moved {jname} to {dest_job_dir}")
            self._persist_queue(force=True)
            return {"ok": True, "job_dir": dest_job_dir}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def set_job_limits(self, job_id, dl_limit="0", ul_limit="0"):
        dl = str(dl_limit or "0").strip().upper()
        ul = str(ul_limit or "0").strip().upper()
        if not re.fullmatch(r"(0|\d+[KM])", dl) or not re.fullmatch(r"(0|\d+[KM])", ul):
            return {"ok": False, "error": "Use 0, 512K, 2M, 10M, etc."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            gid = job.get("gid")
            job["dl_limit"] = dl
            job["ul_limit"] = ul
        if gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {
                    "max-download-limit": dl,
                    "max-upload-limit": ul,
                }])
            except Exception as e:
                return {"ok": False, "error": str(e)}
        self._persist_queue(force=True)
        return {"ok": True, "dl_limit": dl, "ul_limit": ul}

    def set_job_meta(self, job_id, category=None, tags=None, sequential=None):
        if category is not None:
            clean_cat, cat_err = _validate_category_name(category)
            if cat_err:
                return {"ok": False, "error": cat_err}
        else:
            clean_cat = None
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            gid = job.get("gid")
            if clean_cat is not None:
                job["category"] = clean_cat
                if clean_cat not in self.settings["categories"]:
                    self.settings["categories"].append(clean_cat)
                    save_settings(self.settings)
            if tags is not None:
                if isinstance(tags, str):
                    tags = [t.strip() for t in tags.split(",") if t.strip()]
                job["tags"] = list(dict.fromkeys(str(t).strip() for t in tags if str(t).strip()))
            if sequential is not None:
                job["sequential"] = bool(sequential)
        if sequential is not None and gid:
            try:
                self.engine.rpc("aria2.changeOption", [gid, {
                    "bt-prioritize-piece": "head=5M,tail=5M" if sequential else "",
                }])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True}

    def add_trackers(self, job_id, trackers_text):
        if isinstance(trackers_text, (list, tuple)):
            trackers_text = "\n".join(str(x) for x in trackers_text)
        raw_tr = [ln.strip() for ln in re.split(r"[\r\n,\s]+", trackers_text or "") if ln.strip()]
        new_tr = filter_tracker_urls(raw_tr)
        if bool(self.settings.get("https_trackers_only", False)):
            new_tr = [u for u in new_tr if u.lower().startswith("https://")]
        if not new_tr:
            return {"ok": False, "error": "No valid public tracker URLs provided."}
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("gid"):
                return {"ok": False, "error": "Active torrent required."}
            gid = job["gid"]
            base_tr = list(self.trackers)
        if bool(self.settings.get("https_trackers_only", False)):
            base_tr = [u for u in base_tr if str(u).lower().startswith("https://")]
        merged = ",".join(filter_tracker_urls(base_tr + new_tr))
        try:
            self.engine.rpc("aria2.changeOption", [gid, {"bt-tracker": merged}])
            return {"ok": True, "added": len(new_tr)}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def move_job(self, job_id, direction):
        with self.lock:
            keys = list(self.jobs.keys())
            if job_id not in keys:
                return {"ok": False}
            idx = keys.index(job_id)
            gid = self.jobs[job_id].get("gid")
            if direction == "up" and idx > 0:
                keys[idx - 1], keys[idx] = keys[idx], keys[idx - 1]
                self.jobs = OrderedDict((k, self.jobs[k]) for k in keys)
                delta = -1
            elif direction == "down" and idx < len(keys) - 1:
                keys[idx + 1], keys[idx] = keys[idx], keys[idx + 1]
                self.jobs = OrderedDict((k, self.jobs[k]) for k in keys)
                delta = 1
            else:
                return {"ok": True}
        if gid:
            try:
                self.engine.rpc("aria2.changePosition", [gid, delta, "POS_CUR"])
            except Exception:
                pass
        self._persist_queue(force=True)
        return {"ok": True}

    def force_reannounce_job(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("gid"):
                return {"ok": False, "error": "No active transfer handle."}
            gid = job["gid"]
        if hasattr(self.engine, "force_reannounce"):
            ok = bool(self.engine.force_reannounce(gid))
            if ok:
                self._log("info", f"Force reannounce sent for {job.get('name', job_id)}")
            return {"ok": ok, "error": None if ok else "Could not reannounce."}
        return {"ok": False, "error": "Force reannounce requires libtorrent engine."}

    def toggle_super_seeding(self, job_id, enabled=None):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("gid"):
                return {"ok": False, "error": "No active transfer handle."}
            gid = job["gid"]
            nxt = (not bool(job.get("super_seeding"))) if enabled is None else bool(enabled)
        if hasattr(self.engine, "set_super_seeding"):
            ok = bool(self.engine.set_super_seeding(gid, nxt))
            if ok:
                with self.lock:
                    if job_id in self.jobs:
                        self.jobs[job_id]["super_seeding"] = nxt
                self._log("info", f"Super-seeding {'ON' if nxt else 'OFF'} for {job.get('name', job_id)}")
            return {"ok": ok, "super_seeding": nxt, "error": None if ok else "Could not update super-seeding."}
        return {"ok": False, "error": "Super-seeding requires libtorrent engine."}

    def toggle_job_seed(self, job_id, enable=None):
        from app.engine.helpers import toggle_job_seed
        return toggle_job_seed(self, job_id, enable=enable)

    def get_engine_stats(self):
        if hasattr(self.engine, "get_session_stats"):
            return {"ok": True, "stats": self.engine.get_session_stats()}
        return {"ok": True, "stats": {"engine": getattr(self.engine, "name", "aria2"), "handles": len(self.jobs)}}

import os
import time
import uuid
import shutil
import base64
import hashlib
import threading

from app.core.config import (
    CONFIG,
    parse_batch_text_inputs,
    has_real_payload_files,
    load_history,
)
from app.engine.helpers import extract_magnet_trackers
from app.engine.helpers import (
    check_proxy_kill_switch,
    collect_history_dedupe_map,
    curated_trackers_csv,
    upgrade_magnet_metadata_async,
)

class JobsBatchMixin:
    def _wake_monitor(self):
        ev = getattr(self, "_wake_event", None)
        if ev is not None:
            ev.set()

    def _curated_trackers(self, extra=None, limit=32):
        return curated_trackers_csv(self.trackers_csv, extra=extra, limit=limit)

    def _upgrade_magnet_metadata_async(self, job_id, uri, opts):
        return upgrade_magnet_metadata_async(self, job_id, uri, opts)

    def add_batch(self, raw_text="", uploaded_files=None, auto_drive=None, category="Default", tags=None, start_paused=False, allow_local_paths=False):
        """Queue magnets, info hashes, URLs, or .torrent files with smart deduplication."""
        ks_err = check_proxy_kill_switch(self.settings)
        if ks_err:
            return ks_err
        from app.core.guards import MAX_ACTIVE_JOBS, MAX_BATCH_FILES, MAX_TEXTAREA_CHARS, MAX_TORRENT_FILE_BYTES
        uploaded_files = uploaded_files or []
        if len(str(raw_text or "")) > MAX_TEXTAREA_CHARS * 4:
            return {"ok": False, "error": "Input batch is too large."}
        if len(uploaded_files) > MAX_BATCH_FILES:
            return {"ok": False, "error": f"Too many files in one batch (max {MAX_BATCH_FILES})."}
        with self.lock:
            if len(self.jobs) >= MAX_ACTIVE_JOBS:
                return {"ok": False, "error": f"Active queue limit reached ({MAX_ACTIVE_JOBS} transfers). Remove finished items first."}
        parsed_text, invalid_tokens = parse_batch_text_inputs(raw_text, allow_local_paths=bool(allow_local_paths))

        items = list(parsed_text)
        seen_batch = {it[3] for it in items}
        for uf in uploaded_files:
            try:
                raw_b64 = uf.get("b64") or uf.get("content_b64") or ""
                if "," in raw_b64:
                    raw_b64 = raw_b64.split(",", 1)[1]
                if len(raw_b64) > (MAX_TORRENT_FILE_BYTES * 4 // 3) + 64:
                    invalid_tokens.append(uf.get("name", "oversized.torrent"))
                    continue
                raw_bytes = base64.b64decode(raw_b64)
                if len(raw_bytes) > MAX_TORRENT_FILE_BYTES:
                    invalid_tokens.append(uf.get("name", "oversized.torrent"))
                    continue
                key = f"file:{hashlib.sha256(raw_bytes).hexdigest()}"
                if key not in seen_batch:
                    seen_batch.add(key)
                    items.append(("torrent_bytes", raw_bytes, uf.get("name", "uploaded.torrent"), key))
            except Exception:
                invalid_tokens.append(uf.get("name", "invalid.torrent"))

        if not items:
            err = "Provide at least one magnet URI, info hash, .torrent URL, or .torrent file."
            if invalid_tokens:
                err = f"Unrecognized input: {', '.join(invalid_tokens[:3])}"
            return {"ok": False, "error": err}

        if auto_drive is not None:
            with self.lock:
                self.auto_drive = bool(auto_drive)

        clean_cat = str(category or "Default").strip() or "Default"
        clean_tags = [str(t).strip() for t in (tags or []) if str(t).strip()]

        dedupe_on = bool(self.settings.get("dedupe_downloads", True))
        with self.lock:
            existing_keys = {}
            stale_completed = []
            for jid_ex, j in self.jobs.items():
                dk = j.get("dedupe_key")
                if not dk or j["status"] == "error":
                    continue
                if j["status"] in ("complete", "seeding") and not has_real_payload_files(j.get("job_dir")):
                    stale_completed.append(jid_ex)
                    continue
                existing_keys[dk] = j.get("name") or dk
            for sj in stale_completed:
                self.jobs.pop(sj, None)
            seq_mode = self.sequential or bool(self.settings.get("first_last_piece"))

        hist_dedupe_map = collect_history_dedupe_map(load_history() or []) if dedupe_on else {}

        low_bat, bat_pct, min_bat = self._low_battery_state()
        webrtc_paused = str(self.settings.get("torrent_engine_mode") or "auto").strip().lower() == "webtorrent"
        bat_paused = bool(low_bat and not start_paused and not webrtc_paused)
        eff_paused = bool(start_paused or bat_paused or webrtc_paused)

        added = 0
        duplicates = []
        errors = []

        for kind, payload, label, dkey in items:
            if dedupe_on and dkey in hist_dedupe_map:
                ex_name, ex_path = hist_dedupe_map[dkey]
                duplicates.append(f"{ex_name} (already on disk)")
                continue
            if dkey in existing_keys:
                duplicates.append(f"{label} (already in queue)")
                continue

            job_id = uuid.uuid4().hex[:8]
            job_dir = _make_torrent_job_dir(CONFIG["WORK_DIR"], label, job_id)
            os.makedirs(job_dir, exist_ok=True)
            extra_tr = extract_magnet_trackers(payload) if (kind == "uri" and payload.lower().startswith("magnet:?")) else []
            opts = {"dir": job_dir, "bt-tracker": self._curated_trackers(extra=extra_tr)}
            _dl_ul = self._effective_download_ul_limit()
            if _dl_ul and _dl_ul != "0":
                opts["max-upload-limit"] = _dl_ul
            if seq_mode:
                opts["bt-prioritize-piece"] = "head=5M,tail=5M"
            if eff_paused:
                opts["pause"] = "true"

            torrent_path = ""
            try:
                if kind == "uri":
                    src_uri = payload
                    if str(payload).lower().startswith(("http://", "https://")):
                        ok_u, clean_u, err_u = validate_safe_external_url(payload)
                        if not ok_u:
                            raise ValueError(err_u or "Blocked external URL (SSRF protection).")
                        payload = clean_u
                    gid = self.engine.rpc("aria2.addUri", [[payload], opts])
                else:
                    tdir = os.path.join(CONFIG["STATE_DIR"], "torrents")
                    os.makedirs(tdir, exist_ok=True)
                    torrent_path = os.path.join(tdir, f"job_{job_id}.torrent")
                    with open(torrent_path, "wb") as _tf: _tf.write(payload)
                    b64 = base64.b64encode(payload).decode("ascii")
                    gid = self.engine.rpc("aria2.addTorrent", [b64, [], opts])
                    src_uri = ""
            except Exception as e:
                if torrent_path and os.path.isfile(torrent_path):
                    try: os.remove(torrent_path)
                    except OSError: pass
                shutil.rmtree(job_dir, ignore_errors=True)
                errors.append(f"{label}: {e}")
                continue

            job = {
                "id": job_id,
                "gid": gid,
                "source_uri": src_uri,
                "torrent_path": torrent_path,
                "dedupe_key": dkey,
                "job_dir": job_dir,
                "name": label,
                "category": clean_cat,
                "tags": list(clean_tags),
                "status": "paused" if eff_paused else "resolving",
                "paused_by_battery": bat_paused,
                "battery_override": False,
                "done_bytes": 0,
                "total_bytes": 0,
                "pct": 0.0,
                "dl_speed": 0,
                "ul_speed": 0,
                "dl_limit": "0",
                "ul_limit": "0",
                "sequential": seq_mode,
                "peers": 0,
                "seeders": 0,
                "ratio": 0.0,
                "eta": None,
                "indeterminate": not eff_paused,
                "disk_checked": False,
                "files": [],
                "zip_path": None,
                "zip_just_ready": False,
                "drive_path": None,
                "note": (
                    "Waiting: WebRTC mode is enabled — switch to Normal or Auto engine to start."
                    if webrtc_paused
                    else (
                        f"Queued (paused): low battery ({bat_pct}% <= {min_bat}%)"
                        if bat_paused
                        else ("Paused on add." if start_paused else "Connecting to DHT and trackers...")
                    )
                ),
                "note_level": "warn" if eff_paused else "info",
                "io_cancel": threading.Event(),
                "created_at": time.time(),
            }
            with self.lock:
                self.jobs[job_id] = job
                existing_keys[dkey] = label
            self._record_history(job, "added")
            if kind == "uri" and not eff_paused and payload.lower().startswith("magnet:?"):
                pool = getattr(self, "io_pool", None)
                if pool is not None:
                    try:
                        pool.submit(self._upgrade_magnet_metadata_async, job_id, payload, dict(opts))
                    except Exception:
                        pass
            added += 1

        if added:
            self._persist_queue(force=True)
            self._wake_monitor()

        warn_parts = []
        if added and webrtc_paused:
            warn_parts.append("Queued in Waiting (WebRTC mode is enabled) — switch to Normal or Auto engine to start.")
        if added and bat_paused:
            warn_parts.append(f"Queued paused (low battery {bat_pct}% <= {min_bat}%) — will start when charged.")
        if duplicates:
            warn_parts.append(f"Skipped {len(duplicates)} duplicate(s)")
        if invalid_tokens:
            warn_parts.append(f"Skipped invalid input: {', '.join(invalid_tokens[:2])}")
        if errors:
            warn_parts.append("; ".join(errors[:2]))

        return {
            "ok": added > 0,
            "added": added,
            "duplicates": len(duplicates),
            "queued_paused_low_battery": bool(added and bat_paused),
            "queued_paused_webrtc": bool(added and webrtc_paused),
            "warning": " | ".join(warn_parts) if warn_parts else None,
            "error": None if added > 0 else (" | ".join(warn_parts) or "Could not queue torrent."),
        }

    def get_job_details(self, job_id):
        """Return live aria2 file list (for selective picking), connected peers, and trackers."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return {"ok": False, "error": "Job not found."}
            gid = job.get("gid")
            base_info = {
                "id": job["id"],
                "name": job["name"],
                "status": job["status"],
                "category": job.get("category", "Default"),
                "tags": list(job.get("tags") or []),
                "dl_limit": job.get("dl_limit", "0"),
                "ul_limit": job.get("ul_limit", "0"),
                "sequential": bool(job.get("sequential", False)),
                "source_uri": job.get("source_uri") or "",
                "job_dir": job.get("job_dir") or "",
            }

        files_out = []
        peers_out = []
        trackers_out = []

        if gid:
            try:
                afiles = self.engine.rpc("aria2.getFiles", [gid]) or []
                for f in afiles:
                    length = int(f.get("length", 0))
                    done = int(f.get("completedLength", 0))
                    full_p = f.get("path", "")
                    rel = os.path.relpath(full_p, base_info["job_dir"]) if (full_p and base_info["job_dir"]) else os.path.basename(full_p)
                    files_out.append({
                        "index": int(f.get("index", 1)),
                        "rel": rel,
                        "full": full_p,
                        "size": length,
                        "done": done,
                        "pct": round((done / length * 100.0), 1) if length > 0 else 0.0,
                        "selected": str(f.get("selected", "true")).lower() == "true",
                    })
            except Exception:
                pass

            try:
                apeers = self.engine.rpc("aria2.getPeers", [gid]) or []
                for p in apeers[:60]:
                    peers_out.append({
                        "ip": p.get("ip", ""),
                        "port": p.get("port", ""),
                        "dl_speed": int(p.get("downloadSpeed", 0)),
                        "ul_speed": int(p.get("uploadSpeed", 0)),
                        "seeder": str(p.get("seeder", "false")).lower() == "true",
                    })
            except Exception:
                pass

            try:
                st = self.engine.rpc("aria2.tellStatus", [gid]) or {}
                bt = st.get("bittorrent") or {}
                for tier in bt.get("announceList") or []:
                    for tr in tier:
                        if tr not in trackers_out:
                            trackers_out.append(tr)
            except Exception:
                pass

        if not files_out:
            with self.lock:
                job = self.jobs.get(job_id)
                if job and job.get("files"):
                    for idx, f in enumerate(job["files"], 1):
                        files_out.append({
                            "index": idx,
                            "rel": f["rel"],
                            "full": f["full"],
                            "size": f["size"],
                            "done": f["size"],
                            "pct": 100.0,
                            "selected": True,
                        })

        pieces_map = []
        num_pieces = 0
        piece_length = 0
        source_uri = ""
        with self.lock:
            jref = self.jobs.get(job_id)
            if jref:
                source_uri = jref.get("source_uri") or ""
                base_info["seed_ratio"] = jref.get("seed_ratio", 0.0)
                base_info["seed_time"] = jref.get("seed_time", 0)
                base_info["job_dir"] = jref.get("job_dir", "")
                base_info["source_uri"] = source_uri
        if gid:
            try:
                st_p = self.engine.rpc("aria2.tellStatus", [gid, ["bitfield", "numPieces", "pieceLength"]]) or {}
                bf = st_p.get("bitfield") or ""
                num_pieces = int(st_p.get("numPieces", 0) or 0)
                piece_length = int(st_p.get("pieceLength", 0) or 0)
                if bf and num_pieces > 0:
                    bits = []
                    for ch in bf:
                        v = int(ch, 16)
                        bits.extend([(v >> 3) & 1, (v >> 2) & 1, (v >> 1) & 1, v & 1])
                    bits = bits[:num_pieces]
                    buckets = min(120, num_pieces)
                    for bi in range(buckets):
                        s = int(bi * num_pieces / buckets)
                        e = max(s + 1, int((bi + 1) * num_pieces / buckets))
                        seg = bits[s:e]
                        pieces_map.append(round(sum(seg) / len(seg), 2) if seg else 0.0)
            except Exception:
                pass
        elif base_info.get("status") == "complete":
            pieces_map = [1.0] * 60

        return {
            "ok": True,
            "job": base_info,
            "files": files_out,
            "peers": peers_out,
            "trackers": trackers_out,
            "pieces": pieces_map,
            "num_pieces": num_pieces,
            "piece_length": piece_length,
        }

    def select_files(self, job_id, indices):
        """Select specific 1-based file indices to download inside a torrent."""
        with self.lock:
            job = self.jobs.get(job_id)
            if not job or not job.get("gid"):
                return {"ok": False, "error": "Active torrent required for file selection."}
            gid = job["gid"]

        clean = sorted({int(i) for i in (indices or []) if int(i) >= 1})
        if not clean:
            return {"ok": False, "error": "Select at least one file."}
        spec = ",".join(str(i) for i in clean)
        try:
            self.engine.rpc("aria2.changeOption", [gid, {"select-file": spec}])
            return {"ok": True, "selected": clean}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def bulk_action(self, sub_action, job_ids, category=None, delete_files=True, force_battery=False, force_malware=False):
        ids = [str(i) for i in (job_ids or []) if i]
        if not ids:
            return {"ok": False, "error": "No transfers selected."}
        if sub_action == "resume":
            if str(self.settings.get("torrent_engine_mode") or "auto").strip().lower() == "webtorrent":
                return {"ok": False, "webrtc_blocked": True, "error": "WebRTC mode is enabled — switch to Normal or Auto engine mode to resume local transfers."}
            if not force_malware:
                with self.lock:
                    _mw_jobs = [self.jobs[i] for i in ids if i in self.jobs and self.jobs[i].get("malware_detected")]
                if _mw_jobs:
                    _mw_reason = _mw_jobs[0].get("malware_reason") or "Suspicious or executable file detected"
                    return {
                        "ok": False,
                        "needs_malware_confirm": True,
                        "malware_reason": f"{len(_mw_jobs)} selected transfer(s) flagged: {_mw_reason}",
                        "error": f"Malware detected on {len(_mw_jobs)} selected transfer(s) — confirm to resume anyway.",
                    }
            low_bat, pct, min_bat = self._low_battery_state()
            if low_bat and not force_battery:
                return {
                    "ok": False,
                    "needs_battery_confirm": True,
                    "battery_percent": pct,
                    "min_battery_percent": min_bat,
                    "error": f"Low battery ({pct}% <= {min_bat}%) — confirm to start anyway.",
                }
        done = 0
        for jid in ids:
            if sub_action == "pause":
                if self.pause_job(jid).get("ok"): done += 1
            elif sub_action == "resume":
                if self.resume_job(jid, force_battery=force_battery, force_malware=force_malware).get("ok"): done += 1
            elif sub_action == "remove":
                if self.remove_job(jid, delete_files=delete_files).get("ok"): done += 1
            elif sub_action == "category" and category:
                if self.set_job_meta(jid, category=category).get("ok"): done += 1
        self._log("info", f"Bulk {sub_action} applied to {done} transfer(s)")
        return {"ok": True, "count": done}

    def pause_job(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job: return {"ok": False, "error": "Transfer not found."}
            if job["status"] == "paused":
                job["paused_by_battery"] = False
                job["battery_override"] = False
                return {"ok": True}
            if job["status"] in ("complete", "error"): return {"ok": False, "error": "Transfer cannot be paused."}
            gid = job.get("gid")
        try:
            if gid:
                try: self.engine.rpc("aria2.forcePause", [gid])
                except Exception as e:
                    low_err = str(e).lower()
                    if "cannot be paused" not in low_err and "not found" not in low_err and "invalid torrent handle" not in low_err: raise
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id].update(
                        status="paused",
                        paused_by_battery=False,
                        battery_override=False,
                        dl_speed=0,
                        ul_speed=0,
                        indeterminate=False,
                    )
            self._persist_queue(force=True)
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def resume_job(self, job_id, force_battery=False, force_malware=False):
        if str(self.settings.get("torrent_engine_mode") or "auto").strip().lower() == "webtorrent":
            return {"ok": False, "webrtc_blocked": True, "error": "WebRTC mode is enabled — switch to Normal or Auto engine mode to resume local transfers."}
        with self.lock:
            _mw_j = self.jobs.get(job_id)
            if _mw_j and _mw_j.get("malware_detected") and not force_malware:
                _mw_reason = _mw_j.get("malware_reason") or "Suspicious or executable file detected"
                return {
                    "ok": False,
                    "needs_malware_confirm": True,
                    "malware_reason": _mw_reason,
                    "job_name": _mw_j.get("name") or job_id,
                    "error": f"Malware detected ({_mw_reason}) — confirm to resume anyway.",
                }
        low_bat, pct, min_bat = self._low_battery_state()
        if low_bat and not force_battery:
            return {
                "ok": False,
                "needs_battery_confirm": True,
                "battery_percent": pct,
                "min_battery_percent": min_bat,
                "error": f"Low battery ({pct}% <= {min_bat}%) — confirm to start anyway.",
            }
        with self.lock:
            job = self.jobs.get(job_id)
            if not job: return {"ok": False, "error": "Transfer not found."}
            if job["status"] in ("downloading", "resolving"): return {"ok": True}
            if job["status"] not in ("paused", "error"): return {"ok": False, "error": "Transfer cannot be resumed."}
            prev_status, gid = job["status"], job.get("gid")
            src_uri, job_dir = job.get("source_uri") or "", job.get("job_dir") or CONFIG["WORK_DIR"]
            seq_mode = self.sequential or bool(self.settings.get("first_last_piece"))

        def _readd_uri():
            os.makedirs(job_dir, exist_ok=True)
            opts = {"dir": job_dir, "bt-tracker": self.trackers_csv or ",".join(CONFIG.get("FALLBACK_TRACKERS") or [])}
            _eff_ul = self._effective_download_ul_limit(job)
            if _eff_ul and _eff_ul != "0":
                opts["max-upload-limit"] = _eff_ul
            if seq_mode: opts["bt-prioritize-piece"] = "head=5M,tail=5M"
            new_gid = self.engine.rpc("aria2.addUri", [[src_uri], opts])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id].update(
                        gid=new_gid,
                        status="resolving",
                        paused_by_battery=False,
                        battery_override=bool(low_bat),
                        error="",
                        indeterminate=True,
                    )

        def _unpause(g):
            self.engine.rpc("aria2.unpause", [g])
            with self.lock:
                if job_id in self.jobs:
                    self.jobs[job_id].update(
                        status="downloading",
                        paused_by_battery=False,
                        battery_override=bool(low_bat),
                        error="",
                    )

        try:
            if prev_status == "paused" and gid:
                try: _unpause(gid)
                except Exception:
                    if src_uri: _readd_uri()
                    else: raise
            elif src_uri:
                _readd_uri()
            elif gid:
                _unpause(gid)
            else:
                return {"ok": False, "error": "No source URI available to resume."}
            self._persist_queue(force=True)
            self._wake_monitor()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def pause_all(self):
        try:
            self.engine.rpc("aria2.forcePauseAll")
            with self.lock:
                for j in self.jobs.values():
                    if j.get("status") in ("resolving", "downloading", "queued", "seeding"):
                        j.update(
                            status="paused",
                            paused_by_battery=False,
                            battery_override=False,
                            dl_speed=0,
                            ul_speed=0,
                            indeterminate=False,
                        )
            self._persist_queue(force=True)
            self._wake_monitor()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def resume_all(self, force_battery=False, force_malware=False):
        if str(self.settings.get("torrent_engine_mode") or "auto").strip().lower() == "webtorrent":
            return {"ok": False, "webrtc_blocked": True, "error": "WebRTC mode is enabled — switch to Normal or Auto engine mode to resume local transfers."}
        if not force_malware:
            with self.lock:
                _mw_jobs = [j for j in self.jobs.values() if j.get("status") == "paused" and j.get("malware_detected")]
            if _mw_jobs:
                _mw_reason = _mw_jobs[0].get("malware_reason") or "Suspicious or executable file detected"
                return {
                    "ok": False,
                    "needs_malware_confirm": True,
                    "malware_reason": f"{len(_mw_jobs)} paused transfer(s) flagged: {_mw_reason}",
                    "error": f"Malware detected on {len(_mw_jobs)} transfer(s) — confirm to resume anyway.",
                }
        low_bat, pct, min_bat = self._low_battery_state()
        if low_bat and not force_battery:
            return {
                "ok": False,
                "needs_battery_confirm": True,
                "battery_percent": pct,
                "min_battery_percent": min_bat,
                "error": f"Low battery ({pct}% <= {min_bat}%) — confirm to start anyway.",
            }
        try:
            self.engine.rpc("aria2.unpauseAll")
            with self.lock:
                for j in self.jobs.values():
                    if j.get("status") == "paused":
                        j["status"] = "downloading"
                        j["paused_by_battery"] = False
                        if low_bat:
                            j["battery_override"] = True
            self._persist_queue(force=True)
            self._wake_monitor()
            return {"ok": True}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def remove_job(self, job_id, delete_files=False):
        with self.lock:
            job = self.jobs.pop(job_id, None)
        if not job:
            return {"ok": False}

        job["io_cancel"].set()
        gid = job.get("gid")
        if gid:
            for m in ("aria2.forceRemove", "aria2.removeDownloadResult"):
                try:
                    self.engine.rpc(m, [gid])
                except Exception:
                    pass

        tp = job.get("torrent_path") or ""
        if tp and os.path.isfile(tp) and not os.path.islink(tp):
            try:
                os.remove(tp)
            except OSError:
                pass
        if delete_files:
            zp = job.get("zip_path") or ""
            if zp and os.path.isfile(zp) and not os.path.islink(zp):
                try:
                    os.remove(zp)
                except OSError:
                    pass
            jdir = job.get("job_dir") or ""
            owns_dir = job.get("owns_job_dir", None)
            is_seed = str(job.get("dedupe_key") or "").startswith("seed:")
            if jdir and not is_seed and owns_dir is not False:
                try:
                    real_j = os.path.realpath(jdir)
                    real_w = os.path.realpath(CONFIG["WORK_DIR"])
                    if (
                        real_j != real_w
                        and os.path.commonpath([real_w, real_j]) == real_w
                        and not os.path.islink(jdir)
                    ):
                        shutil.rmtree(real_j, ignore_errors=True)
                except (OSError, ValueError):
                    pass
            self._last_storage_scan = 0.0
        prev_st = job.get("status")
        if prev_st not in ("complete", "error"):
            self._record_history(job, "removed")
        self._persist_queue(force=True)
        self._wake_monitor()
        return {"ok": True}

    def clear_finished(self, delete_files=False):
        with self.lock:
            targets = [
                jid for jid, j in self.jobs.items()
                if j["status"] in ("complete", "error")
            ]
        for jid in targets:
            self.remove_job(jid, delete_files=bool(delete_files))
        return {"ok": True, "removed": len(targets)}

import os
import re
import json
import time
import uuid
import shutil
import base64
import hashlib
import zipfile
import threading
import subprocess
import urllib.parse
import urllib.request
import http.client
import urllib.error
import xml.etree.ElementTree as ET
from collections import deque, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from app.core.security import (
    scan_path_security, create_safe_zip, get_crypto,
    encrypt_e2ee_vault, decrypt_e2ee_vault,
    validate_safe_external_url, panic_wipe_traces,
)
from app.core.config import (
    DEFAULT_SETTINGS, DEFAULT_SHORTCUTS, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
    IN_COLAB, CONFIG, colab_drive, fmt_bytes, sanitize_filename,
    get_free_space, is_drive_mounted, find_free_port,
    parse_batch_text_inputs, canonical_uri_key, normalize_btih_hex, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from app.engine.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words, _plain_query,
)

class MonitorMixin:
    def _daily_usage_path(self):
        return os.path.join(CONFIG["STATE_DIR"], "daily_usage.json")

    def _ensure_daily_usage(self):
        today = time.strftime("%Y-%m-%d")
        if getattr(self, "_daily_usage_date", None) == today:
            return
        self._daily_usage_date = today
        self._daily_usage_bytes = 0
        self._last_daily_save = 0.0
        try:
            with open(self._daily_usage_path(), "r", encoding="utf-8") as fh:
                d = json.load(fh)
            if isinstance(d, dict) and d.get("date") == today:
                self._daily_usage_bytes = max(0, int(d.get("bytes") or 0))
        except Exception:
            pass

    def _record_daily_bytes(self, delta_bytes):
        self._ensure_daily_usage()
        if delta_bytes > 0:
            self._daily_usage_bytes = int(getattr(self, "_daily_usage_bytes", 0)) + int(delta_bytes)
            now = time.time()
            if now - getattr(self, "_last_daily_save", 0.0) >= 15.0:
                self._last_daily_save = now
                try:
                    os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
                    with open(self._daily_usage_path(), "w", encoding="utf-8") as fh:
                        json.dump({"date": self._daily_usage_date, "bytes": self._daily_usage_bytes}, fh)
                except Exception:
                    pass

    def _pause_all_active_for_guard(self, reason, level="warn", battery=False):
        with self.lock:
            targets = [
                (jid, j.get("gid"))
                for jid, j in self.jobs.items()
                if j.get("gid")
                and j.get("status") in ("resolving", "downloading", "queued")
                and not (battery and j.get("battery_override"))
            ]
        for jid, gid in targets:
            try:
                self.engine.rpc("aria2.forcePause", [gid])
            except Exception:
                pass
            with self.lock:
                j = self.jobs.get(jid)
                if j:
                    j["status"] = "paused"
                    if battery:
                        j["paused_by_battery"] = True
                    j["dl_speed"] = 0
                    j["ul_speed"] = 0
                    j["note"] = reason
                    j["note_level"] = level
        if targets:
            self._log(level, reason)

    def _enforce_runtime_guards(self):
        from app.engine.helpers import check_proxy_kill_switch, parse_size_limit_bytes
        now = time.time()
        # 1. Live Proxy Kill-Switch check every 5s
        if (self.settings.get("privacy_mask_ip") or self.settings.get("anonymous_mode")) and self.settings.get("privacy_kill_switch"):
            if now - getattr(self, "_last_ks_check", 0.0) >= 5.0:
                self._last_ks_check = now
                ks_err = check_proxy_kill_switch(self.settings)
                if ks_err:
                    self._pause_all_active_for_guard(ks_err.get("error") or "Proxy Kill-Switch triggered", "err")
                    return
        # 2. Daily data limit check
        daily_lim = parse_size_limit_bytes(self.settings.get("daily_data_limit", "0"))
        self._ensure_daily_usage()
        if daily_lim > 0 and getattr(self, "_daily_usage_bytes", 0) >= daily_lim:
            self._pause_all_active_for_guard(
                f"Daily data limit reached ({self.settings.get('daily_data_limit')}) — transfers paused.",
                "warn",
            )
            return
        # 3. Maximum storage limit check (every 10s)
        stor_lim = parse_size_limit_bytes(self.settings.get("max_storage_limit", "0"))
        if stor_lim > 0 and now - getattr(self, "_last_stor_guard_check", 0.0) >= 10.0:
            self._last_stor_guard_check = now
            used = self._compute_storage_used(force=True)
            if used >= stor_lim:
                self._pause_all_active_for_guard(
                    f"Maximum storage limit reached ({self.settings.get('max_storage_limit')}) — transfers paused.",
                    "warn",
                )
        # 4. Laptop / UPS battery optimization & low-battery auto-pause (every 10s)
        if now - getattr(self, "_last_battery_check", 0.0) >= 10.0:
            self._last_battery_check = now
            self._check_battery_power_guard()

    def _low_battery_state(self):
        from app.engine.helpers import get_system_battery_status
        st = get_system_battery_status()
        self._battery_status = st
        min_bat = int(self.settings.get("min_battery_percent", 0) or 0)
        has_bat = bool(st.get("has_battery"))
        pct = st.get("percent")
        charging = bool(st.get("charging", True))
        low = bool(has_bat and (not charging) and min_bat > 0 and pct is not None and pct <= min_bat)
        return low, pct, min_bat

    def _check_battery_power_guard(self, force=False):
        low_bat, pct, min_bat = self._low_battery_state()
        st = getattr(self, "_battery_status", {}) or {}
        has_bat = bool(st.get("has_battery"))
        on_battery = bool(st.get("on_battery", False))

        if low_bat:
            self._low_battery_paused = True
            self._pause_all_active_for_guard(
                f"Low battery ({pct}% <= {min_bat}%) — transfers paused to save power.",
                "warn",
                battery=True,
            )
            return True

        was_bat_paused = bool(getattr(self, "_low_battery_paused", False))
        self._low_battery_paused = False
        to_resume = []
        with self.lock:
            for jid, j in self.jobs.items():
                j["battery_override"] = False
                if j.get("paused_by_battery") and j.get("status") == "paused" and not j.get("malware_detected"):
                    to_resume.append((jid, j.get("gid")))
        if was_bat_paused or to_resume:
            from app.engine.helpers import check_proxy_kill_switch
            if check_proxy_kill_switch(self.settings):
                if to_resume:
                    self._log("warn", "Battery recovered, but Proxy Kill-Switch keeps transfers paused.")
            elif to_resume:
                resumed_n = 0
                for jid, gid in to_resume:
                    try:
                        if gid:
                            self.engine.rpc("aria2.unpause", [gid])
                        with self.lock:
                            j = self.jobs.get(jid)
                            if j:
                                j["status"] = "downloading"
                                j["paused_by_battery"] = False
                                if str(j.get("note") or "").startswith(("Low battery", "Queued (paused): low battery")):
                                    j["note"] = "Resumed after charging."
                                    j["note_level"] = "info"
                        resumed_n += 1
                    except Exception:
                        pass
                if resumed_n:
                    self._log("info", f"Battery recovered ({pct}%) — resumed {resumed_n} queued transfer(s).")
                    self._persist_queue(force=True)
                    self._wake_monitor()

        want_throttle = bool(self.settings.get("battery_saver_on_battery")) and has_bat and on_battery
        was_throttled = bool(getattr(self, "_battery_saver_throttled", False))
        if want_throttle and not was_throttled:
            self._battery_saver_throttled = True
            try:
                dl_cap = str(self.settings.get("alt_dl_limit") or "2M").strip() or "2M"
                ul_cap = str(self.settings.get("alt_ul_limit") or "512K").strip() or "512K"
                self.engine.rpc("aria2.changeGlobalOption", [{
                    "max-overall-download-limit": dl_cap,
                    "max-overall-upload-limit": ul_cap,
                }])
                self._log("info", f"Power optimization active on battery ({pct}%): limits set to {dl_cap} / {ul_cap}.")
            except Exception:
                pass
        elif (not want_throttle) and was_throttled:
            self._battery_saver_throttled = False
            try:
                if not self.alt_speed_enabled:
                    self.engine.rpc("aria2.changeGlobalOption", [{
                        "max-overall-download-limit": str(self.settings.get("dl_limit") or "0"),
                        "max-overall-upload-limit": str(self.settings.get("ul_limit") or "0"),
                    }])
                    self._log("info", "Power optimization cleared (AC power restored).")
            except Exception:
                pass
        return False

    def _check_job_malware(self, jid, gid, files_list, job_dir, done_bytes):
        prot_level = str(self.settings.get("security_protection_level", "normal") or "normal").lower()
        if prot_level == "off" or not self.settings.get("malware_guard", True):
            return False
        strict_shield = (prot_level == "strict")
        with self.lock:
            j = self.jobs.get(jid)
            if not j or j.get("malware_detected"):
                return bool(j and j.get("malware_detected"))
            last_scan = float(j.get("_last_mw_scan") or 0.0)
            scanned_names = bool(j.get("_mw_names_scanned"))
        now = time.time()
        from app.core.security import scan_filenames_security, scan_path_security
        blocked = self.settings.get("blocked_extensions")
        detected = False
        reason = ""
        if files_list and not scanned_names:
            fnames = [f.get("rel") or f.get("name") or f.get("path") or "" for f in files_list if isinstance(f, dict)]
            res = scan_filenames_security(fnames, blocked_exts=blocked, strict=strict_shield)
            with self.lock:
                if jid in self.jobs:
                    self.jobs[jid]["_mw_names_scanned"] = True
            if res.get("malware_detected"):
                detected = True
                reason = res.get("reason") or "Suspicious executable detected"
        if not detected and done_bytes > 0 and job_dir and os.path.exists(job_dir) and (now - last_scan >= 6.0):
            with self.lock:
                if jid in self.jobs:
                    self.jobs[jid]["_last_mw_scan"] = now
            res = scan_path_security(job_dir, blocked_exts=blocked, magic_scan=bool(self.settings.get("malware_magic_scan", True)), strict=strict_shield, include_hash=False)
            if res.get("ok") and res.get("risk") == "high":
                detected = True
                findings = res.get("findings") or []
                reason = findings[0].get("reason") if findings else "High-risk malware indicator"
        if detected:
            try:
                self.engine.rpc("aria2.forcePause", [gid])
            except Exception:
                pass
            with self.lock:
                j = self.jobs.get(jid)
                if j:
                    j["malware_detected"] = True
                    j["malware_reason"] = reason
                    j["status"] = "paused"
                    j["dl_speed"] = 0
                    j["ul_speed"] = 0
                    j["note"] = f"Malware detected: {reason}"
                    j["note_level"] = "err"
            self._log("err", f"Malware detected — paused transfer: {reason}")
            return True
        return False

    def _monitor_loop(self):
        wake_ev = getattr(self, "_wake_event", None)
        if wake_ev is None:
            wake_ev = threading.Event()
            self._wake_event = wake_ev
        active_interval = CONFIG["MONITOR_INTERVAL_SEC"]

        while not self.stop_event.is_set():
            wake_ev.clear()
            agg_dl = 0
            agg_ul = 0
            with self.lock:
                tracked = [
                    (jid, j["gid"])
                    for j, jid in ((self.jobs[k], k) for k in self.jobs)
                    if j.get("gid") and j["status"] in ("resolving", "downloading", "queued", "paused", "seeding")
                ]
                has_active_work = any(
                    j["status"] in ("resolving", "downloading", "queued", "seeding")
                    for j in self.jobs.values()
                )

            if self.settings.get("alt_schedule_enabled"):
                self._check_bandwidth_schedule()
            if has_active_work:
                self._enforce_runtime_guards()


            if not tracked:
                if self.settings.get("rss_feeds"):
                    poll_sec = max(60, int(self.settings.get("rss_poll_minutes", 15)) * 60)
                    if (time.time() - self._last_rss_poll) >= poll_sec:
                        self._last_rss_poll = time.time()
                        self.io_pool.submit(self.poll_rss_feeds)
                wake_ev.wait(timeout=15.0)
                continue

            batch_statuses = {}
            if len(tracked) > 1 and hasattr(self.engine, "multicall"):
                try:
                    results = self.engine.multicall([("aria2.tellStatus", [gid]) for _, gid in tracked])
                    for (jid, _), res in zip(tracked, results):
                        if isinstance(res, dict):
                            batch_statuses[jid] = res
                except Exception:
                    batch_statuses = {}

            for jid, gid in tracked:
                if jid in batch_statuses:
                    st = batch_statuses[jid]
                else:
                    try:
                        st = self.engine.rpc("aria2.tellStatus", [gid])
                    except Exception:
                        continue

                followed = st.get("followedBy")
                if followed:
                    new_gid = followed[0]
                    try:
                        self.engine.rpc("aria2.removeDownloadResult", [gid])
                    except Exception:
                        pass
                    try:
                        with self.lock:
                            src_uri = (self.jobs.get(jid) or {}).get("source_uri") or ""
                        from app.engine.helpers import extract_magnet_trackers
                        extra_tr = extract_magnet_trackers(src_uri)
                        base_tr = [t.strip() for t in (getattr(self, "trackers_csv", "") or "").split(",") if t.strip()]
                        merged_tr = ",".join(list(dict.fromkeys(extra_tr + base_tr))[:32])
                        _follow_opts = {}
                        if merged_tr:
                            _follow_opts["bt-tracker"] = merged_tr
                        with self.lock:
                            _f_job = self.jobs.get(jid)
                        _f_ul = self._effective_download_ul_limit(_f_job)
                        if _f_ul and _f_ul != "0":
                            _follow_opts["max-upload-limit"] = _f_ul
                        if _follow_opts:
                            self.engine.rpc("aria2.changeOption", [new_gid, _follow_opts])
                    except Exception:
                        pass
                    with self.lock:
                        if jid in self.jobs:
                            self.jobs[jid]["gid"] = new_gid
                            self.jobs[jid]["disk_checked"] = False
                    continue

                status = st.get("status")
                bt_info = st.get("bittorrent", {}).get("info", {})
                done_b = int(st.get("completedLength", 0))
                total_b = int(st.get("totalLength", 0))
                ul_b = int(st.get("uploadLength", 0))
                dl_spd = int(st.get("downloadSpeed", 0))
                ul_spd = int(st.get("uploadSpeed", 0))
                peers = int(st.get("connections", 0))
                seeders = int(st.get("numSeeders", 0))

                is_metadata = (total_b == 0) or (
                    st.get("bittorrent") is not None and not bt_info
                )

                if status in ("active", "complete"):
                    if status == "active":
                        agg_dl += dl_spd
                    agg_ul += ul_spd

                trigger_complete = False
                pause_completed_seed = False
                auto_stop_seed = False
                auto_stop_seed_remove = False
                auto_stop_seed_ih = ""
                error_snap = None
                disk_failed = False
                with self.lock:
                    job = self.jobs.get(jid)
                    if not job:
                        continue
                    prev_status = job.get("status")

                    if bt_info.get("name") and not job.get("custom_name"):
                        job["name"] = bt_info["name"]
                    ih = str(st.get("infoHash") or "").strip().lower()
                    if ih:
                        job["info_hash"] = ih

                    if not is_metadata and not job["disk_checked"] and total_b > 0:
                        job["disk_checked"] = True
                        free_b = get_free_space(CONFIG["WORK_DIR"])
                        if total_b > free_b - CONFIG["DISK_RESERVE_BYTES"]:
                            job["status"] = "error"
                            job["indeterminate"] = False
                            job["dl_speed"] = 0
                            job["note"] = (
                                f"Insufficient storage ({fmt_bytes(total_b)} required, "
                                f"{fmt_bytes(free_b)} available)."
                            )
                            job["note_level"] = "err"
                            try:
                                self.engine.rpc("aria2.forceRemove", [gid])
                            except Exception:
                                pass
                            shutil.rmtree(job["job_dir"], ignore_errors=True)
                            disk_failed = True
                            if prev_status != "error":
                                error_snap = dict(job)
                if disk_failed:
                    if error_snap is not None:
                        self._record_history(error_snap, "error")
                    continue
                if status == "active" and not is_metadata:
                    crit_floor = max(64 * 1024 * 1024, CONFIG["DISK_RESERVE_BYTES"] // 4)
                    live_free = get_free_space(CONFIG["WORK_DIR"])
                    if live_free > 0 and live_free < crit_floor:
                        try:
                            self.engine.rpc("aria2.forcePause", [gid])
                        except Exception:
                            pass
                        with self.lock:
                            job = self.jobs.get(jid)
                            if job:
                                job["status"] = "paused"
                                job["dl_speed"] = 0
                                job["note"] = f"Paused: critically low storage ({fmt_bytes(live_free)} free). Free up space to resume."
                                job["note_level"] = "warn"
                        continue
                with self.lock:
                    job = self.jobs.get(jid)
                    if not job:
                        continue

                    is_seed_job = str(job.get("dedupe_key") or "").startswith("seed:") or bool(job.get("manual_seed_override"))
                    is_seeding_now = is_seed_job and (status == "complete" or (status == "active" and total_b > 0 and done_b >= total_b))

                    is_checking_now = bool(st.get("is_checking"))
                    job["is_checking"] = is_checking_now
                    job["done_bytes"] = done_b if (done_b > 0 or not is_seeding_now) else job.get("done_bytes", 0)
                    job["total_bytes"] = total_b if (total_b > 0 or not is_seeding_now) else job.get("total_bytes", 0)
                    job["ul_bytes"] = ul_b
                    job["dl_speed"] = dl_spd if (status == "active" and not is_seeding_now) else 0
                    job["ul_speed"] = ul_spd if (status == "active" or is_seeding_now) else 0
                    job["peers"] = peers
                    job["seeders"] = seeders
                    denom = job["done_bytes"] or done_b
                    job["ratio"] = round(ul_b / denom, 2) if denom > 0 else 0.0
                    job["pct"] = 100.0 if is_seeding_now else ((done_b / total_b * 100.0) if total_b > 0 else 0.0)
                    job["eta"] = (
                        ((total_b - done_b) / dl_spd)
                        if (status == "active" and not is_seeding_now and dl_spd > 0 and total_b > done_b)
                        else None
                    )

                    # Track true per-session downloaded & uploaded bytes across downloading + seeding/publishing
                    sess_ul_raw = st.get("sessionUploadLength")
                    cur_sess_ul = int(sess_ul_raw) if sess_ul_raw is not None else ul_b
                    prev_sess_ul = job.get("_last_sess_ul")
                    if prev_sess_ul is None:
                        delta_ul = cur_sess_ul if cur_sess_ul > 0 else 0
                    elif cur_sess_ul >= prev_sess_ul:
                        delta_ul = cur_sess_ul - prev_sess_ul
                    else:
                        delta_ul = cur_sess_ul
                    job["_last_sess_ul"] = cur_sess_ul
                    if delta_ul > 0:
                        self.session_ul_bytes = int(getattr(self, "session_ul_bytes", 0)) + delta_ul

                    sess_dl_raw = st.get("sessionDownloadLength")
                    if sess_dl_raw is not None:
                        cur_sess_dl = int(sess_dl_raw)
                        prev_sess_dl = job.get("_last_sess_dl")
                        if prev_sess_dl is None:
                            delta_dl = cur_sess_dl if cur_sess_dl > 0 else 0
                        elif cur_sess_dl >= prev_sess_dl:
                            delta_dl = cur_sess_dl - prev_sess_dl
                        else:
                            delta_dl = cur_sess_dl
                        job["_last_sess_dl"] = cur_sess_dl
                        if delta_dl > 0:
                            self.session_dl_bytes = int(getattr(self, "session_dl_bytes", 0)) + delta_dl
                    else:
                        prev_done_b = job.get("_last_done_b")
                        if prev_done_b is not None and not is_checking_now and done_b > prev_done_b:
                            self.session_dl_bytes = int(getattr(self, "session_dl_bytes", 0)) + (done_b - prev_done_b)
                        job["_last_done_b"] = done_b
                    missing_files_now = bool(st.get("missing_files_detected"))
                    if missing_files_now and not job.get("_missing_logged"):
                        job["_missing_logged"] = True
                        self._log("warn", f"Missing file(s) detected for {job.get('name', jid)} — rechecking and re-downloading missing parts.")
                    if not is_checking_now and job.get("_missing_logged"):
                        job["_missing_logged"] = False
                    if is_checking_now:
                        job["dl_speed"] = 0
                        job["eta"] = None

                    if is_seeding_now:
                        job["status"] = "seeding"
                        job["indeterminate"] = False
                        seed_start = float(job.get("seed_started_at") or job.get("created_at") or time.time())
                        job["seed_started_at"] = seed_start
                        job_ratio = job.get("seed_ratio")
                        job_time = job.get("seed_time")
                        seed_ratio_lim = float(job_ratio if (job_ratio is not None and float(job_ratio or 0.0) > 0.0) else (self.settings.get("seed_ratio", 0.0) or 0.0))
                        seed_time_lim = int(job_time if (job_time is not None and int(job_time or 0) > 0) else (self.settings.get("seed_time", 360) or 0))
                        ratio_hit = seed_ratio_lim > 0.0 and job["ratio"] >= seed_ratio_lim
                        time_hit = seed_time_lim > 0 and (time.time() - seed_start) >= (seed_time_lim * 60)
                        if ratio_hit or time_hit:
                            auto_stop_seed = True
                            auto_stop_seed_remove = str(job.get("dedupe_key") or "").startswith("seed:")
                            auto_stop_seed_ih = str(job.get("info_hash") or "").strip().lower()
                            job["manual_seed_override"] = False
                            job["ul_speed"] = 0
                            job["status"] = "complete"
                            job["completed_at"] = time.time()
                            job["note"] = "Seeding limit reached."
                            job["note_level"] = "ok"
                        else:
                            if seed_time_lim > 0:
                                rem_m = max(1, int(((seed_time_lim * 60) - (time.time() - seed_start)) // 60))
                                job["note"] = f"Seeding ({rem_m // 60}h {rem_m % 60}m left)." if rem_m >= 60 else f"Seeding ({rem_m}m left)."
                            else:
                                job["note"] = "Seeding to peers."
                            job["note_level"] = "ok"
                    elif is_checking_now:
                        job["status"] = "downloading"
                        job["indeterminate"] = False
                        job["note"] = (
                            f"Missing file(s) detected — rechecking & re-downloading ({job['pct']:.0f}%)..."
                            if missing_files_now
                            else f"Verifying existing files on disk ({job['pct']:.0f}%)..."
                        )
                        job["note_level"] = "warn" if missing_files_now else "info"
                    elif status == "active":
                        job["status"] = "resolving" if is_metadata else "downloading"
                        job["indeterminate"] = is_metadata
                        if is_metadata:
                            job["note"] = "Resolving metadata via DHT and trackers..."
                            job["note_level"] = "info"
                        else:
                            job["note"] = ""
                    elif status == "waiting":
                        job["status"] = "queued"
                        job["indeterminate"] = False
                        job["note"] = f"Queued (slot limit: {self.max_parallel})."
                        job["note_level"] = "info"
                    elif status == "paused":
                        if prev_status == "complete" and not is_seed_job:
                            job["status"] = "complete"
                            job["ul_speed"] = 0
                        else:
                            job["status"] = "paused"
                            job["indeterminate"] = False
                            if not job.get("paused_by_battery"):
                                job["note"] = "Paused."
                                job["note_level"] = "warn"
                    elif status == "error":
                        err_msg = st.get("errorMessage") or f"Code {st.get('errorCode', '?')}"
                        job["status"] = "error"
                        job["indeterminate"] = False
                        job["note"] = f"Transfer failed: {err_msg}"
                        job["note_level"] = "err"
                        if prev_status != "error":
                            error_snap = dict(job)
                    elif status == "complete":
                        if missing_files_now:
                            job["status"] = "downloading"
                        elif prev_status != "complete":
                            trigger_complete = True
                        else:
                            pause_completed_seed = True

                if error_snap is not None:
                    self._record_history(error_snap, "error")
                if auto_stop_seed:
                    try:
                        self.engine.rpc("aria2.forceRemove" if auto_stop_seed_remove else "aria2.forcePause", [gid])
                    except Exception:
                        pass
                    if auto_stop_seed_remove:
                        with self.lock:
                            self.jobs.pop(jid, None)
                        if auto_stop_seed_ih:
                            try:
                                from app.core.config import load_uploads, save_uploads
                                ups = load_uploads()
                                chg = False
                                for u in ups:
                                    if str(u.get("info_hash") or "").strip().lower() == auto_stop_seed_ih:
                                        u["seeding"] = False
                                        u["seed_until"] = 0
                                        chg = True
                                if chg:
                                    save_uploads(ups)
                            except Exception:
                                pass
                    self._persist_queue(force=True)
                elif pause_completed_seed:
                    try:
                        self.engine.rpc("aria2.forcePause", [gid])
                    except Exception:
                        pass
                if trigger_complete:
                    self._on_job_download_complete(jid)

            with self.lock:
                for j in self.jobs.values():
                    if j["status"] in ("syncing_drive", "packaging"):
                        agg_dl += j["dl_speed"]
                self.speed_history.append(agg_dl)
                self.ul_history.append(agg_ul)
                if agg_dl > 0 or agg_ul > 0:
                    self._record_daily_bytes(int((agg_dl + agg_ul) * active_interval))
                mw_candidates = [
                    (jid, j.get("gid"), list(j.get("files") or []), j.get("job_dir") or "", int(j.get("done_bytes") or 0))
                    for jid, j in self.jobs.items()
                    if j.get("gid") and j.get("status") in ("resolving", "downloading") and not j.get("malware_detected")
                ]
                if agg_dl > self.peak_agg_speed:
                    self.peak_agg_speed = agg_dl
            for _mjid, _mgid, _mfiles, _mdir, _mdone in mw_candidates:
                self._check_job_malware(_mjid, _mgid, _mfiles, _mdir, _mdone)
            with self.lock:
                has_active_dl = any(j["status"] in ("downloading", "resolving") for j in self.jobs.values())
            if has_active_dl:
                self._auto_tune_peers()

            poll_sec = max(60, int(self.settings.get("rss_poll_minutes", 15)) * 60)
            if self.settings.get("rss_feeds") and (time.time() - self._last_rss_poll) >= poll_sec:
                self._last_rss_poll = time.time()
                self.io_pool.submit(self.poll_rss_feeds)

            self._persist_queue(force=False)
            wake_ev.wait(timeout=active_interval if has_active_work else 5.0)

    def _auto_tune_peers(self):
        """Dynamically scale bt-max-peers and bt-request-peer-speed-limit when set to 'auto'."""
        now = time.monotonic()
        if now - getattr(self, "_last_peer_tune_at", 0.0) < 8.0:
            return
        self._last_peer_tune_at = now
        from app.engine.helpers import compute_auto_peer_opts
        tier, opts = compute_auto_peer_opts(self.settings, self.speed_history, getattr(self, "_auto_peer_tier", None))
        if opts:
            try:
                self.engine.rpc("aria2.changeGlobalOption", [opts])
                self._auto_peer_tier = tier
            except Exception:
                pass

    def _on_job_download_complete(self, job_id):
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            job_dir = job["job_dir"]
            gid = job.get("gid")
            is_seed_job = str(job.get("dedupe_key") or "").startswith("seed:") or bool(job.get("manual_seed_override"))
        if gid and not is_seed_job:
            try:
                self.engine.rpc("aria2.forcePause", [gid])
            except Exception:
                pass

        if str(self.settings.get("security_protection_level", "normal") or "normal").lower() != "off":
            _harden_downloaded_files(job_dir)
        files_list = list_job_files(job_dir)
        total_b = sum(f["size"] for f in files_list)
        should_auto_drive = False

        err_snap = None
        done_snap = None
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return
            if not files_list:
                job["status"] = "error"
                job["indeterminate"] = False
                job["note"] = "Completed without output files."
                job["note_level"] = "err"
                err_snap = dict(job)
        if err_snap is not None:
            self._record_history(err_snap, "error")
            self._persist_queue(force=True)
            return
        with self.lock:
            job = self.jobs.get(job_id)
            if not job:
                return

            job["files"] = files_list
            job["done_bytes"] = total_b
            job["total_bytes"] = total_b
            job["pct"] = 100.0
            job["dl_speed"] = 0
            job["ul_speed"] = 0
            job["eta"] = 0
            job["indeterminate"] = False
            job["status"] = "complete"
            job["completed_at"] = time.time()

            over_fat32 = any(f["size"] > CONFIG["FAT32_LIMIT_BYTES"] for f in files_list)
            fat_hint = " (Files over 4 GB require exFAT/NTFS.)" if over_fat32 else ""

            if IN_COLAB and self.auto_drive and is_drive_mounted():
                should_auto_drive = True
            elif IN_COLAB and self.auto_drive and not is_drive_mounted():
                job["note"] = f"Completed ({fmt_bytes(total_b)}) — connect Drive to auto-sync, or save to device.{fat_hint}"
                job["note_level"] = "warn"
            elif IN_COLAB:
                job["note"] = f"Completed ({fmt_bytes(total_b)}) — ready to save to device or upload to Drive.{fat_hint}"
                job["note_level"] = "ok"
            else:
                job["note"] = f"Saved to {job_dir} ({fmt_bytes(total_b)})"
                job["note_level"] = "ok"

            done_snap = dict(job)

        if done_snap is not None:
            self._record_history(done_snap, "complete")
        self._last_storage_scan = 0.0
        self._persist_queue(force=True)
        if should_auto_drive:
            self.start_drive_sync(job_id)
        elif (not is_seed_job) and bool(self.settings.get("clear_workstation_on_complete")):
            self.remove_job(job_id, delete_files=False)

    def snapshot(self, force_storage=False):
        drive_ok = is_drive_mounted()
        vm_free = get_free_space(CONFIG["WORK_DIR"])
        dr_free = get_free_space(os.path.join(CONFIG["DRIVE_MOUNT"], "MyDrive")) if drive_ok else 0

        with self.lock:
            jobs_out = []
            agg_dl = 0
            agg_ul = 0
            active_cnt = 0
            queued_cnt = 0
            done_cnt = 0
            unsynced_cnt = 0

            for j in self.jobs.values():
                st = j["status"]
                if st in ("resolving", "downloading", "syncing_drive", "packaging", "seeding"):
                    active_cnt += 1
                    agg_dl += j["dl_speed"]
                    agg_ul += j["ul_speed"]
                elif st == "queued":
                    queued_cnt += 1
                elif st == "complete":
                    done_cnt += 1
                    if j["files"] and not j.get("drive_path"):
                        unsynced_cnt += 1

                jobs_out.append({
                    "id": j["id"],
                    "name": j["name"],
                    "category": j.get("category", "Default"),
                    "tags": list(j.get("tags") or []),
                    "status": st,
                    "done_bytes": j["done_bytes"],
                    "total_bytes": j["total_bytes"],
                    "pct": round(j["pct"], 1),
                    "dl_speed": j["dl_speed"],
                    "ul_speed": j["ul_speed"],
                    "dl_limit": j.get("dl_limit", "0"),
                    "ul_limit": j.get("ul_limit", "0"),
                    "sequential": bool(j.get("sequential", False)),
                    "peers": j["peers"],
                    "seeders": j["seeders"],
                    "ratio": j.get("ratio", 0.0),
                    "eta": j["eta"],
                    "indeterminate": j["indeterminate"],
                    "files": j["files"],
                    "job_dir": j.get("job_dir") or "",
                    "source_uri": j.get("source_uri") or "",
                    "info_hash": self._extract_info_hash(j),
                    "magnet": self._canonical_magnet(j),
                    "zip_path": j["zip_path"],
                    "zip_just_ready": j["zip_just_ready"],
                    "drive_path": j["drive_path"],
                    "super_seeding": bool(j.get("super_seeding", False)),
                    "seed_started_at": j.get("seed_started_at"),
                    "malware_detected": bool(j.get("malware_detected", False)),
                    "malware_reason": str(j.get("malware_reason") or ""),
                    "ul_bytes": int(j.get("ul_bytes", 0)),
                    "is_checking": bool(j.get("is_checking", False)),
                    "note": j["note"],
                    "note_level": j["note_level"],
                })

            session_dl_bytes = int(getattr(self, "session_dl_bytes", 0))
            session_ul_bytes = int(getattr(self, "session_ul_bytes", 0))
            return {
                "in_colab": IN_COLAB,
                "work_dir": CONFIG["WORK_DIR"],
                "tracker_count": len(self.trackers),
                "max_parallel": self.max_parallel,
                "speed_limit": self.speed_limit,
                "ul_limit": self.ul_limit,
                "alt_speed_enabled": self.alt_speed_enabled,
                "sequential": self.sequential,
                "auto_drive": self.auto_drive,
                "categories": list(self.settings.get("categories") or ["Default"]),
                "network_interfaces": list_network_interfaces(),
                "log_count": len(self.logs),
                "settings": dict(self.settings),
                "vm_free": vm_free,
                "storage_used": self._compute_storage_used(force=force_storage),
                "storage_limit_bytes": __import__("app.engine.helpers", fromlist=["parse_size_limit_bytes"]).parse_size_limit_bytes(self.settings.get("max_storage_limit", "0")),
                "daily_data_used": int(getattr(self, "_daily_usage_bytes", 0)),
                "daily_data_limit_bytes": __import__("app.engine.helpers", fromlist=["parse_size_limit_bytes"]).parse_size_limit_bytes(self.settings.get("daily_data_limit", "0")),
                "battery_status": dict(getattr(self, "_battery_status", None) or {"has_battery": False, "percent": None, "charging": True, "on_battery": False}),
                "low_battery_paused": bool(getattr(self, "_low_battery_paused", False)),
                "history_count": len(self.history),
                "drive_mounted": drive_ok,
                "drive_free": dr_free,
                "agg_dl": agg_dl,
                "agg_ul": agg_ul,
                "peak_dl": self.peak_agg_speed,
                "session_bytes": session_dl_bytes,
                "session_dl_bytes": session_dl_bytes,
                "session_ul_bytes": session_ul_bytes,
                "active_cnt": active_cnt,
                "queued_cnt": queued_cnt,
                "done_cnt": done_cnt,
                "unsynced_cnt": unsynced_cnt,
                "sparkline": list(self.speed_history),
                "ul_sparkline": list(self.ul_history),
                "jobs": jobs_out,
            }

    def _compute_storage_used(self, force=False):
        now = time.time()
        in_progress_statuses = ("resolving", "downloading", "queued", "paused")
        with self.lock:
            active_jobs = []
            completed_job_paths = []
            active_dir_reals = set()
            for j in self.jobs.values():
                if str(j.get("dedupe_key") or "").startswith("seed:"):
                    continue
                st = str(j.get("status") or "").lower()
                jdir = j.get("job_dir") or ""
                if st in in_progress_statuses:
                    active_jobs.append((j["id"], st, int(j.get("done_bytes") or 0), jdir))
                    if jdir:
                        try:
                            active_dir_reals.add(os.path.realpath(str(jdir)))
                        except Exception:
                            pass
                else:
                    if jdir:
                        completed_job_paths.append(jdir)
                    for f in (j.get("files") or []):
                        if isinstance(f, dict):
                            fp = f.get("full") or f.get("path")
                            if fp:
                                completed_job_paths.append(fp)
            hist_paths = [
                h.get("save_path")
                for h in self.history
                if isinstance(h, dict) and h.get("save_path") and str(h.get("status") or "").lower() != "uploaded"
            ]

        need_scan = force or self._last_storage_scan <= 0 or (now - self._last_storage_scan) >= 60.0
        if need_scan:
            self._last_storage_scan = now
            work_dir = os.path.abspath(CONFIG["WORK_DIR"])
            work_real = os.path.realpath(work_dir)
            seen_dirs = set(active_dir_reals)
            seen_files = set()
            completed_total = 0

            def _walk_real_size(root_path):
                subtotal = 0
                try:
                    for root_d, dirnames, files in os.walk(root_path, followlinks=False):
                        dirnames[:] = [
                            d for d in dirnames
                            if d != ".kyoko" and not os.path.islink(os.path.join(root_d, d))
                        ]
                        for fn in files:
                            low = fn.lower()
                            if low.endswith((".aria2", ".tmp")) or low in ("dht.dat", "dht6.dat", "aria2.log", "aria2.session"):
                                continue
                            fp = os.path.join(root_d, fn)
                            if os.path.islink(fp):
                                continue
                            try:
                                st_f = os.lstat(fp)
                                key = (st_f.st_dev, st_f.st_ino)
                                if key in seen_files:
                                    continue
                                seen_files.add(key)
                                subtotal += int(st_f.st_size)
                            except OSError:
                                continue
                except OSError:
                    pass
                return subtotal

            for raw in completed_job_paths + hist_paths:
                if not raw:
                    continue
                if os.path.islink(str(raw)):
                    continue
                try:
                    real = os.path.realpath(str(raw))
                except Exception:
                    continue
                if real == work_real or not os.path.exists(real):
                    continue
                if os.path.isdir(real):
                    if any(real == d or real.startswith(d + os.sep) for d in seen_dirs):
                        continue
                    seen_dirs.add(real)
                    completed_total += _walk_real_size(real)
                elif os.path.isfile(real):
                    if any(real.startswith(d + os.sep) for d in seen_dirs):
                        continue
                    try:
                        st_f = os.lstat(real)
                        key = (st_f.st_dev, st_f.st_ino)
                        if key in seen_files:
                            continue
                        seen_files.add(key)
                        completed_total += int(st_f.st_size)
                    except OSError:
                        pass

            active_caps = {}
            for jid, _st, _done_b, jdir in active_jobs:
                cap = 0
                if jdir and os.path.isdir(jdir) and not os.path.islink(jdir):
                    try:
                        for root_d, dirnames, files in os.walk(jdir, followlinks=False):
                            dirnames[:] = [
                                d for d in dirnames
                                if d != ".kyoko" and not os.path.islink(os.path.join(root_d, d))
                            ]
                            for fn in files:
                                low = fn.lower()
                                if low.endswith((".aria2", ".tmp")) or low in ("dht.dat", "dht6.dat", "aria2.log", "aria2.session"):
                                    continue
                                fp = os.path.join(root_d, fn)
                                if os.path.islink(fp):
                                    continue
                                try:
                                    cap += int(os.lstat(fp).st_size)
                                except OSError:
                                    pass
                    except OSError:
                        pass
                active_caps[jid] = cap

            self._completed_storage_used = completed_total
            self._active_storage_caps = active_caps

        active_total = 0
        caps = getattr(self, "_active_storage_caps", None) or {}
        for jid, st, done_b, _jdir in active_jobs:
            if done_b <= 0:
                continue
            if st == "paused" and jid in caps:
                active_total += min(done_b, caps[jid])
            else:
                active_total += done_b

        self._storage_used = int(getattr(self, "_completed_storage_used", 0) or 0) + active_total
        return self._storage_used

    def _auto_category_for(self, name, requested_cat):
        if requested_cat and requested_cat != "Default":
            return requested_cat
        low = str(name or "").lower()
        for rule in (self.settings.get("auto_cat_rules") or []):
            exts = [e.strip().lower().lstrip(".") for e in str(rule.get("ext") or "").split(",") if e.strip()]
            cat = str(rule.get("category") or "").strip()
            if not cat:
                continue
            for ext in exts:
                if low.endswith("." + ext) or f".{ext}" in low or (len(ext) >= 3 and ext in low):
                    return cat
        return requested_cat or "Default"

    @staticmethod
    def _extract_info_hash(j):
        from app.engine.helpers import extract_job_info_hash
        return extract_job_info_hash(j)

    def _canonical_magnet(self, j):
        from app.engine.helpers import canonical_job_magnet
        return canonical_job_magnet(j)

import os
import sys
import re
import json
import time
import uuid
import shutil
import base64
import hashlib
import zipfile
import threading
import subprocess
import urllib.parse
import urllib.request
import http.client
import urllib.error
import xml.etree.ElementTree as ET
from collections import deque, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from app.core.security import (
    scan_path_security, create_safe_zip, get_crypto,
    encrypt_e2ee_vault, decrypt_e2ee_vault,
    validate_safe_external_url, panic_wipe_traces,
)
from app.core.config import (
    DEFAULT_SETTINGS, DEFAULT_SHORTCUTS, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
    IN_COLAB, CONFIG, colab_drive, fmt_bytes, sanitize_filename,
    get_free_space, is_drive_mounted, find_free_port,
    parse_batch_text_inputs, canonical_uri_key, normalize_btih_hex,
    has_real_payload_files, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from app.engine.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words, _plain_query,
)

from app.core.guards import clamp_page, sanitize_display_name
class HistoryUploadsMixin:
    def _log(self, level, message):
        self.logs.append({
            "ts": time.strftime("%H:%M:%S"),
            "level": str(level or "info"),
            "msg": str(message or ""),
        })

    def get_logs(self):
        return {"ok": True, "logs": list(self.logs)[-100:]}

    def _record_history(self, job, event="added"):
        try:
            jid = job.get("id") or uuid.uuid4().hex[:8]
            src_uri = str(job.get("source_uri") or "")
            magnet = str(job.get("magnet") or (src_uri if src_uri.lower().startswith("magnet:") else ""))
            ih = str(job.get("info_hash") or "").strip()
            if ih:
                ih = normalize_btih_hex(ih) or ih.lower()
            if not ih and magnet:
                m = re.search(r"btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})", magnet, re.I)
                if m:
                    ih = normalize_btih_hex(m.group(1)) or m.group(1).lower()
            if ih and not magnet:
                dn = urllib.parse.quote(str(job.get("name") or "Torrent"))
                magnet = f"magnet:?xt=urn:btih:{ih}&dn={dn}"
            size_b = int(job.get("total_bytes") or job.get("done_bytes") or 0)
            now = time.time()
            ih_low = ih.lower() if ih else ""
            with self.lock:
                prev = next(
                    (
                        h for h in self.history
                        if h.get("id") == jid
                        or (ih_low and str(h.get("info_hash") or "").strip().lower() == ih_low)
                    ),
                    None,
                )
                eff_ih = ih or (prev or {}).get("info_hash", "")
                eff_ih_low = str(eff_ih or "").strip().lower()
                added_at = float((prev or {}).get("added_at") or job.get("created_at") or now)
                entry = {
                    "id": jid,
                    "name": job.get("name") or (prev or {}).get("name") or "Unknown",
                    "category": job.get("category") or (prev or {}).get("category") or "Default",
                    "tags": list(job.get("tags") or (prev or {}).get("tags") or []),
                    "status": event,
                    "size": size_b or int((prev or {}).get("size") or 0),
                    "size_h": fmt_bytes(size_b) if size_b > 0 else (prev or {}).get("size_h", ""),
                    "source_uri": src_uri or (prev or {}).get("source_uri", ""),
                    "magnet": magnet or (prev or {}).get("magnet", ""),
                    "info_hash": eff_ih,
                    "save_path": job.get("job_dir") or job.get("save_path") or (prev or {}).get("save_path", ""),
                    "added_at": added_at,
                    "finished_at": now if event in ("complete", "error", "removed") else float((prev or {}).get("finished_at") or 0.0),
                    "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                    "ts": now,
                }
                self.history = [
                    h for h in self.history
                    if h.get("id") != jid
                    and not (eff_ih_low and str(h.get("info_hash") or "").strip().lower() == eff_ih_low)
                ]
                self.history.insert(0, entry)
                self.history = self.history[:500]
                snap = list(self.history)
            save_history(snap)
        except Exception as e:
            try:
                self._log("warn", f"History save failed: {e}")
            except Exception:
                pass

    def get_history(self, query="", category="all", status="all", page=1, page_size=15, use_regex=False, sort="newest"):
        q_raw = str(query or "").strip()
        match = _regex_or_words(q_raw)
        cat = str(category or "all")
        st = str(status or "all")
        raw_pg, raw_ps = page, page_size
        with self.lock:
            items = list(self.history)
        filtered = []
        for it in items:
            if cat != "all" and (it.get("category") or "Default") != cat:
                continue
            if st != "all" and (it.get("status") or "") != st:
                continue
            hay = f"{it.get('name') or ''} {it.get('category') or ''}"
            if q_raw and not match(hay):
                continue
            filtered.append(it)
        if sort == "oldest":
            filtered.sort(key=lambda x: float(x.get("finished_at") or x.get("ts") or x.get("added_at") or 0))
        elif sort == "largest":
            filtered.sort(key=lambda x: int(x.get("size") or 0), reverse=True)
        elif sort == "name":
            filtered.sort(key=lambda x: str(x.get("name") or "").lower())
        else:
            filtered.sort(key=lambda x: float(x.get("finished_at") or x.get("ts") or x.get("added_at") or 0), reverse=True)
        total = len(filtered)
        pg, ps, total_pages, start = clamp_page(raw_pg, raw_ps, total, min_ps=5, max_ps=100, default_ps=15)
        chunk = [dict(x) for x in filtered[start:start + ps]]
        active_seed_hashes = set()
        with self.lock:
            for j in self.jobs.values():
                st_j = str(j.get("status") or "").lower()
                if st_j != "seeding":
                    continue
                dk = str(j.get("dedupe_key") or "")
                if dk.startswith("seed:"):
                    active_seed_hashes.add(dk[5:].lower())
                ih_j = str(j.get("info_hash") or "").strip().lower()
                if ih_j:
                    active_seed_hashes.add(ih_j)
        from app.engine.helpers import has_real_payload_files
        for it in chunk:
            ih_h = str(it.get("info_hash") or "").strip().lower()
            if not ih_h:
                mag_h = str(it.get("magnet") or it.get("source_uri") or "")
                m_ih = re.search(r"btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})", mag_h, re.I)
                if m_ih:
                    ih_h = (normalize_btih_hex(m_ih.group(1)) or m_ih.group(1)).lower()
            it["seeding"] = bool(ih_h and ih_h in active_seed_hashes)
            sp = str(it.get("save_path") or "").strip()
            it["files_present"] = bool(
                sp and (os.path.isfile(sp) or (os.path.isdir(sp) and has_real_payload_files(sp)))
            )
        return {
            "ok": True,
            "items": chunk,
            "total": total,
            "page": pg,
            "page_size": ps,
            "total_pages": total_pages,
        }

    def rename_history_entry(self, entry_id, new_name):
        eid = str(entry_id or "").strip()
        name = sanitize_display_name(new_name)
        if not eid or not name:
            return {"ok": False, "error": "Please enter a valid name."}
        found = False
        with self.lock:
            for h in self.history:
                if str(h.get("id")) == eid:
                    h["name"] = name
                    found = True
                    break
            if found:
                save_history(self.history)
        return {"ok": True, "name": name} if found else {"ok": False, "error": "History entry not found."}

    def delete_history_entry(self, entry_id):
        with self.lock:
            before = len(self.history)
            self.history = [h for h in self.history if h.get("id") != entry_id]
        save_history(self.history)
        return {"ok": True, "deleted": before - len(self.history)}

    def clear_history(self):
        with self.lock:
            self.history = []
        save_history(self.history)
        self._log("info", "Cleared transfer history")
        return {"ok": True}

    def delete_history_range(self, start_ts=None, end_ts=None):
        """Delete history entries whose finished_at falls between start_ts and end_ts."""
        try:
            s_ts = float(start_ts) if start_ts not in (None, "") else 0.0
            e_ts = float(end_ts) if end_ts not in (None, "") else float("inf")
        except Exception:
            return {"ok": False, "error": "Invalid date/time range."}
        if s_ts > e_ts:
            return {"ok": False, "error": "Start time must be before end time."}
        with self.lock:
            before = len(self.history)
            kept = []
            for h in self.history:
                ts = float(h.get("finished_at") or h.get("added_at") or h.get("ts") or 0)
                if s_ts <= ts <= e_ts:
                    continue
                kept.append(h)
            removed = before - len(kept)
            self.history = kept
            save_history(self.history)
        return {"ok": True, "removed": removed, "remaining": len(self.history)}

    def bulk_delete_history(self, entry_ids):
        ids = set(str(x) for x in (entry_ids or []) if x)
        if not ids:
            return {"ok": False, "error": "No history items selected."}
        with self.lock:
            before = len(self.history)
            self.history = [h for h in self.history if str(h.get("id")) not in ids]
            removed = before - len(self.history)
        save_history(self.history)
        return {"ok": True, "removed": removed}

    def open_in_folder(self, path=None, job_id=None):
        from app.engine.helpers import open_folder_target
        return open_folder_target(self, path=path, job_id=job_id)

    def create_torrent(self, target_path="", uploaded_files=None, upload_batch="", name="", trackers="", comment="", piece_length=0, private=False, web_seeds="", auto_seed=False):
        """Create a real .torrent file and Magnet URI from a local path, streamed batch, or uploaded files."""
        from app.core.guards import clamp_piece_length, consume_upload_batch, filter_tracker_urls, filter_web_seeds
        from app.core.torrent_builder import build_torrent_from_path
        src_path = str(target_path or "").strip()
        if upload_batch:
            try:
                up_base = CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads")
                src_path = consume_upload_batch(upload_batch, up_base)
            except Exception as e:
                return {"ok": False, "error": str(e)}
        elif uploaded_files:
            up_base = CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads")
            os.makedirs(up_base, exist_ok=True)
            saved = []
            if len(uploaded_files) == 1:
                uf = uploaded_files[0]
                fn = sanitize_filename(os.path.basename(str(uf.get("name") or "file.bin")))
                raw = base64.b64decode(str(uf.get("content_b64") or ""))
                digest = hashlib.sha256(raw).hexdigest()[:12]
                dest = os.path.join(up_base, f"{digest}_{fn}")
                if not os.path.isfile(dest):
                    with open(dest, "wb") as f:
                        f.write(raw)
                saved.append(dest)
                src_path = dest
            else:
                batch_h = hashlib.sha256()
                decoded = []
                for uf in uploaded_files:
                    fn = sanitize_filename(os.path.basename(str(uf.get("name") or "file.bin")))
                    raw = base64.b64decode(str(uf.get("content_b64") or ""))
                    batch_h.update(fn.encode("utf-8"))
                    batch_h.update(hashlib.sha256(raw).digest())
                    decoded.append((fn, raw))
                up_root = os.path.join(up_base, f"bundle_{batch_h.hexdigest()[:12]}")
                os.makedirs(up_root, exist_ok=True)
                for fn, raw in decoded:
                    dest = os.path.join(up_root, fn)
                    if not os.path.isfile(dest):
                        with open(dest, "wb") as f:
                            f.write(raw)
                    saved.append(dest)
                src_path = up_root
        if not src_path:
            return {"ok": False, "error": "Select a local file/folder or drop files to package."}
        if not upload_batch and not uploaded_files:
            real_src = os.path.realpath(os.path.abspath(src_path))
            allowed_ct_roots = [
                os.path.realpath(os.path.abspath(r))
                for r in (
                    self.settings.get("download_dir", CONFIG["WORK_DIR"]),
                    CONFIG["WORK_DIR"],
                    CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads"),
                )
                if r
            ]
            if not any(real_src == r or real_src.startswith(r + os.sep) for r in allowed_ct_roots):
                return {"ok": False, "error": "Target path must be inside your downloads or uploads directory."}
            src_path = real_src

        tr_list = filter_tracker_urls(re.split(r"[\r\n,]+", str(trackers or "")))
        if not tr_list:
            tr_list = filter_tracker_urls(list(self.trackers[:16]) or list(CONFIG["FALLBACK_TRACKERS"][:12]))
        ws_list = filter_web_seeds(re.split(r"[\r\n,]+", str(web_seeds or "")))
        out_dir = os.path.join(CONFIG["STATE_DIR"], "created")
        try:
            res = build_torrent_from_path(
                src_path,
                out_dir,
                name=(str(name).strip()[:180] if name and str(name).strip() else None),
                trackers=tr_list,
                comment=comment or "",
                piece_length=clamp_piece_length(piece_length),
                private=bool(private),
                web_seeds=ws_list,
            )
        except Exception as e:
            return {"ok": False, "error": str(e)}

        b64p = base64.urlsafe_b64encode(res["torrent_path"].encode("utf-8")).decode("ascii").rstrip("=")
        res["download_url"] = f"/download?p={b64p}"
        res["total_size_h"] = fmt_bytes(res["total_size"])
        res["source_path"] = src_path
        now_ts = time.time()
        up_id = "up_" + uuid.uuid4().hex[:10]
        rec = {
            "id": up_id,
            "name": res.get("name") or os.path.basename(src_path),
            "info_hash": res.get("info_hash", ""),
            "magnet": res.get("magnet", ""),
            "torrent_path": res.get("torrent_path", ""),
            "source_path": src_path,
            "download_url": res["download_url"],
            "size": int(res.get("total_size") or 0),
            "size_h": res["total_size_h"],
            "created_at": now_ts,
            "private": bool(private),
        }
        res["upload_id"] = up_id
        res["created_at"] = now_ts
        with self.lock:
            ups = [u for u in load_uploads() if u.get("info_hash") != rec["info_hash"]]
            ups.insert(0, rec)
            save_uploads(ups[:300])
            self.history = [h for h in self.history if h.get("id") != up_id]
            self.history.insert(0, {
                "id": up_id,
                "name": rec["name"],
                "category": "Uploads",
                "status": "uploaded",
                "size": rec["size"],
                "size_h": rec["size_h"],
                "magnet": rec["magnet"],
                "info_hash": rec["info_hash"],
                "save_path": rec["source_path"],
                "torrent_path": rec["torrent_path"],
                "finished_at": now_ts,
                "added_at": now_ts,
            })
            save_history(self.history[:500])
        if auto_seed:
            try:
                from app.engine.helpers import seed_created_torrent
                seed_mins = max(0, min(525600, int(self.settings.get("seed_time", 360) or 0)))
                res["seeding_queued"] = bool(seed_created_torrent(self, res["torrent_path"], src_path, rec, seed_minutes=seed_mins))
            except Exception:
                res["seeding_queued"] = False
        return res

    def _fs_allowed_roots(self):
        roots = []
        for d in (
            CONFIG.get("WORK_DIR"),
            (self.settings or {}).get("download_dir"),
        ):
            if d:
                roots.append(os.path.realpath(os.path.abspath(os.path.expanduser(str(d)))))
        return list(dict.fromkeys(roots))

    def _is_sensitive_fs_path(self, target):
        real_t = os.path.realpath(os.path.abspath(os.path.expanduser(str(target or ""))))
        blocked = [
            "/proc", "/sys", "/dev",
            os.path.realpath(os.path.expanduser("~/.ssh")),
            os.path.realpath(os.path.expanduser("~/.gnupg")),
            os.path.realpath(os.path.expanduser("~/.aws")),
        ]
        st_dir = CONFIG.get("STATE_DIR")
        if st_dir:
            blocked.append(os.path.realpath(os.path.abspath(st_dir)))
        for b in blocked:
            if not b:
                continue
            try:
                if real_t == b or os.path.commonpath([real_t, b]) == b:
                    return True
            except ValueError:
                continue
        if bool((self.settings or {}).get("lan_enabled", False)):
            allowed = self._fs_allowed_roots()
            in_root = False
            for r in allowed:
                try:
                    if os.path.commonpath([real_t, r]) == r:
                        in_root = True
                        break
                except ValueError:
                    continue
            if not in_root:
                return True
        return False

    def browse_dir(self, path=None, include_files=False):
        """Safely list subdirectories with LAN-mode root containment and sensitive-dir blocking."""
        roots = []
        default_dir = CONFIG.get("WORK_DIR") or os.path.expanduser("~")
        raw = str(path or "").strip() or default_dir
        target = os.path.realpath(os.path.abspath(os.path.expanduser(raw)))
        if self._is_sensitive_fs_path(target):
            return {"ok": False, "error": "Directory is restricted for security.", "current": default_dir, "parent": "", "dirs": [], "roots": roots}
        if not os.path.isdir(target):
            target = default_dir
        parent = os.path.dirname(target) if target != os.path.dirname(target) else ""
        if parent and (not os.access(parent, os.R_OK | os.X_OK) or self._is_sensitive_fs_path(parent)):
            parent = ""
        dirs, files = [], []
        try:
            with os.scandir(target) as it:
                for entry in it:
                    if entry.name.startswith("."):
                        continue
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            if self._is_sensitive_fs_path(entry.path):
                                continue
                            dirs.append({"name": entry.name, "path": entry.path})
                        elif include_files and entry.is_file(follow_symlinks=False):
                            sz = entry.stat().st_size
                            files.append({"name": entry.name, "path": entry.path, "size": sz, "size_h": fmt_bytes(sz)})
                    except Exception:
                        continue
            dirs.sort(key=lambda d: d["name"].lower())
            files.sort(key=lambda x: x["name"].lower())
        except PermissionError:
            if roots:
                return {"ok": True, "current": "Storage", "parent": "", "dirs": roots, "files": [], "roots": roots}
            return {"ok": False, "error": "Permission denied for this folder.", "current": target, "parent": parent, "dirs": [], "roots": roots}
        except Exception as e:
            return {"ok": False, "error": str(e), "current": target, "parent": parent, "dirs": [], "roots": roots}
        return {"ok": True, "current": target, "parent": parent, "dirs": dirs[:200], "files": files[:200], "roots": roots}

    def create_dir(self, parent_path, name):
        clean = re.sub(r'[/\\<>:"|?*]+', "_", str(name or "").strip())
        if not clean or clean in (".", ".."):
            return {"ok": False, "error": "Invalid folder name."}
        default_dir = CONFIG.get("WORK_DIR") or os.path.expanduser("~")
        base = os.path.realpath(os.path.abspath(os.path.expanduser(str(parent_path or default_dir))))
        new_path = os.path.realpath(os.path.join(base, clean))
        if self._is_sensitive_fs_path(base) or self._is_sensitive_fs_path(new_path):
            return {"ok": False, "error": "Target folder is restricted for security."}
        try:
            os.makedirs(new_path, exist_ok=True)
            return {"ok": True, "path": new_path}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def get_uploads(self, query="", page=1, page_size=12, use_regex=False):
        q_raw = str(query or "").strip()
        match = _regex_or_words(q_raw)
        raw_pg, raw_ps = page, page_size
        from app.engine.helpers import annotate_upload_seeding
        items = annotate_upload_seeding(self, load_uploads())
        filtered = []
        for it in items:
            hay = f"{it.get('name','')} {it.get('info_hash','')} {it.get('source_path','')}"
            if q_raw and not match(hay):
                continue
            filtered.append(it)
        total = len(filtered)
        pg, ps, total_pages, start = clamp_page(raw_pg, raw_ps, total, min_ps=5, max_ps=100, default_ps=12)
        return {
            "ok": True,
            "items": filtered[start:start + ps],
            "total": total,
            "page": pg,
            "page_size": ps,
            "total_pages": total_pages,
            "uploads_dir": CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads"),
            "torrents_dir": os.path.join(CONFIG["STATE_DIR"], "created"),
        }

    def delete_upload(self, upload_id, delete_file=True):
        uid = str(upload_id or "").strip()
        if not uid:
            return {"ok": False, "error": "Missing upload_id"}
        items = load_uploads()
        target = None
        kept = []
        for it in items:
            if str(it.get("id")) == uid:
                target = it
            else:
                kept.append(it)
        if not target:
            return {"ok": False, "error": "Upload record not found"}
        try: from app.engine.helpers import toggle_upload_seed; toggle_upload_seed(self, uid, enable=False)
        except Exception: pass
        if delete_file:
            tp = target.get("torrent_path") or ""
            if tp and os.path.isfile(tp):
                try:
                    os.remove(tp)
                except OSError:
                    pass
            sp = target.get("source_path") or ""
            up_base = os.path.realpath(CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads"))
            if sp and os.path.exists(sp) and os.path.realpath(sp).startswith(up_base + os.sep):
                try:
                    if os.path.isdir(sp):
                        shutil.rmtree(sp, ignore_errors=True)
                    else:
                        os.remove(sp)
                except OSError:
                    pass
        save_uploads(kept)
        with self.lock:
            self.history = [h for h in self.history if str(h.get("id")) != uid]
            save_history(self.history)
        return {"ok": True}

    def rename_upload(self, upload_id, new_name):
        uid = str(upload_id or "").strip()
        name = sanitize_display_name(new_name)
        if not uid or not name:
            return {"ok": False, "error": "Please enter a valid name."}
        items = load_uploads()
        found = False
        for u in items:
            if str(u.get("id")) == uid:
                u["name"] = name
                found = True
                break
        if not found:
            return {"ok": False, "error": "Publication not found."}
        save_uploads(items)
        with self.lock:
            for h in self.history:
                if str(h.get("id")) == uid:
                    h["name"] = name
            save_history(self.history)
        return {"ok": True, "name": name}

    def bulk_delete_uploads(self, upload_ids, delete_files=True):
        removed = 0
        for uid in (upload_ids or []):
            if self.delete_upload(uid, delete_file=delete_files).get("ok"):
                removed += 1
        return {"ok": True, "removed": removed}

    def get_history_details(self, entry_id):
        from app.engine.helpers import fetch_history_details
        return fetch_history_details(self, entry_id)

    def get_upload_details(self, upload_id):
        from app.engine.helpers import fetch_upload_details
        return fetch_upload_details(self, upload_id)

import os
import re
import json
import time
import uuid
import shutil
import base64
import hashlib
import zipfile
import threading
import subprocess
import urllib.parse
import urllib.request
import http.client
import urllib.error
import xml.etree.ElementTree as ET
from collections import deque, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from app.core.security import (
    scan_path_security, create_safe_zip, get_crypto,
    encrypt_e2ee_vault, decrypt_e2ee_vault,
    validate_safe_external_url, panic_wipe_traces,
)
from app.core.config import (
    DEFAULT_SETTINGS, DEFAULT_SHORTCUTS, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
    IN_COLAB, CONFIG, colab_drive, fmt_bytes, sanitize_filename,
    get_free_space, is_drive_mounted, find_free_port,
    parse_batch_text_inputs, canonical_uri_key, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from app.engine.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words, _plain_query,
)

class RssSecurityMixin:
    def add_rss_feed(self, name, url, pattern="", category="Default", enabled=True):
        url = str(url or "").strip()
        if not url.startswith(("http://", "https://")):
            return {"ok": False, "error": "Enter a valid http:// or https:// RSS feed URL."}
        ok_u, clean_u, err_u = validate_safe_external_url(url)
        if not ok_u:
            return {"ok": False, "error": err_u or "Blocked RSS feed URL (SSRF protection)."}
        url = clean_u
        feed = {
            "id": uuid.uuid4().hex[:8],
            "name": str(name or url).strip()[:60],
            "url": url,
            "pattern": str(pattern or "").strip(),
            "category": str(category or "Default").strip() or "Default",
            "enabled": bool(enabled),
            "last_checked": 0,
            "matched": 0,
        }
        with self.lock:
            feeds = list(self.settings.get("rss_feeds") or [])
            feeds.append(feed)
            self.settings["rss_feeds"] = feeds
            save_settings(self.settings)
        return {"ok": True, "feed": feed}

    def remove_rss_feed(self, feed_id):
        with self.lock:
            feeds = [f for f in (self.settings.get("rss_feeds") or []) if f.get("id") != feed_id]
            self.settings["rss_feeds"] = feeds
            save_settings(self.settings)
        return {"ok": True}

    def poll_rss_feeds(self):
        """Fetch enabled RSS feeds and auto-queue matching magnet/.torrent items."""
        with self.lock:
            feeds = list(self.settings.get("rss_feeds") or [])
        total_added = 0
        for feed in feeds:
            if not feed.get("enabled", True):
                continue
            try:
                from app.core.security import open_safe_external_url
                from app.core.guards import is_safe_xml
                bports = {int(p) for p in (self.settings.get("lan_port"), os.environ.get("KYOKO_PORT"), 8000) if str(p or "").isdigit() and int(p) > 0}
                with open_safe_external_url(
                    feed["url"],
                    headers={"User-Agent": "KYOKO-RSS/1.0"},
                    timeout=8,
                    proxy=effective_proxy_url(self.settings),
                    allow_lan=bool(self.settings.get("allow_lan_indexers", False)),
                    allow_loopback=bool(self.settings.get("allow_loopback_indexers", False)),
                    blocked_ports=bports,
                ) as resp:
                    xml_bytes = resp.read(2 * 1024 * 1024)
                if not is_safe_xml(xml_bytes):
                    continue
                root = ET.fromstring(xml_bytes)
                pat = feed.get("pattern") or ""
                rx = re.compile(pat, re.IGNORECASE) if pat else None

                items = root.findall(".//item") or root.findall(".//{http://www.w3.org/2005/Atom}entry")
                for it in items[:40]:
                    title_el = it.find("title")
                    if title_el is None:
                        title_el = it.find("{http://www.w3.org/2005/Atom}title")
                    title = (title_el.text or "").strip() if title_el is not None else ""
                    if rx and not rx.search(title):
                        continue

                    link = ""
                    enc = it.find("enclosure")
                    if enc is not None and enc.attrib.get("url"):
                        link = enc.attrib["url"]
                    if not link:
                        lk = it.find("link")
                        if lk is not None:
                            link = (lk.text or lk.attrib.get("href") or "").strip()
                    if not link or not (link.startswith("magnet:?") or link.lower().endswith(".torrent") or "torrent" in link.lower()):
                        continue

                    sig = f"{feed['id']}:{link}"
                    if sig in self._rss_seen:
                        continue
                    self._rss_seen.add(sig)
                    res = self.add_batch(raw_text=link, category=feed.get("category", "Default"))
                    if res.get("added", 0) > 0:
                        total_added += res["added"]
                        feed["matched"] = int(feed.get("matched", 0)) + res["added"]
                feed["last_checked"] = int(time.time())
            except Exception:
                continue

        with self.lock:
            self.settings["rss_feeds"] = feeds
            save_settings(self.settings)
        return {"ok": True, "added": total_added}

    def get_shortcuts(self):
        return {"ok": True, "shortcuts": load_shortcuts(), "defaults": dict(DEFAULT_SHORTCUTS)}

    def save_shortcuts_map(self, shortcuts):
        saved = save_shortcuts(shortcuts)
        return {"ok": True, "shortcuts": saved}

    def reset_shortcuts_map(self):
        saved = save_shortcuts(DEFAULT_SHORTCUTS)
        return {"ok": True, "shortcuts": saved}

    def _collect_paths_for_zip(self, paths=None, job_ids=None, history_ids=None):
        collected = []
        for p in (paths or []):
            if p and os.path.exists(p):
                collected.append(str(p))
        with self.lock:
            for jid in (job_ids or []):
                j = self.jobs.get(jid)
                if not j:
                    continue
                if j.get("files"):
                    for f in j["files"]:
                        fp = f.get("path") if isinstance(f, dict) else str(f)
                        if fp and os.path.exists(fp):
                            collected.append(fp)
                elif j.get("job_dir") and os.path.exists(j["job_dir"]):
                    collected.append(j["job_dir"])
            if history_ids:
                hset = set(str(x) for x in history_ids)
                for h in self.history:
                    if str(h.get("id")) in hset:
                        sp = h.get("save_path") or h.get("path") or ""
                        if sp and os.path.exists(sp):
                            collected.append(sp)
        return collected

    def zip_items(self, paths=None, job_ids=None, history_ids=None, archive_name="kyoko_bundle.zip", force_zip=False):
        from app.core.guards import MAX_ZIP_FILES
        targets = self._collect_paths_for_zip(paths=paths, job_ids=job_ids, history_ids=history_ids)
        if not targets:
            return {"ok": False, "error": "No existing files found on disk for the selected items."}
        if len(targets) > MAX_ZIP_FILES:
            return {"ok": False, "error": f"Too many items selected for zip (max {MAX_ZIP_FILES})."}
        roots = [
            self.settings.get("download_dir", CONFIG["WORK_DIR"]),
            CONFIG["WORK_DIR"],
            CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads"),
            os.path.join(CONFIG["STATE_DIR"], "created"),
        ]
        zip_mode = "always_zip" if force_zip else str(self.settings.get("save_device_zip_mode", "multi_only")).lower()
        comp_lvl = str(self.settings.get("zip_compression_level", "store")).lower()

        if len(targets) == 1 and os.path.isfile(targets[0]) and zip_mode != "always_zip":
            real_f = os.path.realpath(targets[0])
            norm_roots = [os.path.realpath(os.path.abspath(r)) for r in roots if r]
            if any(real_f == r or real_f.startswith(r + os.sep) for r in norm_roots):
                return {
                    "ok": True,
                    "mode": "direct",
                    "zipped": False,
                    "filename": os.path.basename(real_f),
                    "path": real_f,
                    "size_bytes": os.path.getsize(real_f),
                    "url": f"/download_file?path={urllib.parse.quote(real_f, safe='')}",
                }

        if zip_mode == "never_zip":
            return {
                "ok": False,
                "open_inspector": True,
                "error": "ZIP packaging is disabled (Never ZIP mode). Use Inspect & Files or Open in Folder to access individual files directly.",
            }

        res = create_safe_zip(targets, roots, archive_name=archive_name, compression_level=comp_lvl)
        if res.get("ok"):
            res["mode"] = "zip"
            res["zipped"] = True
            res["url"] = f"/download_zip?id={res['zip_id']}"
        return res

    def scan_item(self, job_id=None, history_id=None, path=None):
        target = None
        if path and os.path.exists(path):
            target = path
        elif job_id:
            with self.lock:
                j = self.jobs.get(job_id)
                if j:
                    if j.get("files"):
                        f0 = j["files"][0]
                        cand = f0.get("path") if isinstance(f0, dict) else str(f0)
                        if cand and os.path.exists(cand):
                            target = cand
                    if not target and j.get("job_dir") and os.path.exists(j["job_dir"]):
                        target = j["job_dir"]
        elif history_id:
            with self.lock:
                for h in self.history:
                    if str(h.get("id")) == str(history_id):
                        sp = h.get("save_path") or h.get("path") or ""
                        if sp and os.path.exists(sp):
                            target = sp
                        break
        if not target:
            return {"ok": False, "error": "File or folder not found on disk."}
        return scan_path_security(
            target,
            blocked_exts=self.settings.get("blocked_extensions", ""),
            magic_scan=bool(self.settings.get("malware_magic_scan", True)),
        )

    def export_signed_backup(self):
        payload = {
            "version": "1.2.0",
            "exported_at": time.time(),
            "settings": dict(self.settings),
            "shortcuts": load_shortcuts(),
            "history": list(self.history),
            "search_history": load_search_history(),
        }
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        crypto = get_crypto()
        pub = crypto.get_public_info()
        return {
            "ok": True,
            "backup": payload,
            "sha512": hashlib.sha512(canonical).hexdigest(),
            "rsa_signature_sha512": crypto.sign_sha512(canonical),
            "rsa_fingerprint": pub.get("fingerprint_short", ""),
            "algorithm": pub.get("algorithm", ""),
        }

    def import_signed_backup(self, bundle, allow_unsigned=False):
        if not isinstance(bundle, dict):
            return {"ok": False, "error": "Invalid backup JSON."}
        payload = bundle.get("backup") if "backup" in bundle else bundle
        if not isinstance(payload, dict):
            return {"ok": False, "error": "Invalid backup payload."}
        sig = bundle.get("rsa_signature_sha512")
        sig_verified = False
        if sig:
            canonical = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
            sig_verified = bool(get_crypto().verify_sha512(canonical, sig))
        if not sig_verified and not allow_unsigned:
            return {"ok": False, "error": "Backup signature missing or invalid.", "signature_verified": sig_verified}
        if isinstance(payload.get("settings"), dict):
            self.update_settings(payload["settings"])
        if isinstance(payload.get("shortcuts"), dict):
            save_shortcuts(payload["shortcuts"])
        if isinstance(payload.get("history"), list):
            with self.lock:
                self.history = payload["history"][:500]
            save_history(self.history)
        if isinstance(payload.get("search_history"), dict):
            save_search_history(payload["search_history"])
        return {"ok": True, "signature_verified": sig_verified}

    def export_e2ee_backup(self, passphrase):
        payload = {
            "version": "1.2.0",
            "exported_at": time.time(),
            "settings": dict(self.settings),
            "shortcuts": load_shortcuts(),
            "history": list(self.history),
            "uploads": load_uploads(),
        }
        return encrypt_e2ee_vault(payload, passphrase)

    def import_e2ee_backup(self, vault, passphrase):
        dec = decrypt_e2ee_vault(vault, passphrase)
        if not dec.get("ok"):
            return dec
        data = dec["data"]
        if isinstance(data.get("settings"), dict):
            self.update_settings(data["settings"])
        if isinstance(data.get("shortcuts"), dict):
            save_shortcuts(data["shortcuts"])
        if isinstance(data.get("history"), list):
            with self.lock:
                self.history = data["history"][:500]
            save_history(self.history)
        if isinstance(data.get("uploads"), list):
            save_uploads(data["uploads"][:300])
        return {"ok": True, "decrypted": True}

    def panic_wipe(self):
        with self.lock:
            self.history = []
        res = panic_wipe_traces()
        return res

    def clear_downloaded_files(self):
        """Delete all stored files inside the active download directory while keeping settings and history intact."""
        dl_dir = CONFIG.get("WORK_DIR") or self.settings.get("download_dir")
        state_dir = CONFIG.get("STATE_DIR")
        if not dl_dir or not os.path.isdir(dl_dir):
            return {"ok": True, "removed": 0, "freed_bytes": 0, "message": "Download folder is already empty."}
        dl_real = os.path.realpath(dl_dir)
        state_real = os.path.realpath(state_dir) if state_dir else ""
        if state_real and (dl_real == state_real or state_real.startswith(dl_real + os.sep)):
            return {"ok": False, "error": "Refused to clear app state directory."}
        removed = 0
        freed_bytes = 0
        errors = 0
        for name in os.listdir(dl_real):
            if name.startswith(".kyoko"):
                continue
            fp = os.path.join(dl_real, name)
            try:
                if os.path.islink(fp) or os.path.isfile(fp):
                    try:
                        freed_bytes += os.path.getsize(fp)
                    except OSError:
                        pass
                    os.unlink(fp)
                    removed += 1
                elif os.path.isdir(fp):
                    for root_d, _dirs, files_d in os.walk(fp):
                        for fn in files_d:
                            try:
                                freed_bytes += os.path.getsize(os.path.join(root_d, fn))
                            except OSError:
                                pass
                    shutil.rmtree(fp)
                    removed += 1
            except OSError:
                errors += 1
        if removed == 0 and errors == 0:
            msg = "No stored files to delete."
        elif errors > 0:
            msg = f"Deleted {removed} stored item{'s' if removed != 1 else ''} ({errors} skipped)."
        else:
            msg = f"Deleted {removed} stored item{'s' if removed != 1 else ''}."
        self._last_storage_scan = 0.0
        return {"ok": True, "removed": removed, "freed_bytes": freed_bytes, "message": msg}

    def delete_all_user_data(self):
        """Permanently delete KYOKO history, search history, saved uploads, temp zips, and logs."""
        with self.lock:
            self.history = []
            self.logs.clear()
        save_history([])
        save_search_history({})
        save_uploads([])
        wiped = ["history", "search_history", "uploads", "logs"]
        for dkey in ("UPLOADS_DIR", "TORRENTS_DIR", "TMP_ZIPS_DIR"):
            dpath = CONFIG.get(dkey)
            if dpath and os.path.isdir(dpath):
                try:
                    for fn in os.listdir(dpath):
                        fp = os.path.join(dpath, fn)
                        if os.path.isfile(fp) or os.path.islink(fp):
                            os.unlink(fp)
                        elif os.path.isdir(fp):
                            shutil.rmtree(fp, ignore_errors=True)
                    wiped.append(dkey.lower())
                except OSError:
                    pass
        panic_wipe_traces()
        return {"ok": True, "wiped": wiped, "message": "All KYOKO user data (history, search logs, saved uploads, and temp archives) has been deleted."}
