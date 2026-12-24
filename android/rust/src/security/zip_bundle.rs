use std::collections::HashSet;
use std::fs::{self, File};
use std::io;
use std::path::{Path, PathBuf};
use zip::write::SimpleFileOptions;
use zip::{CompressionMethod, ZipWriter};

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
        .collect()
}

fn is_in_jail(candidate: &Path, roots: &[PathBuf]) -> Option<PathBuf> {
    let real = fs::canonicalize(candidate).ok()?;
    for root in roots {
        if real == *root || real.starts_with(root) {
            return Some(real);
        }
    }
    None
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
            if p.is_file() {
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

    let safe_base = archive_name
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-') { c } else { '_' })
        .collect::<String>()
        .trim_matches(|c| c == '.' || c == '_')
        .to_string();
    let mut filename = if safe_base.is_empty() { "kyoko_bundle.zip".to_string() } else { safe_base };
    if !filename.to_ascii_lowercase().ends_with(".zip") {
        filename.push_str(".zip");
    }

    let zip_id = uuid::Uuid::new_v4().simple().to_string();
    let out_path = tmp_zips_dir.join(format!("{}__{}", &zip_id[..12], filename));

    let method = match compression_level.to_ascii_lowercase().as_str() {
        "fast" | "balanced" | "max" => CompressionMethod::Deflated,
        _ => CompressionMethod::Stored,
    };
    let lvl = match compression_level.to_ascii_lowercase().as_str() {
        "fast" => Some(1),
        "balanced" => Some(6),
        "max" => Some(9),
        _ => None,
    };
    let mut opts = SimpleFileOptions::default().compression_method(method);
    if let Some(l) = lvl {
        opts = opts.compression_level(Some(l));
    }

    let Ok(out_file) = File::create(&out_path) else {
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
    let max_total = 2 * 1024 * 1024 * 1024u64;

    for raw in paths {
        let p = Path::new(raw);
        let Some(real) = is_in_jail(p, &norm_roots) else { continue };
        if real.is_file() {
            let sz = fs::metadata(&real).map(|m| m.len()).unwrap_or(0);
            if total_bytes + sz > max_total {
                break;
            }
            let base = real.file_name().map(|s| s.to_string_lossy().to_string()).unwrap_or_else(|| "file".to_string());
            let mut arc = base.clone();
            let mut idx = 1;
            while seen.contains(&arc) {
                arc = format!("{idx}_{base}");
                idx += 1;
            }
            if zw.start_file(&arc, opts).is_ok() {
                if let Ok(mut fh) = File::open(&real) {
                    if io::copy(&mut fh, &mut zw).is_ok() {
                        seen.insert(arc);
                        count += 1;
                        total_bytes += sz;
                    }
                }
            }
        } else if real.is_dir() {
            let root_name = real.file_name().map(|s| s.to_string_lossy().to_string()).unwrap_or_default();
            let mut stack = vec![real.clone()];
            while let Some(dir) = stack.pop() {
                let Ok(rd) = fs::read_dir(&dir) else { continue };
                let mut kids: Vec<PathBuf> = rd.filter_map(|e| e.ok().map(|x| x.path())).collect();
                kids.sort();
                for child in kids {
                    let Some(creal) = is_in_jail(&child, &norm_roots) else { continue };
                    if creal.is_dir() {
                        stack.push(creal);
                    } else if creal.is_file() {
                        let sz = fs::metadata(&creal).map(|m| m.len()).unwrap_or(0);
                        if total_bytes + sz > max_total {
                            break;
                        }
                        let rel = creal
                            .strip_prefix(&real)
                            .map(|r| format!("{}/{}", root_name, r.to_string_lossy().replace('\\', "/")))
                            .unwrap_or_else(|_| creal.file_name().unwrap_or_default().to_string_lossy().to_string());
                        if seen.insert(rel.clone()) && zw.start_file(&rel, opts).is_ok() {
                            if let Ok(mut fh) = File::open(&creal) {
                                if io::copy(&mut fh, &mut zw).is_ok() {
                                    count += 1;
                                    total_bytes += sz;
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    let _ = zw.finish();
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
