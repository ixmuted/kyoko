import os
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
    _ensure_private_dir(CONFIG["STATE_DIR"])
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
    _ensure_private_dir(CONFIG["STATE_DIR"])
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
        _ensure_private_dir(CONFIG["STATE_DIR"])
        priv_path = CONFIG["RSA_PRIVATE_FILE"]
        pub_path = CONFIG["RSA_PUBLIC_FILE"]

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


def scan_path_security(path, blocked_exts=None, magic_scan=True, strict=False, include_hash=True):
    """Inspect a file or directory for malware indicators + compute SHA-512."""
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

    targets = [p] if p.is_file() else sorted(itertools.islice((f for f in p.rglob("*") if f.is_file() and not f.is_symlink()), 250))
    findings = []
    highest_risk = "clean"
    risk_rank = {"clean": 0, "low": 1, "medium": 2, "high": 3}

    for f in targets:
        suffixes = [s.lower().rstrip(" .") for s in Path(f.name.rstrip(" .")).suffixes]
        last_ext = suffixes[-1] if suffixes else ""

        for sev, reason in _check_filename_indicators(f.name, custom_blocked, strict=strict):
            findings.append({"file": f.name, "severity": sev, "reason": reason})
            if risk_rank[sev] > risk_rank[highest_risk]:
                highest_risk = sev

        head = b""
        if magic_scan:
            try:
                with open(f, "rb") as fh:
                    head = fh.read(16)
                for sig, label, sev in MAGIC_SIGNATURES:
                    if head.startswith(sig):
                        eff_sev = "high" if (last_ext in BENIGN_MASK_EXTENSIONS and sev in ("medium", "high")) else sev
                        eff_reason = (
                            f"Disguised executable ({last_ext} with {label})"
                            if last_ext in BENIGN_MASK_EXTENSIONS
                            else f"Magic-byte match: {label}"
                        )
                        findings.append({
                            "file": f.name,
                            "severity": eff_sev,
                            "reason": eff_reason,
                        })
                        if risk_rank[eff_sev] > risk_rank[highest_risk]:
                            highest_risk = eff_sev
                        break
            except OSError:
                pass

        is_zip_like = last_ext in _ZIP_ARCHIVE_EXTENSIONS or head.startswith(b"PK\x03\x04")
        if is_zip_like:
            zip_encrypted, inner_entries = _inspect_zip_central_directory(f)
            if strict and zip_encrypted:
                findings.append({
                    "file": f.name,
                    "severity": "high",
                    "reason": "Password-protected ZIP archive detected (Strict mode)",
                })
                if risk_rank["high"] > risk_rank[highest_risk]:
                    highest_risk = "high"
            inner_hits_added = 0
            for raw_inner in inner_entries:
                if inner_hits_added >= 5:
                    break
                inner_norm = str(raw_inner).replace("\\", "/")
                inner_name = Path(inner_norm).name or inner_norm
                inner_low = inner_name.lower().rstrip(" .")
                inner_parts = [s.lower().rstrip(" .") for s in Path(inner_name.rstrip(" .")).suffixes]
                inner_ext = inner_parts[-1] if inner_parts else ""
                if inner_norm.startswith("/") or (len(inner_norm) >= 2 and inner_norm[1] == ":" and inner_norm[0].isalpha()):
                    findings.append({
                        "file": f"{f.name}!/{inner_name}",
                        "severity": "high",
                        "reason": f"Archive contains absolute path entry ({inner_norm})",
                    })
                    highest_risk = "high"
                    inner_hits_added += 1
                    continue
                if inner_low == "classes.dex" or inner_ext in (".dex", ".odex"):
                    findings.append({
                        "file": f"{f.name}!/{inner_name}",
                        "severity": "high",
                        "reason": f"Archive contains Android Dalvik bytecode ({inner_name})",
                    })
                    highest_risk = "high"
                    inner_hits_added += 1
                    continue
                inner_indicators = _check_filename_indicators(inner_name, custom_blocked, strict=strict, raw_name=raw_inner)
                for sev, reason in inner_indicators:
                    eff_sev = "high" if (sev == "high" or inner_ext in _INNER_ARCHIVE_HIGH_EXTS) else sev
                    findings.append({
                        "file": f"{f.name}!/{inner_name}",
                        "severity": eff_sev,
                        "reason": f"Inside archive ({inner_name}): {reason}",
                    })
                    if risk_rank[eff_sev] > risk_rank[highest_risk]:
                        highest_risk = eff_sev
                    inner_hits_added += 1
                    break

    if include_hash:
        sha512 = compute_sha512(p)
        crypto = get_crypto()
        sig = crypto.sign_sha512(f"{p.name}:{sha512}".encode("utf-8"))
        fp = crypto.get_public_info()["fingerprint_short"]
    else:
        sha512 = ""
        sig = ""
        fp = ""
    return {
        "ok": True,
        "name": p.name,
        "path": str(p),
        "is_dir": p.is_dir(),
        "files_scanned": len(targets),
        "risk": highest_risk,
        "safe": highest_risk == "clean",
        "findings": findings[:50],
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

    lvl_map = {"store": (zipfile.ZIP_STORED, None), "fast": (zipfile.ZIP_DEFLATED, 1), "balanced": (zipfile.ZIP_DEFLATED, 6), "max": (zipfile.ZIP_DEFLATED, 9)}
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

def encrypt_e2ee_vault(data_obj, passphrase):
    """Encrypt any JSON-serializable object end-to-end with AES-256-GCM + PBKDF2-SHA512."""
    pw = str(passphrase or "")
    if len(pw) < 12:
        return {"ok": False, "error": "Passphrase must be at least 12 characters."}
    raw = json.dumps(data_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(12)
    key = hashlib.pbkdf2_hmac("sha512", pw.encode("utf-8"), salt, 210000, dklen=32)
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        ct = AESGCM(key).encrypt(nonce, raw, b"KYOKO-E2EE-V1")
        algo = "AES-256-GCM+PBKDF2-SHA512"
    except Exception as e:
        return {"ok": False, "error": f"AES-256-GCM unavailable: {e}"}
    crypto = get_crypto()
    sig = crypto.sign_sha512(salt + nonce + ct)
    return {
        "ok": True,
        "format": "KYOKO-E2EE-VAULT-1",
        "algorithm": algo,
        "kdf_iterations": 210000,
        "salt_b64": base64.b64encode(salt).decode("ascii"),
        "nonce_b64": base64.b64encode(nonce).decode("ascii"),
        "ciphertext_b64": base64.b64encode(ct).decode("ascii"),
        "sha512": hashlib.sha512(ct).hexdigest(),
        "rsa_signature_sha512": sig,
        "rsa_fingerprint": crypto.get_public_info().get("fingerprint_short", ""),
    }

def decrypt_e2ee_vault(vault_obj, passphrase):
    """Decrypt an AES-256-GCM + PBKDF2-SHA512 vault back into JSON."""
    if not isinstance(vault_obj, dict) or not vault_obj.get("ciphertext_b64"):
        return {"ok": False, "error": "Invalid E2EE vault object."}
    if vault_obj.get("format") != "KYOKO-E2EE-VAULT-1":
        return {"ok": False, "error": "Unsupported E2EE vault format."}
    algo = vault_obj.get("algorithm")
    if algo is not None and algo != "AES-256-GCM+PBKDF2-SHA512":
        return {"ok": False, "error": "Unsupported E2EE vault algorithm."}
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        salt = base64.b64decode(vault_obj["salt_b64"], validate=True)
        nonce = base64.b64decode(vault_obj["nonce_b64"], validate=True)
        ct = base64.b64decode(vault_obj["ciphertext_b64"], validate=True)
        if len(salt) != 16 or len(nonce) != 12:
            return {"ok": False, "error": "Invalid E2EE vault parameters."}
        raw_iters = vault_obj.get("kdf_iterations")
        iters = int(210000 if raw_iters is None else raw_iters)
        if iters < 100_000 or iters > 500_000:
            return {"ok": False, "error": "E2EE vault KDF iterations out of allowed range (100000..500000)."}
        key = hashlib.pbkdf2_hmac("sha512", str(passphrase or "").encode("utf-8"), salt, iters, dklen=32)
        pt = AESGCM(key).decrypt(nonce, ct, b"KYOKO-E2EE-V1")
        return {"ok": True, "data": json.loads(pt.decode("utf-8"))}
    except Exception:
        return {"ok": False, "error": "Decryption failed: wrong passphrase or tampered vault."}

def _is_non_public_ip(ip):
    """Return True if an IPv4/IPv6 address (incl. mapped/CGNAT/special ranges) is non-public."""
    from app.core.guards import is_non_public_ip
    return is_non_public_ip(ip)

_LAN_NETS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("fc00::/7"),
)
_ALWAYS_BLOCKED_NETS = (
    ipaddress.ip_network("169.254.0.0/16"),  # link-local & cloud metadata
    ipaddress.ip_network("100.64.0.0/10"),   # CGNAT
    ipaddress.ip_network("0.0.0.0/8"),       # unspecified
    ipaddress.ip_network("198.18.0.0/15"),   # benchmark
    ipaddress.ip_network("224.0.0.0/4"),     # multicast
    ipaddress.ip_network("240.0.0.0/4"),     # reserved / broadcast
    ipaddress.ip_network("fe80::/10"),       # IPv6 link-local
    ipaddress.ip_network("ff00::/8"),        # IPv6 multicast
    ipaddress.ip_network("fd00:ec2::/32"),   # AWS IMDSv2 IPv6
)

def _unwrap_ip(ip):
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return ip.ipv4_mapped
        if ip in ipaddress.ip_network("64:ff9b::/96"):
            return ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
    return ip

def _is_ip_allowed_for_policy(ip, allow_lan=False, allow_loopback=False):
    """Strict per-class SSRF check. Cloud metadata, link-local, CGNAT, and multicast are ALWAYS blocked."""
    uip = _unwrap_ip(ip)
    if uip.is_unspecified or uip.is_multicast or uip.is_link_local:
        return False
    for net in _ALWAYS_BLOCKED_NETS:
        if uip.version == net.version and uip in net:
            return False
    if uip.is_loopback:
        return bool(allow_loopback)
    if any(uip.version == net.version and uip in net for net in _LAN_NETS):
        return bool(allow_lan)
    return not _is_non_public_ip(uip)

def validate_safe_external_url(url, allow_lan=False, allow_loopback=False, blocked_ports=None):
    """Block file://, metadata, and non-public IPs unless explicitly scoped to LAN/loopback custom indexers."""
    raw = str(url or "").strip()
    if raw.lower().startswith("magnet:?"):
        return True, raw, ""
    if "://" not in raw and not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw):
        raw = "https://" + raw
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme.lower() not in ("http", "https"):
        return False, "", "Only http:// and https:// URLs are allowed."
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    if not host or host.endswith(".internal") or host in ("metadata.google.internal", "metadata", "instance-data"):
        return False, "", "Blocked internal/metadata hostname (SSRF protection)."
    is_loopback_host = host in ("localhost", "localhost.localdomain") or host.endswith(".localhost")
    is_mdns_host = host.endswith(".local")
    if is_loopback_host and not allow_loopback:
        return False, "", "Blocked localhost hostname (SSRF protection)."
    if is_mdns_host and not allow_lan:
        return False, "", "Blocked .local hostname (SSRF protection)."
    bports = {int(p) for p in (blocked_ports or ()) if p}
    try:
        packed = socket.inet_aton(host)
        ip = ipaddress.IPv4Address(packed)
        if not _is_ip_allowed_for_policy(ip, allow_lan=allow_lan, allow_loopback=allow_loopback):
            return False, "", f"Blocked non-public IP address ({ip}) by SSRF guard."
        if _unwrap_ip(ip).is_loopback and port in bports:
            return False, "", "Blocked loopback request targeting Kyoko's own port (SSRF protection)."
    except OSError:
        pass
    try:
        infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
        if not infos:
            return False, "", "Could not resolve hostname (SSRF protection)."
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if not _is_ip_allowed_for_policy(ip, allow_lan=allow_lan, allow_loopback=allow_loopback):
                return False, "", f"Blocked non-public IP address ({ip}) by SSRF guard."
            if _unwrap_ip(ip).is_loopback and port in bports:
                return False, "", "Blocked loopback request targeting Kyoko's own port (SSRF protection)."
    except socket.gaierror:
        try:
            ip = ipaddress.ip_address(host)
            if not _is_ip_allowed_for_policy(ip, allow_lan=allow_lan, allow_loopback=allow_loopback):
                return False, "", f"Blocked non-public IP ({ip}) by SSRF guard."
            if _unwrap_ip(ip).is_loopback and port in bports:
                return False, "", "Blocked loopback request targeting Kyoko's own port (SSRF protection)."
        except ValueError:
            return False, "", "Could not resolve hostname (SSRF protection)."
    except Exception as e:
        return False, "", f"Invalid URL: {e}"
    return True, raw, ""

def _resolve_pinned_public_ip(host, port, allow_lan=False, allow_loopback=False):
    """Resolve host and return (ip_str, family) only if ALL returned addresses match the SSRF policy."""
    infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    if not infos:
        raise OSError("Could not resolve hostname.")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not _is_ip_allowed_for_policy(ip, allow_lan=allow_lan, allow_loopback=allow_loopback):
            raise ValueError(f"Blocked non-public IP address ({ip}) by SSRF guard.")
    return infos[0][4][0], infos[0][0]

def open_safe_external_url(url, headers=None, timeout=10, max_redirects=5, proxy=None, allow_lan=False, allow_loopback=False, blocked_ports=None):
    """Fetch an external HTTP(S) URL with DNS-rebinding IP pinning, per-hop redirect checks, and per-request SOCKS/HTTP proxy support."""
    import http.client
    import ssl
    import urllib.error

    current_url = url
    req_headers = dict(headers or {})
    proxy_str = str(proxy or "").strip()

    proxy_parsed = None
    if proxy_str:
        p = urllib.parse.urlparse(proxy_str if "://" in proxy_str else f"http://{proxy_str}")
        scheme_p = (p.scheme or "").lower()
        if scheme_p not in ("http", "https", "socks4", "socks4a", "socks5", "socks5h"):
            raise urllib.error.URLError("Unsupported proxy scheme (fail-closed).")
        if scheme_p.startswith("socks"):
            try:
                import socks as _socks  # noqa: F401
            except Exception:
                raise urllib.error.URLError("SOCKS proxy requires PySocks (fail-closed).")
        proxy_parsed = p

    initial_origin = None
    started_local = False
    for hop in range(max_redirects + 1):
        hop_lan = allow_lan if (hop == 0 or started_local) else False
        hop_loop = allow_loopback if (hop == 0 or started_local) else False
        ok, clean, err = validate_safe_external_url(
            current_url,
            allow_lan=hop_lan,
            allow_loopback=hop_loop,
            blocked_ports=blocked_ports,
        )
        if not ok:
            raise urllib.error.URLError(err or "Blocked URL")

        parsed = urllib.parse.urlparse(clean)
        scheme = parsed.scheme.lower()
        host = (parsed.hostname or "").strip().lower().rstrip(".")
        port = parsed.port or (443 if scheme == "https" else 80)
        if hop == 0:
            initial_origin = (host, port)
            try:
                _p_ip, _ = _resolve_pinned_public_ip(host, port, allow_lan=hop_lan, allow_loopback=hop_loop)
                started_local = _is_non_public_ip(ipaddress.ip_address(_p_ip))
            except Exception:
                started_local = False
        elif started_local and (host, port) != initial_origin:
            raise urllib.error.URLError("Blocked cross-host redirect from local/LAN custom indexer (SSRF protection).")
        target = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")

        hdrs = dict(req_headers)
        if not any(k.lower() == "host" for k in hdrs):
            default_port = 443 if scheme == "https" else 80
            hdrs["Host"] = f"[{host}]" if ":" in host else host
            if port != default_port:
                hdrs["Host"] += f":{port}"

        conn = None
        try:
            if proxy_parsed is not None and (proxy_parsed.scheme or "").lower() in ("http", "https"):
                phost = proxy_parsed.hostname or ""
                pport = proxy_parsed.port or (443 if proxy_parsed.scheme.lower() == "https" else 8080)
                if proxy_parsed.scheme.lower() == "https":
                    conn = http.client.HTTPSConnection(phost, pport, timeout=timeout, context=ssl.create_default_context())
                else:
                    conn = http.client.HTTPConnection(phost, pport, timeout=timeout)
                if scheme == "https":
                    conn.set_tunnel(host, port)
                else:
                    target = clean
                if proxy_parsed.username is not None:
                    creds = f"{urllib.parse.unquote(proxy_parsed.username)}:{urllib.parse.unquote(proxy_parsed.password or '')}".encode("utf-8")
                    hdrs["Proxy-Authorization"] = "Basic " + base64.b64encode(creds).decode("ascii")
            elif proxy_parsed is not None and (proxy_parsed.scheme or "").lower().startswith("socks"):
                import socks as _socks
                pscheme = proxy_parsed.scheme.lower()
                stype = _socks.SOCKS4 if pscheme in ("socks4", "socks4a") else _socks.SOCKS5
                rdns = pscheme in ("socks5h", "socks4a", "socks5")
                phost = proxy_parsed.hostname or ""
                pport = proxy_parsed.port or 1080
                puser = urllib.parse.unquote(proxy_parsed.username) if proxy_parsed.username else None
                ppass = urllib.parse.unquote(proxy_parsed.password) if proxy_parsed.password else None

                class _SocksMixin:
                    def _make_socks_sock(self):
                        s = _socks.socksocket()
                        s.set_proxy(stype, phost, pport, rdns=rdns, username=puser, password=ppass)
                        s.settimeout(self.timeout)
                        s.connect((host, port))
                        return s

                if scheme == "https":
                    ctx = ssl.create_default_context()

                    class _SocksHTTPSConnection(_SocksMixin, http.client.HTTPSConnection):
                        def connect(self):
                            raw_s = self._make_socks_sock()
                            self.sock = ctx.wrap_socket(raw_s, server_hostname=host)

                    conn = _SocksHTTPSConnection(host, port, timeout=timeout, context=ctx)
                else:
                    class _SocksHTTPConnection(_SocksMixin, http.client.HTTPConnection):
                        def connect(self):
                            self.sock = self._make_socks_sock()

                    conn = _SocksHTTPConnection(host, port, timeout=timeout)
            else:
                try:
                    pinned_ip, _fam = _resolve_pinned_public_ip(host, port, allow_lan=hop_lan, allow_loopback=hop_loop)
                except ValueError as ve:
                    raise urllib.error.URLError(str(ve))
                except Exception as e:
                    raise urllib.error.URLError(f"Could not resolve hostname: {e}")

                if scheme == "https":
                    ctx = ssl.create_default_context()

                    class _PinnedHTTPSConnection(http.client.HTTPSConnection):
                        def connect(self):
                            raw_s = socket.create_connection((pinned_ip, port), self.timeout, self.source_address)
                            if self._tunnel_host:
                                self.sock = raw_s
                                self._tunnel()
                            self.sock = ctx.wrap_socket(raw_s, server_hostname=host)

                    conn = _PinnedHTTPSConnection(host, port, timeout=timeout, context=ctx)
                else:
                    class _PinnedHTTPConnection(http.client.HTTPConnection):
                        def connect(self):
                            self.sock = socket.create_connection((pinned_ip, port), self.timeout, self.source_address)

                    conn = _PinnedHTTPConnection(host, port, timeout=timeout)

            conn.request("GET", target, headers=hdrs)
            resp = conn.getresponse()

            if resp.status in (301, 302, 303, 307, 308):
                loc = resp.getheader("Location")
                resp.read()
                resp.close()
                conn.close()
                if not loc:
                    raise urllib.error.URLError("Redirect missing Location header.")
                if hop >= max_redirects:
                    raise urllib.error.URLError("Too many redirects (SSRF guard).")
                current_url = urllib.parse.urljoin(clean, loc)
                continue

            # Wrap response so closing it also closes the underlying connection
            class _ManagedResponse:
                def __init__(self, r, c, final_url):
                    self._r = r
                    self._c = c
                    self.url = final_url
                    self.status = r.status
                    self.code = r.status
                    self.headers = r.headers
                    self.msg = r.reason

                def read(self, amt=None):
                    return self._r.read(amt)

                def readline(self, limit=-1):
                    return self._r.readline(limit)

                def geturl(self):
                    return self.url

                def close(self):
                    try:
                        self._r.close()
                    finally:
                        try:
                            self._c.close()
                        except Exception:
                            pass

                def __enter__(self):
                    return self

                def __exit__(self, *args):
                    self.close()
                    return False

            return _ManagedResponse(resp, conn, clean)
        except urllib.error.URLError:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
            raise
        except Exception as e:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
            raise urllib.error.URLError(str(e))

    raise urllib.error.URLError("Too many redirects (SSRF guard).")

def panic_wipe_traces():
    """Atomically purge history, search history, session state, cached torrents, temp zips, and logs."""
    removed = []
    state_dir = CONFIG.get("STATE_DIR") or STATE_DIR
    for key in ("HISTORY_FILE", "SEARCH_HISTORY_FILE", "SECURITY_LOG_FILE", "QUEUE_FILE", "UPLOADS_FILE"):
        fp = CONFIG.get(key)
        if fp and os.path.isfile(fp):
            try:
                os.remove(fp)
                removed.append(os.path.basename(fp))
            except OSError:
                pass
    for rel_file in ("aria2.log", "dht.dat", "dht6.dat", "lt_session.state", "daily_usage.json", "queue.json", "uploads.json"):
        fp = os.path.join(state_dir, rel_file)
        if os.path.isfile(fp):
            try:
                os.remove(fp)
                removed.append(rel_file)
            except OSError:
                pass
    zdir = CONFIG.get("TMP_ZIPS_DIR")
    if zdir and os.path.isdir(zdir):
        shutil.rmtree(zdir, ignore_errors=True)
        _ensure_private_dir(zdir)
        removed.append("tmp_zips")
    for rel_dir in ("torrents", "created", "fastresume"):
        dpath = os.path.join(state_dir, rel_dir)
        if os.path.isdir(dpath):
            shutil.rmtree(dpath, ignore_errors=True)
            _ensure_private_dir(dpath)
            removed.append(rel_dir)
    return {"ok": True, "wiped": removed}


def _get_or_create_at_rest_key():
    """Load or generate a machine-local 256-bit AES-GCM key atomically with 0600 permissions."""
    key_path = Path(CONFIG["STATE_DIR"]) / ".kyoko_aes256.key"
    try:
        if key_path.is_file() and not key_path.is_symlink():
            raw = key_path.read_bytes()
            if len(raw) == 32:
                _chmod_private(key_path, 0o600)
                return raw
    except OSError:
        pass
    key = os.urandom(32)
    try:
        _atomic_write_private(str(key_path), key)
    except OSError:
        pass
    return key


def encrypt_secret_at_rest(plaintext: str) -> str:
    """Encrypt a sensitive string using AES-256-GCM with a local 256-bit key."""
    if not plaintext:
        return ""
    if plaintext.startswith("aes256gcm:"):
        return plaintext
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = _get_or_create_at_rest_key()
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), b"KYOKO-AT-REST-V1")
    return "aes256gcm:" + base64.b64encode(nonce + ct).decode("ascii")


def decrypt_secret_at_rest(value: str) -> str:
    """Decrypt an AES-256-GCM at-rest value (passes through legacy plaintext safely)."""
    if not value or not value.startswith("aes256gcm:"):
        return value or ""
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        blob = base64.b64decode(value[len("aes256gcm:"):], validate=True)
        if len(blob) < 28:
            return ""
        nonce, ct = blob[:12], blob[12:]
        key = _get_or_create_at_rest_key()
        return AESGCM(key).decrypt(nonce, ct, b"KYOKO-AT-REST-V1").decode("utf-8")
    except Exception:
        return ""
