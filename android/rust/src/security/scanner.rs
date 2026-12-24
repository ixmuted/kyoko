use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha512};
use std::collections::HashSet;
use std::fs::{self, File};
use std::io::Read;
use std::path::{Path, PathBuf};

const DANGEROUS_EXTS: &[&str] = &[
    ".exe", ".bat", ".cmd", ".com", ".scr", ".pif", ".vbs", ".vbe", ".js", ".jse", ".wsf",
    ".wsh", ".ps1", ".psm1", ".msi", ".msp", ".hta", ".cpl", ".msc", ".jar", ".reg", ".inf",
    ".lnk", ".dll", ".sys", ".drv", ".sh", ".command", ".app", ".apk", ".deb", ".rpm",
];

const BENIGN_MASK_EXTS: &[&str] = &[
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".jpg", ".jpeg", ".png", ".gif",
    ".webp", ".mp4", ".mkv", ".mp3", ".txt", ".csv", ".zip", ".rar", ".7z",
];

const MAGIC_SIGS: &[(&[u8], &str, &str)] = &[
    (b"MZ", "Windows PE executable (MZ header)", "high"),
    (b"\x4c\x00\x00\x00\x01\x14\x02\x00", "Windows Shortcut (.lnk)", "high"),
    (b"\x7fELF", "Linux/Unix ELF binary", "medium"),
    (b"\xfe\xed\xfa\xce", "macOS Mach-O 32-bit binary", "medium"),
    (b"\xfe\xed\xfa\xcf", "macOS Mach-O 64-bit binary", "medium"),
    (b"\xcf\xfa\xed\xfe", "macOS Mach-O 64-bit LE binary", "medium"),
    (b"\xca\xfe\xba\xbe", "Java class / Universal binary", "medium"),
    (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", "OLE2 compound document (may contain macros)", "low"),
    (b"#!/", "Unix executable script (shebang)", "low"),
];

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

fn collect_files(root: &Path, limit: usize) -> Vec<PathBuf> {
    let mut out = Vec::new();
    if root.is_file() {
        out.push(root.to_path_buf());
        return out;
    }
    let mut stack = vec![root.to_path_buf()];
    while let Some(dir) = stack.pop() {
        let Ok(rd) = fs::read_dir(&dir) else { continue };
        let mut children: Vec<PathBuf> = rd.filter_map(|e| e.ok().map(|x| x.path())).collect();
        children.sort();
        for p in children {
            if out.len() >= limit {
                return out;
            }
            let Ok(meta) = fs::symlink_metadata(&p) else { continue };
            if meta.file_type().is_symlink() {
                continue;
            }
            if meta.is_dir() {
                stack.push(p);
            } else if meta.is_file() {
                out.push(p);
            }
        }
    }
    out
}

pub fn compute_sha512(path: &Path) -> String {
    let mut h = Sha512::new();
    if path.is_file() {
        if let Ok(mut f) = File::open(path) {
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
    if path.is_dir() {
        for p in collect_files(path, 500) {
            let rel = p
                .strip_prefix(path)
                .map(|r| r.to_string_lossy().replace('\\', "/"))
                .unwrap_or_else(|_| p.file_name().unwrap_or_default().to_string_lossy().to_string());
            h.update(rel.as_bytes());
            if let Ok(meta) = fs::metadata(&p) {
                h.update(meta.len().to_string().as_bytes());
            }
            if let Ok(mut f) = File::open(&p) {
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

const HIGH_RISK_SCRIPT_EXTS: &[&str] = &[
    ".scr", ".pif", ".hta", ".vbs", ".vbe", ".jse", ".wsf", ".wsh", ".ps1", ".lnk", ".bat", ".cmd",
];

fn has_bidi_spoof(s: &str) -> bool {
    s.chars().any(|c| matches!(c, '\u{202a}'..='\u{202e}' | '\u{2066}'..='\u{2069}'))
}

fn is_lure_filename(low: &str) -> bool {
    let lures = ["codec", "player_setup", "player-setup", "install_player", "keygen", "crack.", "patcher", "activator", "decryptor"];
    let exec_ends = [".exe", ".msi", ".scr", ".bat", ".cmd", ".vbs", ".ps1", ".lnk", ".hta", ".com", ".pif"];
    lures.iter().any(|l| low.contains(l)) && exec_ends.iter().any(|e| low.ends_with(e))
}

const STRICT_BLOCKED_EXTS: &[&str] = &[
    ".exe", ".msi", ".msp", ".apk", ".apks", ".xapk", ".apkm", ".jar",
    ".iso", ".img", ".dmg", ".docm", ".xlsm", ".pptm", ".lnk", ".hta",
    ".chm", ".reg", ".bat", ".cmd", ".ps1", ".psm1", ".vbs", ".vbe",
    ".sh", ".scr", ".pif", ".com", ".js", ".jse", ".wsf", ".wsh",
];

fn is_encrypted_zip(path: &Path) -> bool {
    let Ok(mut fh) = File::open(path) else { return false };
    let mut head = [0u8; 8];
    if let Ok(n) = fh.read(&mut head) {
        if n >= 8 && &head[..4] == b"PK\x03\x04" {
            return (head[6] & 0x01) != 0;
        }
    }
    false
}

pub fn scan_filenames_security(names: &[String], extra_blocked_exts: &str, strict: bool) -> (String, String) {
    let mut blocked: HashSet<String> = DANGEROUS_EXTS.iter().map(|s| (*s).to_string()).collect();
    for raw in extra_blocked_exts.split(',') {
        let e = raw.trim().to_ascii_lowercase();
        if !e.is_empty() {
            blocked.insert(if e.starts_with('.') { e } else { format!(".{e}") });
        }
    }
    let mut highest = "clean";
    let mut first_reason = String::new();
    for raw in names.iter().take(500) {
        let fname = Path::new(raw)
            .file_name()
            .map(|s| s.to_string_lossy().to_string())
            .unwrap_or_else(|| raw.clone());
        let low = fname.to_ascii_lowercase();
        if has_bidi_spoof(&fname) {
            return ("high".to_string(), "Unicode Right-to-Left filename spoofing detected".to_string());
        }
        if raw.replace('\\', "/").split('/').any(|seg| seg == "..") {
            return ("high".to_string(), "Path traversal sequence in filename".to_string());
        }
        if is_lure_filename(&low) {
            return ("high".to_string(), format!("Suspicious executable lure ({fname})"));
        }
        let parts: Vec<&str> = low.split('.').collect();
        let last_ext = if parts.len() >= 2 { format!(".{}", parts.last().unwrap()) } else { String::new() };
        let prev_ext = if parts.len() >= 3 { format!(".{}", parts[parts.len() - 2]) } else { String::new() };
        if !prev_ext.is_empty() && BENIGN_MASK_EXTS.contains(&prev_ext.as_str()) && blocked.contains(&last_ext) {
            return ("high".to_string(), format!("Suspicious double extension ({prev_ext}{last_ext})"));
        }
        if !last_ext.is_empty() && HIGH_RISK_SCRIPT_EXTS.contains(&last_ext.as_str()) {
            return ("high".to_string(), format!("High-risk executable/script ({last_ext})"));
        }
        if strict && !last_ext.is_empty() && STRICT_BLOCKED_EXTS.contains(&last_ext.as_str()) {
            return ("high".to_string(), format!("Strict protection blocked executable/installer ({last_ext})"));
        }
        if !last_ext.is_empty() && blocked.contains(&last_ext) && risk_rank("medium") > risk_rank(highest) {
            highest = "medium";
            if first_reason.is_empty() {
                first_reason = format!("Executable or script extension ({last_ext})");
            }
        }
    }
    (highest.to_string(), first_reason)
}

pub fn scan_path_security(path: &Path, extra_blocked_exts: &str, magic_scan: bool, strict: bool) -> SecurityScanResult {
    if !path.exists() {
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
    }

    let mut blocked: HashSet<String> = DANGEROUS_EXTS.iter().map(|s| (*s).to_string()).collect();
    for raw in extra_blocked_exts.split(',') {
        let e = raw.trim().to_ascii_lowercase();
        if !e.is_empty() {
            blocked.insert(if e.starts_with('.') { e } else { format!(".{e}") });
        }
    }

    let targets = collect_files(path, 250);
    let mut findings = Vec::new();
    let mut highest = "clean";

    for f in &targets {
        let fname = f.file_name().map(|s| s.to_string_lossy().to_string()).unwrap_or_default();
        let low = fname.to_ascii_lowercase();
        let parts: Vec<&str> = low.split('.').collect();
        let last_ext = if parts.len() >= 2 { format!(".{}", parts.last().unwrap()) } else { String::new() };
        let prev_ext = if parts.len() >= 3 { format!(".{}", parts[parts.len() - 2]) } else { String::new() };

        if !prev_ext.is_empty() && BENIGN_MASK_EXTS.contains(&prev_ext.as_str()) && blocked.contains(&last_ext) {
            findings.push(SecurityFinding {
                file: fname.clone(),
                severity: "high".to_string(),
                reason: format!("Suspicious double extension ({prev_ext}{last_ext})"),
            });
            if risk_rank("high") > risk_rank(highest) {
                highest = "high";
            }
        } else if strict && !last_ext.is_empty() && STRICT_BLOCKED_EXTS.contains(&last_ext.as_str()) {
            findings.push(SecurityFinding {
                file: fname.clone(),
                severity: "high".to_string(),
                reason: format!("Strict protection blocked executable/installer ({last_ext})"),
            });
            if risk_rank("high") > risk_rank(highest) {
                highest = "high";
            }
        } else if !last_ext.is_empty() && blocked.contains(&last_ext) {
            findings.push(SecurityFinding {
                file: fname.clone(),
                severity: "medium".to_string(),
                reason: format!("Executable or script extension ({last_ext})"),
            });
            if risk_rank("medium") > risk_rank(highest) {
                highest = "medium";
            }
        }
        if strict && last_ext == ".zip" && is_encrypted_zip(f) {
            findings.push(SecurityFinding {
                file: fname.clone(),
                severity: "high".to_string(),
                reason: "Password-protected ZIP archive detected (Strict mode)".to_string(),
            });
            if risk_rank("high") > risk_rank(highest) {
                highest = "high";
            }
        }

        if magic_scan {
            if let Ok(mut fh) = File::open(f) {
                let mut head = [0u8; 16];
                if let Ok(n) = fh.read(&mut head) {
                    let slice = &head[..n];
                    for (sig, label, sev) in MAGIC_SIGS {
                        if slice.starts_with(sig) {
                            let is_disguised = BENIGN_MASK_EXTS.contains(&last_ext.as_str()) && (*sev == "high" || *sev == "medium");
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
    }

    let sha512 = compute_sha512(path);
    let sig_short = sha512.chars().take(24).collect();
    SecurityScanResult {
        ok: true,
        error: None,
        name: path.file_name().map(|s| s.to_string_lossy().to_string()).unwrap_or_default(),
        path: path.to_string_lossy().to_string(),
        files_scanned: targets.len() as u32,
        risk: highest.to_string(),
        safe: highest == "clean",
        findings: findings.into_iter().take(50).collect(),
        sha512,
        signature_short: sig_short,
    }
}
