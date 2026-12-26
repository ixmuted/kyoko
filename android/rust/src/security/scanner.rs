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

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct SecurityFinding {
    pub file: String,
    pub severity: String,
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
    pub safe: bool,
    pub findings: Vec<SecurityFinding>,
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

fn scan_target_list(
    targets: &[PathBuf],
    base_root: Option<&Path>,
    extra_blocked_exts: &str,
    magic_scan: bool,
    strict: bool,
    compute_hash: bool,
    hash_target: Option<&Path>,
    display_name: String,
    display_path: String,
) -> SecurityScanResult {
    let blocked = build_blocked_set(extra_blocked_exts);
    let mut findings = Vec::new();
    let mut highest = "clean";

    for f in targets.iter().take(250) {
        let fname = f
            .file_name()
            .map(|s| s.to_string_lossy().to_string())
            .unwrap_or_default();
        let rel_str = base_root
            .and_then(|r| f.strip_prefix(r).ok())
            .map(|p| p.to_string_lossy().to_string())
            .unwrap_or_else(|| fname.clone());
        let (_, last_ext, _) = extract_clean_exts(&fname);

        if let Some((sev, reason)) = check_filename_indicators(&rel_str, &blocked, strict) {
            findings.push(SecurityFinding {
                file: fname.clone(),
                severity: sev.to_string(),
                reason,
            });
            if risk_rank(sev) > risk_rank(highest) {
                highest = sev;
            }
        }

        let mut head_is_zip = false;
        if magic_scan {
            if let Ok(mut fh) = open_file_nofollow(f) {
                let mut head = [0u8; 16];
                if let Ok(n) = fh.read(&mut head) {
                    let slice = &head[..n];
                    head_is_zip = slice.starts_with(b"PK\x03\x04");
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
                            findings.push(SecurityFinding {
                                file: fname.clone(),
                                severity: eff_sev.to_string(),
                                reason: eff_reason,
                            });
                            if risk_rank(eff_sev) > risk_rank(highest) {
                                highest = eff_sev;
                            }
                            break;
                        }
                    }
                }
            }
        }

        let is_zip_like = ZIP_ARCHIVE_EXTS.contains(&last_ext.as_str()) || head_is_zip;
        if is_zip_like {
            let zip_info = inspect_zip_central_directory(f);
            if strict && zip_info.encrypted {
                findings.push(SecurityFinding {
                    file: fname.clone(),
                    severity: "high".to_string(),
                    reason: "Password-protected ZIP archive detected (Strict mode)".to_string(),
                });
                if risk_rank("high") > risk_rank(highest) {
                    highest = "high";
                }
            }
            let mut inner_hits = 0usize;
            for raw_inner in &zip_info.entries {
                if inner_hits >= 5 {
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
                    findings.push(SecurityFinding {
                        file: format!("{fname}!/{inner_name}"),
                        severity: "high".to_string(),
                        reason: format!("Archive contains absolute path entry ({inner_norm})"),
                    });
                    highest = "high";
                    inner_hits += 1;
                    continue;
                }
                if inner_low == "classes.dex" || inner_ext == ".dex" || inner_ext == ".odex" {
                    findings.push(SecurityFinding {
                        file: format!("{fname}!/{inner_name}"),
                        severity: "high".to_string(),
                        reason: format!("Archive contains Android Dalvik bytecode ({inner_name})"),
                    });
                    highest = "high";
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
                    findings.push(SecurityFinding {
                        file: format!("{fname}!/{inner_name}"),
                        severity: eff_sev.to_string(),
                        reason: format!("Inside archive ({inner_name}): {reason}"),
                    });
                    if risk_rank(eff_sev) > risk_rank(highest) {
                        highest = eff_sev;
                    }
                    inner_hits += 1;
                }
            }
        }
    }

    let sha512 = if compute_hash {
        hash_target.map(compute_sha512).unwrap_or_default()
    } else {
        String::new()
    };
    let sig_short = sha512.chars().take(24).collect();
    SecurityScanResult {
        ok: true,
        error: None,
        name: display_name,
        path: display_path,
        files_scanned: targets.len().min(250) as u32,
        risk: highest.to_string(),
        safe: highest == "clean",
        findings: findings.into_iter().take(50).collect(),
        sha512,
        signature_short: sig_short,
    }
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
    let valid: Vec<PathBuf> = files
        .iter()
        .filter(|p| {
            fs::symlink_metadata(p)
                .map(|m| !m.file_type().is_symlink() && m.is_file())
                .unwrap_or(false)
        })
        .take(250)
        .cloned()
        .collect();
    scan_target_list(
        &valid,
        None,
        extra_blocked_exts,
        magic_scan,
        strict,
        compute_hash,
        valid.first().map(|p| p.as_path()),
        display_name.to_string(),
        display_path.to_string(),
    )
}

pub fn scan_path_security_opts(
    path: &Path,
    extra_blocked_exts: &str,
    magic_scan: bool,
    strict: bool,
    compute_hash: bool,
) -> SecurityScanResult {
    let Ok(meta) = fs::symlink_metadata(path) else {
        return SecurityScanResult {
            ok: false,
            error: Some("Path does not exist on disk.".to_string()),
            name: String::new(),
            path: path.to_string_lossy().to_string(),
            files_scanned: 0,
            risk: "clean".to_string(),
            safe: false,
            findings: Vec::new(),
            sha512: String::new(),
            signature_short: String::new(),
        };
    };
    if meta.file_type().is_symlink() {
        return SecurityScanResult {
            ok: false,
            error: Some("Refusing to scan symbolic link.".to_string()),
            name: String::new(),
            path: path.to_string_lossy().to_string(),
            files_scanned: 0,
            risk: "high".to_string(),
            safe: false,
            findings: vec![SecurityFinding {
                file: path
                    .file_name()
                    .map(|s| s.to_string_lossy().to_string())
                    .unwrap_or_default(),
                severity: "high".to_string(),
                reason: "Symbolic link skipped by security scanner".to_string(),
            }],
            sha512: String::new(),
            signature_short: String::new(),
        };
    }

    let targets = collect_files(path, 250);
    let base_root = if meta.is_dir() { Some(path) } else { None };
    scan_target_list(
        &targets,
        base_root,
        extra_blocked_exts,
        magic_scan,
        strict,
        compute_hash,
        Some(path),
        path.file_name()
            .map(|s| s.to_string_lossy().to_string())
            .unwrap_or_default(),
        path.to_string_lossy().to_string(),
    )
}

pub fn scan_path_security(
    path: &Path,
    extra_blocked_exts: &str,
    magic_scan: bool,
    strict: bool,
) -> SecurityScanResult {
    scan_path_security_opts(path, extra_blocked_exts, magic_scan, strict, true)
}
