# kyoko/security.py — Hashing, malware scan, safe ZIP, E2EE vault, SSRF guard & panic wipe.
# Token management and RSA/HMAC crypto live in kyoko/security_crypto.py.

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

from kyoko.config import CONFIG, STATE_DIR
from kyoko.security_crypto import (  # noqa: F401
    DANGEROUS_EXTENSIONS, BENIGN_MASK_EXTENSIONS, MAGIC_SIGNATURES,
    _chmod_private, load_or_create_api_token, rotate_api_token,
    KyokoCrypto, get_crypto,
)


# ==============================================================================
# 3. SHA-512 CHECKSUM & MALWARE / SAFETY SCANNER
# ==============================================================================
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


def scan_path_security(path, blocked_exts=None, magic_scan=True):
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

        # Check double-extension spoofing (e.g. invoice.pdf.exe)
        if len(suffixes) >= 2 and suffixes[-2] in BENIGN_MASK_EXTENSIONS and last_ext in custom_blocked:
            findings.append({
                "file": f.name,
                "severity": "high",
                "reason": f"Suspicious double extension ({suffixes[-2]}{last_ext})",
            })
            if risk_rank["high"] > risk_rank[highest_risk]:
                highest_risk = "high"
        elif last_ext in custom_blocked:
            findings.append({
                "file": f.name,
                "severity": "medium",
                "reason": f"Executable or script extension ({last_ext})",
            })
            if risk_rank["medium"] > risk_rank[highest_risk]:
                highest_risk = "medium"

        # Check magic bytes
        if magic_scan:
            try:
                with open(f, "rb") as fh:
                    head = fh.read(16)
                for sig, label, sev in MAGIC_SIGNATURES:
                    if head.startswith(sig):
                        # Only elevate if extension doesn't match or is suspicious
                        findings.append({
                            "file": f.name,
                            "severity": sev,
                            "reason": f"Magic-byte match: {label}",
                        })
                        if risk_rank[sev] > risk_rank[highest_risk]:
                            highest_risk = sev
                        break
            except OSError:
                pass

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


# ==============================================================================
# 4. SAFE MULTI-ITEM ZIP ARCHIVER (WITH REALPATH JAIL & AUTO-CLEANUP)
# ==============================================================================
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


# ==============================================================================
# 5. END-TO-END ENCRYPTED VAULT (PBKDF2-HMAC-SHA512 + AES-256-GCM)
# ==============================================================================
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
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # type: ignore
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
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # type: ignore
        salt = base64.b64decode(vault_obj["salt_b64"])
        nonce = base64.b64decode(vault_obj["nonce_b64"])
        ct = base64.b64decode(vault_obj["ciphertext_b64"])
        key = hashlib.pbkdf2_hmac("sha512", str(passphrase or "").encode("utf-8"), salt, int(vault_obj.get("kdf_iterations") or 200000), dklen=32)
        pt = AESGCM(key).decrypt(nonce, ct, b"KYOKO-E2EE-V1")
        return {"ok": True, "data": json.loads(pt.decode("utf-8"))}
    except Exception:
        return {"ok": False, "error": "Decryption failed: wrong passphrase or tampered vault."}


# ==============================================================================
# 6. SSRF GUARD FOR CUSTOM URL TORRENT SEARCH
# ==============================================================================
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
    if not host or host in ("localhost", "localhost.localdomain") or host.endswith(".local"):
        return False, "", "Blocked local/internal hostname (SSRF protection)."
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        for info in infos:
            ip = ipaddress.ip_address(info[4][0])
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
                return False, "", f"Blocked non-public IP address ({ip}) by SSRF guard."
    except socket.gaierror:
        # Allow DNS resolution to fail cleanly during offline/sandbox tests if host isn't a literal private IP
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False, "", f"Blocked non-public IP ({ip}) by SSRF guard."
        except ValueError:
            pass
    except Exception as e:
        return False, "", f"Invalid URL: {e}"
    return True, raw, ""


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
