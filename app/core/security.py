import os
import io
import re
import time
import json
import base64
import shutil
import hashlib
import secrets
import zipfile
import threading
import subprocess
import tempfile
from pathlib import Path

from app.core.config import CONFIG

DANGEROUS_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".com", ".scr", ".pif", ".vbs", ".vbe",
    ".js", ".jse", ".wsf", ".wsh", ".ps1", ".psm1", ".msi", ".msp",
    ".hta", ".cpl", ".msc", ".jar", ".reg", ".inf", ".lnk", ".dll",
    ".sys", ".drv", ".sh", ".command", ".app", ".apk", ".apks",
    ".xapk", ".apkm", ".dex", ".so", ".deb", ".rpm",
}

BENIGN_MASK_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".mp4", ".mkv",
    ".mp3", ".txt", ".csv", ".zip", ".rar", ".7z",
}

MAGIC_SIGNATURES = [
    (b"MZ", "Windows PE executable (MZ header)", "high"),
    (b"\x4c\x00\x00\x00\x01\x14\x02\x00", "Windows Shortcut (.lnk)", "high"),
    (b"\x7fELF", "Linux/Unix ELF binary", "medium"),
    (b"\xfe\xed\xfa\xce", "macOS Mach-O 32-bit binary", "medium"),
    (b"\xfe\xed\xfa\xcf", "macOS Mach-O 64-bit binary", "medium"),
    (b"\xcf\xfa\xed\xfe", "macOS Mach-O 64-bit LE binary", "medium"),
    (b"\xca\xfe\xba\xbe", "Java class / Universal binary", "medium"),
    (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "OLE2 compound document (may contain macros)", "low"),
    (b"#!/", "Unix executable script (shebang)", "low"),
    (b"#!", "Script with interpreter directive", "low"),
]

def _chmod_private(path, mode=0o600):
    """Best-effort restrict file/dir permissions."""
    try:
        os.chmod(path, mode)
    except OSError:
        pass

def _ensure_private_dir(path):
    os.makedirs(path, mode=0o700, exist_ok=True)
    _chmod_private(path, 0o700)

def _atomic_write_private(path, data_bytes):
    parent = os.path.dirname(os.path.abspath(path)) or "."
    _ensure_private_dir(parent)
    fd, tmp = tempfile.mkstemp(prefix=".kyoko_sec_", dir=parent)
    try:
        _chmod_private(tmp, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data_bytes)
            fh.flush()
            try:
                os.fsync(fh.fileno())
            except OSError:
                pass
        os.replace(tmp, path)
        _chmod_private(path, 0o600)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise

def load_or_create_api_token(override=None):
    """Return an explicit override or a persisted 128-hex-character API token."""
    if override and len(str(override).strip()) >= 16:
        return str(override).strip()
    _ensure_private_dir(os.path.dirname(CONFIG["AUTH_TOKEN_FILE"]))
    tok_file = CONFIG["AUTH_TOKEN_FILE"]
    try:
        if os.path.isfile(tok_file):
            raw = Path(tok_file).read_text(encoding="utf-8").strip()
            if len(raw) == 128 and re.fullmatch(r"[0-9a-fA-F]{128}", raw):
                _chmod_private(tok_file, 0o600)
                return raw
    except OSError:
        pass
    return rotate_api_token()

def rotate_api_token():
    """Generate and atomically persist a new 128-hex-character (512-bit) token."""
    _ensure_private_dir(os.path.dirname(CONFIG["AUTH_TOKEN_FILE"]))
    token = secrets.token_hex(64)
    tok_file = CONFIG["AUTH_TOKEN_FILE"]
    _atomic_write_private(tok_file, (token + "\n").encode("utf-8"))
    return token

class KyokoCrypto:
    """Manages a persistent RSA-2048 keypair and SHA-512 signing/verification."""

    def __init__(self):
        self._lock = threading.Lock()
        self._priv_obj = None
        self._pub_obj = None
        self._backend = "none"
        self._pub_pem = ""
        self._fingerprint = ""
        self._created_at = 0.0
        self._ensure_keys()

    def _ensure_keys(self, force_regen=False):
        priv_path = CONFIG["RSA_PRIVATE_FILE"]
        pub_path = CONFIG["RSA_PUBLIC_FILE"]
        _ensure_private_dir(os.path.dirname(priv_path))

        try:
            from cryptography.hazmat.primitives.asymmetric import rsa
            from cryptography.hazmat.primitives import serialization

            if not force_regen and os.path.isfile(priv_path) and os.path.isfile(pub_path):
                priv_bytes = Path(priv_path).read_bytes()
                self._priv_obj = serialization.load_pem_private_key(priv_bytes, password=None)
                self._pub_obj = self._priv_obj.public_key()
                self._pub_pem = Path(pub_path).read_text(encoding="utf-8")
                self._created_at = os.path.getmtime(priv_path)
                _chmod_private(priv_path, 0o600)
            else:
                self._priv_obj = rsa.generate_private_key(public_exponent=65537, key_size=2048)
                self._pub_obj = self._priv_obj.public_key()
                priv_pem = self._priv_obj.private_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PrivateFormat.PKCS8,
                    encryption_algorithm=serialization.NoEncryption(),
                )
                pub_pem_bytes = self._pub_obj.public_bytes(
                    encoding=serialization.Encoding.PEM,
                    format=serialization.PublicFormat.SubjectPublicKeyInfo,
                )
                _atomic_write_private(priv_path, priv_pem)
                Path(pub_path).write_bytes(pub_pem_bytes)
                self._pub_pem = pub_pem_bytes.decode("utf-8")
                self._created_at = time.time()

            self._backend = "cryptography"
            self._fingerprint = hashlib.sha512(self._pub_pem.encode("utf-8")).hexdigest()
            return
        except Exception:
            pass

        if shutil.which("openssl"):
            try:
                if force_regen or not (os.path.isfile(priv_path) and os.path.isfile(pub_path)):
                    # Pre-create private key file with 0600 to prevent world-readable window
                    fd = os.open(priv_path, os.O_CREAT | os.O_WRONLY | os.O_TRUNC, 0o600)
                    os.close(fd)
                    _chmod_private(priv_path, 0o600)
                    subprocess.run(
                        ["openssl", "genrsa", "-out", priv_path, "2048"],
                        check=True, capture_output=True, timeout=20,
                    )
                    _chmod_private(priv_path, 0o600)
                    subprocess.run(
                        ["openssl", "rsa", "-in", priv_path, "-pubout", "-out", pub_path],
                        check=True, capture_output=True, timeout=15,
                    )
                self._pub_pem = Path(pub_path).read_text(encoding="utf-8")
                self._created_at = os.path.getmtime(priv_path)
                self._backend = "openssl"
                self._fingerprint = hashlib.sha512(self._pub_pem.encode("utf-8")).hexdigest()
                return
            except Exception:
                pass

        self._backend = "sha512-only"
        self._pub_pem = ""
        self._created_at = time.time()
        self._fingerprint = hashlib.sha512(load_or_create_api_token().encode("utf-8")).hexdigest()

    def regenerate_keys(self):
        """Generate a fresh RSA-2048 keypair and return updated public info."""
        with self._lock:
            self._ensure_keys(force_regen=True)
            return self.get_public_info()

    def sign_sha512(self, payload_bytes):
        """Sign bytes with RSA-2048 + SHA-512 (base64 output)."""
        if isinstance(payload_bytes, str):
            payload_bytes = payload_bytes.encode("utf-8")
        with self._lock:
            if self._backend == "cryptography" and self._priv_obj is not None:
                from cryptography.hazmat.primitives.asymmetric import padding
                from cryptography.hazmat.primitives import hashes

                sig = self._priv_obj.sign(
                    payload_bytes,
                    padding.PSS(
                        mgf=padding.MGF1(hashes.SHA512()),
                        salt_length=padding.PSS.MAX_LENGTH,
                    ),
                    hashes.SHA512(),
                )
                return base64.b64encode(sig).decode("ascii")

            if self._backend == "openssl":
                res = subprocess.run(
                    ["openssl", "dgst", "-sha512", "-sign", CONFIG["RSA_PRIVATE_FILE"]],
                    input=payload_bytes,
                    capture_output=True,
                    timeout=10,
                )
                if res.returncode == 0:
                    return base64.b64encode(res.stdout).decode("ascii")

            import hmac
            key = load_or_create_api_token().encode("utf-8")
            return base64.b64encode(hmac.new(key, payload_bytes, hashlib.sha512).digest()).decode("ascii")

    def verify_sha512(self, payload_bytes, sig_b64):
        """Verify an RSA-2048 + SHA-512 signature."""
        if isinstance(payload_bytes, str):
            payload_bytes = payload_bytes.encode("utf-8")
        try:
            sig = base64.b64decode(sig_b64)
        except Exception:
            return False
        with self._lock:
            if self._backend == "cryptography" and self._pub_obj is not None:
                from cryptography.hazmat.primitives.asymmetric import padding
                from cryptography.hazmat.primitives import hashes

                try:
                    self._pub_obj.verify(
                        sig,
                        payload_bytes,
                        padding.PSS(
                            mgf=padding.MGF1(hashes.SHA512()),
                            salt_length=padding.PSS.MAX_LENGTH,
                        ),
                        hashes.SHA512(),
                    )
                    return True
                except Exception:
                    return False

            if self._backend == "openssl":
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False) as tf:
                    tf.write(sig)
                    sig_path = tf.name
                try:
                    res = subprocess.run(
                        ["openssl", "dgst", "-sha512", "-verify", CONFIG["RSA_PUBLIC_FILE"], "-signature", sig_path],
                        input=payload_bytes,
                        capture_output=True,
                        timeout=10,
                    )
                    return res.returncode == 0
                finally:
                    try:
                        os.unlink(sig_path)
                    except OSError:
                        pass

            import hmac
            key = load_or_create_api_token().encode("utf-8")
            expected = hmac.new(key, payload_bytes, hashlib.sha512).digest()
            return hmac.compare_digest(expected, sig)

    def get_public_info(self):
        algo = (
            "RSA-2048-PSS-SHA512" if self._backend == "cryptography"
            else "RSA-2048-PKCS1v15-SHA512" if self._backend == "openssl"
            else "HMAC-SHA512"
        )
        return {
            "algorithm": algo,
            "backend": self._backend,
            "key_bits": 2048 if self._backend in ("cryptography", "openssl") else 512,
            "hash": "SHA-512",
            "fingerprint_sha512": self._fingerprint,
            "fingerprint_short": self._fingerprint[:32] if self._fingerprint else "",
            "public_key_pem": self._pub_pem,
            "created_at": self._created_at,
        }

_CRYPTO_SINGLETON = None
_CRYPTO_LOCK = threading.Lock()

def get_crypto():
    global _CRYPTO_SINGLETON
    with _CRYPTO_LOCK:
        if _CRYPTO_SINGLETON is None:
            _CRYPTO_SINGLETON = KyokoCrypto()
        return _CRYPTO_SINGLETON

import os
import re
import json
import time
import hmac
import base64
import socket
import shutil
import itertools
import hashlib
import secrets
import zipfile
import ipaddress
import urllib.parse
from pathlib import Path

from app.core.config import CONFIG, STATE_DIR

def compute_sha512(path, max_bytes=None):
    """Compute streaming SHA-512 hex digest of a file (or full directory manifest)."""
    p = Path(path)
    h = hashlib.sha512()
    if p.is_file():
        read_total = 0
        with open(p, "rb") as fh:
            while True:
                chunk = fh.read(1024 * 1024)
                if not chunk:
                    break
                h.update(chunk)
                read_total += len(chunk)
                if max_bytes and read_total >= max_bytes:
                    break
        return h.hexdigest()
    if p.is_dir():
        read_total = 0
        files = sorted(itertools.islice((f for f in p.rglob("*") if f.is_file() and not f.is_symlink()), 500))
        for f in files:
            rel = str(f.relative_to(p)).replace("\\", "/")
            h.update(rel.encode("utf-8"))
            h.update(str(f.stat().st_size).encode("ascii"))
            with open(f, "rb") as fh:
                while True:
                    chunk = fh.read(1024 * 1024)
                    if not chunk:
                        break
                    h.update(chunk)
                    read_total += len(chunk)
                    if max_bytes and read_total >= max_bytes:
                        break
            if max_bytes and read_total >= max_bytes:
                break
        return h.hexdigest()
    return ""

BIDI_SPOOF_CHARS = {
    "\u061c", "\u200e", "\u200f",
    "\u202a", "\u202b", "\u202c", "\u202d", "\u202e",
    "\u2066", "\u2067", "\u2068", "\u2069",
}
LURE_NAME_RE = re.compile(
    r"(?:codec|player[_\- ]?setup|install[_\- ]?player|keygen|crack|patcher|activator|decryptor).*\.(?:exe|msi|scr|bat|cmd|vbs|ps1|lnk|hta|com|pif)$",
    re.IGNORECASE,
)


STRICT_BLOCKED_EXTENSIONS = frozenset({
    ".exe", ".msi", ".msp", ".apk", ".apks", ".xapk", ".apkm", ".dex", ".so", ".jar",
    ".iso", ".img", ".dmg", ".docm", ".xlsm", ".pptm", ".lnk", ".hta",
    ".chm", ".reg", ".bat", ".cmd", ".ps1", ".psm1", ".vbs", ".vbe",
    ".sh", ".scr", ".pif", ".com", ".js", ".jse", ".wsf", ".wsh",
})

_STATE_SECRET_NAMES = frozenset({
    "auth_token",
    "rsa_2048_private.pem",
    ".kyoko_aes256.key",
    "settings.json",
    "security.log",
    "aria2.log",
    "queue.json",
    "history.json",
    "search_history.json",
    "uploads.json",
    "daily_usage.json",
    "lt_session.state",
})


_ZIP_ARCHIVE_EXTENSIONS = frozenset({".zip", ".apk", ".apks", ".xapk", ".apkm", ".jar"})
_INNER_ARCHIVE_HIGH_EXTS = frozenset({
    ".exe", ".msi", ".msp", ".com", ".cpl", ".scr", ".pif", ".hta",
    ".bat", ".cmd", ".ps1", ".psm1", ".vbs", ".vbe", ".js", ".jse",
    ".wsf", ".wsh", ".lnk", ".reg", ".apk", ".apks", ".xapk", ".apkm",
    ".dex", ".odex", ".jar",
})


def _inspect_zip_central_directory(path, max_entries=500):
    """Read ZIP/APK Central Directory without extracting; return (is_encrypted, entry_names)."""
    encrypted = False
    entries = []
    try:
        with zipfile.ZipFile(path, "r") as zf:
            for info in itertools.islice(zf.infolist(), max_entries):
                if info.flag_bits & 0x01:
                    encrypted = True
                name = info.filename or ""
                if name and not name.endswith("/"):
                    entries.append(name)
        return encrypted, entries
    except (zipfile.BadZipFile, OSError, ValueError):
        try:
            with open(path, "rb") as fh:
                head = fh.read(8)
            if len(head) >= 8 and head[:4] == b"PK\x03\x04":
                encrypted = bool(head[6] & 0x01)
        except OSError:
            pass
        return encrypted, entries


def _is_encrypted_zip(path):
    encrypted, _ = _inspect_zip_central_directory(path)
    return encrypted


def _check_filename_indicators(fname, custom_blocked, strict=False, raw_name=None):
    """Return list of (severity, reason) malware indicators for a single filename."""
    hits = []
    check_raw = raw_name if raw_name is not None else fname
    if any(ch in check_raw for ch in BIDI_SPOOF_CHARS) or any(ch in fname for ch in BIDI_SPOOF_CHARS):
        hits.append(("high", "Unicode Right-to-Left / BiDi filename spoofing detected"))
    if ".." in str(check_raw).replace("\\", "/").split("/"):
        hits.append(("high", "Path traversal sequence in filename"))
    norm_name = fname.rstrip(" .")
    if LURE_NAME_RE.search(norm_name):
        hits.append(("high", "Suspicious executable lure filename"))
    parts = [s.lower().rstrip(" .") for s in Path(norm_name).suffixes]
    last_ext = parts[-1] if parts else ""
    if len(parts) >= 2 and parts[-2] in BENIGN_MASK_EXTENSIONS and last_ext in custom_blocked:
        hits.append(("high", f"Suspicious double extension ({parts[-2]}{last_ext})"))
    elif strict and last_ext in STRICT_BLOCKED_EXTENSIONS:
        hits.append(("high", f"Strict protection blocked executable/installer ({last_ext})"))
    elif last_ext in custom_blocked:
        sev = "high" if last_ext in {".scr", ".pif", ".hta", ".vbs", ".vbe", ".jse", ".wsf", ".wsh", ".ps1", ".lnk", ".bat", ".cmd"} else "medium"
        hits.append((sev, f"Executable or script extension ({last_ext})"))
    return hits


def scan_filenames_security(filenames, blocked_exts=None, strict=False):
    """Fast pre-download / live metadata malware scan over torrent file paths."""
    custom_blocked = set(DANGEROUS_EXTENSIONS)
    if blocked_exts:
        for ext in str(blocked_exts).split(","):
            e = ext.strip().lower()
            if e:
                custom_blocked.add(e if e.startswith(".") else "." + e)
    findings = []
    highest_risk = "clean"
    risk_rank = {"clean": 0, "low": 1, "medium": 2, "high": 3}
    for raw_name in (filenames or [])[:500]:
        raw_str = str(raw_name or "")
        fname = Path(raw_str).name or raw_str
        if not fname:
            continue
        for sev, reason in _check_filename_indicators(fname, custom_blocked, strict=strict, raw_name=raw_str):
            findings.append({"file": fname, "severity": sev, "reason": reason})
            if risk_rank[sev] > risk_rank[highest_risk]:
                highest_risk = sev
    return {
        "ok": True,
        "risk": highest_risk,
        "safe": highest_risk == "clean",
        "malware_detected": highest_risk == "high",
        "reason": findings[0]["reason"] if findings else "",
        "findings": findings[:50],
    }


def scan_path_security(
    path,
    blocked_exts=None,
    magic_scan=True,
    strict=False,
    include_hash=True,
    level=None,
    settings=None,
    allow_native_av=False,
    allow_online_hash=False,
    remediate_av=False,
):
    """Inspect a file or directory (up to 10,000 files) for deep offline malware indicators + hashes."""
    from app.core import deep_scan as ds

    t0 = time.monotonic()
    eff_level = str(level or ("strict" if strict else "normal")).lower()
    if eff_level not in ("off", "normal", "strict"):
        eff_level = "normal"
    eff_strict = eff_level == "strict"
    cfg = settings or {}
    deep_enabled = bool(cfg.get("deep_content_scan", True))

    p = Path(path)
    if p.is_symlink():
        return {"ok": False, "error": "Symlinks are not allowed."}
    if not p.exists():
        return {"ok": False, "error": "Path does not exist on disk."}

    custom_blocked = set(DANGEROUS_EXTENSIONS)
    if blocked_exts:
        for ext in str(blocked_exts).split(","):
            e = ext.strip().lower()
            if e:
                custom_blocked.add(e if e.startswith(".") else "." + e)

    targets = []
    truncated = False
    if p.is_file():
        targets = [p]
    else:
        stack = [(p, 0)]
        while stack:
            cur_dir, depth = stack.pop()
            if depth >= ds.MAX_SCAN_DEPTH:
                continue
            try:
                with os.scandir(cur_dir) as it:
                    children = sorted(it, key=lambda e: e.name)
            except OSError:
                continue
            for entry in children:
                if len(targets) >= ds.MAX_SCAN_FILES:
                    truncated = True
                    break
                if time.monotonic() - t0 > ds.MAX_SCAN_TIME_SEC:
                    truncated = True
                    break
                try:
                    if entry.is_symlink():
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        stack.append((Path(entry.path), depth + 1))
                    elif entry.is_file(follow_symlinks=False):
                        targets.append(Path(entry.path))
                except OSError:
                    continue
            if truncated:
                break

    findings = []
    highest_risk = "clean"
    risk_rank = {"clean": 0, "info": 0, "low": 1, "medium": 2, "high": 3}
    has_encrypted_archive = False
    checks_run = ["Extensions & spoofing"]
    if magic_scan:
        checks_run.append("Magic headers")
    if deep_enabled:
        checks_run.extend([
            "PE entropy & imports",
            "APK permissions",
            "Macros & PDFs",
            "Script droppers",
            "Archives & bombs",
            "Bait heuristics",
        ])

    def _add(item):
        nonlocal highest_risk
        sev = str(item.get("severity") or "low").lower()
        if "category" not in item:
            item["category"] = "extension"
        findings.append(item)
        if risk_rank.get(sev, 0) > risk_rank.get(highest_risk, 0):
            highest_risk = sev

    nested_budget = [16 * 1024 * 1024]  # Total uncompressed bytes read for nested ZIP inspection

    def _inspect_zip_recursive(zf_obj, arc_label, root_ext, depth):
        nonlocal has_encrypted_archive
        z_enc = False
        entries = []
        for info in itertools.islice(zf_obj.infolist(), ds.MAX_ARCHIVE_ENTRIES):
            if info.flag_bits & 0x01:
                z_enc = True
            nm = info.filename or ""
            if nm and not nm.endswith("/"):
                entries.append(info)
        if z_enc:
            has_encrypted_archive = True
        if eff_strict and z_enc:
            _add({
                "file": arc_label,
                "severity": "high",
                "category": "archive",
                "reason": "Password-protected ZIP archive detected (Strict mode)",
            })
        if deep_enabled:
            for hit in ds.check_zip_bomb(zf_obj, arc_label):
                _add(hit)
            entry_names = [i.filename or "" for i in entries]
            if root_ext in ds._APK_EXTS or "AndroidManifest.xml" in entry_names:
                for hit in ds.inspect_apk_zip(zf_obj, arc_label, level=eff_level):
                    _add(hit)
            if root_ext in ds._OFFICE_ZIP_EXTS:
                for hit in ds.inspect_office_zip(zf_obj, arc_label, root_ext):
                    _add(hit)

        inner_hits_added = 0
        for info in entries:
            raw_inner = info.filename or ""
            inner_norm = str(raw_inner).replace("\\", "/")
            inner_name = Path(inner_norm).name or inner_norm
            inner_low = inner_name.lower().rstrip(" .")
            inner_parts = [s.lower().rstrip(" .") for s in Path(inner_name.rstrip(" .")).suffixes]
            inner_ext = inner_parts[-1] if inner_parts else ""
            if inner_hits_added < 8:
                if inner_norm.startswith("/") or (len(inner_norm) >= 2 and inner_norm[1] == ":" and inner_norm[0].isalpha()):
                    _add({
                        "file": f"{arc_label}!/{inner_name}",
                        "severity": "high",
                        "category": "archive",
                        "reason": f"Archive contains absolute path entry ({inner_norm})",
                    })
                    inner_hits_added += 1
                    continue
                if inner_low == "classes.dex" or inner_ext in (".dex", ".odex"):
                    _add({
                        "file": f"{arc_label}!/{inner_name}",
                        "severity": "high",
                        "category": "archive",
                        "reason": f"Archive contains Android Dalvik bytecode ({inner_name})",
                    })
                    inner_hits_added += 1
                    continue
                inner_indicators = _check_filename_indicators(inner_name, custom_blocked, strict=eff_strict, raw_name=raw_inner)
                for sev, reason in inner_indicators:
                    eff_sev = "high" if (sev == "high" or inner_ext in _INNER_ARCHIVE_HIGH_EXTS) else sev
                    _add({
                        "file": f"{arc_label}!/{inner_name}",
                        "severity": eff_sev,
                        "category": "archive",
                        "reason": f"Inside archive ({inner_name}): {reason}",
                    })
                    inner_hits_added += 1
                    break

            # Traverse nested ZIP archives up to MAX_ARCHIVE_DEPTH with strict size bounds
            if (
                deep_enabled
                and depth < ds.MAX_ARCHIVE_DEPTH
                and not (info.flag_bits & 0x01)
                and inner_ext in _ZIP_ARCHIVE_EXTENSIONS
                and 0 < int(info.file_size or 0) <= min(8 * 1024 * 1024, nested_budget[0])
            ):
                try:
                    max_nested = min(8 * 1024 * 1024, max(0, nested_budget[0]))
                    chunks = []
                    total_read = 0
                    exceeded = False
                    with zf_obj.open(info, "r") as zstream:
                        while True:
                            chunk = zstream.read(65536)
                            if not chunk:
                                break
                            total_read += len(chunk)
                            if total_read > max_nested:
                                exceeded = True
                                break
                            chunks.append(chunk)
                    nested_budget[0] = max(0, nested_budget[0] - total_read)
                    if not exceeded and total_read > 0:
                        raw_nested = b"".join(chunks)
                        with zipfile.ZipFile(io.BytesIO(raw_nested), "r") as nested_zf:
                            _inspect_zip_recursive(nested_zf, f"{arc_label}!/{inner_name}", inner_ext, depth + 1)
                except (zipfile.BadZipFile, OSError, ValueError, RuntimeError):
                    pass

    for f in targets:
        if time.monotonic() - t0 > ds.MAX_SCAN_TIME_SEC:
            truncated = True
            break
        suffixes = [s.lower().rstrip(" .") for s in Path(f.name.rstrip(" .")).suffixes]
        last_ext = suffixes[-1] if suffixes else ""

        for sev, reason in _check_filename_indicators(f.name, custom_blocked, strict=eff_strict):
            _add({"file": f.name, "severity": sev, "category": "extension", "reason": reason})

        head = b""
        buf = b""
        if magic_scan or deep_enabled:
            try:
                with open(f, "rb") as fh:
                    if deep_enabled and last_ext in ds._PE_EXTS:
                        buf = fh.read(min(ds.MAX_SCAN_READ_BYTES, 131_072))
                        head = buf[:16]
                    elif deep_enabled and last_ext in ds._SCRIPT_EXTS:
                        buf = fh.read(ds.MAX_SCRIPT_READ_BYTES)
                        head = buf[:16]
                    elif deep_enabled and last_ext in (".doc", ".xls", ".ppt", ".rar", ".7z"):
                        buf = fh.read(512 * 1024)
                        head = buf[:16]
                    else:
                        head = fh.read(16)
            except OSError:
                pass

        if magic_scan and head:
            for sig, label, sev in MAGIC_SIGNATURES:
                if head.startswith(sig):
                    eff_sev = "high" if (last_ext in BENIGN_MASK_EXTENSIONS and sev in ("medium", "high")) else sev
                    eff_reason = (
                        f"Disguised executable ({last_ext} with {label})"
                        if last_ext in BENIGN_MASK_EXTENSIONS
                        else f"Magic-byte match: {label}"
                    )
                    _add({"file": f.name, "severity": eff_sev, "category": "header", "reason": eff_reason})
                    break

        if deep_enabled:
            if head.startswith(b"MZ") or last_ext in ds._PE_EXTS:
                for hit in ds.inspect_pe_file(f, f.name, level=eff_level, head_data=buf or None):
                    _add(hit)
            if head.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
                if not buf:
                    try:
                        with open(f, "rb") as fh:
                            buf = fh.read(512 * 1024)
                    except OSError:
                        buf = b""
                for hit in ds.inspect_ole2_bytes(buf, f.name):
                    _add(hit)
            if last_ext == ".pdf" or head.startswith(b"%PDF-"):
                try:
                    sz = f.stat().st_size
                    with open(f, "rb") as fh:
                        p_head = fh.read(512 * 1024)
                        p_tail = b""
                        if sz > 512 * 1024:
                            fh.seek(max(0, sz - 64 * 1024))
                            p_tail = fh.read(64 * 1024)
                    for hit in ds.inspect_pdf_bytes(p_head, p_tail, f.name, level=eff_level):
                        _add(hit)
                except OSError:
                    pass
            if last_ext in ds._SCRIPT_EXTS and buf:
                for hit in ds.inspect_script_bytes(buf, f.name):
                    _add(hit)
            if last_ext in ds._TAR_EXTS or (len(suffixes) >= 2 and suffixes[-2] == ".tar"):
                for hit in ds.inspect_tar_archive(f, f.name, _check_filename_indicators, custom_blocked, eff_strict):
                    _add(hit)
            if last_ext in (".rar", ".7z") or head.startswith((b"Rar!\x1a\x07", b"7z\xbc\xaf\x27\x1c")):
                if not buf:
                    try:
                        with open(f, "rb") as fh:
                            buf = fh.read(512 * 1024)
                    except OSError:
                        buf = b""
                if buf:
                    enc_r, r_hits = ds.inspect_raw_archive_peek(buf, f.name, fpath=f)
                    if enc_r:
                        has_encrypted_archive = True
                        if eff_strict:
                            _add({
                                "file": f.name,
                                "severity": "high",
                                "category": "archive",
                                "reason": "Password-protected archive detected (Strict mode)",
                            })
                    for hit in r_hits:
                        _add(hit)

        is_zip_like = last_ext in _ZIP_ARCHIVE_EXTENSIONS or last_ext in ds._OFFICE_ZIP_EXTS or head.startswith(b"PK\x03\x04")
        if is_zip_like:
            try:
                with zipfile.ZipFile(f, "r") as zf:
                    _inspect_zip_recursive(zf, f.name, last_ext, depth=1)
            except (zipfile.BadZipFile, OSError, ValueError):
                zip_encrypted, _ = _inspect_zip_central_directory(f, max_entries=ds.MAX_ARCHIVE_ENTRIES)
                if zip_encrypted:
                    has_encrypted_archive = True
                    if eff_strict:
                        _add({
                            "file": f.name,
                            "severity": "high",
                            "category": "archive",
                            "reason": "Password-protected ZIP archive detected (Strict mode)",
                        })

    if deep_enabled:
        for hit in ds.check_readme_password_bait(targets, has_encrypted_archive):
            _add(hit)
        for hit in ds.check_media_bait_mismatch(p.name, targets):
            _add(hit)

    engines_used = ["Deep Scan"]
    if allow_native_av and cfg.get("native_av_scan", True):
        def_ok, def_hits = ds.scan_with_windows_defender(p, remediate=bool(remediate_av))
        if def_ok:
            engines_used.append("Windows Defender")
            checks_run.append("Windows Defender")
            for hit in def_hits:
                _add(hit)
        clam_ok, clam_hits = ds.scan_with_clamav(p)
        if clam_ok:
            engines_used.append("ClamAV")
            checks_run.append("ClamAV")
            for hit in clam_hits:
                _add(hit)

    sha256_hex = ""
    candidate_digests: list[tuple[str, str]] = []
    if include_hash:
        sha512 = compute_sha512(p)
        priority_exts = set(custom_blocked) | set(ds._PE_EXTS) | set(ds._SCRIPT_EXTS) | set(ds._APK_EXTS) | {".zip", ".rar", ".7z", ".tar", ".tgz", ".tbz2", ".txz", ".iso"}
        flagged_names = {str(item.get("file") or "").split("!/", 1)[0] for item in findings if item.get("severity") in ("high", "medium")}
        hash_candidates: list[Path] = []
        if p.is_file():
            hash_candidates = [p]
        elif targets:
            flagged_cands = []
            risky_ext_cands = []
            largest_cand = None
            largest_sz = -1
            for cand in targets[:400]:
                try:
                    if cand.is_symlink() or not cand.is_file():
                        continue
                    sz = cand.stat().st_size
                    if sz <= 0 or sz >= 512 * 1024 * 1024:
                        continue
                    c_ext = Path(cand.name.rstrip(" .")).suffix.lower()
                    if cand.name in flagged_names:
                        flagged_cands.append((sz, cand))
                    elif c_ext in priority_exts:
                        risky_ext_cands.append((sz, cand))
                    if sz > largest_sz:
                        largest_sz = sz
                        largest_cand = cand
                except OSError:
                    continue
            flagged_cands.sort(key=lambda x: x[0])
            risky_ext_cands.sort(key=lambda x: x[0])
            seen_paths: set[Path] = set()
            for _, cand in flagged_cands + risky_ext_cands:
                if cand not in seen_paths:
                    seen_paths.add(cand)
                    hash_candidates.append(cand)
                if len(hash_candidates) >= 16:
                    break
            if largest_cand is not None and largest_cand not in seen_paths and len(hash_candidates) < 16:
                hash_candidates.append(largest_cand)

        total_hashed_bytes = 0
        seen_digests: set[str] = set()
        for idx, cand in enumerate(hash_candidates):
            try:
                sz = cand.stat().st_size
                if idx > 0 and total_hashed_bytes + sz > 512 * 1024 * 1024:
                    continue
                h256 = hashlib.sha256()
                read_b = 0
                with open(cand, "rb") as fh:
                    while read_b < 512 * 1024 * 1024:
                        chunk = fh.read(256 * 1024)
                        if not chunk:
                            break
                        h256.update(chunk)
                        read_b += len(chunk)
                if read_b < 512 * 1024 * 1024:
                    dig = h256.hexdigest()
                    total_hashed_bytes += read_b
                    if not sha256_hex:
                        sha256_hex = dig
                    if dig not in seen_digests:
                        seen_digests.add(dig)
                        candidate_digests.append((cand.name, dig))
            except OSError:
                continue

        crypto = get_crypto()
        sig = crypto.sign_sha512(f"{p.name}:{sha512}".encode("utf-8"))
        fp = crypto.get_public_info()["fingerprint_short"]
    else:
        sha512 = ""
        sig = ""
        fp = ""

    if allow_online_hash and candidate_digests:
        rep_engines_seen: set[str] = set()
        checked_online = False
        for cand_name, dig in candidate_digests[:16]:
            if time.monotonic() - t0 > ds.MAX_SCAN_TIME_SEC:
                break
            rep_engines, rep_hits = ds.lookup_hash_reputation(dig, cfg)
            for eng in rep_engines:
                if eng not in rep_engines_seen:
                    rep_engines_seen.add(eng)
                    engines_used.append(eng)
            if rep_engines:
                checked_online = True
            for hit in rep_hits:
                if len(candidate_digests) > 1 and cand_name and hit.get("severity") in ("high", "medium"):
                    hit = dict(hit, file=cand_name)
                _add(hit)
        if checked_online:
            checks_run.append("Online hash lookup")

    total_findings = len(findings)
    risk_score = ds.compute_risk_score(findings)
    summary = ds.build_summary_text(highest_risk, eff_level, total_findings, len(targets), truncated=truncated)
    duration_ms = int((time.monotonic() - t0) * 1000)

    return {
        "ok": True,
        "name": p.name,
        "path": str(p),
        "is_dir": p.is_dir(),
        "files_scanned": len(targets),
        "risk": highest_risk,
        "risk_score": risk_score,
        "safe": highest_risk in ("clean", "info"),
        "protection_level": eff_level,
        "summary": summary,
        "engines_used": engines_used,
        "checks_run": checks_run,
        "duration_ms": duration_ms,
        "truncated": truncated,
        "total_findings": total_findings,
        "findings": findings[:ds.MAX_FINDINGS],
        "sha256": sha256_hex,
        "sha512": sha512,
        "rsa_signature_sha512": sig,
        "rsa_fingerprint": fp,
    }

def _cleanup_old_zips(zip_dir, max_age_sec=1800):
    now = time.time()
    try:
        for f in Path(zip_dir).glob("*.zip"):
            if now - f.stat().st_mtime > max_age_sec:
                f.unlink(missing_ok=True)
    except OSError:
        pass

def create_safe_zip(paths, allowed_roots, archive_name="kyoko_bundle.zip", max_total_bytes=2 * 1024 ** 3, compression_level="store"):
    """Safely zip one or more files/folders strictly within allowed_roots (skipping symlinks and STATE_DIR secrets)."""
    if not paths:
        return {"ok": False, "error": "No files selected to zip."}
    _ensure_private_dir(CONFIG["TMP_ZIPS_DIR"])
    _cleanup_old_zips(CONFIG["TMP_ZIPS_DIR"])

    norm_roots = [os.path.realpath(os.path.abspath(r)) for r in allowed_roots if r]
    real_state_dir = os.path.realpath(os.path.abspath(str(CONFIG.get("STATE_DIR") or STATE_DIR)))
    secret_files = {
        os.path.realpath(os.path.join(real_state_dir, name))
        for name in _STATE_SECRET_NAMES
    }

    def _is_secret_path(real_path):
        if real_path in secret_files:
            return True
        if os.path.basename(real_path) in _STATE_SECRET_NAMES and (
            real_path == real_state_dir or real_path.startswith(real_state_dir + os.sep)
        ):
            return True
        return False

    def _in_jail(candidate):
        if os.path.islink(candidate):
            return False
        real = os.path.realpath(candidate)
        if _is_secret_path(real):
            return False
        for root in norm_roots:
            if real == root or real.startswith(root + os.sep):
                return True
        return False

    zip_id = secrets.token_hex(12)
    safe_base = re.sub(r'[^a-zA-Z0-9._-]+', '_', str(archive_name or "kyoko_bundle.zip")).strip("._") or "kyoko_bundle"
    if not safe_base.lower().endswith(".zip"):
        safe_base += ".zip"
    out_path = os.path.join(CONFIG["TMP_ZIPS_DIR"], f"{zip_id}__{safe_base}")

    added_files = 0
    total_bytes = 0
    seen_arcnames = set()

    lvl_map = {"store": (zipfile.ZIP_STORED, None), "fast": (zipfile.ZIP_DEFLATED, 1), "balanced": (zipfile.ZIP_DEFLATED, 6), "max": (zipfile.ZIP_DEFLATED, 9), "best": (zipfile.ZIP_DEFLATED, 9)}
    comp_mode, comp_lvl = lvl_map.get(str(compression_level or "store").lower(), (zipfile.ZIP_STORED, None))
    zf_kwargs = {"compression": comp_mode}
    if comp_lvl is not None:
        zf_kwargs["compresslevel"] = comp_lvl
    with zipfile.ZipFile(out_path, "w", **zf_kwargs) as zf:
        for raw_p in paths:
            if not raw_p or os.path.islink(raw_p) or not os.path.exists(raw_p):
                continue
            p = Path(raw_p)
            if p.is_symlink() or not _in_jail(str(p)):
                continue
            if p.is_file():
                sz = p.stat().st_size
                if total_bytes + sz > max_total_bytes:
                    break
                arc = p.name
                idx = 1
                while arc in seen_arcnames:
                    arc = f"{p.stem}_{idx}{p.suffix}"
                    idx += 1
                seen_arcnames.add(arc)
                zf.write(p, arc)
                added_files += 1
                total_bytes += sz
            elif p.is_dir():
                for child in sorted(p.rglob("*")):
                    if child.is_symlink() or not child.is_file() or not _in_jail(str(child)):
                        continue
                    sz = child.stat().st_size
                    if total_bytes + sz > max_total_bytes:
                        break
                    rel = str(Path(p.name) / child.relative_to(p)).replace("\\", "/")
                    if rel in seen_arcnames:
                        continue
                    seen_arcnames.add(rel)
                    zf.write(child, rel)
                    added_files += 1
                    total_bytes += sz

    if added_files == 0:
        try:
            os.unlink(out_path)
        except OSError:
            pass
        return {"ok": False, "error": "No accessible files found to zip inside allowed download folders."}

    _chmod_private(out_path, 0o600)
    zip_size = os.path.getsize(out_path)
    return {
        "ok": True,
        "zip_id": zip_id,
        "filename": safe_base,
        "path": out_path,
        "files_count": added_files,
        "size": zip_size,
    }

_VAULT_ARGON2ID_MEM_KIB = 65536
_VAULT_ARGON2ID_TIME = 3
_VAULT_ARGON2ID_PAR = 4


def _derive_argon2id_key(passphrase: str, salt: bytes, memory_kib: int, iterations: int, parallelism: int):
    """Derive a 32-byte key with Argon2id (v0x13) via argon2-cffi or cryptography>=44."""
    pw_bytes = str(passphrase or "").encode("utf-8")
    try:
        from argon2.low_level import Type, hash_secret_raw
        return hash_secret_raw(
            secret=pw_bytes,
            salt=salt,
            time_cost=iterations,
            memory_cost=memory_kib,
            parallelism=parallelism,
            hash_len=32,
            type=Type.ID,
        )
    except ImportError:
        pass
    try:
        from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
        return Argon2id(
            salt=salt,
            length=32,
            iterations=iterations,
            lanes=parallelism,
            memory_cost=memory_kib,
        ).derive(pw_bytes)
    except Exception:
        return None


_VAULT_FORMAT_V1 = "KYOKO-E2EE-VAULT-1"
_VAULT_FORMAT_V2 = "KYOKO-E2EE-VAULT-2"
_VAULT_ORIGIN_V2 = "kyoko.vault"
_VAULT_FEATURE_PROFILE_KEY = b"KYOKO::FEATURE-PROFILE::V2"
_VAULT_ENVELOPE_SEAL_KEY = b"KYOKO::VAULT-ORIGIN-SEAL::V2"
_VAULT_APP_DOMAIN_TAG = b"KYOKO-TORRENT-E2EE-V2"
_VAULT_FEATURE_KEYS = (
    "auto_update_check",
    "deep_content_scan",
    "dht",
    "e2ee_backup_enabled",
    "ephemeral_mode",
    "malware_guard",
    "malware_magic_scan",
    "pex",
    "proxy_enabled",
    "rss_enabled",
    "safe_search",
    "security_protection_level",
    "theme",
    "upnp",
)


def _vault_hmac_sha512(key_bytes, *parts):
    m = hmac.new(key_bytes, digestmod=hashlib.sha512)
    for part in parts:
        m.update(part)
    return m.digest()


def _compute_vault_feature_code(data_obj, salt):
    canonical = "kyoko.features.v2:"
    settings_obj = None
    if isinstance(data_obj, dict):
        if isinstance(data_obj.get("settings"), dict):
            settings_obj = data_obj["settings"]
        else:
            settings_obj = data_obj
    if isinstance(settings_obj, dict):
        for k in _VAULT_FEATURE_KEYS:
            canonical += f"{k}="
            v = settings_obj.get(k)
            if isinstance(v, bool):
                canonical += "1" if v else "0"
            elif isinstance(v, str):
                canonical += v.strip().lower()
            elif isinstance(v, (int, float)):
                canonical += str(v)
            else:
                canonical += "-"
            canonical += ";"
    digest = _vault_hmac_sha512(_VAULT_FEATURE_PROFILE_KEY, canonical.encode("utf-8"), b"|", salt)
    return "KYK-" + digest[:8].hex().upper()


def _is_valid_feature_code(code):
    if not isinstance(code, str) or not code.startswith("KYK-"):
        return False
    rest = code[4:]
    return len(rest) == 16 and all(c in "0123456789abcdefABCDEF" for c in rest)


def _derive_v2_subkeys(base_key, feature_code):
    fc_bytes = feature_code.encode("ascii")
    enc_key = _vault_hmac_sha512(
        base_key, b"KYOKO-VAULT-V2::ENC-KEY::", fc_bytes, b"::", _VAULT_APP_DOMAIN_TAG
    )[:32]
    auth_key = _vault_hmac_sha512(
        base_key, b"KYOKO-VAULT-V2::AUTH-KEY::", fc_bytes, b"::", _VAULT_APP_DOMAIN_TAG
    )[:32]
    return enc_key, auth_key


def _compute_kyoko_seal(algorithm, feature_code, salt, nonce, ct):
    return _vault_hmac_sha512(
        _VAULT_ENVELOPE_SEAL_KEY,
        _VAULT_FORMAT_V2.encode("ascii"),
        b"|",
        algorithm.encode("ascii"),
        b"|",
        feature_code.encode("ascii"),
        b"|",
        salt,
        nonce,
        ct,
    ).hex()


def _compute_vault_mac(auth_key, feature_code, salt, nonce, ct, kyoko_seal):
    return _vault_hmac_sha512(
        auth_key,
        b"KYOKO-VAULT-MAC-V2|",
        feature_code.encode("ascii"),
        b"|",
        salt,
        nonce,
        ct,
        kyoko_seal.encode("ascii"),
    ).hex()


def encrypt_e2ee_vault(data_obj, passphrase):
    """Encrypt any JSON-serializable object end-to-end with KYOKO-E2EE-VAULT-2 (AES-256-GCM + Argon2id + feature-bound HMAC-SHA512)."""
    pw = str(passphrase or "")
    if len(pw) < 12:
        return {"ok": False, "error": "Passphrase must be at least 12 characters."}
    raw = json.dumps(data_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(12)
    feature_code = _compute_vault_feature_code(data_obj, salt)
    base_key = _derive_argon2id_key(pw, salt, _VAULT_ARGON2ID_MEM_KIB, _VAULT_ARGON2ID_TIME, _VAULT_ARGON2ID_PAR)
    use_argon2 = base_key is not None
    if not use_argon2:
        base_key = hashlib.pbkdf2_hmac("sha512", pw.encode("utf-8"), salt, 210000, dklen=32)
    algo = "AES-256-GCM+ARGON2ID" if use_argon2 else "AES-256-GCM+PBKDF2-SHA512"
    enc_key, auth_key = _derive_v2_subkeys(base_key, feature_code)
    aad = f"KYOKO-E2EE-V2|{feature_code}|{algo}".encode("ascii")
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        ct = AESGCM(enc_key).encrypt(nonce, raw, aad)
    except Exception as e:
        return {"ok": False, "error": f"AES-256-GCM unavailable: {e}"}
    kyoko_seal = _compute_kyoko_seal(algo, feature_code, salt, nonce, ct)
    vault_mac = _compute_vault_mac(auth_key, feature_code, salt, nonce, ct, kyoko_seal)
    crypto = get_crypto()
    sig = crypto.sign_sha512(salt + nonce + ct)
    out = {
        "ok": True,
        "format": _VAULT_FORMAT_V2,
        "kyoko_origin": _VAULT_ORIGIN_V2,
        "algorithm": algo,
        "kdf_iterations": _VAULT_ARGON2ID_TIME if use_argon2 else 210000,
        "feature_code": feature_code,
        "salt_b64": base64.b64encode(salt).decode("ascii"),
        "nonce_b64": base64.b64encode(nonce).decode("ascii"),
        "ciphertext_b64": base64.b64encode(ct).decode("ascii"),
        "sha512": hashlib.sha512(ct).hexdigest(),
        "kyoko_seal": kyoko_seal,
        "vault_mac": vault_mac,
        "rsa_signature_sha512": sig,
        "rsa_fingerprint": crypto.get_public_info().get("fingerprint_short", ""),
    }
    if use_argon2:
        out["kdf"] = "argon2id"
        out["kdf_memory_kib"] = _VAULT_ARGON2ID_MEM_KIB
        out["kdf_parallelism"] = _VAULT_ARGON2ID_PAR
    return out


def decrypt_e2ee_vault(vault_obj, passphrase):
    """Verify and decrypt a KYOKO-E2EE-VAULT-2 (or legacy VAULT-1) encrypted backup back into JSON."""
    if not isinstance(vault_obj, dict) or not vault_obj.get("ciphertext_b64"):
        return {"ok": False, "error": "Not a valid Kyoko encrypted vault file."}
    fmt = vault_obj.get("format")
    if fmt == _VAULT_FORMAT_V2:
        is_v2 = True
    elif fmt == _VAULT_FORMAT_V1:
        is_v2 = False
    else:
        return {"ok": False, "error": "Unsupported or unrecognized vault format. Only Kyoko vaults are accepted."}
    algo = vault_obj.get("algorithm")
    if algo is not None and algo not in ("AES-256-GCM+ARGON2ID", "AES-256-GCM+PBKDF2-SHA512"):
        return {"ok": False, "error": "Unsupported E2EE vault algorithm."}
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        salt = base64.b64decode(vault_obj["salt_b64"], validate=True)
        nonce = base64.b64decode(vault_obj["nonce_b64"], validate=True)
        ct = base64.b64decode(vault_obj["ciphertext_b64"], validate=True)
        if len(salt) != 16 or len(nonce) != 12 or len(ct) < 16:
            return {"ok": False, "error": "Invalid E2EE vault parameters."}
        sha_expected = str(vault_obj.get("sha512") or "").lower()
        if sha_expected:
            if not hmac.compare_digest(hashlib.sha512(ct).hexdigest(), sha_expected):
                return {"ok": False, "error": "Vault verification failed: checksum mismatch."}
        elif is_v2:
            return {"ok": False, "error": "Vault verification failed: missing SHA-512 digest."}

        feature_code = None
        seal_low = None
        if is_v2:
            if vault_obj.get("kyoko_origin") != _VAULT_ORIGIN_V2:
                return {"ok": False, "error": "Vault verification failed: file was not created by Kyoko."}
            feature_code = vault_obj.get("feature_code")
            if not _is_valid_feature_code(feature_code):
                return {"ok": False, "error": "Vault verification failed: missing or invalid Kyoko feature code."}
            seal_low = str(vault_obj.get("kyoko_seal") or "").lower()
            if len(seal_low) != 128:
                return {"ok": False, "error": "Vault verification failed: missing Kyoko origin seal."}
            expected_seal = _compute_kyoko_seal(algo or "AES-256-GCM+ARGON2ID", feature_code, salt, nonce, ct)
            if not hmac.compare_digest(expected_seal, seal_low):
                return {"ok": False, "error": "Vault verification failed: invalid Kyoko authenticity seal."}
            if len(str(vault_obj.get("vault_mac") or "")) != 128:
                return {"ok": False, "error": "Vault verification failed: missing vault authentication MAC."}

        if algo == "AES-256-GCM+ARGON2ID":
            iters = int(vault_obj.get("kdf_iterations") or _VAULT_ARGON2ID_TIME)
            mem_kib = int(vault_obj.get("kdf_memory_kib") or _VAULT_ARGON2ID_MEM_KIB)
            par = int(vault_obj.get("kdf_parallelism") or _VAULT_ARGON2ID_PAR)
            if not (2 <= iters <= 10 and 16_384 <= mem_kib <= 262_144 and 1 <= par <= 8):
                return {"ok": False, "error": "E2EE vault Argon2id parameters out of allowed range."}
            base_key = _derive_argon2id_key(str(passphrase or ""), salt, mem_kib, iters, par)
            if base_key is None:
                return {"ok": False, "error": "Argon2id KDF unavailable; install argon2-cffi or cryptography>=44."}
        else:
            raw_iters = vault_obj.get("kdf_iterations")
            iters = int(210000 if raw_iters is None else raw_iters)
            if iters < 100_000 or iters > 500_000:
                return {"ok": False, "error": "E2EE vault KDF iterations out of allowed range (100000..500000)."}
            base_key = hashlib.pbkdf2_hmac("sha512", str(passphrase or "").encode("utf-8"), salt, iters, dklen=32)

        if is_v2:
            enc_key, auth_key = _derive_v2_subkeys(base_key, feature_code)
            expected_mac = _compute_vault_mac(auth_key, feature_code, salt, nonce, ct, seal_low)
            actual_mac = str(vault_obj.get("vault_mac") or "").lower()
            if not hmac.compare_digest(expected_mac, actual_mac):
                return {"ok": False, "error": "Decryption failed: wrong passphrase or tampered vault."}
            compression = str(vault_obj.get("compression") or "").strip().lower()
            if compression == "zlib":
                import zlib
                aad = f"KYOKO-E2EE-V2|{feature_code}|{algo or 'AES-256-GCM+ARGON2ID'}|zlib".encode("ascii")
                pt_comp = AESGCM(enc_key).decrypt(nonce, ct, aad)
                dobj = zlib.decompressobj()
                pt = dobj.decompress(pt_comp, 16 * 1024 * 1024)
                if dobj.unconsumed_tail:
                    return {"ok": False, "error": "Decryption failed: vault payload exceeds maximum allowed size."}
            elif compression in ("", "none"):
                aad = f"KYOKO-E2EE-V2|{feature_code}|{algo or 'AES-256-GCM+ARGON2ID'}".encode("ascii")
                pt = AESGCM(enc_key).decrypt(nonce, ct, aad)
            else:
                return {"ok": False, "error": "Unsupported E2EE vault compression format."}
        else:
            pt = AESGCM(base_key).decrypt(nonce, ct, b"KYOKO-E2EE-V1")
        return {"ok": True, "data": json.loads(pt.decode("utf-8"))}
    except Exception:
        return {"ok": False, "error": "Decryption failed: wrong passphrase or tampered vault."}


from app.core.security_net import (  # noqa: E402, F401
    _get_or_create_at_rest_key,
    _is_ip_allowed_for_policy,
    _is_non_public_ip,
    _resolve_pinned_public_ip,
    _unwrap_ip,
    decrypt_json_at_rest,
    decrypt_secret_at_rest,
    encrypt_json_at_rest,
    encrypt_secret_at_rest,
    get_at_rest_key_storage_backend,
    install_sanitized_excepthook,
    sanitize_log_text,
    open_safe_external_url,
    panic_wipe_traces,
    validate_safe_external_url,
)
