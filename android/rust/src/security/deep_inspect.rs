//! Pure-Rust offline deep structural analyzer for PE, APK, Office macros, PDFs, scripts,
//! multi-format archives, zip bombs, and malware bait heuristics. Zero network calls.

use std::fs::File;
use std::io::{Read, Seek, SeekFrom};
use std::path::Path;
use zip::ZipArchive;

pub const MAX_SCAN_FILES: usize = 10_000;
pub const MAX_ARCHIVE_ENTRIES: usize = 10_000;
pub const MAX_ARCHIVE_DEPTH: usize = 2;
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

fn read_u64_le(data: &[u8], off: usize) -> Option<u64> {
    let b = data.get(off..off + 8)?;
    Some(u64::from_le_bytes([
        b[0], b[1], b[2], b[3], b[4], b[5], b[6], b[7],
    ]))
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

fn rva_to_file_offset(rva: u64, sections: &[(u64, u64, u64, u64)]) -> Option<u64> {
    if rva == 0 {
        return None;
    }
    for &(va, vsz, rptr, rsz) in sections {
        let span = vsz.max(rsz);
        if span > 0 && rva >= va && rva < va.saturating_add(span) {
            let off = rptr.saturating_add(rva - va);
            if rsz == 0 || off < rptr.saturating_add(rsz) {
                return Some(off);
            }
        }
    }
    if rva < 0x1000 {
        Some(rva)
    } else {
        None
    }
}

fn read_pe_region(data: &[u8], fh: &mut Option<File>, fsize: u64, offset: u64, length: usize) -> Vec<u8> {
    if length == 0 || offset >= fsize {
        return Vec::new();
    }
    let want = length.min((fsize - offset).min(usize::MAX as u64) as usize);
    if let Some(end) = (offset as usize).checked_add(want) {
        if end <= data.len() && (offset as u64) == offset {
            return data[offset as usize..end].to_vec();
        }
    }
    if let Some(file) = fh.as_mut() {
        if file.seek(SeekFrom::Start(offset)).is_ok() {
            let mut out = vec![0u8; want];
            let mut total = 0usize;
            while total < want {
                match file.read(&mut out[total..]) {
                    Ok(0) => break,
                    Ok(n) => total += n,
                    Err(_) => break,
                }
            }
            out.truncate(total);
            return out;
        }
    }
    let off_u = offset as usize;
    if off_u < data.len() {
        data[off_u..data.len().min(off_u.saturating_add(want))].to_vec()
    } else {
        Vec::new()
    }
}

fn parse_pe_imports(
    data: &[u8],
    fh: &mut Option<File>,
    fsize: u64,
    sections: &[(u64, u64, u64, u64)],
    imp_rva: u64,
    is_pe64: bool,
) -> Vec<String> {
    let Some(imp_off) = rva_to_file_offset(imp_rva, sections) else {
        return Vec::new();
    };
    let desc_buf = read_pe_region(data, fh, fsize, imp_off, 128 * 20);
    if desc_buf.len() < 20 {
        return Vec::new();
    }
    let mut out = Vec::new();
    let mut seen_low: std::collections::HashSet<String> = std::collections::HashSet::new();
    let thunk_size = if is_pe64 { 8usize } else { 4usize };
    let ord_mask = if is_pe64 { 1u64 << 63 } else { 0x8000_0000u64 };
    let mut total_thunks = 0usize;
    for chunk in desc_buf.chunks_exact(20) {
        let oft = read_u32_le(chunk, 0).unwrap_or(0) as u64;
        let name_rva = read_u32_le(chunk, 12).unwrap_or(0) as u64;
        let ft = read_u32_le(chunk, 16).unwrap_or(0) as u64;
        if oft == 0 && ft == 0 && name_rva == 0 {
            break;
        }
        let thunk_rva = if oft != 0 { oft } else { ft };
        let Some(thunk_off) = rva_to_file_offset(thunk_rva, sections) else {
            continue;
        };
        let thunk_buf = read_pe_region(data, fh, fsize, thunk_off, 512 * thunk_size);
        for t in thunk_buf.chunks_exact(thunk_size) {
            total_thunks += 1;
            if total_thunks > 2048 {
                return out;
            }
            let val = if is_pe64 {
                read_u64_le(t, 0).unwrap_or(0)
            } else {
                read_u32_le(t, 0).unwrap_or(0) as u64
            };
            if val == 0 {
                break;
            }
            if (val & ord_mask) != 0 {
                continue;
            }
            let hint_rva = val & 0x7FFF_FFFF;
            let Some(sym_off) = rva_to_file_offset(hint_rva, sections) else {
                continue;
            };
            let raw_sym = read_pe_region(data, fh, fsize, sym_off.saturating_add(2), 128);
            let sym_end = raw_sym.iter().position(|&b| b == 0).unwrap_or(raw_sym.len());
            let sym = &raw_sym[..sym_end];
            if sym.len() >= 2 && sym.len() <= 120 && sym.iter().all(|&b| (32..127).contains(&b)) {
                let name = String::from_utf8_lossy(sym).to_string();
                let low = name.to_ascii_lowercase();
                if seen_low.insert(low) {
                    out.push(name);
                }
            }
        }
    }
    out
}

pub fn inspect_pe_file(path: &Path, fname: &str, level: &str, head_buf: &[u8]) -> Vec<DeepHit> {
    let Ok(meta) = std::fs::symlink_metadata(path) else {
        return if !head_buf.is_empty() {
            inspect_pe_bytes(head_buf, fname, level)
        } else {
            Vec::new()
        };
    };
    let fsize = meta.len();
    let Ok(mut fh) = File::open(path) else {
        return inspect_pe_bytes(head_buf, fname, level);
    };
    let mut local_head;
    let buf: &[u8] = if head_buf.len() >= 4096 {
        head_buf
    } else {
        local_head = Vec::new();
        let _ = (&mut fh).take(65_536).read_to_end(&mut local_head);
        &local_head
    };
    let mut fh_opt = Some(fh);
    inspect_pe_impl(buf, fname, level, &mut fh_opt, fsize)
}

pub fn inspect_pe_bytes(data: &[u8], fname: &str, level: &str) -> Vec<DeepHit> {
    let mut none_fh = None;
    inspect_pe_impl(data, fname, level, &mut none_fh, data.len() as u64)
}

fn inspect_pe_impl(
    data: &[u8],
    fname: &str,
    level: &str,
    fh: &mut Option<File>,
    fsize: u64,
) -> Vec<DeepHit> {
    let mut hits = Vec::new();
    if data.len() < 64 || &data[..2] != b"MZ" {
        return hits;
    }
    let Some(pe_off_u32) = read_u32_le(data, 0x3C) else {
        return hits;
    };
    let pe_off = pe_off_u32 as u64;
    let pe_hdr = read_pe_region(data, fh, fsize, pe_off, 264);
    if pe_hdr.len() < 26 || &pe_hdr[..4] != b"PE\0\0" {
        return hits;
    }
    let num_sections = read_u16_le(&pe_hdr, 6).unwrap_or(0) as usize;
    let opt_size = read_u16_le(&pe_hdr, 20).unwrap_or(0) as usize;
    let opt_hdr = read_pe_region(data, fh, fsize, pe_off.saturating_add(24), opt_size);
    if opt_hdr.len() < 2 || opt_size < 2 {
        return hits;
    }
    let magic = read_u16_le(&opt_hdr, 0).unwrap_or(0);
    let is_pe64 = magic == 0x20B;
    let dd_base = if is_pe64 {
        Some(112usize)
    } else if magic == 0x10B {
        Some(96usize)
    } else {
        None
    };

    let mut imp_rva = 0u64;
    let mut cert_off = 0u64;
    let mut cert_size = 0u64;
    if let Some(base) = dd_base {
        if opt_hdr.len() >= base + 16 {
            imp_rva = read_u32_le(&opt_hdr, base + 8).unwrap_or(0) as u64;
        }
        if opt_hdr.len() >= base + 40 {
            cert_off = read_u32_le(&opt_hdr, base + 4 * 8).unwrap_or(0) as u64;
            cert_size = read_u32_le(&opt_hdr, base + 4 * 8 + 4).unwrap_or(0) as u64;
        }
    }

    let mut cert_corrupt = false;
    if cert_off == 0 || cert_size == 0 {
        if level == "strict" {
            hits.push(DeepHit {
                file: fname.to_string(),
                severity: "low",
                category: "pe",
                reason: "Unsigned Windows executable (no Authenticode signature)".to_string(),
            });
        } else if level == "normal" {
            hits.push(DeepHit {
                file: fname.to_string(),
                severity: "info",
                category: "pe",
                reason: "Unsigned Windows executable".to_string(),
            });
        }
    } else {
        if cert_size < 8 || cert_off < 0x80 || cert_off.saturating_add(cert_size) > fsize {
            cert_corrupt = true;
        } else {
            let win_cert = read_pe_region(data, fh, fsize, cert_off, 16);
            if win_cert.len() < 8 {
                cert_corrupt = true;
            } else {
                let dw_len = read_u32_le(&win_cert, 0).unwrap_or(0) as u64;
                let w_rev = read_u16_le(&win_cert, 4).unwrap_or(0);
                let w_type = read_u16_le(&win_cert, 6).unwrap_or(0);
                if dw_len < 8
                    || dw_len > cert_size
                    || cert_off.saturating_add(dw_len) > fsize
                    || !matches!(w_rev, 0x0100 | 0x0200)
                    || !matches!(w_type, 1..=4)
                {
                    cert_corrupt = true;
                }
            }
        }
        if cert_corrupt {
            hits.push(DeepHit {
                file: fname.to_string(),
                severity: "high",
                category: "pe",
                reason: "Tampered or corrupt Authenticode signature table".to_string(),
            });
        }
    }

    let sec_off = pe_off.saturating_add(24).saturating_add(opt_size as u64);
    let sec_count = num_sections.min(64);
    let sec_tbl = read_pe_region(data, fh, fsize, sec_off, sec_count * 40);
    let mut packed_sec: Option<String> = None;
    let mut high_ent_sec: Option<(String, f64)> = None;
    let mut sections: Vec<(u64, u64, u64, u64)> = Vec::with_capacity(sec_count);
    for i in 0..sec_count {
        let sh = i * 40;
        if sh + 40 > sec_tbl.len() {
            break;
        }
        let end = sec_tbl[sh..sh + 8].iter().position(|&b| b == 0).unwrap_or(8);
        let raw_name = String::from_utf8_lossy(&sec_tbl[sh..sh + end]).to_ascii_lowercase();
        let vsize = read_u32_le(&sec_tbl, sh + 8).unwrap_or(0) as u64;
        let va = read_u32_le(&sec_tbl, sh + 12).unwrap_or(0) as u64;
        let raw_size = read_u32_le(&sec_tbl, sh + 16).unwrap_or(0) as u64;
        let raw_ptr = read_u32_le(&sec_tbl, sh + 20).unwrap_or(0) as u64;
        let chars = read_u32_le(&sec_tbl, sh + 36).unwrap_or(0);
        sections.push((va, vsize, raw_ptr, raw_size));
        if PACKER_SECTIONS.contains(&raw_name.as_str()) {
            packed_sec = Some(raw_name.clone());
        }
        if raw_size >= 4096 && raw_ptr < fsize {
            let sample = read_pe_region(data, fh, fsize, raw_ptr, (raw_size.min(262_144)) as usize);
            if sample.len() >= 4096 {
                let ent = shannon_entropy(&sample);
                let is_exec = (chars & 0x2000_0000) != 0;
                if ent >= 7.25 && (is_exec || raw_size >= 32_768) {
                    if high_ent_sec.as_ref().is_none_or(|(_, prev)| ent > *prev) {
                        high_ent_sec = Some((if raw_name.is_empty() { format!("sec{i}") } else { raw_name }, ent));
                    }
                }
            }
        }
    }

    if let Some(psec) = packed_sec {
        hits.push(DeepHit {
            file: fname.to_string(),
            severity: if cert_off == 0 || cert_size == 0 || cert_corrupt { "high" } else { "medium" },
            category: "pe",
            reason: format!("Executable appears packed with known packer section ({psec})"),
        });
    } else if let Some((sname, ent)) = high_ent_sec {
        hits.push(DeepHit {
            file: fname.to_string(),
            severity: if (cert_off == 0 || cert_size == 0 || cert_corrupt) && level == "strict" { "high" } else { "medium" },
            category: "pe",
            reason: format!("Very high section entropy ({sname}: {ent:.2}/8.0), possibly packed or encrypted"),
        });
    }

    let imported = if imp_rva != 0 {
        parse_pe_imports(data, fh, fsize, &sections, imp_rva, is_pe64)
    } else {
        Vec::new()
    };
    let (high_apis, med_apis): (Vec<&str>, Vec<&str>) = if !imported.is_empty() {
        let imp_low: Vec<String> = imported.iter().map(|s| s.to_ascii_lowercase()).collect();
        let h = HIGH_RISK_PE_APIS
            .iter()
            .filter_map(|api| {
                let s = std::str::from_utf8(api).ok()?;
                let slow = s.to_ascii_lowercase();
                if imp_low.iter().any(|l| l.starts_with(&slow)) { Some(s) } else { None }
            })
            .collect();
        let m = MED_RISK_PE_APIS
            .iter()
            .filter_map(|api| {
                let s = std::str::from_utf8(api).ok()?;
                let slow = s.to_ascii_lowercase();
                if imp_low.iter().any(|l| l.starts_with(&slow)) { Some(s) } else { None }
            })
            .collect();
        (h, m)
    } else {
        let h = HIGH_RISK_PE_APIS
            .iter()
            .filter(|api| contains_bytes(data, api))
            .filter_map(|api| std::str::from_utf8(api).ok())
            .collect();
        let m = MED_RISK_PE_APIS
            .iter()
            .filter(|api| contains_bytes(data, api))
            .filter_map(|api| std::str::from_utf8(api).ok())
            .collect();
        (h, m)
    };

    let non_crt_med = med_apis
        .iter()
        .filter(|a| !matches!(**a, "ShellExecute" | "IsDebuggerPresent"))
        .count();
    if high_apis.len() >= 2 {
        let joined = high_apis.iter().take(4).copied().collect::<Vec<_>>().join(", ");
        hits.push(DeepHit {
            file: fname.to_string(),
            severity: "high",
            category: "pe",
            reason: format!("Contains multiple process-injection/keylogging APIs ({joined})"),
        });
    } else if !high_apis.is_empty() || med_apis.len() >= 3 || (med_apis.len() >= 2 && non_crt_med >= 1) {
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
    let Ok(file) = File::open(path) else {
        return (false, Vec::new());
    };
    let Ok(mut archive) = ZipArchive::new(file) else {
        return (false, Vec::new());
    };
    let mut nested_budget = 16 * 1024 * 1024u64;
    inspect_zip_archive_recursive(&mut archive, fname, ext, level, 1, &mut nested_budget)
}

fn inspect_zip_archive_recursive<R: Read + Seek>(
    archive: &mut ZipArchive<R>,
    fname: &str,
    ext: &str,
    level: &str,
    depth: usize,
    nested_budget: &mut u64,
) -> (bool, Vec<DeepHit>) {
    let mut hits = Vec::new();
    let mut encrypted = false;
    let strict = level == "strict";
    let len = archive.len().min(MAX_ARCHIVE_ENTRIES);
    let mut total_unc = 0u64;
    let mut total_comp = 0u64;
    let mut has_manifest = false;
    let mut has_dex = false;
    let macro_expected = matches!(ext, ".docm" | ".xlsm" | ".pptm");
    let mut macro_flagged = false;
    let mut nested_indices: Vec<(usize, String, String)> = Vec::new();
    let mut nested_inner_hits = 0usize;

    for i in 0..len {
        let Ok(entry) = archive.by_index(i) else {
            continue;
        };
        if entry.encrypted() {
            encrypted = true;
        }
        let unc_sz = entry.size();
        total_unc = total_unc.saturating_add(unc_sz);
        total_comp = total_comp.saturating_add(entry.compressed_size().max(1));
        let Ok(raw_ename) = entry.name() else {
            continue;
        };
        let ename = raw_ename.replace('\\', "/");
        let elow = ename.to_ascii_lowercase();
        let inner_name = Path::new(&ename)
            .file_name()
            .map(|s| s.to_string_lossy().to_string())
            .unwrap_or_else(|| ename.clone());
        if elow == "androidmanifest.xml" {
            has_manifest = true;
        }
        if elow == "classes.dex" {
            has_dex = true;
        }
        if depth > 1 && nested_inner_hits < 8 {
            let is_abs = ename.starts_with('/')
                || (ename.len() >= 2 && ename.as_bytes()[1] == b':' && ename.as_bytes()[0].is_ascii_alphabetic())
                || ename.split('/').any(|s| s == "..");
            if is_abs {
                hits.push(DeepHit {
                    file: format!("{fname}!/{inner_name}"),
                    severity: "high",
                    category: "archive",
                    reason: format!("Nested archive contains unsafe path entry ({ename})"),
                });
                nested_inner_hits += 1;
            } else if elow.ends_with("/classes.dex") || elow == "classes.dex" || elow.ends_with(".dex") || elow.ends_with(".odex") {
                hits.push(DeepHit {
                    file: format!("{fname}!/{inner_name}"),
                    severity: "high",
                    category: "archive",
                    reason: format!("Nested archive contains Android Dalvik bytecode ({inner_name})"),
                });
                nested_inner_hits += 1;
            } else if [".exe", ".scr", ".lnk", ".bat", ".cmd", ".ps1", ".vbs", ".hta", ".apk", ".msi", ".pif", ".dll"]
                .iter()
                .any(|x| elow.ends_with(x))
            {
                let high_inner = [".exe", ".scr", ".lnk", ".bat", ".cmd", ".ps1", ".vbs", ".hta", ".apk", ".pif"]
                    .iter()
                    .any(|x| elow.ends_with(x));
                hits.push(DeepHit {
                    file: format!("{fname}!/{inner_name}"),
                    severity: if strict || high_inner { "high" } else { "medium" },
                    category: "archive",
                    reason: format!("Inside nested archive ({inner_name}): executable or script"),
                });
                nested_inner_hits += 1;
            }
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
        if depth < MAX_ARCHIVE_DEPTH && !entry.encrypted() && unc_sz > 0 && unc_sz <= 8 * 1024 * 1024 {
            let nested_ext = [".zip", ".apk", ".apks", ".xapk", ".jar", ".cbz"]
                .iter()
                .find(|x| elow.ends_with(*x))
                .copied();
            if let Some(nx) = nested_ext {
                nested_indices.push((i, inner_name, nx.to_string()));
            }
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

    for (idx, inner_name, inner_ext) in nested_indices {
        if *nested_budget == 0 {
            break;
        }
        let max_take = (*nested_budget).min(8 * 1024 * 1024);
        let Ok(entry) = archive.by_index(idx) else {
            continue;
        };
        let mut raw_nested = Vec::new();
        if entry.take(max_take.saturating_add(1)).read_to_end(&mut raw_nested).is_err() {
            continue;
        }
        if raw_nested.len() as u64 > max_take {
            continue;
        }
        *nested_budget = nested_budget.saturating_sub(raw_nested.len() as u64);
        if let Ok(mut nested_arc) = ZipArchive::new(std::io::Cursor::new(raw_nested)) {
            let sub_label = format!("{fname}!/{inner_name}");
            let (sub_enc, sub_hits) = inspect_zip_archive_recursive(
                &mut nested_arc,
                &sub_label,
                &inner_ext,
                level,
                depth + 1,
                nested_budget,
            );
            if sub_enc {
                encrypted = true;
                if strict {
                    hits.push(DeepHit {
                        file: sub_label,
                        severity: "high",
                        category: "archive",
                        reason: "Password-protected nested ZIP archive detected (Strict mode)".to_string(),
                    });
                }
            }
            hits.extend(sub_hits);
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

const MAX_TAR_STREAM_BYTES: u64 = 32 * 1024 * 1024;

fn inspect_tar_stream<R: Read>(mut reader: R, fname: &str) -> Vec<DeepHit> {
    let mut hits = Vec::new();
    let mut hdr = [0u8; 512];
    let mut seen = 0usize;
    let mut consumed = 0u64;
    while seen < MAX_ARCHIVE_ENTRIES && hits.len() < 10 && consumed < MAX_TAR_STREAM_BYTES {
        if reader.read_exact(&mut hdr).is_err() {
            break;
        }
        consumed = consumed.saturating_add(512);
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
            if [".exe", ".scr", ".lnk", ".bat", ".cmd", ".ps1", ".vbs", ".hta", ".apk", ".msi", ".pif", ".dll"]
                .iter()
                .any(|x| low.ends_with(x))
            {
                let bn = Path::new(norm).file_name().unwrap_or_default().to_string_lossy().to_string();
                let high_ext = [".exe", ".scr", ".lnk", ".bat", ".cmd", ".ps1", ".vbs", ".hta", ".apk", ".pif"]
                    .iter()
                    .any(|x| low.ends_with(x));
                hits.push(DeepHit {
                    file: format!("{fname}!/{bn}"),
                    severity: if high_ext { "high" } else { "medium" },
                    category: "archive",
                    reason: format!("TAR archive contains executable or script ({bn})"),
                });
            }
        }
        let padded = ((size.saturating_add(511)) / 512).saturating_mul(512);
        if padded > 0 {
            if consumed.saturating_add(padded) > MAX_TAR_STREAM_BYTES {
                break;
            }
            if std::io::copy(&mut (&mut reader).take(padded), &mut std::io::sink()).unwrap_or(0) < padded {
                break;
            }
            consumed = consumed.saturating_add(padded);
        }
        seen += 1;
    }
    hits
}

pub fn inspect_tar_headers(path: &Path, fname: &str) -> Vec<DeepHit> {
    let Ok(mut fh) = File::open(path) else {
        return Vec::new();
    };
    let mut magic = [0u8; 6];
    let n = fh.read(&mut magic).unwrap_or(0);
    if fh.seek(SeekFrom::Start(0)).is_err() {
        return Vec::new();
    }
    let head = &magic[..n];
    let low = fname.to_ascii_lowercase();
    let bounded = fh.take(MAX_TAR_STREAM_BYTES);
    if head.starts_with(&[0x1f, 0x8b]) || low.ends_with(".tgz") || low.ends_with(".tar.gz") || low.ends_with(".gz") {
        inspect_tar_stream(flate2::read::GzDecoder::new(bounded), fname)
    } else if head.starts_with(b"BZh") || low.ends_with(".tbz2") || low.ends_with(".tar.bz2") || low.ends_with(".bz2") {
        inspect_tar_stream(bzip2_rs::DecoderReader::new(bounded), fname)
    } else if head.starts_with(&[0xfd, b'7', b'z', b'X', b'Z', 0x00]) || low.ends_with(".txz") || low.ends_with(".tar.xz") || low.ends_with(".xz") {
        inspect_tar_stream(lzma_rust2::XzReader::new_mem_limit(bounded, false, 64 * 1024), fname)
    } else {
        inspect_tar_stream(std::io::BufReader::new(bounded), fname)
    }
}

fn read_vint(buf: &[u8], mut pos: usize) -> (u64, usize) {
    let mut val = 0u64;
    let mut shift = 0u32;
    let limit = buf.len().min(pos.saturating_add(10));
    while pos < limit {
        let b = buf[pos];
        pos += 1;
        val |= ((b & 0x7F) as u64) << shift;
        if (b & 0x80) == 0 {
            return (val, pos);
        }
        shift += 7;
    }
    (val, pos)
}

pub fn inspect_raw_archive_peek(path: &Path, data: &[u8], fname: &str) -> (bool, Vec<DeepHit>) {
    let mut hits = Vec::new();
    let mut encrypted = false;
    let mut extra_text = String::new();

    if data.starts_with(b"Rar!\x1a\x07\x01\x00") {
        // RAR5 format
        let mut pos = 8usize;
        for _ in 0..64 {
            if pos + 6 > data.len() {
                break;
            }
            pos += 4; // CRC32
            let (hdr_sz, next_p) = read_vint(data, pos);
            pos = next_p;
            let Ok(hdr_sz_usize) = usize::try_from(hdr_sz) else {
                break;
            };
            if hdr_sz_usize == 0 || pos.saturating_add(hdr_sz_usize) > data.len() {
                break;
            }
            let hdr_end = pos + hdr_sz_usize;
            let (hdr_type, cur1) = read_vint(data, pos);
            let (hdr_flags, cur2) = read_vint(data, cur1);
            let mut cur = cur2;
            if hdr_type == 4 {
                encrypted = true;
                break;
            }
            let mut extra_sz = 0usize;
            let mut data_sz = 0usize;
            if (hdr_flags & 0x0001) != 0 {
                let (es, c) = read_vint(data, cur);
                extra_sz = usize::try_from(es).unwrap_or(0);
                cur = c;
            }
            if (hdr_flags & 0x0002) != 0 {
                let (ds, _) = read_vint(data, cur);
                data_sz = usize::try_from(ds).unwrap_or(usize::MAX);
            }
            if hdr_type == 2 && extra_sz > 0 && extra_sz <= hdr_end.saturating_sub(cur) {
                let mut ex_pos = hdr_end - extra_sz;
                while ex_pos < hdr_end {
                    let (rec_sz, nx) = read_vint(data, ex_pos);
                    let Ok(rsz) = usize::try_from(rec_sz) else {
                        break;
                    };
                    if rsz == 0 || nx.saturating_add(rsz) > hdr_end {
                        break;
                    }
                    let (rec_type, _) = read_vint(data, nx);
                    if rec_type == 0x01 {
                        encrypted = true;
                        break;
                    }
                    ex_pos = nx + rsz;
                }
            }
            let Some(next_blk) = hdr_end.checked_add(data_sz) else {
                break;
            };
            if next_blk <= pos || next_blk > data.len() {
                break;
            }
            pos = next_blk;
        }
    } else if data.starts_with(b"Rar!\x1a\x07\x00") {
        // RAR4 format
        let mut pos = 7usize;
        for _ in 0..64 {
            if pos + 7 > data.len() {
                break;
            }
            let head_type = data[pos + 2];
            let head_flags = read_u16_le(data, pos + 3).unwrap_or(0);
            let head_size = read_u16_le(data, pos + 5).unwrap_or(0) as usize;
            if head_size < 7 || pos + head_size > data.len() {
                break;
            }
            if head_type == 0x73 && (head_flags & 0x0080) != 0 {
                encrypted = true;
                break;
            }
            if head_type == 0x74 && (head_flags & 0x0004) != 0 {
                encrypted = true;
                break;
            }
            let add_sz = if ((head_flags & 0x8000) != 0 || head_type == 0x74) && pos + 11 <= data.len() {
                read_u32_le(data, pos + 7).unwrap_or(0) as usize
            } else {
                0
            };
            let Some(nxt) = pos.checked_add(head_size).and_then(|v| v.checked_add(add_sz)) else {
                break;
            };
            if nxt <= pos || nxt > data.len() {
                break;
            }
            pos = nxt;
        }
    } else if data.starts_with(b"7z\xbc\xaf\x27\x1c") && data.len() >= 32 {
        let rel_off = read_u64_le(data, 12).unwrap_or(0);
        let next_sz = read_u64_le(data, 20).unwrap_or(0);
        if next_sz > 0 && next_sz <= 1024 * 1024 {
            if let Some(next_off) = 32u64.checked_add(rel_off) {
                let mut hdr_buf = Vec::new();
                if let Some(end_u) = next_off.checked_add(next_sz).and_then(|v| usize::try_from(v).ok()) {
                    if end_u <= data.len() {
                        hdr_buf.extend_from_slice(&data[next_off as usize..end_u]);
                    }
                }
                if hdr_buf.is_empty() {
                    if let Ok(meta) = std::fs::symlink_metadata(path) {
                        if next_off.saturating_add(next_sz) <= meta.len() {
                            if let Ok(mut fh) = File::open(path) {
                                if fh.seek(SeekFrom::Start(next_off)).is_ok() {
                                    let _ = fh.take(next_sz).read_to_end(&mut hdr_buf);
                                }
                            }
                        }
                    }
                }
                if !hdr_buf.is_empty() {
                    if contains_bytes(&hdr_buf, b"\x06\xf1\x07\x01") {
                        encrypted = true;
                    }
                    if hdr_buf[0] == 0x01 {
                        extra_text = decode_utf16le_lossy(&hdr_buf);
                    }
                }
            }
        }
    }

    let mut scan_str = String::from_utf8_lossy(&data[..data.len().min(512 * 1024)]).to_string();
    if !extra_text.is_empty() {
        scan_str.push('\n');
        scan_str.push_str(&extra_text);
    }
    if let Ok(re) = regex::Regex::new(r"(?i)\b[A-Za-z0-9 _.\-]{1,64}\.(?:exe|scr|lnk|bat|cmd|ps1|vbs|hta|apk|dex)\b") {
        let mut seen = std::collections::HashSet::new();
        for m in re.find_iter(&scan_str) {
            let hit = m.as_str().to_string();
            if seen.insert(hit.to_ascii_lowercase()) {
                hits.push(DeepHit {
                    file: format!("{fname}!/{hit}"),
                    severity: "medium",
                    category: "archive",
                    reason: format!("Archive header references executable file ({hit})"),
                });
                if hits.len() >= 5 {
                    break;
                }
            }
        }
    }

    (encrypted, hits)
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

pub fn quarantine_threat_files(
    targets: &[std::path::PathBuf],
    state_dir: &Path,
    flagged_files: &[String],
    reason: &str,
) -> Option<String> {
    if targets.is_empty() {
        return None;
    }
    let q_root = state_dir.join("quarantine");
    if std::fs::create_dir_all(&q_root).is_err() {
        return None;
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = std::fs::set_permissions(&q_root, std::fs::Permissions::from_mode(0o700));
    }
    let ts = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);
    let rand_hex: String = uuid::Uuid::new_v4().to_string().chars().take(8).collect();
    let entry_dir = q_root.join(format!("{ts}_{rand_hex}"));
    if std::fs::create_dir_all(&entry_dir).is_err() {
        return None;
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = std::fs::set_permissions(&entry_dir, std::fs::Permissions::from_mode(0o700));
    }

    let flagged_basenames: std::collections::HashSet<String> = flagged_files
        .iter()
        .map(|f| {
            let head = f.split("!/").next().unwrap_or(f.as_str());
            Path::new(head)
                .file_name()
                .map(|s| s.to_string_lossy().to_ascii_lowercase())
                .unwrap_or_default()
        })
        .filter(|s| !s.is_empty())
        .collect();

    let mut to_move: Vec<&std::path::PathBuf> = if !flagged_basenames.is_empty() {
        targets
            .iter()
            .filter(|p| {
                p.file_name()
                    .map(|s| flagged_basenames.contains(&s.to_string_lossy().to_ascii_lowercase()))
                    .unwrap_or(false)
            })
            .collect()
    } else {
        Vec::new()
    };
    if to_move.is_empty() {
        to_move = targets.iter().take(100).collect();
    }

    let mut moved_entries = Vec::new();
    for (idx, src) in to_move.into_iter().take(100).enumerate() {
        let Ok(meta) = std::fs::symlink_metadata(src) else {
            continue;
        };
        if meta.file_type().is_symlink() || !meta.is_file() {
            continue;
        }
        let clean: String = src
            .file_name()
            .map(|s| s.to_string_lossy().to_string())
            .unwrap_or_else(|| format!("file_{idx}"))
            .chars()
            .map(|c| if c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-') { c } else { '_' })
            .collect();
        let dst = entry_dir.join(format!("{idx:02}_{clean}.quarantined"));
        let moved_ok = if std::fs::rename(src, &dst).is_ok() {
            true
        } else if std::fs::copy(src, &dst).is_ok() {
            let _ = std::fs::remove_file(src);
            true
        } else {
            false
        };
        if moved_ok {
            #[cfg(unix)]
            {
                use std::os::unix::fs::PermissionsExt;
                let _ = std::fs::set_permissions(&dst, std::fs::Permissions::from_mode(0o600));
            }
            moved_entries.push(serde_json::json!({
                "original": src.to_string_lossy(),
                "quarantined": dst.to_string_lossy(),
            }));
        }
    }

    if moved_entries.is_empty() {
        let _ = std::fs::remove_dir(&entry_dir);
        return None;
    }

    let manifest = serde_json::json!({
        "reason": reason.chars().take(300).collect::<String>(),
        "timestamp": ts,
        "files": moved_entries,
    });
    if let Ok(raw) = serde_json::to_vec_pretty(&manifest) {
        let mpath = entry_dir.join("quarantine_manifest.json");
        let _ = std::fs::write(&mpath, raw);
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let _ = std::fs::set_permissions(&mpath, std::fs::Permissions::from_mode(0o600));
        }
    }
    Some(entry_dir.to_string_lossy().to_string())
}

pub fn quarantine_path(
    target: &Path,
    state_dir: &Path,
    flagged_files: &[String],
    reason: &str,
) -> Option<String> {
    let Ok(meta) = std::fs::symlink_metadata(target) else {
        return None;
    };
    if meta.file_type().is_symlink() {
        return None;
    }
    if meta.is_file() {
        return quarantine_threat_files(&[target.to_path_buf()], state_dir, flagged_files, reason);
    }
    if !meta.is_dir() {
        return None;
    }
    let mut files = Vec::new();
    let mut stack = vec![target.to_path_buf()];
    while let Some(dir) = stack.pop() {
        if files.len() >= 1000 {
            break;
        }
        let Ok(rd) = std::fs::read_dir(&dir) else {
            continue;
        };
        for ent in rd.flatten() {
            let p = ent.path();
            let Ok(m) = std::fs::symlink_metadata(&p) else {
                continue;
            };
            if m.file_type().is_symlink() {
                continue;
            }
            if m.is_dir() {
                stack.push(p);
            } else if m.is_file() {
                files.push(p);
                if files.len() >= 1000 {
                    break;
                }
            }
        }
    }
    quarantine_threat_files(&files, state_dir, flagged_files, reason)
}
