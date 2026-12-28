use crate::config::AppSettings;
use std::path::{Path, PathBuf};

pub(crate) fn is_path_within_roots(target: &Path, roots: &[PathBuf]) -> bool {
    let Ok(meta) = std::fs::symlink_metadata(target) else {
        return false;
    };
    if meta.file_type().is_symlink() {
        return false;
    }
    let Ok(real) = std::fs::canonicalize(target) else {
        return false;
    };
    for r in roots {
        if let Ok(canon_r) = std::fs::canonicalize(r) {
            if canon_r != Path::new("/") && (real == canon_r || real.starts_with(&canon_r)) {
                return true;
            }
        }
    }
    false
}

pub(crate) fn check_search_rate_limit() -> Result<(), String> {
    use std::collections::VecDeque;
    use std::sync::{Mutex, OnceLock};
    use std::time::{SystemTime, UNIX_EPOCH};

    const MAX_SEARCH_PER_MIN: usize = 1_000;
    const MAX_SEARCH_PER_DAY: usize = 50_000;
    static STATE: OnceLock<Mutex<(VecDeque<u64>, u64, usize)>> = OnceLock::new();
    let now = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);
    let day = now / 86_400;
    let m = STATE.get_or_init(|| Mutex::new((VecDeque::new(), day, 0)));
    if let Ok(mut guard) = m.lock() {
        let (ref mut min_q, ref mut cur_day, ref mut day_cnt) = *guard;
        while let Some(&ts) = min_q.front() {
            if now.saturating_sub(ts) >= 60 {
                min_q.pop_front();
            } else {
                break;
            }
        }
        if *cur_day != day {
            *cur_day = day;
            *day_cnt = 0;
        }
        if min_q.len() >= MAX_SEARCH_PER_MIN {
            return Err("Search rate limit reached. Wait a moment and try again.".to_string());
        }
        if *day_cnt >= MAX_SEARCH_PER_DAY {
            return Err("Daily search safety limit reached.".to_string());
        }
        min_q.push_back(now);
        *day_cnt += 1;
    }
    Ok(())
}

pub(crate) fn safe_download_roots(cfg: &AppSettings, default_dl: &str, state_dir: &Path) -> Vec<PathBuf> {
    let canon_state = std::fs::canonicalize(state_dir).unwrap_or_else(|_| state_dir.to_path_buf());
    let mut roots = Vec::new();
    let mut candidates: Vec<PathBuf> = [cfg.download_dir.as_str(), default_dl]
        .into_iter()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(PathBuf::from)
        .collect();
    // Include Kyoko's upload staging directory (sibling of state_dir, never inside state_dir)
    // so published torrents can be security-scanned and archived safely.
    if let Some(parent) = state_dir.parent() {
        candidates.push(parent.join("upload_staging"));
    }
    for p in candidates {
        if p == Path::new("/") {
            continue;
        }
        if let Ok(canon) = std::fs::canonicalize(&p) {
            if canon == Path::new("/") {
                continue;
            }
            // Never allow zip/scan roots that expose state_dir secrets.
            if canon == canon_state || canon_state.starts_with(&canon) || canon.starts_with(&canon_state) {
                continue;
            }
            if !roots.contains(&canon) {
                roots.push(canon);
            }
        }
    }
    roots
}
