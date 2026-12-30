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


def _rva_to_file_offset(rva: int, sections: list[tuple[int, int, int, int]]) -> int | None:
    if rva == 0:
        return None
    for va, vsz, rptr, rsz in sections:
        span = max(vsz, rsz)
        if span > 0 and va <= rva < va + span:
            off = rptr + (rva - va)
            if off < rptr + rsz or rsz == 0:
                return off
    if rva < 0x1000:
        return rva
    return None


def _read_pe_region(data: bytes, fh, file_size: int, offset: int, length: int) -> bytes:
    if offset < 0 or length <= 0 or offset >= file_size:
        return b""
    want = min(length, file_size - offset)
    if offset + want <= len(data):
        return data[offset:offset + want]
    if fh is None:
        if offset < len(data):
            return data[offset:offset + want]
        return b""
    try:
        fh.seek(offset)
        return fh.read(want)
    except OSError:
        return b""


def _parse_pe_imports(
    data: bytes,
    fh,
    file_size: int,
    sections: list[tuple[int, int, int, int]],
    imp_rva: int,
    is_pe64: bool,
) -> list[str]:
    """Parse IMAGE_IMPORT_DESCRIPTOR + ILT/INT thunks to extract real imported API names."""
    imp_off = _rva_to_file_offset(imp_rva, sections)
    if imp_off is None:
        return []
    desc_buf = _read_pe_region(data, fh, file_size, imp_off, 128 * 20)
    if len(desc_buf) < 20:
        return []
    names: list[str] = []
    seen_low: set[bytes] = set()
    thunk_size = 8 if is_pe64 else 4
    ord_mask = (1 << 63) if is_pe64 else 0x80000000
    max_entries = 2048
    total_thunks = 0
    for idx in range(0, len(desc_buf) - 19, 20):
        oft, _ts, _fwd, name_rva, ft = struct.unpack_from("<IIIII", desc_buf, idx)
        if oft == 0 and ft == 0 and name_rva == 0:
            break
        thunk_rva = oft if oft != 0 else ft
        thunk_off = _rva_to_file_offset(thunk_rva, sections)
        if thunk_off is None:
            continue
        thunk_buf = _read_pe_region(data, fh, file_size, thunk_off, 512 * thunk_size)
        for pos in range(0, len(thunk_buf) - thunk_size + 1, thunk_size):
            total_thunks += 1
            if total_thunks > max_entries:
                return names
            val = struct.unpack_from("<Q" if is_pe64 else "<I", thunk_buf, pos)[0]
            if val == 0:
                break
            if val & ord_mask:
                continue
            hint_rva = val & 0x7FFFFFFF
            sym_off = _rva_to_file_offset(hint_rva, sections)
            if sym_off is None:
                continue
            raw_sym = _read_pe_region(data, fh, file_size, sym_off + 2, 128)
            if not raw_sym:
                continue
            sym = raw_sym.split(b"\x00", 1)[0]
            if 2 <= len(sym) <= 120 and all(32 <= b < 127 for b in sym):
                low = sym.lower()
                if low not in seen_low:
                    seen_low.add(low)
                    names.append(sym.decode("ascii", errors="ignore"))
    return names


def inspect_pe_file(fpath: Path, fname: str, level: str = "normal", head_data: bytes | None = None) -> list[dict]:
    """Seek-capable PE analyzer handling >2 MB binaries, real Import Table, sections, and Authenticode."""
    try:
        file_size = fpath.stat().st_size
    except OSError:
        return []
    try:
        with open(fpath, "rb") as fh:
            if head_data and len(head_data) >= 4096:
                buf = head_data
            else:
                buf = fh.read(min(file_size, 65_536))
            return _inspect_pe_impl(buf, fname, level=level, fh=fh, file_size=file_size)
    except OSError:
        if head_data:
            return _inspect_pe_impl(head_data, fname, level=level, fh=None, file_size=len(head_data))
        return []


def inspect_pe_bytes(data: bytes, fname: str, level: str = "normal") -> list[dict]:
    """Parse DOS/PE headers, section entropy, packer names, Authenticode directory, and API imports."""
    return _inspect_pe_impl(data, fname, level=level, fh=None, file_size=len(data))


def _inspect_pe_impl(
    data: bytes,
    fname: str,
    level: str = "normal",
    fh=None,
    file_size: int | None = None,
) -> list[dict]:
    findings: list[dict] = []
    if len(data) < 64 or data[:2] != b"MZ":
        return findings
    fsize = file_size if file_size is not None else len(data)
    try:
        pe_off = struct.unpack_from("<I", data, 0x3C)[0]
        pe_hdr = _read_pe_region(data, fh, fsize, pe_off, 264)
        if len(pe_hdr) < 26 or pe_hdr[:4] != b"PE\x00\x00":
            return findings
        num_sections = struct.unpack_from("<H", pe_hdr, 6)[0]
        opt_size = struct.unpack_from("<H", pe_hdr, 20)[0]
        opt_off_rel = 24
        opt_hdr = _read_pe_region(data, fh, fsize, pe_off + opt_off_rel, opt_size)
        if len(opt_hdr) < 2 or opt_size < 2:
            return findings
        magic = struct.unpack_from("<H", opt_hdr, 0)[0]
        is_pe64 = (magic == 0x20B)
        dd_base = 112 if is_pe64 else (96 if magic == 0x10B else -1)

        imp_rva, imp_size = 0, 0
        cert_off, cert_size = 0, 0
        if dd_base >= 0:
            if len(opt_hdr) >= dd_base + 16:
                imp_rva, imp_size = struct.unpack_from("<II", opt_hdr, dd_base + 8)
            if len(opt_hdr) >= dd_base + 40:
                cert_off, cert_size = struct.unpack_from("<II", opt_hdr, dd_base + 4 * 8)

        cert_corrupt = False
        if cert_off == 0 or cert_size == 0:
            if level == "strict":
                findings.append({"file": fname, "severity": "low", "category": "pe", "reason": "Unsigned Windows executable (no Authenticode signature)"})
            elif level == "normal":
                findings.append({"file": fname, "severity": "info", "category": "pe", "reason": "Unsigned Windows executable"})
        else:
            if cert_size < 8 or cert_off < 0x80 or cert_off + cert_size > fsize:
                cert_corrupt = True
            else:
                win_cert = _read_pe_region(data, fh, fsize, cert_off, 16)
                if len(win_cert) < 8:
                    cert_corrupt = True
                else:
                    dw_len, w_rev, w_type = struct.unpack_from("<IHH", win_cert, 0)
                    if dw_len < 8 or dw_len > cert_size or cert_off + dw_len > fsize or w_rev not in (0x0100, 0x0200) or w_type not in (1, 2, 3, 4):
                        cert_corrupt = True
            if cert_corrupt:
                findings.append({
                    "file": fname,
                    "severity": "high",
                    "category": "pe",
                    "reason": "Tampered or corrupt Authenticode signature table",
                })

        sec_off = pe_off + opt_off_rel + opt_size
        sec_count = min(num_sections, 64)
        sec_tbl = _read_pe_region(data, fh, fsize, sec_off, sec_count * 40)
        packed_sec = None
        high_ent_sec = None
        sections: list[tuple[int, int, int, int]] = []
        for i in range(sec_count):
            sh = i * 40
            if sh + 40 > len(sec_tbl):
                break
            raw_name = sec_tbl[sh:sh + 8].split(b"\x00", 1)[0].decode("ascii", errors="ignore").lower()
            vsize = struct.unpack_from("<I", sec_tbl, sh + 8)[0]
            va = struct.unpack_from("<I", sec_tbl, sh + 12)[0]
            raw_size = struct.unpack_from("<I", sec_tbl, sh + 16)[0]
            raw_ptr = struct.unpack_from("<I", sec_tbl, sh + 20)[0]
            chars = struct.unpack_from("<I", sec_tbl, sh + 36)[0]
            sections.append((va, vsize, raw_ptr, raw_size))
            if raw_name in _PACKER_SECTIONS:
                packed_sec = raw_name
            if raw_size >= 4096 and raw_ptr < fsize:
                sample = _read_pe_region(data, fh, fsize, raw_ptr, min(raw_size, 262_144))
                if len(sample) >= 4096:
                    ent = shannon_entropy(sample)
                    is_exec = bool(chars & 0x20000000)
                    if ent >= 7.25 and (is_exec or raw_size >= 32_768):
                        if high_ent_sec is None or ent > high_ent_sec[1]:
                            high_ent_sec = (raw_name or f"sec{i}", round(ent, 2))

        if packed_sec:
            findings.append({
                "file": fname,
                "severity": "high" if (cert_size == 0 or cert_corrupt) else "medium",
                "category": "pe",
                "reason": f"Executable appears packed with known packer section ({packed_sec})",
            })
        elif high_ent_sec:
            s_name, s_ent = high_ent_sec
            findings.append({
                "file": fname,
                "severity": "high" if ((cert_size == 0 or cert_corrupt) and level == "strict") else "medium",
                "category": "pe",
                "reason": f"Very high section entropy ({s_name}: {s_ent}/8.0), possibly packed or encrypted",
            })

        # Parse real PE Import Table (even beyond 2 MB), falling back to raw scan only when no IAT was parsed
        imported = _parse_pe_imports(data, fh, fsize, sections, imp_rva, is_pe64) if imp_rva else []
        if imported:
            imp_lows = [(s, s.lower()) for s in imported]
            high_apis = [
                api.decode("ascii")
                for api in _HIGH_RISK_PE_APIS
                if any(low.startswith(api.lower().decode("ascii")) for _, low in imp_lows)
            ]
            med_apis = [
                api.decode("ascii")
                for api in _MED_RISK_PE_APIS
                if any(low.startswith(api.lower().decode("ascii")) for _, low in imp_lows)
            ]
        else:
            high_apis = [api.decode("ascii") for api in _HIGH_RISK_PE_APIS if api in data]
            med_apis = [api.decode("ascii") for api in _MED_RISK_PE_APIS if api in data]

        # ShellExecute + IsDebuggerPresent is linked by default in many legitimate MSVC/NSIS installers.
        non_crt_med = [a for a in med_apis if a not in ("ShellExecute", "IsDebuggerPresent")]
        if len(high_apis) >= 2:
            findings.append({
                "file": fname,
                "severity": "high",
                "category": "pe",
                "reason": f"Contains multiple process-injection/keylogging APIs ({', '.join(high_apis[:4])})",
            })
        elif high_apis or len(med_apis) >= 3 or (len(med_apis) >= 2 and len(non_crt_med) >= 1):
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


def _read_vint(buf: bytes, pos: int) -> tuple[int, int]:
    """Decode RAR5 unsigned LEB128 varint returning (value, next_pos)."""
    val = 0
    shift = 0
    limit = min(len(buf), pos + 10)
    while pos < limit:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7
    return val, pos


def inspect_raw_archive_peek(data: bytes, fname: str, fpath: Path | None = None) -> tuple[bool, list[dict]]:
    """Bounded parser for .rar (RAR4/RAR5) and .7z headers, encryption flags, and embedded dangerous filenames."""
    findings: list[dict] = []
    encrypted = False
    extra_text_chunks: list[bytes] = []

    if data.startswith(b"Rar!\x1a\x07\x01\x00"):
        # RAR5 format: blocks start right after the 8-byte signature.
        pos = 8
        for _ in range(64):
            if pos + 6 > len(data):
                break
            pos += 4  # CRC32
            hdr_size, pos = _read_vint(data, pos)
            if hdr_size == 0 or pos + hdr_size > len(data):
                break
            hdr_end = pos + hdr_size
            hdr_type, cur = _read_vint(data, pos)
            hdr_flags, cur = _read_vint(data, cur)
            if hdr_type == 4:
                # HEAD_CRYPT: Archive Encryption Header (whole archive metadata encrypted)
                encrypted = True
                break
            extra_size = 0
            data_size = 0
            if hdr_flags & 0x0001:  # HFL_EXTRA
                extra_size, cur = _read_vint(data, cur)
            if hdr_flags & 0x0002:  # HFL_DATA
                data_size, cur = _read_vint(data, cur)
            if hdr_type == 2 and extra_size > 0 and extra_size <= hdr_end - cur:
                # Parse extra area at the tail of File Header; rec_type == 0x01 is FHEXTRA_CRYPT
                ex_pos = hdr_end - extra_size
                while ex_pos < hdr_end:
                    rec_sz, nx = _read_vint(data, ex_pos)
                    if rec_sz == 0 or nx + rec_sz > hdr_end:
                        break
                    rec_type, _ = _read_vint(data, nx)
                    if rec_type == 0x01:
                        encrypted = True
                        break
                    ex_pos = nx + rec_sz
            pos = hdr_end + data_size
    elif data.startswith(b"Rar!\x1a\x07\x00"):
        # RAR4 format: blocks start right after the 7-byte signature.
        pos = 7
        for _ in range(64):
            if pos + 7 > len(data):
                break
            head_type = data[pos + 2]
            head_flags, head_size = struct.unpack_from("<HH", data, pos + 3)
            if head_size < 7 or pos + head_size > len(data):
                break
            if head_type == 0x73 and (head_flags & 0x0080):  # MHD_PASSWORD
                encrypted = True
                break
            if head_type == 0x74 and (head_flags & 0x0004):  # LHD_PASSWORD
                encrypted = True
                break
            add_size = 0
            if ((head_flags & 0x8000) or head_type == 0x74) and pos + 11 <= len(data):
                add_size = struct.unpack_from("<I", data, pos + 7)[0]
            nxt = pos + head_size + add_size
            if nxt <= pos or nxt > len(data):
                break
            pos = nxt
    elif data.startswith(b"7z\xbc\xaf\x27\x1c") and len(data) >= 32:
        # 7z signature header stores NextHeaderOffset (relative to byte 32) and NextHeaderSize.
        rel_off, next_sz = struct.unpack_from("<QQ", data, 12)
        next_off = 32 + rel_off
        hdr_buf = b""
        if 0 < next_sz <= 1024 * 1024:
            if next_off + next_sz <= len(data):
                hdr_buf = data[next_off:next_off + next_sz]
            elif fpath is not None:
                try:
                    fsize = fpath.stat().st_size
                    if next_off + next_sz <= fsize:
                        with open(fpath, "rb") as fh:
                            fh.seek(next_off)
                            hdr_buf = fh.read(next_sz)
                except OSError:
                    hdr_buf = b""
        if hdr_buf:
            # 7zAES-256 + SHA-256 codec ID is 06 F1 07 01 (present for both -p and -mhe=on)
            if b"\x06\xf1\x07\x01" in hdr_buf:
                encrypted = True
            # 7z stores plaintext filenames as UTF-16LE inside unencrypted kHeader (0x01)
            if hdr_buf[0] == 0x01:
                extra_text_chunks.append(hdr_buf.decode("utf-16le", errors="ignore").encode("ascii", errors="ignore"))

    scan_blob = data[:512 * 1024]
    if extra_text_chunks:
        scan_blob = scan_blob + b"\n" + b"\n".join(extra_text_chunks)
    pat = re.compile(rb"[A-Za-z0-9 _.\-]{1,64}\.(?:exe|scr|lnk|bat|cmd|ps1|vbs|hta|apk|dex)\b", re.IGNORECASE)
    seen_hits: set[str] = set()
    for m in pat.finditer(scan_blob):
        hit = m.group(0).decode("ascii", errors="ignore")
        low = hit.lower()
        if low in seen_hits:
            continue
        seen_hits.add(low)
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


def scan_with_windows_defender(target_path: Path, timeout: int = 40, remediate: bool = False) -> tuple[bool, list[dict]]:
    """Run Windows Defender custom scan (read-only by default, or with remediation when enabled)."""
    mp = _find_windows_defender()
    if not mp:
        return False, []
    try:
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        cmd = [mp, "-Scan", "-ScanType", "3"]
        if not remediate:
            cmd.append("-DisableRemediation")
        cmd.extend(["-File", str(target_path)])
        proc = subprocess.run(
            cmd,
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


def quarantine_threat_files(
    target_path: Path | str,
    state_dir: Path | str | None = None,
    flagged_files: list[str] | None = None,
    reason: str = "",
) -> dict:
    """Safely isolate detected malware payloads out of the downloads directory into a locked quarantine vault."""
    import hashlib
    import secrets

    p = Path(target_path)
    if p.is_symlink() or not p.exists():
        return {"ok": False, "error": "Target path does not exist or is a symlink.", "quarantined_count": 0, "files": []}

    base_state = Path(state_dir) if state_dir else Path(os.environ.get("KYOKO_STATE_DIR") or (Path.home() / ".config" / "kyoko"))
    q_root = base_state / "quarantine"
    try:
        q_root.mkdir(parents=True, exist_ok=True)
        try:
            os.chmod(q_root, 0o700)
        except OSError:
            pass
    except OSError as exc:
        return {"ok": False, "error": str(exc), "quarantined_count": 0, "files": []}

    safe_tag = re.sub(r"[^A-Za-z0-9._-]+", "_", p.name or "threat").strip("._")[:40] or "threat"
    entry_dir = q_root / f"{int(time.time())}_{secrets.token_hex(4)}_{safe_tag}"
    try:
        entry_dir.mkdir(parents=True, exist_ok=False)
        try:
            os.chmod(entry_dir, 0o700)
        except OSError:
            pass
    except OSError as exc:
        return {"ok": False, "error": str(exc), "quarantined_count": 0, "files": []}

    flagged_basenames = {
        Path(str(item).split("!/", 1)[0]).name.lower()
        for item in (flagged_files or [])
        if str(item).strip()
    }

    candidates: list[Path] = []
    p_real = os.path.realpath(p)
    if p.is_file():
        candidates.append(p)
    elif p.is_dir():
        all_files: list[Path] = []
        for root, dirs, files in os.walk(p, followlinks=False):
            dirs[:] = [d for d in dirs if not Path(root, d).is_symlink()]
            for fn in files:
                fp = Path(root) / fn
                if fp.is_symlink():
                    continue
                fp_real = os.path.realpath(fp)
                if fp_real != p_real and not fp_real.startswith(p_real + os.sep):
                    continue
                all_files.append(fp)
                if len(all_files) >= 500:
                    break
            if len(all_files) >= 500:
                break
        if flagged_basenames:
            for fp in all_files:
                if fp.name.lower() in flagged_basenames:
                    candidates.append(fp)
        if not candidates:
            candidates = all_files

    moved: list[dict] = []
    for idx, src in enumerate(candidates):
        if idx >= 100:
            break
        try:
            if src.is_symlink() or not src.is_file():
                continue
            sha = ""
            try:
                sz = src.stat().st_size
                if sz <= 64 * 1024 * 1024:
                    h = hashlib.sha256()
                    with open(src, "rb") as fh:
                        while True:
                            ch = fh.read(256 * 1024)
                            if not ch:
                                break
                            h.update(ch)
                    sha = h.hexdigest()
            except OSError:
                pass
            clean_name = re.sub(r"[^A-Za-z0-9._-]+", "_", src.name or f"file_{idx}").strip("._") or f"file_{idx}"
            dst_name = f"{idx:02d}_{clean_name}.quarantined"
            dst = entry_dir / dst_name
            shutil.move(str(src), str(dst))
            try:
                os.chmod(dst, 0o600)
            except OSError:
                pass
            moved.append({"original": str(src), "quarantined": str(dst), "sha256": sha})
        except OSError:
            continue

    manifest = {
        "target_path": str(p),
        "reason": str(reason or "High-risk malware detected")[:300],
        "timestamp": int(time.time()),
        "files": moved,
    }
    try:
        m_path = entry_dir / "quarantine_manifest.json"
        m_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        try:
            os.chmod(m_path, 0o600)
        except OSError:
            pass
    except OSError:
        pass

    return {
        "ok": bool(moved),
        "quarantined_count": len(moved),
        "quarantine_dir": str(entry_dir),
        "files": moved,
    }
