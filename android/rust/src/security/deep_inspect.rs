//! Pure-Rust offline deep structural analyzer for PE, APK, Office macros, PDFs, scripts,
//! multi-format archives, zip bombs, and malware bait heuristics. Zero network calls.

use std::fs::File;
use std::io::{Read, Seek, SeekFrom};
use std::path::Path;
use zip::ZipArchive;

pub const MAX_SCAN_FILES: usize = 10_000;
pub const MAX_ARCHIVE_ENTRIES: usize = 10_000;
pub const MAX_FINDINGS: usize = 200;
pub const MAX_SCAN_READ_BYTES: usize = 2 * 1024 * 1024;
pub const MAX_SCRIPT_READ_BYTES: usize = 256 * 1024;
pub const MAX_ZIP_ENTRY_READ_BYTES: u64 = 1024 * 1024;
pub const MAX_SCAN_SECS: u64 = 45;
pub const MAX_ZIP_BOMB_RATIO: f64 = 100.0;
pub const MAX_ZIP_BOMB_UNCOMPRESSED: u64 = 50 * 1024 * 1024;

#[derive(Debug, Clone)]
pub struct DeepHit {
    pub file: String,
    pub severity: &'static str,
    pub category: &'static str,
    pub reason: String,
}

pub fn shannon_entropy(data: &[u8]) -> f64 {
    if data.is_empty() {
        return 0.0;
    }
    let mut counts = [0u32; 256];
    for &b in data {
        counts[b as usize] += 1;
    }
    let len = data.len() as f64;
    let mut ent = 0.0;
    for &c in &counts {
        if c > 0 {
            let p = c as f64 / len;
            ent -= p * p.log2();
        }
    }
    ent
}

fn contains_bytes(hay: &[u8], needle: &[u8]) -> bool {
    if needle.is_empty() || needle.len() > hay.len() {
        return false;
    }
    hay.windows(needle.len()).any(|w| w == needle)
}

fn contains_bytes_ci(hay: &[u8], needle_lower: &[u8]) -> bool {
    if needle_lower.is_empty() || needle_lower.len() > hay.len() {
        return false;
    }
    hay.windows(needle_lower.len())
        .any(|w| w.iter().zip(needle_lower.iter()).all(|(a, b)| a.to_ascii_lowercase() == *b))
}

fn read_u16_le(data: &[u8], off: usize) -> Option<u16> {
    let b = data.get(off..off + 2)?;
    Some(u16::from_le_bytes([b[0], b[1]]))
}

fn read_u32_le(data: &[u8], off: usize) -> Option<u32> {
    let b = data.get(off..off + 4)?;
    Some(u32::from_le_bytes([b[0], b[1], b[2], b[3]]))
}

const PACKER_SECTIONS: &[&str] = &[
    "upx0", "upx1", "upx2", ".themida", ".vmp0", ".vmp1", ".vmp2",
    ".aspack", ".adata", ".enigma1", ".enigma2", "mpress1", "mpress2",
    ".petite", ".nsp0", ".nsp1",
];

const HIGH_RISK_PE_APIS: &[&[u8]] = &[
    b"VirtualAllocEx",
    b"WriteProcessMemory",
    b"CreateRemoteThread",
    b"NtUnmapViewOfSection",
    b"QueueUserAPC",
    b"SetWindowsHookEx",
    b"GetAsyncKeyState",
    b"MiniDumpWriteDump",
];

const MED_RISK_PE_APIS: &[&[u8]] = &[
    b"URLDownloadToFile",
    b"WinExec",
    b"ShellExecute",
    b"IsDebuggerPresent",
    b"CheckRemoteDebuggerPresent",
    b"CryptEncrypt",
    b"RegSetValue",
];

pub fn inspect_pe_bytes(data: &[u8], fname: &str, level: &str) -> Vec<DeepHit> {
    let mut hits = Vec::new();
    if data.len() < 64 || &data[..2] != b"MZ" {
        return hits;
    }
    let Some(pe_off_u32) = read_u32_le(data, 0x3C) else {
        return hits;
    };
    let pe_off = pe_off_u32 as usize;
    if pe_off + 24 > data.len() || &data[pe_off..pe_off + 4] != b"PE\0\0" {
        return hits;
    }
    let num_sections = read_u16_le(data, pe_off + 6).unwrap_or(0) as usize;
    let opt_size = read_u16_le(data, pe_off + 20).unwrap_or(0) as usize;
    let opt_off = pe_off + 24;
    if opt_off + opt_size > data.len() || opt_size < 2 {
        return hits;
    }
    let magic = read_u16_le(data, opt_off).unwrap_or(0);
    let cert_size = if magic == 0x10B && opt_size >= 136 {
        read_u32_le(data, opt_off + 96 + 4 * 8 + 4).unwrap_or(0)
    } else if magic == 0x20B && opt_size >= 152 {
        read_u32_le(data, opt_off + 112 + 4 * 8 + 4).unwrap_or(0)
    } else {
        0
    };

    if cert_size == 0 {
        if level == "strict" {
            hits.push(DeepHit {
                file: fname.to_string(),
                severity: "medium",
                category: "pe",
                reason: "Unsigned Windows executable (no Authenticode signature)".to_string(),
            });
        } else if level == "normal" {
            hits.push(DeepHit {
                file: fname.to_string(),
                severity: "low",
                category: "pe",
                reason: "Unsigned Windows executable".to_string(),
            });
        }
    }

    let sec_off = opt_off + opt_size;
    let mut packed_sec: Option<String> = None;
    let mut high_ent_sec: Option<(String, f64)> = None;
    for i in 0..num_sections.min(32) {
        let sh = sec_off + i * 40;
        if sh + 40 > data.len() {
            break;
        }
        let end = data[sh..sh + 8].iter().position(|&b| b == 0).unwrap_or(8);
        let raw_name = String::from_utf8_lossy(&data[sh..sh + end]).to_ascii_lowercase();
        let raw_size = read_u32_le(data, sh + 16).unwrap_or(0) as usize;
        let raw_ptr = read_u32_le(data, sh + 20).unwrap_or(0) as usize;
        let chars = read_u32_le(data, sh + 36).unwrap_or(0);
        if PACKER_SECTIONS.contains(&raw_name.as_str()) {
            packed_sec = Some(raw_name.clone());
        }
        if raw_size >= 4096 && raw_ptr < data.len() {
            let take_end = (raw_ptr + raw_size.min(262_144)).min(data.len());
            let ent = shannon_entropy(&data[raw_ptr..take_end]);
            let is_exec = (chars & 0x2000_0000) != 0;
            if ent >= 7.25 && (is_exec || raw_size >= 32_768) {
                high_ent_sec = Some((if raw_name.is_empty() { format!("sec{i}") } else { raw_name }, ent));
            }
        }
    }

    if let Some(psec) = packed_sec {
        hits.push(DeepHit {
            file: fname.to_string(),
            severity: if cert_size == 0 { "high" } else { "medium" },
            category: "pe",
            reason: format!("Executable appears packed with known packer section ({psec})"),
        });
    } else if let Some((sname, ent)) = high_ent_sec {
        hits.push(DeepHit {
            file: fname.to_string(),
            severity: if cert_size == 0 && level == "strict" { "high" } else { "medium" },
            category: "pe",
            reason: format!("Very high section entropy ({sname}: {ent:.2}/8.0), possibly packed or encrypted"),
        });
    }

    let high_apis: Vec<&str> = HIGH_RISK_PE_APIS
        .iter()
        .filter(|api| contains_bytes(data, api))
        .filter_map(|api| std::str::from_utf8(api).ok())
        .collect();
    let med_apis: Vec<&str> = MED_RISK_PE_APIS
        .iter()
        .filter(|api| contains_bytes(data, api))
        .filter_map(|api| std::str::from_utf8(api).ok())
        .collect();
    if high_apis.len() >= 2 {
        let joined = high_apis.iter().take(4).copied().collect::<Vec<_>>().join(", ");
        hits.push(DeepHit {
            file: fname.to_string(),
            severity: "high",
            category: "pe",
            reason: format!("Contains multiple process-injection/keylogging APIs ({joined})"),
        });
    } else if !high_apis.is_empty() || med_apis.len() >= 2 {
        let joined = high_apis
            .iter()
            .chain(med_apis.iter())
            .take(3)
            .copied()
            .collect::<Vec<_>>()
            .join(", ");
        hits.push(DeepHit {
            file: fname.to_string(),
            severity: "medium",
            category: "pe",
            reason: format!("Contains sensitive Windows APIs ({joined})"),
        });
    }
    hits
}

const HIGH_RISK_APK_PERMS: &[&str] = &[
    "BIND_ACCESSIBILITY_SERVICE",
    "BIND_DEVICE_ADMIN",
    "REQUEST_INSTALL_PACKAGES",
    "SYSTEM_ALERT_WINDOW",
    "READ_SMS",
    "RECEIVE_SMS",
    "SEND_SMS",
    "READ_CALL_LOG",
];

const MED_RISK_APK_PERMS: &[&str] = &[
    "RECEIVE_BOOT_COMPLETED",
    "RECORD_AUDIO",
    "CAMERA",
    "READ_CONTACTS",
    "MANAGE_EXTERNAL_STORAGE",
    "QUERY_ALL_PACKAGES",
];

fn decode_utf16le_lossy(raw: &[u8]) -> String {
    let mut u16s = Vec::with_capacity(raw.len() / 2);
    for pair in raw.chunks_exact(2) {
        u16s.push(u16::from_le_bytes([pair[0], pair[1]]));
    }
    String::from_utf16_lossy(&u16s)
}

pub fn inspect_zip_deep(path: &Path, fname: &str, ext: &str, level: &str) -> (bool, Vec<DeepHit>) {
    let mut hits = Vec::new();
    let mut encrypted = false;
    let Ok(file) = File::open(path) else {
        return (false, hits);
    };
    let Ok(mut archive) = ZipArchive::new(file) else {
        return (false, hits);
    };
    let len = archive.len().min(MAX_ARCHIVE_ENTRIES);
    let mut total_unc = 0u64;
    let mut total_comp = 0u64;
    let mut has_manifest = false;
    let mut has_dex = false;
    let macro_expected = matches!(ext, ".docm" | ".xlsm" | ".pptm");
    let mut macro_flagged = false;

    for i in 0..len {
        let Ok(entry) = archive.by_index(i) else {
            continue;
        };
        if entry.encrypted() {
            encrypted = true;
        }
        total_unc = total_unc.saturating_add(entry.size());
        total_comp = total_comp.saturating_add(entry.compressed_size().max(1));
        let Ok(raw_ename) = entry.name() else {
            continue;
        };
        let ename = raw_ename.replace('\\', "/");
        let elow = ename.to_ascii_lowercase();
        if elow == "androidmanifest.xml" {
            has_manifest = true;
        }
        if elow == "classes.dex" {
            has_dex = true;
        }
        if !macro_flagged && (elow.ends_with("vbaproject.bin") || elow.contains("xl/macrosheets/")) {
            macro_flagged = true;
            hits.push(DeepHit {
                file: format!("{fname}!/{}", Path::new(&elow).file_name().unwrap_or_default().to_string_lossy()),
                severity: if macro_expected { "medium" } else { "high" },
                category: "macro",
                reason: if macro_expected {
                    "Office document contains executable macro code".to_string()
                } else {
                    "Office document contains executable macro code inside a non-macro file type".to_string()
                },
            });
        } else if !macro_flagged
            && elow.contains("/embeddings/")
            && [".exe", ".bat", ".ps1", ".vbs", ".bin", ".scr"].iter().any(|x| elow.ends_with(x))
        {
            macro_flagged = true;
            hits.push(DeepHit {
                file: format!("{fname}!/{}", Path::new(&elow).file_name().unwrap_or_default().to_string_lossy()),
                severity: "high",
                category: "macro",
                reason: "Office document contains an embedded executable object".to_string(),
            });
        }
    }

    if total_unc > MAX_ZIP_BOMB_UNCOMPRESSED
        && (total_unc as f64 / total_comp.max(1) as f64) > MAX_ZIP_BOMB_RATIO
    {
        let ratio = total_unc as f64 / total_comp.max(1) as f64;
        hits.push(DeepHit {
            file: fname.to_string(),
            severity: "high",
            category: "archive",
            reason: format!("Possible zip bomb detected ({ratio:.0}:1 compression ratio)"),
        });
    }

    if has_manifest {
        if let Ok(manifest) = archive.by_name("AndroidManifest.xml") {
            if manifest.size() <= MAX_ZIP_ENTRY_READ_BYTES {
                let mut raw = Vec::new();
                if manifest.take(MAX_ZIP_ENTRY_READ_BYTES).read_to_end(&mut raw).is_ok() {
                    let utf8 = String::from_utf8_lossy(&raw).to_string();
                    let utf16 = decode_utf16le_lossy(&raw);
                    let contains = |p: &str| utf8.contains(p) || utf16.contains(p);
                    let high_perms: Vec<&str> = HIGH_RISK_APK_PERMS.iter().copied().filter(|p| contains(p)).collect();
                    let med_perms: Vec<&str> = MED_RISK_APK_PERMS.iter().copied().filter(|p| contains(p)).collect();
                    let has_access = high_perms.contains(&"BIND_ACCESSIBILITY_SERVICE");
                    let has_sms = high_perms.iter().any(|p| matches!(*p, "READ_SMS" | "RECEIVE_SMS" | "SEND_SMS"));
                    let has_overlay = high_perms.contains(&"SYSTEM_ALERT_WINDOW");
                    let has_install = high_perms.contains(&"REQUEST_INSTALL_PACKAGES");
                    let has_admin = high_perms.contains(&"BIND_DEVICE_ADMIN");
                    let has_boot = med_perms.contains(&"RECEIVE_BOOT_COMPLETED");

                    if has_access && (has_sms || has_overlay || has_install || has_admin) {
                        let list = high_perms.iter().chain(med_perms.iter()).take(4).copied().collect::<Vec<_>>().join(", ");
                        hits.push(DeepHit {
                            file: fname.to_string(),
                            severity: "high",
                            category: "apk",
                            reason: format!("High-risk Android permission combo ({list})"),
                        });
                    } else if has_admin && has_boot {
                        hits.push(DeepHit {
                            file: fname.to_string(),
                            severity: "high",
                            category: "apk",
                            reason: "Requests Device Admin + Boot persistence (common malware behavior)".to_string(),
                        });
                    } else if !high_perms.is_empty() {
                        let list = high_perms.iter().take(4).copied().collect::<Vec<_>>().join(", ");
                        hits.push(DeepHit {
                            file: fname.to_string(),
                            severity: if level == "strict" { "high" } else { "medium" },
                            category: "apk",
                            reason: format!("Requests sensitive Android permissions ({list})"),
                        });
                    } else if med_perms.len() >= 3 && level == "strict" {
                        let list = med_perms.iter().take(4).copied().collect::<Vec<_>>().join(", ");
                        hits.push(DeepHit {
                            file: fname.to_string(),
                            severity: "low",
                            category: "apk",
                            reason: format!("Requests multiple device permissions ({list})"),
                        });
                    }
                }
            }
        }
    }

    if has_dex && level == "strict" {
        if let Ok(dex) = archive.by_name("classes.dex") {
            if dex.size() <= 8 * 1024 * 1024 {
                let mut sample = Vec::new();
                if dex.take(MAX_ZIP_ENTRY_READ_BYTES).read_to_end(&mut sample).is_ok() {
                    let hits_dyn: Vec<&str> = [
                        ("DexClassLoader", b"DexClassLoader".as_slice()),
                        ("Runtime.getRuntime", b"Runtime.getRuntime".as_slice()),
                    ]
                    .iter()
                    .filter(|(_, pat)| contains_bytes(&sample, pat))
                    .map(|(lbl, _)| *lbl)
                    .collect();
                    if !hits_dyn.is_empty() {
                        hits.push(DeepHit {
                            file: format!("{fname}!/classes.dex"),
                            severity: "low",
                            category: "apk",
                            reason: format!("Uses dynamic code loading or shell execution ({})", hits_dyn.join(", ")),
                        });
                    }
                }
            }
        }
    }

    (encrypted, hits)
}

pub fn inspect_ole2_bytes(data: &[u8], fname: &str) -> Vec<DeepHit> {
    if data.len() < 8 || &data[..8] != b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" {
        return Vec::new();
    }
    let has_vba = contains_bytes(data, b"_VBA_PROJECT")
        || contains_bytes(data, b"V\0B\0A\0")
        || contains_bytes(data, b"M\0a\0c\0r\0o\0s\0");
    if has_vba {
        vec![DeepHit {
            file: fname.to_string(),
            severity: "high",
            category: "macro",
            reason: "Legacy Office file contains VBA macro streams".to_string(),
        }]
    } else {
        Vec::new()
    }
}

pub fn inspect_pdf_file(path: &Path, fname: &str, level: &str) -> Vec<DeepHit> {
    let Ok(mut fh) = File::open(path) else {
        return Vec::new();
    };
    let len = fh.metadata().map(|m| m.len()).unwrap_or(0);
    let mut head = Vec::new();
    let _ = fh.by_ref().take(512 * 1024).read_to_end(&mut head);
    let mut tail = Vec::new();
    if len > 512 * 1024 {
        let start = len.saturating_sub(64 * 1024);
        if fh.seek(SeekFrom::Start(start)).is_ok() {
            let _ = fh.take(64 * 1024).read_to_end(&mut tail);
        }
    }
    let has = |pat: &[u8]| contains_bytes(&head, pat) || contains_bytes(&tail, pat);
    let has_launch = has(b"/Launch");
    let has_open = has(b"/OpenAction") || has(b"/AA");
    let has_js = has(b"/JavaScript") || (has(b"/JS") && has_open);
    let has_embed = has(b"/EmbeddedFiles");

    if has_launch {
        vec![DeepHit {
            file: fname.to_string(),
            severity: "high",
            category: "pdf",
            reason: "PDF contains a /Launch action that tries to run programs".to_string(),
        }]
    } else if has_js && has_open {
        vec![DeepHit {
            file: fname.to_string(),
            severity: "high",
            category: "pdf",
            reason: "PDF contains JavaScript paired with an automatic open action".to_string(),
        }]
    } else if has_js {
        vec![DeepHit {
            file: fname.to_string(),
            severity: "medium",
            category: "pdf",
            reason: "PDF contains embedded JavaScript".to_string(),
        }]
    } else if has_embed && level == "strict" {
        vec![DeepHit {
            file: fname.to_string(),
            severity: "low",
            category: "pdf",
            reason: "PDF contains embedded files".to_string(),
        }]
    } else if has_open && level == "strict" {
        vec![DeepHit {
            file: fname.to_string(),
            severity: "low",
            category: "pdf",
            reason: "PDF contains an automatic open action".to_string(),
        }]
    } else {
        Vec::new()
    }
}

pub fn inspect_script_bytes(data: &[u8], fname: &str) -> Vec<DeepHit> {
    if data.is_empty() {
        return Vec::new();
    }
    let high_pats: &[(&[u8], &str)] = &[
        (b"-encodedcommand", "Obfuscated encoded PowerShell command"),
        (b"frombase64string(", "Base64 payload decoding in script"),
        (b"invoke-expression", "Dynamic download-and-execute dropper pattern"),
        (b"downloadstring(", "Dynamic download-and-execute dropper pattern"),
        (b"downloadfile(", "Dynamic download-and-execute dropper pattern"),
        (b"certutil", "Living-off-the-land file download command"),
        (b"bitsadmin", "Living-off-the-land file download command"),
        (b"mshta http", "Remote script execution command"),
        (b"/dev/tcp/", "Reverse shell network pattern"),
    ];
    for (pat, reason) in high_pats {
        if contains_bytes_ci(data, pat) {
            return vec![DeepHit {
                file: fname.to_string(),
                severity: "high",
                category: "script",
                reason: (*reason).to_string(),
            }];
        }
    }
    let med_pats: &[(&[u8], &str)] = &[
        (b"wscript.shell", "Windows scripting/network dropper API"),
        (b"adodb.stream", "Windows scripting/network dropper API"),
        (b"net.webclient", "Windows scripting/network dropper API"),
        (b"rundll32", "Windows execution or persistence command"),
        (b"schtasks", "Windows execution or persistence command"),
        (b"base64 -d", "Base64 decode step in shell script"),
    ];
    for (pat, reason) in med_pats {
        if contains_bytes_ci(data, pat) {
            return vec![DeepHit {
                file: fname.to_string(),
                severity: "medium",
                category: "script",
                reason: (*reason).to_string(),
            }];
        }
    }
    for line in data.split(|&b| b == b'\n') {
        if line.len() >= 400 {
            let ent = shannon_entropy(&line[..line.len().min(4096)]);
            if ent >= 5.6 {
                return vec![DeepHit {
                    file: fname.to_string(),
                    severity: "medium",
                    category: "script",
                    reason: format!("Script has a long obfuscated line (entropy {ent:.1}/8.0)"),
                }];
            }
        }
    }
    Vec::new()
}

pub fn inspect_tar_headers(path: &Path, fname: &str) -> Vec<DeepHit> {
    let mut hits = Vec::new();
    let Ok(mut fh) = File::open(path) else {
        return hits;
    };
    let mut hdr = [0u8; 512];
    let mut seen = 0usize;
    while seen < MAX_ARCHIVE_ENTRIES && hits.len() < 10 {
        if fh.read_exact(&mut hdr).is_err() {
            break;
        }
        if hdr.iter().all(|&b| b == 0) {
            break;
        }
        if &hdr[257..262] != b"ustar" {
            break;
        }
        let end = hdr[..100].iter().position(|&b| b == 0).unwrap_or(100);
        let name = String::from_utf8_lossy(&hdr[..end]).replace('\\', "/");
        let size_end = hdr[124..136].iter().position(|&b| b == 0 || b == b' ').unwrap_or(12);
        let size_str = String::from_utf8_lossy(&hdr[124..124 + size_end]).trim().to_string();
        let size = u64::from_str_radix(&size_str, 8).unwrap_or(0);
        let norm = name.trim();
        if norm.starts_with('/') || norm.split('/').any(|s| s == "..") {
            hits.push(DeepHit {
                file: format!("{fname}!/{}", Path::new(norm).file_name().unwrap_or_default().to_string_lossy()),
                severity: "high",
                category: "archive",
                reason: "TAR archive contains unsafe path".to_string(),
            });
        } else {
            let low = norm.to_ascii_lowercase();
            if [".exe", ".scr", ".lnk", ".bat", ".cmd", ".ps1", ".vbs", ".hta", ".apk"].iter().any(|x| low.ends_with(x)) {
                let bn = Path::new(norm).file_name().unwrap_or_default().to_string_lossy().to_string();
                hits.push(DeepHit {
                    file: format!("{fname}!/{bn}"),
                    severity: "medium",
                    category: "archive",
                    reason: format!("TAR archive contains executable or script ({bn})"),
                });
            }
        }
        let padded = ((size + 511) / 512) * 512;
        if fh.seek(SeekFrom::Current(padded as i64)).is_err() {
            break;
        }
        seen += 1;
    }
    hits
}

pub fn check_readme_password_bait(targets: &[std::path::PathBuf], has_encrypted_archive: bool) -> Vec<DeepHit> {
    if !has_encrypted_archive {
        return Vec::new();
    }
    let readme_exts = [".txt", ".nfo", ".md", ".rtf", ".html", ".htm"];
    let keywords = ["password", "passwd", "pwd", "unlock", "passcode", "pass:", "pw:"];
    for p in targets.iter().take(500) {
        let name = p.file_name().and_then(|s| s.to_str()).unwrap_or_default();
        let low = name.to_ascii_lowercase();
        if !readme_exts.iter().any(|e| low.ends_with(e)) {
            continue;
        }
        let Ok(meta) = std::fs::symlink_metadata(p) else {
            continue;
        };
        if meta.len() > 16 * 1024 {
            continue;
        }
        let Ok(text) = std::fs::read_to_string(p) else {
            continue;
        };
        let tlow = text.to_ascii_lowercase();
        if keywords.iter().any(|k| tlow.contains(k)) {
            return vec![DeepHit {
                file: name.to_string(),
                severity: "high",
                category: "bait",
                reason: "Encrypted archive paired with password instructions in README (common malware evasion tactic)".to_string(),
            }];
        }
    }
    Vec::new()
}

pub fn check_media_bait_mismatch(display_name: &str, targets: &[std::path::PathBuf]) -> Vec<DeepHit> {
    let low = display_name.to_ascii_lowercase();
    let media_hints = [
        "1080p", "2160p", "720p", "4k", "web-dl", "webrip", "bluray",
        "brrip", "dvdrip", "hevc", "x264", "x265", "flac", "mp3", "album", "ebook",
    ];
    if !media_hints.iter().any(|h| low.contains(h)) {
        return Vec::new();
    }
    let bait_exts = [".exe", ".scr", ".lnk", ".bat", ".cmd", ".ps1", ".hta", ".vbs", ".pif", ".msi"];
    let mut total_size = 0u64;
    let mut exec_hit: Option<String> = None;
    for p in targets.iter().take(200) {
        if let Ok(m) = std::fs::symlink_metadata(p) {
            total_size = total_size.saturating_add(m.len());
        }
        let fn_str = p.file_name().and_then(|s| s.to_str()).unwrap_or_default();
        let fn_low = fn_str.to_ascii_lowercase();
        if exec_hit.is_none() && bait_exts.iter().any(|e| fn_low.ends_with(e)) {
            exec_hit = Some(fn_str.to_string());
        }
    }
    if let Some(hit) = exec_hit {
        if total_size < 25 * 1024 * 1024 {
            return vec![DeepHit {
                file: hit.clone(),
                severity: "high",
                category: "bait",
                reason: format!("Small media/document torrent contains executable bait ({hit})"),
            }];
        }
    }
    Vec::new()
}

pub fn compute_risk_score(hits: &[(&str, &str)]) -> u32 {
    let mut penalty = 0u32;
    for (sev, cat) in hits {
        match *sev {
            "high" => penalty += if *cat == "antivirus" || *cat == "reputation" { 45 } else { 30 },
            "medium" => penalty += 15,
            "low" => penalty += 5,
            _ => {}
        }
    }
    100u32.saturating_sub(penalty.min(100))
}

pub fn build_summary_text(risk: &str, level: &str, findings_count: usize, files_scanned: usize, truncated: bool) -> String {
    let lvl = match level {
        "off" => "Off",
        "strict" => "Strict",
        _ => "Normal",
    };
    let tail = if truncated { " (stopped at safety limit)" } else { "" };
    match risk {
        "high" => format!("High-risk threats found across {files_scanned} file(s) under {lvl} protection{tail}. Review before opening."),
        "medium" => format!("{findings_count} caution item(s) found across {files_scanned} file(s) under {lvl} protection{tail}."),
        "low" => format!("Minor notes only across {files_scanned} file(s) under {lvl} protection{tail}."),
        _ => format!("No threats found across {files_scanned} file(s) with {lvl} offline protection{tail}."),
    }
}
