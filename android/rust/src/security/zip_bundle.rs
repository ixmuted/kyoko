use std::collections::HashSet;
use std::fs::{self, File};
use std::io::{self, Read};
use std::path::{Path, PathBuf};
use zip::write::SimpleFileOptions;
use zip::{CompressionMethod, ZipWriter};

const MAX_ZIP_DEPTH: usize = 32;
const MAX_ZIP_FILES: u32 = 10_000;
const MAX_ZIP_TOTAL_BYTES: u64 = 2 * 1024 * 1024 * 1024;
const MAX_ARCHIVE_NAME_LEN: usize = 120;

#[derive(Debug, Clone, uniffi::Record)]
pub struct ZipBundleResult {
    pub ok: bool,
    pub error: Option<String>,
    pub zip_path: String,
    pub filename: String,
    pub files_count: u32,
    pub size: u64,
}

fn canonicalize_roots(allowed_roots: &[PathBuf]) -> Vec<PathBuf> {
    allowed_roots
        .iter()
        .filter_map(|p| fs::canonicalize(p).ok())
        .filter(|p| p != Path::new("/"))
        .collect()
}

fn is_in_jail_no_symlink(candidate: &Path, roots: &[PathBuf]) -> Option<PathBuf> {
    let meta = fs::symlink_metadata(candidate).ok()?;
    if meta.file_type().is_symlink() {
        return None;
    }
    let real = fs::canonicalize(candidate).ok()?;
    for root in roots {
        if real == *root || real.starts_with(root) {
            return Some(real);
        }
    }
    None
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

fn create_private_file(path: &Path) -> io::Result<File> {
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(path)
    }
    #[cfg(not(unix))]
    {
        fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .open(path)
    }
}

pub fn create_safe_zip(
    paths: &[String],
    allowed_roots: &[PathBuf],
    tmp_zips_dir: &Path,
    archive_name: &str,
    compression_level: &str,
) -> ZipBundleResult {
    let _ = fs::create_dir_all(tmp_zips_dir);
    // Prune stale temp zip bundles older than 1 hour so storage never accumulates
    if let Ok(rd) = fs::read_dir(tmp_zips_dir) {
        let cutoff = std::time::SystemTime::now()
            .checked_sub(std::time::Duration::from_secs(3600));
        for entry in rd.flatten() {
            let p = entry.path();
            let is_reg = fs::symlink_metadata(&p).map(|m| m.is_file()).unwrap_or(false);
            if is_reg {
                let stale = entry
                    .metadata()
                    .ok()
                    .and_then(|m| m.modified().ok())
                    .zip(cutoff)
                    .map(|(m, c)| m < c)
                    .unwrap_or(false);
                if stale {
                    let _ = fs::remove_file(&p);
                }
            }
        }
    }
    let norm_roots = canonicalize_roots(allowed_roots);

    let mut safe_base: String = archive_name
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-') { c } else { '_' })
        .collect::<String>()
        .trim_matches(|c| c == '.' || c == '_')
        .to_string();
    if safe_base.len() > MAX_ARCHIVE_NAME_LEN {
        safe_base.truncate(MAX_ARCHIVE_NAME_LEN);
        safe_base = safe_base.trim_matches(|c| c == '.' || c == '_').to_string();
    }
    let mut filename = if safe_base.is_empty() {
        "kyoko_bundle.zip".to_string()
    } else {
        safe_base
    };
    if !filename.to_ascii_lowercase().ends_with(".zip") {
        filename.push_str(".zip");
    }

    let zip_id = uuid::Uuid::new_v4().simple().to_string();
    let out_path = tmp_zips_dir.join(format!("{}__{}", &zip_id[..12], filename));

    if paths.is_empty() {
        return ZipBundleResult {
            ok: false,
            error: Some("No files selected to zip.".to_string()),
            zip_path: String::new(),
            filename,
            files_count: 0,
            size: 0,
        };
    }
    let method = match compression_level.to_ascii_lowercase().as_str() {
        "fast" | "balanced" | "max" | "best" => CompressionMethod::Deflated,
        _ => CompressionMethod::Stored,
    };
    let lvl = match compression_level.to_ascii_lowercase().as_str() {
        "fast" => Some(1),
        "balanced" => Some(6),
        "max" | "best" => Some(9),
        _ => None,
    };
    let mut opts = SimpleFileOptions::default().compression_method(method);
    if let Some(l) = lvl {
        opts = opts.compression_level(Some(l));
    }

    let Ok(out_file) = create_private_file(&out_path) else {
        return ZipBundleResult {
            ok: false,
            error: Some("Unable to create archive output file.".to_string()),
            zip_path: String::new(),
            filename,
            files_count: 0,
            size: 0,
        };
    };

    let mut zw = ZipWriter::new(out_file);
    let mut count = 0u32;
    let mut seen = HashSet::new();
    let mut total_bytes = 0u64;
    #[cfg(unix)]
    let mut visited_dirs: HashSet<(u64, u64)> = HashSet::new();

    'outer: for raw in paths {
        if count >= MAX_ZIP_FILES || total_bytes >= MAX_ZIP_TOTAL_BYTES {
            break;
        }
        let p = Path::new(raw);
        let Some(real) = is_in_jail_no_symlink(p, &norm_roots) else {
            continue;
        };
        let Ok(real_meta) = fs::symlink_metadata(&real) else {
            continue;
        };
        if real_meta.is_file() {
            let sz = real_meta.len();
            let Some(remaining) = MAX_ZIP_TOTAL_BYTES.checked_sub(total_bytes) else {
                break;
            };
            if total_bytes.checked_add(sz).is_none_or(|n| n > MAX_ZIP_TOTAL_BYTES) {
                break;
            }
            let base = real
                .file_name()
                .map(|s| s.to_string_lossy().to_string())
                .unwrap_or_else(|| "file".to_string());
            let mut arc = base.clone();
            let mut idx = 1;
            while seen.contains(&arc) {
                arc = format!("{idx}_{base}");
                idx += 1;
            }
            if let Ok(fh) = open_file_nofollow(&real) {
                if zw.start_file(&arc, opts).is_ok() {
                    let mut limited = fh.take(remaining);
                    if let Ok(copied) = io::copy(&mut limited, &mut zw) {
                        seen.insert(arc);
                        count += 1;
                        total_bytes = total_bytes.saturating_add(copied);
                    }
                }
            }
        } else if real_meta.is_dir() {
            let root_name = real
                .file_name()
                .map(|s| s.to_string_lossy().to_string())
                .unwrap_or_default();
            #[cfg(unix)]
            {
                use std::os::unix::fs::MetadataExt;
                if !visited_dirs.insert((real_meta.dev(), real_meta.ino())) {
                    continue;
                }
            }
            let mut stack = vec![(real.clone(), 0usize)];
            while let Some((dir, depth)) = stack.pop() {
                if depth >= MAX_ZIP_DEPTH {
                    continue;
                }
                let Ok(rd) = fs::read_dir(&dir) else {
                    continue;
                };
                let mut kids: Vec<PathBuf> = rd.filter_map(|e| e.ok().map(|x| x.path())).collect();
                kids.sort();
                for child in kids {
                    if count >= MAX_ZIP_FILES || total_bytes >= MAX_ZIP_TOTAL_BYTES {
                        break 'outer;
                    }
                    let Some(creal) = is_in_jail_no_symlink(&child, &norm_roots) else {
                        continue;
                    };
                    let Ok(cmeta) = fs::symlink_metadata(&creal) else {
                        continue;
                    };
                    if cmeta.is_dir() {
                        #[cfg(unix)]
                        {
                            use std::os::unix::fs::MetadataExt;
                            if !visited_dirs.insert((cmeta.dev(), cmeta.ino())) {
                                continue;
                            }
                        }
                        stack.push((creal, depth + 1));
                    } else if cmeta.is_file() {
                        let sz = cmeta.len();
                        let Some(remaining) = MAX_ZIP_TOTAL_BYTES.checked_sub(total_bytes) else {
                            break 'outer;
                        };
                        if total_bytes.checked_add(sz).is_none_or(|n| n > MAX_ZIP_TOTAL_BYTES) {
                            break 'outer;
                        }
                        let rel = creal
                            .strip_prefix(&real)
                            .map(|r| {
                                let r_str = r.to_string_lossy().replace('\\', "/");
                                if root_name.is_empty() {
                                    r_str.trim_start_matches('/').to_string()
                                } else {
                                    format!("{}/{}", root_name, r_str.trim_start_matches('/'))
                                }
                            })
                            .unwrap_or_else(|_| {
                                creal
                                    .file_name()
                                    .unwrap_or_default()
                                    .to_string_lossy()
                                    .to_string()
                            });
                        if rel.is_empty() || seen.contains(&rel) {
                            continue;
                        }
                        if let Ok(fh) = open_file_nofollow(&creal) {
                            if zw.start_file(&rel, opts).is_ok() {
                                let mut limited = fh.take(remaining);
                                if let Ok(copied) = io::copy(&mut limited, &mut zw) {
                                    seen.insert(rel);
                                    count += 1;
                                    total_bytes = total_bytes.saturating_add(copied);
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if let Err(e) = zw.finish() {
        let _ = fs::remove_file(&out_path);
        return ZipBundleResult {
            ok: false,
            error: Some(format!("Failed finalizing ZIP archive: {e}")),
            zip_path: String::new(),
            filename,
            files_count: 0,
            size: 0,
        };
    }

    if count == 0 {
        let _ = fs::remove_file(&out_path);
        return ZipBundleResult {
            ok: false,
            error: Some("No accessible files found inside download directory.".to_string()),
            zip_path: String::new(),
            filename,
            files_count: 0,
            size: 0,
        };
    }

    let zip_size = fs::metadata(&out_path).map(|m| m.len()).unwrap_or(0);
    ZipBundleResult {
        ok: true,
        error: None,
        zip_path: out_path.to_string_lossy().to_string(),
        filename,
        files_count: count,
        size: zip_size,
    }
}
