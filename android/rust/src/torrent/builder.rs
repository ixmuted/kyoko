use crate::security::is_safe_endpoint_url;
use crate::util::build_canonical_magnet;
use serde::{Deserialize, Serialize};
use sha1::{Digest, Sha1};
use std::collections::BTreeMap;
use std::fs::{self, File};
use std::io::{ErrorKind, Read};
use std::path::{Component, Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

const MIN_PIECE_LENGTH: u64 = 16 * 1024;
const MAX_PIECE_LENGTH: u64 = 64 * 1024 * 1024;
const MAX_WALK_DEPTH: usize = 32;
const MAX_WALK_ENTRIES: usize = 10_000;

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct TorrentBuildResult {
    pub ok: bool,
    pub error: Option<String>,
    pub name: String,
    pub info_hash: String,
    pub magnet: String,
    pub torrent_path: String,
    pub total_size: u64,
    pub piece_length: u64,
    pub piece_count: u64,
    pub file_count: u64,
    pub files: Vec<String>,
    pub trackers: Vec<String>,
    pub comment: String,
    pub private: bool,
}

#[derive(Debug, Clone)]
pub enum BencodeVal {
    Int(i64),
    Bytes(Vec<u8>),
    List(Vec<BencodeVal>),
    Dict(BTreeMap<Vec<u8>, BencodeVal>),
}

impl BencodeVal {
    pub fn encode(&self) -> Vec<u8> {
        let mut out = Vec::new();
        self.write_to(&mut out);
        out
    }

    fn write_to(&self, out: &mut Vec<u8>) {
        match self {
            BencodeVal::Int(n) => {
                out.push(b'i');
                out.extend_from_slice(n.to_string().as_bytes());
                out.push(b'e');
            }
            BencodeVal::Bytes(b) => {
                out.extend_from_slice(b.len().to_string().as_bytes());
                out.push(b':');
                out.extend_from_slice(b);
            }
            BencodeVal::List(items) => {
                out.push(b'l');
                for item in items {
                    item.write_to(out);
                }
                out.push(b'e');
            }
            BencodeVal::Dict(map) => {
                out.push(b'd');
                for (k, v) in map {
                    out.extend_from_slice(k.len().to_string().as_bytes());
                    out.push(b':');
                    out.extend_from_slice(k);
                    v.write_to(out);
                }
                out.push(b'e');
            }
        }
    }
}

fn pick_piece_length(total_size: u64, requested: u64) -> usize {
    if requested > 0 {
        let clamped = requested.clamp(MIN_PIECE_LENGTH, MAX_PIECE_LENGTH);
        let pow2 = if clamped.is_power_of_two() {
            clamped
        } else {
            clamped.next_power_of_two().clamp(MIN_PIECE_LENGTH, MAX_PIECE_LENGTH)
        };
        return pow2 as usize;
    }
    if total_size < 16 * 1024 * 1024 {
        256 * 1024
    } else if total_size < 512 * 1024 * 1024 {
        512 * 1024
    } else if total_size < 4 * 1024 * 1024 * 1024 {
        1024 * 1024
    } else {
        4 * 1024 * 1024
    }
}

fn sanitize_info_name(raw: &str) -> String {
    let cleaned: String = raw
        .chars()
        .filter(|c| !c.is_control() && *c != '/' && *c != '\\')
        .collect();
    let trimmed = cleaned.trim().trim_matches('.');
    let without_dots = trimmed.replace("..", "_");
    let final_s = without_dots.trim().to_string();
    if final_s.is_empty() {
        "kyoko_torrent".to_string()
    } else {
        final_s.chars().take(180).collect()
    }
}

fn open_file_nofollow(path: &Path) -> std::io::Result<File> {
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

fn build_err(
    msg: impl Into<String>,
    name: String,
    comment: &str,
    private: bool,
    trackers: Vec<String>,
) -> TorrentBuildResult {
    TorrentBuildResult {
        ok: false,
        error: Some(msg.into()),
        name,
        info_hash: String::new(),
        magnet: String::new(),
        torrent_path: String::new(),
        total_size: 0,
        piece_length: 0,
        piece_count: 0,
        file_count: 0,
        files: Vec::new(),
        trackers,
        comment: comment.to_string(),
        private,
    }
}

pub fn build_torrent_from_path<F: Fn(u64, u64)>(
    target_path: &Path,
    output_dir: &Path,
    name_override: Option<&str>,
    trackers: &[String],
    comment: &str,
    requested_piece_length: u64,
    private: bool,
    web_seeds: &[String],
    on_progress: F,
) -> TorrentBuildResult {
    let is_single_file = fs::symlink_metadata(target_path)
        .map(|m| m.is_file())
        .unwrap_or(false);
    let raw_name = if is_single_file {
        target_path
            .file_name()
            .map(|s| s.to_string_lossy().to_string())
            .filter(|s| !s.is_empty())
            .unwrap_or_else(|| "kyoko_torrent".to_string())
    } else {
        name_override
            .map(|s| s.trim().to_string())
            .filter(|s| !s.is_empty())
            .or_else(|| target_path.file_name().map(|s| s.to_string_lossy().to_string()))
            .unwrap_or_else(|| "kyoko_torrent".to_string())
    };
    let torrent_name = if is_single_file {
        raw_name
    } else {
        sanitize_info_name(&raw_name)
    };

    let clean_trackers: Vec<String> = trackers
        .iter()
        .map(|s| s.trim())
        .filter(|s| !s.is_empty() && is_safe_endpoint_url(s, &["http", "https", "udp", "ws", "wss"]))
        .map(String::from)
        .collect();
    let mut seen_seeds = std::collections::HashSet::new();
    let clean_seeds: Vec<String> = web_seeds
        .iter()
        .map(|s| s.trim())
        .filter(|s| {
            !s.is_empty()
                && s.len() <= 1024
                && is_safe_endpoint_url(s, &["https"])
                && seen_seeds.insert(s.to_ascii_lowercase())
        })
        .take(8)
        .map(String::from)
        .collect();

    let Ok(root_meta) = fs::symlink_metadata(target_path) else {
        return build_err(
            format!("Path not found: {}", target_path.display()),
            torrent_name,
            comment,
            private,
            clean_trackers,
        );
    };
    if root_meta.file_type().is_symlink() {
        return build_err(
            "Refusing to build torrent from a symbolic link.",
            torrent_name,
            comment,
            private,
            clean_trackers,
        );
    }

    let mut entries: Vec<(PathBuf, Option<Vec<String>>, u64)> = Vec::new();
    let mut total_size = 0u64;

    if root_meta.is_file() {
        let sz = root_meta.len();
        if i64::try_from(sz).is_err() {
            return build_err("File exceeds supported size.", torrent_name, comment, private, clean_trackers);
        }
        total_size = sz;
        entries.push((target_path.to_path_buf(), None, total_size));
    } else if root_meta.is_dir() {
        let mut stack = vec![(target_path.to_path_buf(), 0usize)];
        while let Some((dir, depth)) = stack.pop() {
            if depth >= MAX_WALK_DEPTH {
                continue;
            }
            let Ok(rd) = fs::read_dir(&dir) else { continue };
            let mut kids: Vec<PathBuf> = rd.filter_map(|e| e.ok().map(|x| x.path())).collect();
            kids.sort();
            for kid in kids {
                if entries.len() >= MAX_WALK_ENTRIES {
                    return build_err(
                        "Folder exceeds maximum supported file count.",
                        torrent_name,
                        comment,
                        private,
                        clean_trackers,
                    );
                }
                let Ok(kmeta) = fs::symlink_metadata(&kid) else { continue };
                if kmeta.file_type().is_symlink() {
                    continue;
                }
                if kmeta.is_dir() {
                    stack.push((kid, depth + 1));
                } else if kmeta.is_file() {
                    let sz = kmeta.len();
                    if i64::try_from(sz).is_err() {
                        return build_err(
                            "File exceeds supported size.",
                            torrent_name,
                            comment,
                            private,
                            clean_trackers,
                        );
                    }
                    let Some(next_total) = total_size.checked_add(sz) else {
                        return build_err(
                            "Total torrent size overflow.",
                            torrent_name,
                            comment,
                            private,
                            clean_trackers,
                        );
                    };
                    if i64::try_from(next_total).is_err() {
                        return build_err(
                            "Total torrent size exceeds supported limit.",
                            torrent_name,
                            comment,
                            private,
                            clean_trackers,
                        );
                    }
                    let Ok(rel_path) = kid.strip_prefix(target_path) else { continue };
                    let mut rel_parts = Vec::new();
                    let mut bad_part = false;
                    for comp in rel_path.components() {
                        match comp {
                            Component::Normal(s) => {
                                let part = s.to_string_lossy().to_string();
                                if part.is_empty() || part == "." || part == ".." {
                                    bad_part = true;
                                    break;
                                }
                                rel_parts.push(part);
                            }
                            _ => {
                                bad_part = true;
                                break;
                            }
                        }
                    }
                    if bad_part || rel_parts.is_empty() {
                        continue;
                    }
                    total_size = next_total;
                    entries.push((kid, Some(rel_parts), sz));
                }
            }
        }
        entries.sort_by(|a, b| a.1.cmp(&b.1));
        if entries.is_empty() {
            return build_err(
                "Selected folder contains no files.",
                torrent_name,
                comment,
                private,
                clean_trackers,
            );
        }
    } else {
        return build_err(
            "Target path must be a regular file or directory.",
            torrent_name,
            comment,
            private,
            clean_trackers,
        );
    }

    let plen = pick_piece_length(total_size, requested_piece_length);
    let mut pieces = Vec::new();
    let buf_cap = usize::try_from(total_size).map(|t| plen.min(t)).unwrap_or(plen);
    let mut buf = Vec::with_capacity(buf_cap);
    let mut hashed_bytes = 0u64;
    let mut read_buf = vec![0u8; 256 * 1024];

    for (full, _, expected_sz) in &entries {
        let mut f = match open_file_nofollow(full) {
            Ok(fh) => fh,
            Err(e) => {
                return build_err(
                    format!("Failed to read {}: {e}", full.display()),
                    torrent_name,
                    comment,
                    private,
                    clean_trackers,
                );
            }
        };
        let mut file_read = 0u64;
        loop {
            match f.read(&mut read_buf) {
                Ok(0) => break,
                Ok(n) => {
                    file_read = file_read.saturating_add(n as u64);
                    let mut offset = 0;
                    while offset < n {
                        let take = (plen - buf.len()).min(n - offset);
                        buf.extend_from_slice(&read_buf[offset..offset + take]);
                        offset += take;
                        hashed_bytes = hashed_bytes.saturating_add(take as u64);
                        if buf.len() == plen {
                            let digest = Sha1::digest(&buf);
                            pieces.extend_from_slice(&digest);
                            buf.clear();
                            on_progress(hashed_bytes, total_size.max(1));
                        }
                    }
                }
                Err(e) if e.kind() == ErrorKind::Interrupted => continue,
                Err(e) => {
                    return build_err(
                        format!("Read error in {}: {e}", full.display()),
                        torrent_name,
                        comment,
                        private,
                        clean_trackers,
                    );
                }
            }
        }
        if file_read != *expected_sz {
            return build_err(
                format!("File changed size while hashing: {}", full.display()),
                torrent_name,
                comment,
                private,
                clean_trackers,
            );
        }
    }
    if !buf.is_empty() {
        let digest = Sha1::digest(&buf);
        pieces.extend_from_slice(&digest);
    }
    on_progress(total_size.max(1), total_size.max(1));

    let mut info = BTreeMap::new();
    info.insert(b"name".to_vec(), BencodeVal::Bytes(torrent_name.as_bytes().to_vec()));
    info.insert(b"piece length".to_vec(), BencodeVal::Int(plen as i64));
    info.insert(b"pieces".to_vec(), BencodeVal::Bytes(pieces.clone()));
    if private {
        info.insert(b"private".to_vec(), BencodeVal::Int(1));
    }

    let mut display_files = Vec::new();
    if entries.len() == 1 && entries[0].1.is_none() {
        info.insert(b"length".to_vec(), BencodeVal::Int(total_size as i64));
        display_files.push(torrent_name.clone());
    } else {
        let mut flist = Vec::new();
        for (_, parts_opt, sz) in &entries {
            let parts = parts_opt.clone().unwrap_or_else(|| vec![torrent_name.clone()]);
            display_files.push(parts.join("/"));
            let mut fd = BTreeMap::new();
            fd.insert(b"length".to_vec(), BencodeVal::Int(*sz as i64));
            fd.insert(
                b"path".to_vec(),
                BencodeVal::List(parts.into_iter().map(|s| BencodeVal::Bytes(s.into_bytes())).collect()),
            );
            flist.push(BencodeVal::Dict(fd));
        }
        info.insert(b"files".to_vec(), BencodeVal::List(flist));
    }

    let info_encoded = BencodeVal::Dict(info.clone()).encode();
    let info_hash = hex::encode(Sha1::digest(&info_encoded));

    let mut meta = BTreeMap::new();
    meta.insert(b"info".to_vec(), BencodeVal::Dict(info));
    meta.insert(b"created by".to_vec(), BencodeVal::Bytes(b"KYOKO".to_vec()));
    let now_s = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
    meta.insert(b"creation date".to_vec(), BencodeVal::Int(now_s));
    if !comment.trim().is_empty() {
        meta.insert(b"comment".to_vec(), BencodeVal::Bytes(comment.trim().as_bytes().to_vec()));
    }
    if !clean_trackers.is_empty() {
        meta.insert(b"announce".to_vec(), BencodeVal::Bytes(clean_trackers[0].as_bytes().to_vec()));
        let tiers = clean_trackers
            .iter()
            .map(|t| BencodeVal::List(vec![BencodeVal::Bytes(t.as_bytes().to_vec())]))
            .collect();
        meta.insert(b"announce-list".to_vec(), BencodeVal::List(tiers));
    }
    if !clean_seeds.is_empty() {
        meta.insert(
            b"url-list".to_vec(),
            BencodeVal::List(clean_seeds.iter().map(|w| BencodeVal::Bytes(w.as_bytes().to_vec())).collect()),
        );
    }

    if let Err(e) = fs::create_dir_all(output_dir) {
        return build_err(
            format!("Failed creating output dir: {e}"),
            torrent_name,
            comment,
            private,
            clean_trackers,
        );
    }
    let out_path = output_dir.join(format!("{info_hash}.torrent"));
    if let Err(e) = fs::write(&out_path, BencodeVal::Dict(meta).encode()) {
        return TorrentBuildResult {
            ok: false,
            error: Some(format!("Failed writing .torrent: {e}")),
            name: torrent_name,
            info_hash,
            magnet: String::new(),
            torrent_path: String::new(),
            total_size,
            piece_length: plen as u64,
            piece_count: (pieces.len() / 20) as u64,
            file_count: entries.len() as u64,
            files: display_files,
            trackers: clean_trackers,
            comment: comment.to_string(),
            private,
        };
    }

    let magnet = build_canonical_magnet(&info_hash, &torrent_name, &clean_trackers);
    TorrentBuildResult {
        ok: true,
        error: None,
        name: torrent_name,
        info_hash,
        magnet,
        torrent_path: out_path.to_string_lossy().to_string(),
        total_size,
        piece_length: plen as u64,
        piece_count: (pieces.len() / 20) as u64,
        file_count: entries.len() as u64,
        files: display_files,
        trackers: clean_trackers,
        comment: comment.to_string(),
        private,
    }
}
