use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha512};
use std::collections::HashSet;
use std::fs::{self, File};
use std::io::{self, Read, Seek, SeekFrom};
use std::path::{Path, PathBuf};

const DANGEROUS_EXTS: &[&str] = &[
    ".exe", ".bat", ".cmd", ".com", ".scr", ".pif", ".vbs", ".vbe", ".js", ".jse", ".wsf",
    ".wsh", ".ps1", ".psm1", ".msi", ".msp", ".hta", ".cpl", ".msc", ".jar", ".reg", ".inf",
    ".lnk", ".dll", ".sys", ".drv", ".sh", ".command", ".app", ".apk", ".apks", ".xapk", ".apkm",
    ".dex", ".so", ".deb", ".rpm",
];

const BENIGN_MASK_EXTS: &[&str] = &[
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".jpg", ".jpeg", ".png", ".gif",
    ".webp", ".mp4", ".mkv", ".mp3", ".txt", ".csv", ".zip", ".rar", ".7z",
];

const MAGIC_SIGS: &[(&[u8], &str, &str)] = &[
    (b"MZ", "Windows PE executable (MZ header)", "high"),
    (b"\x4c\x00\x00\x00\x01\x14\x02\x00", "Windows Shortcut (.lnk)", "high"),
    (b"dex\n", "Android Dalvik executable (.dex)", "high"),
    (b"dey\n", "Android optimized Dalvik executable (.odex)", "high"),
    (b"\x7fELF", "Linux/Unix ELF binary", "medium"),
    (b"\xfe\xed\xfa\xce", "macOS Mach-O 32-bit binary", "medium"),
    (b"\xfe\xed\xfa\xcf", "macOS Mach-O 64-bit binary", "medium"),
    (b"\xcf\xfa\xed\xfe", "macOS Mach-O 64-bit LE binary", "medium"),
    (b"\xca\xfe\xba\xbe", "Java class / Universal binary", "medium"),
    (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "OLE2 compound document (may contain macros)", "low"),
    (b"#!", "Unix executable script (shebang)", "low"),
];

const HIGH_RISK_SCRIPT_EXTS: &[&str] = &[
    ".scr", ".pif", ".hta", ".vbs", ".vbe", ".jse", ".wsf", ".wsh", ".ps1", ".lnk", ".bat", ".cmd",
];

const STRICT_BLOCKED_EXTS: &[&str] = &[
    ".exe", ".msi", ".msp", ".apk", ".apks", ".xapk", ".apkm", ".jar", ".dex", ".so",
    ".iso", ".img", ".dmg", ".docm", ".xlsm", ".pptm", ".lnk", ".hta",
    ".chm", ".reg", ".bat", ".cmd", ".ps1", ".psm1", ".vbs", ".vbe",
    ".sh", ".scr", ".pif", ".com", ".js", ".jse", ".wsf", ".wsh",
];

const MAX_SCAN_DEPTH: usize = 32;

use crate::security::deep_inspect::{
    build_summary_text, check_media_bait_mismatch, check_readme_password_bait, compute_risk_score,
    inspect_ole2_bytes, inspect_pdf_file, inspect_pe_file, inspect_raw_archive_peek,
    inspect_script_bytes, inspect_tar_headers, inspect_zip_deep, MAX_FINDINGS, MAX_SCAN_FILES,
    MAX_SCAN_READ_BYTES, MAX_SCAN_SECS, MAX_SCRIPT_READ_BYTES,
};
use sha2::Sha256;
use std::time::Instant;

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct SecurityFinding {
    pub file: String,
    pub severity: String,
    pub category: String,
    pub reason: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct SecurityScanResult {
    pub ok: bool,
    pub error: Option<String>,
    pub name: String,
    pub path: String,
    pub files_scanned: u32,
    pub risk: String,
    pub risk_score: u32,
    pub safe: bool,
    pub protection_level: String,
    pub summary: String,
    pub engines_used: Vec<String>,
    pub checks_run: Vec<String>,
    pub duration_ms: u32,
    pub truncated: bool,
    pub total_findings: u32,
    pub findings: Vec<SecurityFinding>,
    pub sha256: String,
    pub sha512: String,
    pub signature_short: String,
}

fn risk_rank(r: &str) -> u8 {
    match r {
        "high" => 3,
        "medium" => 2,
        "low" => 1,
        _ => 0,
    }
}

fn open_file_nofollow(path: &Path) -> io::Result<File> {
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        fs::OpenOptions::new()
            .read(true)
            .custom_flags(libc::O_NOFOLLOW)
            .open(path)
    }
    #[cfg(not(unix))]
    {
        File::open(path)
    }
}

fn collect_files(root: &Path, limit: usize) -> Vec<PathBuf> {
    let mut out = Vec::new();
    let Ok(root_meta) = fs::symlink_metadata(root) else {
        return out;
    };
    if root_meta.file_type().is_symlink() {
        return out;
    }
    if root_meta.is_file() {
        out.push(root.to_path_buf());
        return out;
    }
    if !root_meta.is_dir() {
        return out;
    }
    let mut stack = vec![(root.to_path_buf(), 0usize)];
    while let Some((dir, depth)) = stack.pop() {
        if depth >= MAX_SCAN_DEPTH {
            continue;
        }
        let Ok(rd) = fs::read_dir(&dir) else {
            continue;
        };
        let mut children: Vec<PathBuf> = rd.filter_map(|e| e.ok().map(|x| x.path())).collect();
        children.sort();
        for p in children {
            if out.len() >= limit {
                return out;
            }
            let Ok(meta) = fs::symlink_metadata(&p) else {
                continue;
            };
            if meta.file_type().is_symlink() {
                continue;
            }
            if meta.is_dir() {
                stack.push((p, depth + 1));
            } else if meta.is_file() {
                out.push(p);
            }
        }
    }
    out
}

pub fn compute_sha512(path: &Path) -> String {
    let Ok(meta) = fs::symlink_metadata(path) else {
        return String::new();
    };
    if meta.file_type().is_symlink() {
        return String::new();
    }
    let mut h = Sha512::new();
    if meta.is_file() {
        if let Ok(mut f) = open_file_nofollow(path) {
            let mut buf = vec![0u8; 256 * 1024];
            while let Ok(n) = f.read(&mut buf) {
                if n == 0 {
                    break;
                }
                h.update(&buf[..n]);
            }
        }
        return hex::encode(h.finalize());
    }
    if meta.is_dir() {
        for p in collect_files(path, 500) {
            let rel = p
                .strip_prefix(path)
                .map(|r| r.to_string_lossy().replace('\\', "/"))
                .unwrap_or_else(|_| {
                    p.file_name()
                        .unwrap_or_default()
                        .to_string_lossy()
                        .to_string()
                });
            h.update(rel.as_bytes());
            if let Ok(m) = fs::symlink_metadata(&p) {
                h.update(m.len().to_string().as_bytes());
            }
            if let Ok(mut f) = open_file_nofollow(&p) {
                let mut buf = vec![0u8; 65536];
                if let Ok(n) = f.read(&mut buf) {
                    h.update(&buf[..n]);
                }
            }
        }
        return hex::encode(h.finalize());
    }
    String::new()
}

fn has_bidi_spoof(s: &str) -> bool {
    s.chars().any(|c| {
        matches!(
            c,
            '\u{061c}' | '\u{200e}' | '\u{200f}' | '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}'
        )
    })
}

fn is_lure_filename(clean_low: &str) -> bool {
    let lures = [
        "codec",
        "player_setup",
        "player-setup",
        "install_player",
        "keygen",
        "crack.",
        "patcher",
        "activator",
        "decryptor",
    ];
    let exec_ends = [
        ".exe", ".msi", ".scr", ".bat", ".cmd", ".vbs", ".ps1", ".lnk", ".hta", ".com", ".pif",
    ];
    lures.iter().any(|l| clean_low.contains(l)) && exec_ends.iter().any(|e| clean_low.ends_with(e))
}

fn build_blocked_set(extra_blocked_exts: &str) -> HashSet<String> {
    let mut blocked: HashSet<String> = DANGEROUS_EXTS.iter().map(|s| (*s).to_string()).collect();
    for raw in extra_blocked_exts.split(',') {
        let e = raw.trim().trim_end_matches([' ', '.']).to_ascii_lowercase();
        if !e.is_empty() {
            blocked.insert(if e.starts_with('.') { e } else { format!(".{e}") });
        }
    }
    blocked
}

fn extract_clean_exts(fname: &str) -> (String, String, String) {
    let clean_low = fname.to_ascii_lowercase().trim_end_matches([' ', '.']).to_string();
    let parts: Vec<&str> = clean_low.split('.').collect();
    let last_ext = if parts.len() >= 2 {
        format!(".{}", parts[parts.len() - 1])
    } else {
        String::new()
    };
    let prev_ext = if parts.len() >= 3 {
        format!(".{}", parts[parts.len() - 2])
    } else {
        String::new()
    };
    (clean_low, last_ext, prev_ext)
}

fn check_filename_indicators(
    raw: &str,
    blocked: &HashSet<String>,
    strict: bool,
) -> Option<(&'static str, String)> {
    let fname = Path::new(raw)
        .file_name()
        .map(|s| s.to_string_lossy().to_string())
        .unwrap_or_else(|| raw.to_string());
    if has_bidi_spoof(raw) || has_bidi_spoof(&fname) {
        return Some(("high", "Unicode Right-to-Left filename spoofing detected".to_string()));
    }
    if raw.replace('\\', "/").split('/').any(|seg| seg == "..") {
        return Some(("high", "Path traversal sequence in filename".to_string()));
    }
    let (clean_low, last_ext, prev_ext) = extract_clean_exts(&fname);
    if is_lure_filename(&clean_low) {
        return Some(("high", format!("Suspicious executable lure ({fname})")));
    }
    if !prev_ext.is_empty()
        && BENIGN_MASK_EXTS.contains(&prev_ext.as_str())
        && blocked.contains(&last_ext)
    {
        return Some(("high", format!("Suspicious double extension ({prev_ext}{last_ext})")));
    }
    if !last_ext.is_empty() && HIGH_RISK_SCRIPT_EXTS.contains(&last_ext.as_str()) {
        return Some(("high", format!("High-risk executable/script ({last_ext})")));
    }
    if strict && !last_ext.is_empty() && STRICT_BLOCKED_EXTS.contains(&last_ext.as_str()) {
        return Some((
            "high",
            format!("Strict protection blocked executable/installer ({last_ext})"),
        ));
    }
    if !last_ext.is_empty() && blocked.contains(&last_ext) {
        return Some(("medium", format!("Executable or script extension ({last_ext})")));
    }
    None
}

const ZIP_ARCHIVE_EXTS: &[&str] = &[".zip", ".apk", ".apks", ".xapk", ".apkm", ".jar"];

const INNER_ARCHIVE_HIGH_EXTS: &[&str] = &[
    ".exe", ".msi", ".msp", ".com", ".cpl", ".scr", ".pif", ".hta",
    ".bat", ".cmd", ".ps1", ".psm1", ".vbs", ".vbe", ".js", ".jse",
    ".wsf", ".wsh", ".lnk", ".reg", ".apk", ".apks", ".xapk", ".apkm",
    ".dex", ".odex", ".jar",
];

struct ZipInspection {
    encrypted: bool,
    entries: Vec<String>,
}

/// Inspects the ZIP/APK central directory (falling back to the first local header) to detect
/// encrypted entries and collect inner filenames without extracting anything.
fn inspect_zip_central_directory(path: &Path) -> ZipInspection {
    let mut out = ZipInspection {
        encrypted: false,
        entries: Vec::new(),
    };
    let Ok(mut fh) = open_file_nofollow(path) else {
        return out;
    };
    let Ok(len) = fh.metadata().map(|m| m.len()) else {
        return out;
    };
    if len >= 22 {
        let tail_len = len.min(65_557);
        if fh.seek(SeekFrom::Start(len - tail_len)).is_ok() {
            let mut tail = Vec::with_capacity(tail_len as usize);
            if fh.by_ref().take(tail_len).read_to_end(&mut tail).is_ok() {
                if let Some(pos) = tail.windows(4).rposition(|w| w == b"PK\x05\x06") {
                    if pos + 22 <= tail.len() {
                        let cd_size = u32::from_le_bytes([
                            tail[pos + 12],
                            tail[pos + 13],
                            tail[pos + 14],
                            tail[pos + 15],
                        ]) as u64;
                        let cd_offset = u32::from_le_bytes([
                            tail[pos + 16],
                            tail[pos + 17],
                            tail[pos + 18],
                            tail[pos + 19],
                        ]) as u64;
                        if cd_offset < len && cd_size > 0 && cd_size <= 8 * 1024 * 1024 {
                            let read_sz = cd_size.min(len - cd_offset);
                            if fh.seek(SeekFrom::Start(cd_offset)).is_ok() {
                                let mut cd = Vec::with_capacity(read_sz as usize);
                                if fh.by_ref().take(read_sz).read_to_end(&mut cd).is_ok() {
                                    let mut off = 0usize;
                                    let mut entries_seen = 0usize;
                                    while off + 46 <= cd.len() && entries_seen < 10_000 {
                                        if &cd[off..off + 4] != b"PK\x01\x02" {
                                            break;
                                        }
                                        let gp_flags = u16::from_le_bytes([cd[off + 8], cd[off + 9]]);
                                        if (gp_flags & 0x01) != 0 {
                                            out.encrypted = true;
                                        }
                                        let fname_len = u16::from_le_bytes([cd[off + 28], cd[off + 29]]) as usize;
                                        let extra_len = u16::from_le_bytes([cd[off + 30], cd[off + 31]]) as usize;
                                        let comment_len = u16::from_le_bytes([cd[off + 32], cd[off + 33]]) as usize;
                                        let name_start = off + 46;
                                        let name_end = name_start.saturating_add(fname_len);
                                        if name_end <= cd.len() && out.entries.len() < 500 {
                                            let entry_name = String::from_utf8_lossy(&cd[name_start..name_end]).to_string();
                                            if !entry_name.is_empty() && !entry_name.ends_with('/') {
                                                out.entries.push(entry_name);
                                            }
                                        }
                                        let next = name_end
                                            .saturating_add(extra_len)
                                            .saturating_add(comment_len);
                                        if next <= off {
                                            break;
                                        }
                                        off = next;
                                        entries_seen += 1;
                                    }
                                    return out;
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    if fh.seek(SeekFrom::Start(0)).is_ok() {
        let mut head = [0u8; 8];
        if let Ok(n) = fh.read(&mut head) {
            if n >= 8 && &head[..4] == b"PK\x03\x04" {
                out.encrypted = (head[6] & 0x01) != 0;
            }
        }
    }
    out
}

pub fn scan_filenames_security(
    names: &[String],
    extra_blocked_exts: &str,
    strict: bool,
) -> (String, String) {
    let blocked = build_blocked_set(extra_blocked_exts);
    let mut highest = "clean";
    let mut first_reason = String::new();
    for raw in names.iter().take(500) {
        if let Some((sev, reason)) = check_filename_indicators(raw, &blocked, strict) {
            if sev == "high" {
                return ("high".to_string(), reason);
            }
            if risk_rank(sev) > risk_rank(highest) {
                highest = sev;
                if first_reason.is_empty() {
                    first_reason = reason;
                }
            }
        }
    }
    (highest.to_string(), first_reason)
}

fn hash_file_sha256(path: &Path) -> Option<String> {
    let meta = fs::symlink_metadata(path).ok()?;
    if meta.file_type().is_symlink() || !meta.is_file() || meta.len() == 0 || meta.len() >= 512 * 1024 * 1024 {
        return None;
    }
    let mut fh = open_file_nofollow(path).ok()?;
    let mut h256 = Sha256::new();
    let mut buf = vec![0u8; 256 * 1024];
    let mut total = 0u64;
    while total < 512 * 1024 * 1024 {
        match fh.read(&mut buf) {
            Ok(0) => break,
            Ok(n) => {
                h256.update(&buf[..n]);
                total = total.saturating_add(n as u64);
            }
            Err(_) => return None,
        }
    }
    Some(hex::encode(h256.finalize()))
}

fn scan_target_list_ex(
    targets: &[PathBuf],
    base_root: Option<&Path>,
    extra_blocked_exts: &str,
    magic_scan: bool,
    deep_scan: bool,
    level: &str,
    compute_hash: bool,
    hash_target: Option<&Path>,
    display_name: String,
    display_path: String,
    truncated_walk: bool,
) -> (SecurityScanResult, Vec<(String, String)>) {
    let t0 = Instant::now();
    let eff_level = match level.trim().to_ascii_lowercase().as_str() {
        "off" => "off",
        "strict" => "strict",
        _ => "normal",
    };
    let strict = eff_level == "strict";
    let blocked = build_blocked_set(extra_blocked_exts);
    let mut findings: Vec<SecurityFinding> = Vec::new();
    let mut highest = "clean";
    let mut truncated = truncated_walk;
    let mut has_encrypted_archive = false;
    let mut checks_run = vec!["Extensions & spoofing".to_string()];
    if magic_scan {
        checks_run.push("Magic headers".to_string());
    }
    if deep_scan {
        checks_run.extend([
            "PE entropy & imports".to_string(),
            "APK permissions".to_string(),
            "Macros & PDFs".to_string(),
            "Script droppers".to_string(),
            "Archives & bombs".to_string(),
            "Bait heuristics".to_string(),
        ]);
    }

    let mut push_hit = |file: String, sev: &str, category: &str, reason: String| {
        if risk_rank(sev) > risk_rank(highest) {
            highest = match sev {
                "high" => "high",
                "medium" => "medium",
                "low" => "low",
                _ => highest,
            };
        }
        findings.push(SecurityFinding {
            file,
            severity: sev.to_string(),
            category: category.to_string(),
            reason,
        });
    };

    let pe_exts = [".exe", ".dll", ".scr", ".sys", ".drv", ".cpl", ".ocx"];
    let script_exts = [
        ".ps1", ".psm1", ".bat", ".cmd", ".vbs", ".vbe", ".js", ".jse", ".wsf", ".wsh", ".hta",
        ".sh",
    ];
    let office_zip_exts = [".docx", ".xlsx", ".pptx", ".docm", ".xlsm", ".pptm", ".odt", ".ods"];
    let tar_exts = [".tar", ".tgz", ".tbz2", ".txz", ".gz", ".bz2", ".xz"];

    let mut files_scanned = 0usize;
    for f in targets.iter().take(MAX_SCAN_FILES) {
        if t0.elapsed().as_secs() >= MAX_SCAN_SECS {
            truncated = true;
            break;
        }
        files_scanned += 1;
        let fname = f
            .file_name()
            .map(|s| s.to_string_lossy().to_string())
            .unwrap_or_default();
        let rel_str = base_root
            .and_then(|r| f.strip_prefix(r).ok())
            .map(|p| p.to_string_lossy().to_string())
            .unwrap_or_else(|| fname.clone());
        let (_, last_ext, prev_ext) = extract_clean_exts(&fname);

        if let Some((sev, reason)) = check_filename_indicators(&rel_str, &blocked, strict) {
            push_hit(fname.clone(), sev, "extension", reason);
        }

        let mut head = [0u8; 16];
        let mut head_len = 0usize;
        let mut buf: Vec<u8> = Vec::new();
        let want_pe = deep_scan && pe_exts.contains(&last_ext.as_str());
        let want_script = deep_scan && script_exts.contains(&last_ext.as_str());
        let want_ole = deep_scan && matches!(last_ext.as_str(), ".doc" | ".xls" | ".ppt");
        let want_raw_arc = deep_scan && matches!(last_ext.as_str(), ".rar" | ".7z");
        if magic_scan || want_pe || want_script || want_ole || want_raw_arc {
            if let Ok(mut fh) = open_file_nofollow(f) {
                if want_pe {
                    let cap = MAX_SCAN_READ_BYTES.min(131_072) as u64;
                    let _ = fh.take(cap).read_to_end(&mut buf);
                    head_len = buf.len().min(16);
                    head[..head_len].copy_from_slice(&buf[..head_len]);
                } else if want_script {
                    let _ = fh.take(MAX_SCRIPT_READ_BYTES as u64).read_to_end(&mut buf);
                    head_len = buf.len().min(16);
                    head[..head_len].copy_from_slice(&buf[..head_len]);
                } else if want_ole || want_raw_arc {
                    let _ = fh.take(512 * 1024).read_to_end(&mut buf);
                    head_len = buf.len().min(16);
                    head[..head_len].copy_from_slice(&buf[..head_len]);
                } else if let Ok(n) = fh.read(&mut head) {
                    head_len = n;
                }
            }
        }
        let slice = &head[..head_len];
        let head_is_zip = slice.starts_with(b"PK\x03\x04");
        let head_is_pe = slice.starts_with(b"MZ");
        let head_is_ole = slice.starts_with(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1");
        let head_is_pdf = slice.starts_with(b"%PDF-");
        let head_is_raw_arc = slice.starts_with(b"Rar!\x1a\x07") || slice.starts_with(b"7z\xbc\xaf\x27\x1c");

        if magic_scan && head_len > 0 {
            for (sig, label, sev) in MAGIC_SIGS {
                if slice.starts_with(sig) {
                    let is_disguised = BENIGN_MASK_EXTS.contains(&last_ext.as_str())
                        && (*sev == "high" || *sev == "medium");
                    let eff_sev = if is_disguised { "high" } else { *sev };
                    let eff_reason = if is_disguised {
                        format!("Disguised executable ({last_ext} with {label})")
                    } else {
                        format!("Magic-byte match: {label}")
                    };
                    push_hit(fname.clone(), eff_sev, "header", eff_reason);
                    break;
                }
            }
        }

        if deep_scan {
            if head_is_pe || want_pe {
                for h in inspect_pe_file(f, &fname, eff_level, &buf) {
                    push_hit(h.file, h.severity, h.category, h.reason);
                }
            }

            if head_is_ole {
                if buf.is_empty() {
                    if let Ok(fh) = open_file_nofollow(f) {
                        let _ = fh.take(512 * 1024).read_to_end(&mut buf);
                    }
                }
                for h in inspect_ole2_bytes(&buf, &fname) {
                    push_hit(h.file, h.severity, h.category, h.reason);
                }
            }

            if last_ext == ".pdf" || head_is_pdf {
                for h in inspect_pdf_file(f, &fname, eff_level) {
                    push_hit(h.file, h.severity, h.category, h.reason);
                }
            }

            if want_script && !buf.is_empty() {
                for h in inspect_script_bytes(&buf, &fname) {
                    push_hit(h.file, h.severity, h.category, h.reason);
                }
            }

            if tar_exts.contains(&last_ext.as_str()) || prev_ext == ".tar" {
                for h in inspect_tar_headers(f, &fname) {
                    push_hit(h.file, h.severity, h.category, h.reason);
                }
            }

            if want_raw_arc || head_is_raw_arc {
                if buf.is_empty() {
                    if let Ok(fh) = open_file_nofollow(f) {
                        let _ = fh.take(512 * 1024).read_to_end(&mut buf);
                    }
                }
                if !buf.is_empty() {
                    let (enc_r, r_hits) = inspect_raw_archive_peek(f, &buf, &fname);
                    if enc_r {
                        has_encrypted_archive = true;
                        if strict {
                            push_hit(
                                fname.clone(),
                                "high",
                                "archive",
                                "Password-protected archive detected (Strict mode)".to_string(),
                            );
                        }
                    }
                    for h in r_hits {
                        push_hit(h.file, h.severity, h.category, h.reason);
                    }
                }
            }
        }

        let is_zip_like = ZIP_ARCHIVE_EXTS.contains(&last_ext.as_str())
            || office_zip_exts.contains(&last_ext.as_str())
            || head_is_zip;
        if is_zip_like {
            let zip_info = inspect_zip_central_directory(f);
            if zip_info.encrypted {
                has_encrypted_archive = true;
            }
            if strict && zip_info.encrypted {
                push_hit(
                    fname.clone(),
                    "high",
                    "archive",
                    "Password-protected ZIP archive detected (Strict mode)".to_string(),
                );
            }
            if deep_scan {
                let (deep_enc, deep_hits) = inspect_zip_deep(f, &fname, &last_ext, eff_level);
                if deep_enc {
                    has_encrypted_archive = true;
                }
                for h in deep_hits {
                    push_hit(h.file, h.severity, h.category, h.reason);
                }
            }
            let mut inner_hits = 0usize;
            for raw_inner in &zip_info.entries {
                if inner_hits >= 8 {
                    break;
                }
                let inner_norm = raw_inner.replace('\\', "/");
                let inner_name = Path::new(&inner_norm)
                    .file_name()
                    .map(|s| s.to_string_lossy().to_string())
                    .unwrap_or_else(|| inner_norm.clone());
                let (inner_low, inner_ext, _) = extract_clean_exts(&inner_name);
                let is_abs = inner_norm.starts_with('/')
                    || (inner_norm.len() >= 2
                        && inner_norm.as_bytes()[1] == b':'
                        && inner_norm.as_bytes()[0].is_ascii_alphabetic());
                if is_abs {
                    push_hit(
                        format!("{fname}!/{inner_name}"),
                        "high",
                        "archive",
                        format!("Archive contains absolute path entry ({inner_norm})"),
                    );
                    inner_hits += 1;
                    continue;
                }
                if inner_low == "classes.dex" || inner_ext == ".dex" || inner_ext == ".odex" {
                    push_hit(
                        format!("{fname}!/{inner_name}"),
                        "high",
                        "archive",
                        format!("Archive contains Android Dalvik bytecode ({inner_name})"),
                    );
                    inner_hits += 1;
                    continue;
                }
                if let Some((sev, reason)) = check_filename_indicators(raw_inner, &blocked, strict) {
                    let eff_sev = if sev == "high"
                        || INNER_ARCHIVE_HIGH_EXTS.contains(&inner_ext.as_str())
                    {
                        "high"
                    } else {
                        sev
                    };
                    push_hit(
                        format!("{fname}!/{inner_name}"),
                        eff_sev,
                        "archive",
                        format!("Inside archive ({inner_name}): {reason}"),
                    );
                    inner_hits += 1;
                }
            }
        }
    }

    if deep_scan {
        for h in check_readme_password_bait(targets, has_encrypted_archive) {
            push_hit(h.file, h.severity, h.category, h.reason);
        }
        for h in check_media_bait_mismatch(&display_name, targets) {
            push_hit(h.file, h.severity, h.category, h.reason);
        }
    }

    let mut sha256_hex = String::new();
    let mut candidate_digests: Vec<(String, String)> = Vec::new();
    let sha512 = if compute_hash {
        let mut priority_paths: Vec<PathBuf> = Vec::new();
        let flagged_names: HashSet<String> = findings
            .iter()
            .filter(|f| f.severity == "high" || f.severity == "medium")
            .map(|f| f.file.split("!/").next().unwrap_or(f.file.as_str()).to_string())
            .collect();
        if targets.len() <= 1 {
            if let Some(ht) = hash_target.or_else(|| targets.first().map(|p| p.as_path())) {
                if let Ok(m) = fs::symlink_metadata(ht) {
                    if !m.file_type().is_symlink() && m.is_file() && m.len() < 512 * 1024 * 1024 {
                        priority_paths.push(ht.to_path_buf());
                    }
                }
            }
        } else {
            let mut flagged_cands: Vec<(u64, PathBuf)> = Vec::new();
            let mut risky_cands: Vec<(u64, PathBuf)> = Vec::new();
            let mut largest: Option<(u64, PathBuf)> = None;
            for cand in targets.iter().take(400) {
                if let Ok(m) = fs::symlink_metadata(cand) {
                    if m.file_type().is_symlink() || !m.is_file() || m.len() == 0 || m.len() >= 512 * 1024 * 1024 {
                        continue;
                    }
                    let fname = cand
                        .file_name()
                        .map(|s| s.to_string_lossy().to_string())
                        .unwrap_or_default();
                    let (_, c_ext, _) = extract_clean_exts(&fname);
                    let is_priority_ext = blocked.contains(c_ext.as_str())
                        || matches!(
                            c_ext.as_str(),
                            ".exe" | ".dll" | ".scr" | ".apk" | ".apks" | ".xapk" | ".bat" | ".cmd" | ".ps1" | ".vbs" | ".zip" | ".rar" | ".7z" | ".tar" | ".tgz" | ".tbz2" | ".txz" | ".iso"
                        );
                    if flagged_names.contains(&fname) {
                        flagged_cands.push((m.len(), cand.clone()));
                    } else if is_priority_ext {
                        risky_cands.push((m.len(), cand.clone()));
                    }
                    if largest.as_ref().is_none_or(|(bsz, _)| m.len() > *bsz) {
                        largest = Some((m.len(), cand.clone()));
                    }
                }
            }
            flagged_cands.sort_by_key(|(sz, _)| *sz);
            risky_cands.sort_by_key(|(sz, _)| *sz);
            let mut seen_p: HashSet<PathBuf> = HashSet::new();
            for (_, cp) in flagged_cands.into_iter().chain(risky_cands.into_iter()) {
                if seen_p.insert(cp.clone()) {
                    priority_paths.push(cp);
                }
                if priority_paths.len() >= 16 {
                    break;
                }
            }
            if let Some((_, lp)) = largest {
                if priority_paths.len() < 16 && seen_p.insert(lp.clone()) {
                    priority_paths.push(lp);
                }
            }
        }

        let mut total_hashed = 0u64;
        let mut seen_digs: HashSet<String> = HashSet::new();
        for (idx, cp) in priority_paths.iter().enumerate() {
            let sz = fs::symlink_metadata(cp).map(|m| m.len()).unwrap_or(0);
            if idx > 0 && total_hashed.saturating_add(sz) > 512 * 1024 * 1024 {
                continue;
            }
            if let Some(dig) = hash_file_sha256(cp) {
                total_hashed = total_hashed.saturating_add(sz);
                if sha256_hex.is_empty() {
                    sha256_hex = dig.clone();
                }
                if seen_digs.insert(dig.clone()) {
                    let bn = cp
                        .file_name()
                        .map(|s| s.to_string_lossy().to_string())
                        .unwrap_or_default();
                    candidate_digests.push((bn, dig));
                }
            }
        }

        if let Some(ht) = hash_target.or_else(|| priority_paths.first().map(|p| p.as_path())) {
            compute_sha512(ht)
        } else {
            String::new()
        }
    } else {
        String::new()
    };
    let sig_short = sha512.chars().take(24).collect();
    let total_findings = findings.len();
    let score_pairs: Vec<(&str, &str)> = findings
        .iter()
        .map(|f| (f.severity.as_str(), f.category.as_str()))
        .collect();
    let risk_score = compute_risk_score(&score_pairs);
    let summary = build_summary_text(highest, eff_level, total_findings, files_scanned, truncated);
    let duration_ms = t0.elapsed().as_millis().min(u32::MAX as u128) as u32;

    let res = SecurityScanResult {
        ok: true,
        error: None,
        name: display_name,
        path: display_path,
        files_scanned: files_scanned as u32,
        risk: highest.to_string(),
        risk_score,
        safe: highest == "clean",
        protection_level: eff_level.to_string(),
        summary,
        engines_used: vec!["Offline Deep Scan".to_string()],
        checks_run,
        duration_ms,
        truncated,
        total_findings: total_findings as u32,
        findings: findings.into_iter().take(MAX_FINDINGS).collect(),
        sha256: sha256_hex,
        sha512,
        signature_short: sig_short,
    };
    (res, candidate_digests)
}

pub fn scan_files_security_full(
    files: &[PathBuf],
    display_name: &str,
    display_path: &str,
    extra_blocked_exts: &str,
    magic_scan: bool,
    deep_scan: bool,
    level: &str,
    compute_hash: bool,
) -> (SecurityScanResult, Vec<(String, String)>) {
    let valid: Vec<PathBuf> = files
        .iter()
        .filter(|p| {
            fs::symlink_metadata(p)
                .map(|m| !m.file_type().is_symlink() && m.is_file())
                .unwrap_or(false)
        })
        .take(MAX_SCAN_FILES)
        .cloned()
        .collect();
    let truncated_walk = files.len() > MAX_SCAN_FILES;
    scan_target_list_ex(
        &valid,
        None,
        extra_blocked_exts,
        magic_scan,
        deep_scan,
        level,
        compute_hash,
        valid.first().map(|p| p.as_path()),
        display_name.to_string(),
        display_path.to_string(),
        truncated_walk,
    )
}

pub fn scan_files_security_level(
    files: &[PathBuf],
    display_name: &str,
    display_path: &str,
    extra_blocked_exts: &str,
    magic_scan: bool,
    level: &str,
    compute_hash: bool,
) -> SecurityScanResult {
    scan_files_security_full(
        files,
        display_name,
        display_path,
        extra_blocked_exts,
        magic_scan,
        true,
        level,
        compute_hash,
    )
    .0
}

pub fn scan_files_security_opts(
    files: &[PathBuf],
    display_name: &str,
    display_path: &str,
    extra_blocked_exts: &str,
    magic_scan: bool,
    strict: bool,
    compute_hash: bool,
) -> SecurityScanResult {
    let lvl = if strict { "strict" } else { "normal" };
    scan_files_security_level(
        files,
        display_name,
        display_path,
        extra_blocked_exts,
        magic_scan,
        lvl,
        compute_hash,
    )
}

pub fn scan_path_security_full(
    path: &Path,
    extra_blocked_exts: &str,
    magic_scan: bool,
    deep_scan: bool,
    level: &str,
    compute_hash: bool,
) -> (SecurityScanResult, Vec<(String, String)>) {
    let Ok(meta) = fs::symlink_metadata(path) else {
        return (
            SecurityScanResult {
                ok: false,
                error: Some("Path does not exist on disk.".to_string()),
                name: String::new(),
                path: path.to_string_lossy().to_string(),
                files_scanned: 0,
                risk: "clean".to_string(),
                risk_score: 0,
                safe: false,
                protection_level: level.to_string(),
                summary: "Path does not exist on disk.".to_string(),
                engines_used: vec!["Offline Deep Scan".to_string()],
                checks_run: Vec::new(),
                duration_ms: 0,
                truncated: false,
                total_findings: 0,
                findings: Vec::new(),
                sha256: String::new(),
                sha512: String::new(),
                signature_short: String::new(),
            },
            Vec::new(),
        );
    };
    if meta.file_type().is_symlink() {
        return (
            SecurityScanResult {
                ok: false,
                error: Some("Refusing to scan symbolic link.".to_string()),
                name: String::new(),
                path: path.to_string_lossy().to_string(),
                files_scanned: 0,
                risk: "high".to_string(),
                risk_score: 70,
                safe: false,
                protection_level: level.to_string(),
                summary: "Refusing to scan symbolic link.".to_string(),
                engines_used: vec!["Offline Deep Scan".to_string()],
                checks_run: Vec::new(),
                duration_ms: 0,
                truncated: false,
                total_findings: 1,
                findings: vec![SecurityFinding {
                    file: path
                        .file_name()
                        .map(|s| s.to_string_lossy().to_string())
                        .unwrap_or_default(),
                    severity: "high".to_string(),
                    category: "extension".to_string(),
                    reason: "Symbolic link skipped by security scanner".to_string(),
                }],
                sha256: String::new(),
                sha512: String::new(),
                signature_short: String::new(),
            },
            Vec::new(),
        );
    }

    let targets = collect_files(path, MAX_SCAN_FILES + 1);
    let truncated_walk = targets.len() > MAX_SCAN_FILES;
    let capped: Vec<PathBuf> = targets.into_iter().take(MAX_SCAN_FILES).collect();
    let base_root = if meta.is_dir() { Some(path) } else { None };
    scan_target_list_ex(
        &capped,
        base_root,
        extra_blocked_exts,
        magic_scan,
        deep_scan,
        level,
        compute_hash,
        Some(path),
        path.file_name()
            .map(|s| s.to_string_lossy().to_string())
            .unwrap_or_default(),
        path.to_string_lossy().to_string(),
        truncated_walk,
    )
}

pub fn scan_path_security_level(
    path: &Path,
    extra_blocked_exts: &str,
    magic_scan: bool,
    level: &str,
    compute_hash: bool,
) -> SecurityScanResult {
    scan_path_security_full(path, extra_blocked_exts, magic_scan, true, level, compute_hash).0
}

pub fn scan_path_security_opts(
    path: &Path,
    extra_blocked_exts: &str,
    magic_scan: bool,
    strict: bool,
    compute_hash: bool,
) -> SecurityScanResult {
    let lvl = if strict { "strict" } else { "normal" };
    scan_path_security_level(path, extra_blocked_exts, magic_scan, lvl, compute_hash)
}

pub fn scan_path_security(
    path: &Path,
    extra_blocked_exts: &str,
    magic_scan: bool,
    strict: bool,
) -> SecurityScanResult {
    scan_path_security_opts(path, extra_blocked_exts, magic_scan, strict, true)
}
