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
from pathlib import Path

from app.core.config import CONFIG

DANGEROUS_EXTENSIONS = {
    ".exe", ".bat", ".cmd", ".com", ".scr", ".pif", ".vbs", ".vbe",
    ".js", ".jse", ".wsf", ".wsh", ".ps1", ".psm1", ".msi", ".msp",
    ".hta", ".cpl", ".msc", ".jar", ".reg", ".inf", ".lnk", ".dll",
    ".sys", ".drv", ".sh", ".command", ".app", ".apk", ".deb", ".rpm",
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

def _chmod_private(path):
    """Best-effort restrict file permissions to owner read/write (0600)."""
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass

def load_or_create_api_token(override=None):
    """Return an explicit override or a persisted 128-hex-character API token."""
    if override and len(str(override).strip()) >= 16:
        return str(override).strip()
    os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
    tok_file = CONFIG["AUTH_TOKEN_FILE"]
    try:
        if os.path.isfile(tok_file):
            raw = Path(tok_file).read_text(encoding="utf-8").strip()
            if len(raw) == 128 and re.fullmatch(r"[0-9a-fA-F]{128}", raw):
                return raw
    except OSError:
        pass
    return rotate_api_token()

def rotate_api_token():
    """Generate and atomically persist a new 128-hex-character (512-bit) token."""
    os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
    token = secrets.token_hex(64)
    tok_file = CONFIG["AUTH_TOKEN_FILE"]
    tmp = tok_file + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(token + "\n")
    _chmod_private(tmp)
    os.replace(tmp, tok_file)
    _chmod_private(tok_file)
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
        os.makedirs(CONFIG["STATE_DIR"], exist_ok=True)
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
                tmp_priv = priv_path + ".tmp"
                Path(tmp_priv).write_bytes(priv_pem)
                _chmod_private(tmp_priv)
                os.replace(tmp_priv, priv_path)
                _chmod_private(priv_path)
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
                    subprocess.run(
                        ["openssl", "genrsa", "-out", priv_path, "2048"],
                        check=True, capture_output=True, timeout=20,
                    )
                    _chmod_private(priv_path)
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
    """Compute streaming SHA-512 hex digest of a file (or directory manifest)."""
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
        files = sorted(itertools.islice((f for f in p.rglob("*") if f.is_file() and not f.is_symlink()), 500))
        for f in files:
            rel = str(f.relative_to(p)).replace("\\", "/")
            h.update(rel.encode("utf-8"))
            h.update(str(f.stat().st_size).encode("ascii"))
            with open(f, "rb") as fh:
                h.update(fh.read(65536))
        return h.hexdigest()
    return ""

BIDI_SPOOF_CHARS = {"\u202a", "\u202b", "\u202c", "\u202d", "\u202e", "\u2066", "\u2067", "\u2068", "\u2069"}
LURE_NAME_RE = re.compile(
    r"(?:codec|player[_\- ]?setup|install[_\- ]?player|keygen|crack|patcher|activator|decryptor).*\.(?:exe|msi|scr|bat|cmd|vbs|ps1|lnk|hta|com|pif)$",
    re.IGNORECASE,
)


STRICT_BLOCKED_EXTENSIONS = frozenset({
    ".exe", ".msi", ".msp", ".apk", ".apks", ".xapk", ".apkm", ".jar",
    ".iso", ".img", ".dmg", ".docm", ".xlsm", ".pptm", ".lnk", ".hta",
    ".chm", ".reg", ".bat", ".cmd", ".ps1", ".psm1", ".vbs", ".vbe",
    ".sh", ".scr", ".pif", ".com", ".js", ".jse", ".wsf", ".wsh",
})


def _is_encrypted_zip(path):
    try:
        with open(path, "rb") as fh:
            head = fh.read(8)
        return len(head) >= 8 and head[:4] == b"PK\x03\x04" and bool(head[6] & 0x01)
    except OSError:
        return False


def _check_filename_indicators(fname, custom_blocked, strict=False):
    """Return list of (severity, reason) malware indicators for a single filename."""
    hits = []
    if any(ch in fname for ch in BIDI_SPOOF_CHARS):
        hits.append(("high", "Unicode Right-to-Left / BiDi filename spoofing detected"))
    if ".." in fname.replace("\\", "/").split("/"):
        hits.append(("high", "Path traversal sequence in filename"))
    if LURE_NAME_RE.search(fname):
        hits.append(("high", "Suspicious executable lure filename"))
    parts = [s.lower() for s in Path(fname).suffixes]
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
        fname = Path(str(raw_name or "")).name
        if not fname:
            continue
        for sev, reason in _check_filename_indicators(fname, custom_blocked, strict=strict):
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


def scan_path_security(path, blocked_exts=None, magic_scan=True, strict=False):
    """Inspect a file or directory for malware indicators + compute SHA-512."""
    p = Path(path)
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
        name_low = f.name.lower()
        suffixes = [s.lower() for s in f.suffixes]
        last_ext = suffixes[-1] if suffixes else ""

        for sev, reason in _check_filename_indicators(f.name, custom_blocked, strict=strict):
            findings.append({"file": f.name, "severity": sev, "reason": reason})
            if risk_rank[sev] > risk_rank[highest_risk]:
                highest_risk = sev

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

        if strict and last_ext == ".zip" and _is_encrypted_zip(f):
            findings.append({
                "file": f.name,
                "severity": "high",
                "reason": "Password-protected ZIP archive detected (Strict mode)",
            })
            if risk_rank["high"] > risk_rank[highest_risk]:
                highest_risk = "high"

    sha512 = compute_sha512(p)
    crypto = get_crypto()
    sig = crypto.sign_sha512(f"{p.name}:{sha512}".encode("utf-8"))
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
        "rsa_fingerprint": crypto.get_public_info()["fingerprint_short"],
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
    """Safely zip one or more files/folders strictly within allowed_roots."""
    os.makedirs(CONFIG["TMP_ZIPS_DIR"], exist_ok=True)
    _cleanup_old_zips(CONFIG["TMP_ZIPS_DIR"])

    norm_roots = [os.path.realpath(os.path.abspath(r)) for r in allowed_roots if r]

    def _in_jail(candidate):
        real = os.path.realpath(candidate)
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
            if not raw_p or not os.path.exists(raw_p):
                continue
            if not _in_jail(raw_p):
                continue
            p = Path(raw_p)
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
                    if not child.is_file() or not _in_jail(str(child)):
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
    if len(pw) < 6:
        return {"ok": False, "error": "Passphrase must be at least 6 characters."}
    raw = json.dumps(data_obj, sort_keys=True, separators=(",", ":")).encode("utf-8")
    salt = secrets.token_bytes(16)
    nonce = secrets.token_bytes(12)
    key = hashlib.pbkdf2_hmac("sha512", pw.encode("utf-8"), salt, 200000, dklen=32)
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
        "kdf_iterations": 200000,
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
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        salt = base64.b64decode(vault_obj["salt_b64"])
        nonce = base64.b64decode(vault_obj["nonce_b64"])
        ct = base64.b64decode(vault_obj["ciphertext_b64"])
        iters = max(10_000, min(1_000_000, int(vault_obj.get("kdf_iterations") or 200000)))
        key = hashlib.pbkdf2_hmac("sha512", str(passphrase or "").encode("utf-8"), salt, iters, dklen=32)
        pt = AESGCM(key).decrypt(nonce, ct, b"KYOKO-E2EE-V1")
        return {"ok": True, "data": json.loads(pt.decode("utf-8"))}
    except Exception:
        return {"ok": False, "error": "Decryption failed: wrong passphrase or tampered vault."}

def _is_non_public_ip(ip):
    """Return True if an IPv4/IPv6 address (including IPv4-mapped IPv6) is non-public."""
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )

def validate_safe_external_url(url):
    """Block file://, localhost, loopback, cloud metadata, and RFC1918 private IPs."""
    import socket, ipaddress, urllib.parse
    raw = str(url or "").strip()
    if raw.lower().startswith("magnet:?"):
        return True, raw, ""
    if "://" not in raw and not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw):
        raw = "https://" + raw
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme.lower() not in ("http", "https"):
        return False, "", "Only http:// and https:// URLs are allowed."
    host = (parsed.hostname or "").strip().lower()
    if (
        not host
        or host in ("localhost", "localhost.localdomain")
        or host.endswith(".local")
        or host.endswith(".internal")
        or host.endswith(".localhost")
    ):
        return False, "", "Blocked local/internal hostname (SSRF protection)."
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        if not infos:
            return False, "", "Could not resolve hostname (SSRF protection)."
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if _is_non_public_ip(ip):
                return False, "", f"Blocked non-public IP address ({ip}) by SSRF guard."
    except socket.gaierror:
        try:
            ip = ipaddress.ip_address(host)
            if _is_non_public_ip(ip):
                return False, "", f"Blocked non-public IP ({ip}) by SSRF guard."
        except ValueError:
            return False, "", "Could not resolve hostname (SSRF protection)."
    except Exception as e:
        return False, "", f"Invalid URL: {e}"
    return True, raw, ""

def open_safe_external_url(url, headers=None, timeout=10, max_redirects=5, proxy=None):
    """Fetch an external HTTP(S) URL while re-validating every redirect hop and verifying the connected peer IP."""
    import ipaddress, urllib.parse, urllib.request, urllib.error

    ok, clean, err = validate_safe_external_url(url)
    if not ok:
        raise urllib.error.URLError(err or "Blocked URL")

    hops = {"count": 0}

    class _SafeRedirectHandler(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, hdrs, newurl):
            hops["count"] += 1
            if hops["count"] > max_redirects:
                raise urllib.error.URLError("Too many redirects (SSRF guard).")
            resolved = urllib.parse.urljoin(req.full_url, newurl)
            ok_r, clean_r, err_r = validate_safe_external_url(resolved)
            if not ok_r:
                raise urllib.error.URLError(err_r or "Blocked redirect target (SSRF guard).")
            return super().redirect_request(req, fp, code, msg, hdrs, clean_r)

    handlers = [_SafeRedirectHandler()]
    proxy_str = str(proxy or "").strip()
    if proxy_str:
        p = urllib.parse.urlparse(proxy_str if "://" in proxy_str else f"http://{proxy_str}")
        if (p.scheme or "").lower() in ("http", "https"):
            handlers.append(urllib.request.ProxyHandler({"http": proxy_str, "https": proxy_str}))
        elif (p.scheme or "").lower().startswith("socks"):
            raise urllib.error.URLError("SOCKS proxy requires proxied fetcher (fail-closed).")

    opener = urllib.request.build_opener(*handlers)
    req = urllib.request.Request(clean, headers=headers or {})
    resp = opener.open(req, timeout=timeout)
    if not proxy_str:
        try:
            sock = getattr(getattr(resp, "fp", None), "raw", None)
            raw_sock = getattr(sock, "_sock", None)
            if raw_sock is not None and hasattr(raw_sock, "getpeername"):
                peer_ip = ipaddress.ip_address(raw_sock.getpeername()[0])
                if _is_non_public_ip(peer_ip):
                    resp.close()
                    raise urllib.error.URLError(f"Blocked rebinding to non-public peer IP ({peer_ip}).")
        except urllib.error.URLError:
            raise
        except Exception:
            pass
    return resp

def panic_wipe_traces():
    """Atomically purge history, search history, temp zips, and security audit logs."""
    removed = []
    for key in ("HISTORY_FILE", "SEARCH_HISTORY_FILE", "SECURITY_LOG_FILE"):
        fp = CONFIG.get(key)
        if fp and os.path.isfile(fp):
            try:
                os.remove(fp)
                removed.append(os.path.basename(fp))
            except OSError:
                pass
    zdir = CONFIG.get("TMP_ZIPS_DIR")
    if zdir and os.path.isdir(zdir):
        shutil.rmtree(zdir, ignore_errors=True)
        os.makedirs(zdir, exist_ok=True)
        removed.append("tmp_zips")
    return {"ok": True, "wiped": removed}


def _get_or_create_at_rest_key():
    """Load or generate a machine-local 256-bit AES-GCM key with 0600 permissions."""
    key_path = Path(CONFIG["STATE_DIR"]) / ".kyoko_aes256.key"
    try:
        if key_path.is_file():
            raw = key_path.read_bytes()
            if len(raw) == 32:
                return raw
    except OSError:
        pass
    key = os.urandom(32)
    try:
        key_path.parent.mkdir(parents=True, exist_ok=True)
        key_path.write_bytes(key)
        try:
            os.chmod(key_path, 0o600)
        except OSError:
            pass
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
        blob = base64.b64decode(value[len("aes256gcm:"):])
        if len(blob) < 28:
            return ""
        nonce, ct = blob[:12], blob[12:]
        key = _get_or_create_at_rest_key()
        return AESGCM(key).decrypt(nonce, ct, b"KYOKO-AT-REST-V1").decode("utf-8")
    except Exception:
        return ""
