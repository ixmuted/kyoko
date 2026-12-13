# KYOKO — Cryptographic Security, 128-Char Token, RSA-2048 + SHA-512, Malware Guard & Safe Zip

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

from kyoko.config import CONFIG

# Dangerous executable / script extensions and double-extension patterns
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


# ==============================================================================
# 1. PERSISTENT 128-CHARACTER API TOKEN (512 BITS OF ENTROPY)
# ==============================================================================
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
    token = secrets.token_hex(64)  # 64 random bytes = 128 hex characters
    tok_file = CONFIG["AUTH_TOKEN_FILE"]
    tmp = tok_file + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        fh.write(token + "\n")
    _chmod_private(tmp)
    os.replace(tmp, tok_file)
    _chmod_private(tok_file)
    return token


# ==============================================================================
# 2. REAL RSA-2048 + SHA-512 SIGNING & VERIFICATION ENGINE
# ==============================================================================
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

        # 1) Try Python cryptography library first (fast, in-process RSA-2048 + PSS-SHA512)
        try:
            from cryptography.hazmat.primitives.asymmetric import rsa  # type: ignore
            from cryptography.hazmat.primitives import serialization  # type: ignore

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

        # 2) Fallback to OpenSSL CLI for real RSA-2048 + SHA-512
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

        # 3) Minimal fallback if neither cryptography nor openssl is available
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
                from cryptography.hazmat.primitives.asymmetric import padding  # type: ignore
                from cryptography.hazmat.primitives import hashes  # type: ignore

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

            # Fallback keyed SHA-512 digest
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
                from cryptography.hazmat.primitives.asymmetric import padding  # type: ignore
                from cryptography.hazmat.primitives import hashes  # type: ignore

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

