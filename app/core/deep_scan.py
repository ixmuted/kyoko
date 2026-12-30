"""Deep offline malware & structural analyzer plus optional OS AV and opt-in hash lookup.

All local checks run completely offline with zero telemetry and strict resource bounds
to defeat zip bombs, gigantic ISOs, and runaway directory trees.
"""
from __future__ import annotations

import itertools
import json
import math
import os
import re
import shutil
import struct
import subprocess
import tarfile
import time
import urllib.parse
import zipfile
from collections import Counter
from pathlib import Path

MAX_SCAN_FILES = 10_000
MAX_SCAN_DEPTH = 32
MAX_ARCHIVE_ENTRIES = 10_000
MAX_ARCHIVE_DEPTH = 2
MAX_FINDINGS = 200
MAX_SCAN_READ_BYTES = 2 * 1024 * 1024
MAX_SCRIPT_READ_BYTES = 256 * 1024
MAX_ZIP_ENTRY_READ_BYTES = 1024 * 1024
MAX_SCAN_TIME_SEC = 45.0
MAX_ZIP_BOMB_RATIO = 100.0
MAX_ZIP_BOMB_UNCOMPRESSED = 50 * 1024 * 1024

_PACKER_SECTIONS = frozenset({
    "upx0", "upx1", "upx2", ".themida", ".vmp0", ".vmp1", ".vmp2",
    ".aspack", ".adata", ".enigma1", ".enigma2", "mpress1", "mpress2",
    ".petite", ".nsp0", ".nsp1",
})

_HIGH_RISK_PE_APIS = (
    b"VirtualAllocEx",
    b"WriteProcessMemory",
    b"CreateRemoteThread",
    b"NtUnmapViewOfSection",
    b"QueueUserAPC",
    b"SetWindowsHookEx",
    b"GetAsyncKeyState",
    b"MiniDumpWriteDump",
)
_MED_RISK_PE_APIS = (
    b"URLDownloadToFile",
    b"WinExec",
    b"ShellExecute",
    b"IsDebuggerPresent",
    b"CheckRemoteDebuggerPresent",
    b"CryptEncrypt",
    b"RegSetValue",
)

_HIGH_RISK_APK_PERMS = (
    "BIND_ACCESSIBILITY_SERVICE",
    "BIND_DEVICE_ADMIN",
    "REQUEST_INSTALL_PACKAGES",
    "SYSTEM_ALERT_WINDOW",
    "READ_SMS",
    "RECEIVE_SMS",
    "SEND_SMS",
    "READ_CALL_LOG",
)
_MED_RISK_APK_PERMS = (
    "RECEIVE_BOOT_COMPLETED",
    "RECORD_AUDIO",
    "CAMERA",
    "READ_CONTACTS",
    "MANAGE_EXTERNAL_STORAGE",
    "QUERY_ALL_PACKAGES",
)
_APK_DYN_INDICATORS = (
    b"DexClassLoader",
    b"PathClassLoader",
    b"Runtime.getRuntime",
    b"Ldalvik/system/DexClassLoader",
)

_SCRIPT_EXTS = frozenset({
    ".ps1", ".psm1", ".bat", ".cmd", ".vbs", ".vbe",
    ".js", ".jse", ".wsf", ".wsh", ".hta", ".sh",
})
_PE_EXTS = frozenset({".exe", ".dll", ".scr", ".sys", ".drv", ".cpl", ".ocx"})
_OFFICE_ZIP_EXTS = frozenset({".docx", ".xlsx", ".pptx", ".docm", ".xlsm", ".pptm", ".odt", ".ods"})
_APK_EXTS = frozenset({".apk", ".apks", ".xapk", ".apkm"})
_TAR_EXTS = frozenset({".tar", ".tgz", ".tbz2", ".txz"})
_README_EXTS = frozenset({".txt", ".nfo", ".md", ".rtf", ".html", ".htm"})

_HIGH_SCRIPT_PATTERNS = (
    (re.compile(rb"(?i)(?:-enc|-encodedcommand)\s+[a-z0-9+/=]{24,}"), "Obfuscated encoded PowerShell command"),
    (re.compile(rb"(?i)frombase64string\s*\("), "Base64 payload decoding in script"),
    (re.compile(rb"(?i)(?:invoke-expression|\biex\s*\(|downloadstring\s*\(|downloadfile\s*\()"), "Dynamic download-and-execute dropper pattern"),
    (re.compile(rb"(?i)(?:certutil(?:\.exe)?\s+.*-urlcache|bitsadmin(?:\.exe)?\s+.*\/transfer)"), "Living-off-the-land file download command"),
    (re.compile(rb"(?i)(?:mshta(?:\.exe)?\s+https?:|regsvr32(?:\.exe)?\s+.*\/i:https?:)"), "Remote script execution command"),
    (re.compile(rb"(?i)(?:curl|wget)\s+[^\n|]{4,180}\|\s*(?:sh|bash|zsh)"), "Shell pipe remote download execution"),
    (re.compile(rb"(?i)(?:/dev/tcp/|\bnc\s+-[a-z]*e\s)"), "Reverse shell network pattern"),
)
_MED_SCRIPT_PATTERNS = (
    (re.compile(rb"(?i)(?:wscript\.shell|adodb\.stream|new-object\s+net\.webclient)"), "Windows scripting/network dropper API"),
    (re.compile(rb"(?i)(?:rundll32(?:\.exe)?\s+|schtasks(?:\.exe)?\s+\/create)"), "Windows execution or persistence command"),
    (re.compile(rb"(?i)base64\s+-d"), "Base64 decode step in shell script"),
)

_PASSWORD_BAIT_RE = re.compile(r"(?i)\b(?:password|passwd|pwd|unlock|passcode|pass\s*[:=]|pw\s*[:=])\b")
_MEDIA_HINT_RE = re.compile(r"(?i)\b(?:1080p|2160p|720p|4k|web[-.]?dl|webrip|bluray|brrip|dvdrip|hevc|x264|x265|flac|mp3|album|audiobook|ebook|s\d{1,2}e\d{1,2})\b")
_BAIT_EXEC_EXTS = frozenset({".exe", ".scr", ".lnk", ".bat", ".cmd", ".ps1", ".hta", ".vbs", ".pif", ".msi"})


def shannon_entropy(data: bytes) -> float:
    """Compute Shannon entropy (0.0 to 8.0 bits/byte) for a byte buffer."""
    if not data:
        return 0.0
    counts = Counter(data)
    total = float(len(data))
    return -sum((c / total) * math.log2(c / total) for c in counts.values())


def _level_allows(level: str, sev: str) -> bool:
    lvl = (level or "normal").lower()
    if lvl == "off":
        return True  # manual scan reports findings as advisory
    if lvl == "strict":
        return True
    return sev in ("high", "medium", "low")


def inspect_pe_bytes(data: bytes, fname: str, level: str = "normal") -> list[dict]:
    """Parse DOS/PE headers, section entropy, packer names, Authenticode directory, and API imports."""
    findings: list[dict] = []
    if len(data) < 64 or data[:2] != b"MZ":
        return findings
    try:
        pe_off = struct.unpack_from("<I", data, 0x3C)[0]
        if pe_off + 24 > len(data) or data[pe_off:pe_off + 4] != b"PE\x00\x00":
            return findings
        num_sections = struct.unpack_from("<H", data, pe_off + 6)[0]
        opt_size = struct.unpack_from("<H", data, pe_off + 20)[0]
        opt_off = pe_off + 24
        if opt_off + opt_size > len(data) or opt_size < 2:
            return findings
        magic = struct.unpack_from("<H", data, opt_off)[0]
        cert_size = 0
        if magic == 0x10B and opt_size >= 136:  # PE32
            cert_size = struct.unpack_from("<I", data, opt_off + 96 + 4 * 8 + 4)[0]
        elif magic == 0x20B and opt_size >= 152:  # PE32+
            cert_size = struct.unpack_from("<I", data, opt_off + 112 + 4 * 8 + 4)[0]

        if cert_size == 0:
            if level == "strict":
                findings.append({"file": fname, "severity": "medium", "category": "pe", "reason": "Unsigned Windows executable (no Authenticode signature)"})
            elif level == "normal":
                findings.append({"file": fname, "severity": "low", "category": "pe", "reason": "Unsigned Windows executable"})

        sec_off = opt_off + opt_size
        packed_sec = None
        high_ent_sec = None
        for i in range(min(num_sections, 32)):
            sh = sec_off + i * 40
            if sh + 40 > len(data):
                break
            raw_name = data[sh:sh + 8].split(b"\x00", 1)[0].decode("ascii", errors="ignore").lower()
            raw_size = struct.unpack_from("<I", data, sh + 16)[0]
            raw_ptr = struct.unpack_from("<I", data, sh + 20)[0]
            chars = struct.unpack_from("<I", data, sh + 36)[0]
            if raw_name in _PACKER_SECTIONS:
                packed_sec = raw_name
            if raw_size >= 4096 and raw_ptr < len(data):
                sample = data[raw_ptr:min(len(data), raw_ptr + min(raw_size, 262_144))]
                ent = shannon_entropy(sample)
                is_exec = bool(chars & 0x20000000)
                if ent >= 7.25 and (is_exec or raw_size >= 32_768):
                    high_ent_sec = (raw_name or f"sec{i}", round(ent, 2))

        if packed_sec:
            findings.append({
                "file": fname,
                "severity": "high" if cert_size == 0 else "medium",
                "category": "pe",
                "reason": f"Executable appears packed with known packer section ({packed_sec})",
            })
        elif high_ent_sec:
            s_name, s_ent = high_ent_sec
            findings.append({
                "file": fname,
                "severity": "high" if (cert_size == 0 and level == "strict") else "medium",
                "category": "pe",
                "reason": f"Very high section entropy ({s_name}: {s_ent}/8.0), possibly packed or encrypted",
            })

        high_apis = [api.decode("ascii") for api in _HIGH_RISK_PE_APIS if api in data]
        med_apis = [api.decode("ascii") for api in _MED_RISK_PE_APIS if api in data]
        if len(high_apis) >= 2:
            findings.append({
                "file": fname,
                "severity": "high",
                "category": "pe",
                "reason": f"Contains multiple process-injection/keylogging APIs ({', '.join(high_apis[:4])})",
            })
        elif high_apis or len(med_apis) >= 2:
            shown = (high_apis + med_apis)[:3]
            findings.append({
                "file": fname,
                "severity": "medium",
                "category": "pe",
                "reason": f"Contains sensitive Windows APIs ({', '.join(shown)})",
            })
    except (struct.error, ValueError):
        pass
    return findings


def _decode_axml_strings(raw: bytes) -> str:
    """Extract ASCII and UTF-16LE readable strings from Android binary XML without external parsers."""
    parts = [raw.decode("latin-1", errors="ignore")]
    if len(raw) >= 4:
        try:
            parts.append(raw.decode("utf-16le", errors="ignore"))
        except Exception:
            pass
    return "\n".join(parts)


def inspect_apk_zip(zf: zipfile.ZipFile, fname: str, level: str = "normal") -> list[dict]:
    """Inspect AndroidManifest.xml permissions and dynamic-loader indicators inside an APK."""
    findings: list[dict] = []
    names = zf.namelist()
    has_manifest = "AndroidManifest.xml" in names
    if not has_manifest:
        return findings
    try:
        info = zf.getinfo("AndroidManifest.xml")
        if info.file_size <= MAX_ZIP_ENTRY_READ_BYTES:
            manifest_raw = zf.read(info)
            text = _decode_axml_strings(manifest_raw)
            high_perms = [p for p in _HIGH_RISK_APK_PERMS if p in text]
            med_perms = [p for p in _MED_RISK_APK_PERMS if p in text]
            has_access = "BIND_ACCESSIBILITY_SERVICE" in high_perms
            has_sms = any(p in high_perms for p in ("READ_SMS", "RECEIVE_SMS", "SEND_SMS"))
            has_overlay = "SYSTEM_ALERT_WINDOW" in high_perms
            has_install = "REQUEST_INSTALL_PACKAGES" in high_perms
            has_admin = "BIND_DEVICE_ADMIN" in high_perms
            has_boot = "RECEIVE_BOOT_COMPLETED" in med_perms

            if has_access and (has_sms or has_overlay or has_install or has_admin):
                findings.append({
                    "file": fname,
                    "severity": "high",
                    "category": "apk",
                    "reason": f"High-risk Android permission combo ({', '.join((high_perms + med_perms)[:4])})",
                })
            elif has_admin and has_boot:
                findings.append({
                    "file": fname,
                    "severity": "high",
                    "category": "apk",
                    "reason": "Requests Device Admin + Boot persistence (common malware behavior)",
                })
            elif high_perms:
                findings.append({
                    "file": fname,
                    "severity": "medium" if level != "strict" else "high",
                    "category": "apk",
                    "reason": f"Requests sensitive Android permissions ({', '.join(high_perms[:4])})",
                })
            elif len(med_perms) >= 3 and level == "strict":
                findings.append({
                    "file": fname,
                    "severity": "low",
                    "category": "apk",
                    "reason": f"Requests multiple device permissions ({', '.join(med_perms[:4])})",
                })
    except (KeyError, zipfile.BadZipFile, OSError, RuntimeError):
        pass

    # Peek small classes.dex if present for dynamic class loading indicators
    for dex_name in ("classes.dex",):
        if dex_name in names:
            try:
                dinfo = zf.getinfo(dex_name)
                if dinfo.file_size <= 8 * 1024 * 1024:
                    with zf.open(dinfo, "r") as dfh:
                        sample = dfh.read(MAX_ZIP_ENTRY_READ_BYTES)
                    hits = [tok.decode("ascii", errors="ignore") for tok in _APK_DYN_INDICATORS if tok in sample]
                    if hits and level == "strict":
                        findings.append({
                            "file": f"{fname}!/{dex_name}",
                            "severity": "low",
                            "category": "apk",
                            "reason": f"Uses dynamic code loading or shell execution ({', '.join(hits[:2])})",
                        })
            except (KeyError, zipfile.BadZipFile, OSError, RuntimeError):
                pass
    return findings


def inspect_office_zip(zf: zipfile.ZipFile, fname: str, ext: str) -> list[dict]:
    """Detect VBA macros, Excel 4 macrosheets, embedded objects, and external links in OOXML files."""
    findings: list[dict] = []
    macro_expected = ext in (".docm", ".xlsm", ".pptm")
    for name in itertools.islice(zf.namelist(), MAX_ARCHIVE_ENTRIES):
        low = name.replace("\\", "/").lower()
        if low.endswith("vbaproject.bin") or "xl/macrosheets/" in low:
            findings.append({
                "file": f"{fname}!/{Path(low).name}",
                "severity": "high" if not macro_expected else "medium",
                "category": "macro",
                "reason": "Office document contains executable macro code" + (" inside a non-macro file type" if not macro_expected else ""),
            })
            break
        if "/embeddings/" in low and any(low.endswith(x) for x in (".exe", ".bat", ".ps1", ".vbs", ".bin", ".scr")):
            findings.append({
                "file": f"{fname}!/{Path(low).name}",
                "severity": "high",
                "category": "macro",
                "reason": "Office document contains an embedded executable object",
            })
            break
    return findings


def inspect_ole2_bytes(data: bytes, fname: str) -> list[dict]:
    """Detect VBA macro streams inside legacy OLE2 Office documents."""
    findings: list[dict] = []
    if len(data) < 8 or data[:8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return findings
    markers = (
        b"_VBA_PROJECT",
        b"V\x00B\x00A\x00",
        b"M\x00a\x00c\x00r\x00o\x00s\x00",
    )
    if any(m in data for m in markers):
        findings.append({
            "file": fname,
            "severity": "high",
            "category": "macro",
            "reason": "Legacy Office file contains VBA macro streams",
        })
    return findings


def inspect_pdf_bytes(head: bytes, tail: bytes, fname: str, level: str = "normal") -> list[dict]:
    """Scan bounded PDF head and tail buffers for JavaScript, auto-run, and launch actions."""
    findings: list[dict] = []
    blob = head + b"\n" + tail
    has_js = (b"/JavaScript" in blob) or (b"/JS" in blob and (b"/OpenAction" in blob or b"/AA" in blob))
    has_launch = b"/Launch" in blob
    has_open = b"/OpenAction" in blob or b"/AA" in blob
    has_embed = b"/EmbeddedFiles" in blob
    if has_launch:
        findings.append({"file": fname, "severity": "high", "category": "pdf", "reason": "PDF contains a /Launch action that tries to run programs"})
    elif has_js and has_open:
        findings.append({"file": fname, "severity": "high", "category": "pdf", "reason": "PDF contains JavaScript paired with an automatic open action"})
    elif has_js:
        findings.append({"file": fname, "severity": "medium", "category": "pdf", "reason": "PDF contains embedded JavaScript"})
    elif has_embed and level == "strict":
        findings.append({"file": fname, "severity": "low", "category": "pdf", "reason": "PDF contains embedded files"})
    elif has_open and level == "strict":
        findings.append({"file": fname, "severity": "low", "category": "pdf", "reason": "PDF contains an automatic open action"})
    return findings


def inspect_script_bytes(data: bytes, fname: str) -> list[dict]:
    """Detect obfuscation, encoded payloads, and dropper commands in script files."""
    findings: list[dict] = []
    if not data:
        return findings
    for rx, reason in _HIGH_SCRIPT_PATTERNS:
        if rx.search(data):
            findings.append({"file": fname, "severity": "high", "category": "script", "reason": reason})
            return findings
    for rx, reason in _MED_SCRIPT_PATTERNS:
        if rx.search(data):
            findings.append({"file": fname, "severity": "medium", "category": "script", "reason": reason})
            break
    # Check abnormally high entropy single-line obfuscation blob
    if not findings:
        for line in data.splitlines():
            if len(line) >= 400:
                ent = shannon_entropy(line[:4096])
                if ent >= 5.6:
                    findings.append({
                        "file": fname,
                        "severity": "medium",
                        "category": "script",
                        "reason": f"Script has a long obfuscated line (entropy {ent:.1f}/8.0)",
                    })
                    break
    return findings


def inspect_tar_archive(path: Path, fname: str, check_name_fn, blocked: set[str], strict: bool) -> list[dict]:
    """Inspect TAR / TGZ / TBZ2 / TXZ entry headers without extracting."""
    findings: list[dict] = []
    try:
        with tarfile.open(path, "r:*") as tf:
            seen = 0
            hits = 0
            for member in tf:
                if seen >= MAX_ARCHIVE_ENTRIES or hits >= 10:
                    break
                seen += 1
                raw_name = member.name or ""
                norm = raw_name.replace("\\", "/")
                if norm.startswith("/") or ".." in norm.split("/"):
                    findings.append({
                        "file": f"{fname}!/{Path(norm).name}",
                        "severity": "high",
                        "category": "archive",
                        "reason": f"TAR archive contains unsafe path ({raw_name[:80]})",
                    })
                    hits += 1
                    continue
                if member.isfile():
                    for sev, reason in check_name_fn(Path(norm).name, blocked, strict=strict, raw_name=raw_name):
                        findings.append({
                            "file": f"{fname}!/{Path(norm).name}",
                            "severity": "high" if sev == "high" else sev,
                            "category": "archive",
                            "reason": f"Inside archive: {reason}",
                        })
                        hits += 1
                        break
    except (tarfile.TarError, OSError, EOFError, ValueError):
        pass
    return findings


def inspect_raw_archive_peek(data: bytes, fname: str) -> tuple[bool, list[dict]]:
    """Lightweight bounded peek for .rar and .7z headers and embedded dangerous filenames."""
    findings: list[dict] = []
    encrypted = False
    if data.startswith(b"Rar!\x1a\x07"):
        # RAR5 encrypted header flag appears as 0x04 in header type; simple marker check
        if b"\x04\x00" in data[:64] and len(data) > 16:
            pass
    pat = re.compile(rb"[A-Za-z0-9 _.\-]{1,64}\.(?:exe|scr|lnk|bat|cmd|ps1|vbs|hta|apk|dex)\b", re.IGNORECASE)
    for m in pat.finditer(data[:512 * 1024]):
        hit = m.group(0).decode("ascii", errors="ignore")
        findings.append({
            "file": f"{fname}!/{hit}",
            "severity": "medium",
            "category": "archive",
            "reason": f"Archive header references executable file ({hit})",
        })
        if len(findings) >= 5:
            break
    return encrypted, findings


def check_zip_bomb(zf: zipfile.ZipFile, fname: str) -> list[dict]:
    """Detect archives whose uncompressed payload size far exceeds their compressed size."""
    total_unc = 0
    total_comp = 0
    for info in itertools.islice(zf.infolist(), MAX_ARCHIVE_ENTRIES):
        total_unc += max(0, int(info.file_size or 0))
        total_comp += max(1, int(info.compress_size or 0))
    if total_unc > MAX_ZIP_BOMB_UNCOMPRESSED and (total_unc / max(1, total_comp)) > MAX_ZIP_BOMB_RATIO:
        ratio = total_unc / max(1, total_comp)
        return [{
            "file": fname,
            "severity": "high",
            "category": "archive",
            "reason": f"Possible zip bomb detected ({ratio:.0f}:1 compression ratio)",
        }]
    return []


def check_readme_password_bait(targets: list[Path], has_encrypted_archive: bool) -> list[dict]:
    """Flag encrypted archives paired with small README/TXT files containing password instructions."""
    if not has_encrypted_archive:
        return []
    for f in targets[:500]:
        ext = f.suffix.lower()
        if ext not in _README_EXTS:
            continue
        try:
            if f.stat().st_size > 16 * 1024:
                continue
            txt = f.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        if _PASSWORD_BAIT_RE.search(txt):
            return [{
                "file": f.name,
                "severity": "high",
                "category": "bait",
                "reason": "Encrypted archive paired with password instructions in README (common malware evasion tactic)",
            }]
    return []


def check_media_bait_mismatch(display_name: str, targets: list[Path]) -> list[dict]:
    """Flag tiny media/document-named downloads that actually contain executables or shortcuts."""
    if not _MEDIA_HINT_RE.search(display_name or ""):
        return []
    total_size = 0
    exec_hit = None
    for f in targets[:200]:
        try:
            total_size += f.stat().st_size
        except OSError:
            continue
        if f.suffix.lower() in _BAIT_EXEC_EXTS and exec_hit is None:
            exec_hit = f.name
    if exec_hit and total_size < 25 * 1024 * 1024:
        return [{
            "file": exec_hit,
            "severity": "high",
            "category": "bait",
            "reason": f"Small media/document torrent contains executable bait ({exec_hit})",
        }]
    return []


def _find_windows_defender() -> str | None:
    if os.name != "nt":
        return None
    cands: list[Path] = []
    pf = os.environ.get("ProgramFiles") or r"C:\Program Files"
    cands.append(Path(pf) / "Windows Defender" / "MpCmdRun.exe")
    pd = os.environ.get("ProgramData") or r"C:\ProgramData"
    plat_dir = Path(pd) / "Microsoft" / "Windows Defender" / "Platform"
    if plat_dir.is_dir():
        try:
            versions = sorted((p for p in plat_dir.iterdir() if p.is_dir()), reverse=True)
            for v in versions[:3]:
                cands.insert(0, v / "MpCmdRun.exe")
        except OSError:
            pass
    for c in cands:
        if c.is_file():
            return str(c)
    return None


def scan_with_windows_defender(target_path: Path, timeout: int = 40) -> tuple[bool, list[dict]]:
    """Run Windows Defender custom read-only scan (-DisableRemediation) if available."""
    mp = _find_windows_defender()
    if not mp:
        return False, []
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = subprocess.run(
            [mp, "-Scan", "-ScanType", "3", "-DisableRemediation", "-File", str(target_path)],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=flags,
        )
        if proc.returncode == 2:
            out = (proc.stdout or "") + "\n" + (proc.stderr or "")
            threat = "Threat detected by Windows Defender"
            for line in out.splitlines():
                if "Threat" in line and ":" in line:
                    threat = line.strip()[:160]
                    break
            return True, [{
                "file": target_path.name,
                "severity": "high",
                "category": "antivirus",
                "reason": threat,
            }]
        return True, []
    except (subprocess.SubprocessError, OSError):
        return False, []


def scan_with_clamav(target_path: Path, timeout: int = 40) -> tuple[bool, list[dict]]:
    """Run local clamdscan/clamscan in read-only mode if installed on the system."""
    binary = shutil.which("clamdscan") or shutil.which("clamscan")
    if not binary:
        return False, []
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        proc = subprocess.run(
            [binary, "--no-summary", "--infected", str(target_path)],
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=flags,
        )
        if proc.returncode == 1:
            findings: list[dict] = []
            for line in (proc.stdout or "").splitlines()[:20]:
                if "FOUND" in line:
                    parts = line.rsplit(":", 1)
                    fname = Path(parts[0].strip()).name if parts else target_path.name
                    sig = parts[1].replace("FOUND", "").strip() if len(parts) > 1 else "Malware"
                    findings.append({
                        "file": fname,
                        "severity": "high",
                        "category": "antivirus",
                        "reason": f"ClamAV detected {sig}",
                    })
            return True, findings or [{
                "file": target_path.name,
                "severity": "high",
                "category": "antivirus",
                "reason": "ClamAV detected malware",
            }]
        return True, []
    except (subprocess.SubprocessError, OSError):
        return False, []


def lookup_hash_reputation(sha256_hex: str, settings: dict | None = None) -> tuple[list[str], list[dict]]:
    """Opt-in advanced hash-only reputation lookup using trusted public threat feeds.

    Never uploads files or filenames. Disabled automatically when offline,
    anonymous_mode, or privacy_kill_switch is active.
    """
    cfg = settings or {}
    if not sha256_hex or not re.fullmatch(r"[0-9a-fA-F]{64}", sha256_hex):
        return [], []
    if not cfg.get("online_hash_reputation", False):
        return [], []
    if cfg.get("anonymous_mode", False) or cfg.get("privacy_kill_switch", False):
        return [], []

    from app.core.security import open_safe_external_url

    proxy = str(cfg.get("tor_socks5_proxy") or cfg.get("proxy_url") or "").strip() or None
    engines: list[str] = []
    findings: list[dict] = []
    digest = sha256_hex.lower()

    import urllib.error

    # 1. CIRCL Hashlookup (free, no key, known-good verification)
    try:
        with open_safe_external_url(
            f"https://hashlookup.circl.lu/lookup/sha256/{digest}",
            headers={"User-Agent": "KYOKO-Security/1.4", "Accept": "application/json"},
            timeout=6,
            proxy=proxy,
        ) as resp:
            if getattr(resp, "status", 200) == 200:
                body = json.loads(resp.read(65536).decode("utf-8", errors="ignore"))
                engines.append("CIRCL Hashlookup")
                if isinstance(body, dict) and body.get("FileName"):
                    findings.append({
                        "file": str(body.get("FileName"))[:80],
                        "severity": "info",
                        "category": "reputation",
                        "reason": "Known legitimate file hash confirmed by CIRCL Hashlookup",
                    })
    except urllib.error.HTTPError as he:
        if getattr(he, "code", 0) == 404:
            engines.append("CIRCL Hashlookup")
    except Exception:
        pass

    # 2. VirusTotal v3 (user-supplied API key only)
    vt_key = str(cfg.get("virustotal_api_key") or "").strip()
    if vt_key:
        try:
            with open_safe_external_url(
                f"https://www.virustotal.com/api/v3/files/{digest}",
                headers={"x-apikey": vt_key, "Accept": "application/json"},
                timeout=8,
                proxy=proxy,
            ) as resp:
                data = json.loads(resp.read(131072).decode("utf-8", errors="ignore"))
                engines.append("VirusTotal")
                stats = (((data or {}).get("data") or {}).get("attributes") or {}).get("last_analysis_stats") or {}
                mal = int(stats.get("malicious") or 0)
                susp = int(stats.get("suspicious") or 0)
                if mal >= 1:
                    findings.append({
                        "file": digest[:16],
                        "severity": "high",
                        "category": "reputation",
                        "reason": f"VirusTotal flagged hash ({mal} malicious, {susp} suspicious engines)",
                    })
                elif susp >= 2:
                    findings.append({
                        "file": digest[:16],
                        "severity": "medium",
                        "category": "reputation",
                        "reason": f"VirusTotal reported {susp} suspicious engine hits",
                    })
        except urllib.error.HTTPError as he:
            if getattr(he, "code", 0) == 404:
                engines.append("VirusTotal")
        except Exception:
            pass

    # 3. MalwareBazaar (abuse.ch), user-supplied Auth-Key
    mb_key = str(cfg.get("malwarebazaar_api_key") or "").strip()
    if mb_key:
        try:
            import urllib.request
            from app.core.security import validate_safe_external_url
            url = "https://mb-api.abuse.ch/api/v1/"
            ok_u, clean_u, _ = validate_safe_external_url(url)
            if ok_u:
                payload = urllib.parse.urlencode({"query": "get_info", "hash": digest}).encode("utf-8")
                req = urllib.request.Request(
                    clean_u,
                    data=payload,
                    headers={"Auth-Key": mb_key, "Content-Type": "application/x-www-form-urlencoded", "User-Agent": "KYOKO-Security/1.4"},
                    method="POST",
                )
                opener = urllib.request.build_opener(
                    urllib.request.ProxyHandler({"http": proxy, "https": proxy})
                ) if proxy else urllib.request.build_opener()
                with opener.open(req, timeout=8) as resp:
                    mb = json.loads(resp.read(131072).decode("utf-8", errors="ignore"))
                qst = str(mb.get("query_status") or "").lower()
                if qst not in ("unknown_auth_key", "invalid_auth_key", "no_auth_key"):
                    engines.append("MalwareBazaar")
                if qst == "ok" and mb.get("data"):
                    sig = str((mb["data"][0] or {}).get("signature") or "known malware")
                    findings.append({
                        "file": digest[:16],
                        "severity": "high",
                        "category": "reputation",
                        "reason": f"MalwareBazaar matched known malware ({sig})",
                    })
        except Exception:
            pass

    return engines, findings


_PROBE_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def verify_threat_api_key(provider: str, api_key: str, settings: dict | None = None) -> dict:
    """Verify a VirusTotal v3 or MalwareBazaar v1 API key live before accepting it."""
    prov = str(provider or "").strip().lower()
    key = str(api_key or "").strip()
    if not key:
        return {"ok": True, "provider": prov, "message": "Key cleared."}
    if len(key) > 256 or any(ord(ch) < 33 or ord(ch) > 126 for ch in key):
        return {"ok": False, "provider": prov, "error": "Invalid API key format (no spaces or control characters)."}

    import urllib.error
    import urllib.request
    from app.core.security import open_safe_external_url, validate_safe_external_url

    cfg = settings or {}
    proxy = str(cfg.get("tor_socks5_proxy") or cfg.get("proxy_url") or "").strip() or None

    if prov in ("virustotal", "virustotal_api_key", "vt"):
        try:
            with open_safe_external_url(
                f"https://www.virustotal.com/api/v3/files/{_PROBE_SHA256}",
                headers={"x-apikey": key, "Accept": "application/json", "User-Agent": "KYOKO-Security/1.4"},
                timeout=8,
                proxy=proxy,
            ) as resp:
                code = getattr(resp, "status", 200)
                if code in (200, 404, 429):
                    return {"ok": True, "provider": "virustotal", "message": "VirusTotal API key verified."}
                return {"ok": False, "provider": "virustotal", "error": f"VirusTotal rejected this API key (HTTP {code})."}
        except urllib.error.HTTPError as he:
            code = getattr(he, "code", 0)
            if code in (404, 429):
                return {"ok": True, "provider": "virustotal", "message": "VirusTotal API key verified."}
            if code in (401, 403):
                return {"ok": False, "provider": "virustotal", "error": "Invalid VirusTotal API key — rejected by VirusTotal."}
            return {"ok": False, "provider": "virustotal", "error": f"VirusTotal verification failed (HTTP {code})."}
        except Exception:
            return {"ok": False, "provider": "virustotal", "network_error": True, "error": "Could not reach VirusTotal to verify the key. Check your internet connection."}

    if prov in ("malwarebazaar", "malwarebazaar_api_key", "mb"):
        url = "https://mb-api.abuse.ch/api/v1/"
        ok_u, clean_u, _ = validate_safe_external_url(url)
        if not ok_u:
            return {"ok": False, "provider": "malwarebazaar", "error": "Blocked MalwareBazaar endpoint."}
        try:
            payload = urllib.parse.urlencode({"query": "get_info", "hash": _PROBE_SHA256}).encode("utf-8")
            req = urllib.request.Request(
                clean_u,
                data=payload,
                headers={
                    "Auth-Key": key,
                    "Content-Type": "application/x-www-form-urlencoded",
                    "User-Agent": "KYOKO-Security/1.4",
                },
                method="POST",
            )
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({"http": proxy, "https": proxy})
            ) if proxy else urllib.request.build_opener()
            with opener.open(req, timeout=8) as resp:
                mb = json.loads(resp.read(65536).decode("utf-8", errors="ignore"))
            qst = str((mb or {}).get("query_status") or "").lower()
            if qst in ("ok", "hash_not_found", "no_results"):
                return {"ok": True, "provider": "malwarebazaar", "message": "MalwareBazaar Auth-Key verified."}
            if qst in ("unknown_auth_key", "invalid_auth_key", "no_auth_key", "user_blacklisted"):
                return {"ok": False, "provider": "malwarebazaar", "error": "Invalid MalwareBazaar Auth-Key — rejected by abuse.ch."}
            return {"ok": False, "provider": "malwarebazaar", "error": f"MalwareBazaar rejected this key ({qst or 'invalid'})."}
        except urllib.error.HTTPError as he:
            code = getattr(he, "code", 0)
            if code in (401, 403):
                return {"ok": False, "provider": "malwarebazaar", "error": "Invalid MalwareBazaar Auth-Key — rejected by abuse.ch."}
            return {"ok": False, "provider": "malwarebazaar", "error": f"MalwareBazaar verification failed (HTTP {code})."}
        except Exception:
            return {"ok": False, "provider": "malwarebazaar", "network_error": True, "error": "Could not reach MalwareBazaar to verify the key. Check your internet connection."}

    return {"ok": False, "provider": prov, "error": "Unknown API key provider."}


def compute_risk_score(findings: list[dict]) -> int:
    """Compute a 0 to 100 safety score (100 = clean/safe, lower = higher risk)."""
    penalty = 0
    for f in findings:
        sev = str(f.get("severity") or "").lower()
        cat = str(f.get("category") or "").lower()
        if sev == "high":
            penalty += 45 if cat in ("antivirus", "reputation") else 30
        elif sev == "medium":
            penalty += 15
        elif sev == "low":
            penalty += 5
    return max(0, 100 - min(100, penalty))


def build_summary_text(risk: str, level: str, findings_count: int, files_scanned: int, truncated: bool = False) -> str:
    """Return a clear, plain-English verdict sentence tailored to the active protection level."""
    lvl_lbl = {"off": "Off", "strict": "Strict"}.get((level or "normal").lower(), "Normal")
    tail = " (stopped at safety limit)" if truncated else ""
    if risk == "high":
        return f"High-risk threats found across {files_scanned} file(s) under {lvl_lbl} protection{tail}. Review before opening."
    if risk == "medium":
        return f"{findings_count} caution item(s) found across {files_scanned} file(s) under {lvl_lbl} protection{tail}."
    if risk == "low":
        return f"Minor notes only across {files_scanned} file(s) under {lvl_lbl} protection{tail}."
    return f"No threats found across {files_scanned} file(s) with {lvl_lbl} offline protection{tail}."
