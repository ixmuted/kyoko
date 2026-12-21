use crate::util::build_canonical_magnet;
use serde::{Deserialize, Serialize};
use sha1::{Digest, Sha1};
use std::collections::BTreeMap;
use std::fs::{self, File};
use std::io::Read;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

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
    if requested >= 16384 {
        return requested as usize;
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
    if !target_path.exists() {
        return TorrentBuildResult {
            ok: false,
            error: Some(format!("Path not found: {}", target_path.display())),
            name: String::new(),
            info_hash: String::new(),
            magnet: String::new(),
            torrent_path: String::new(),
            total_size: 0,
            piece_length: 0,
            piece_count: 0,
            file_count: 0,
            files: Vec::new(),
            trackers: Vec::new(),
            comment: comment.to_string(),
            private,
        };
    }

    let torrent_name = name_override
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .or_else(|| target_path.file_name().map(|s| s.to_string_lossy().to_string()))
        .unwrap_or_else(|| "kyoko_torrent".to_string());

    let clean_trackers: Vec<String> = trackers.iter().map(|s| s.trim().to_string()).filter(|s| !s.is_empty()).collect();
    let clean_seeds: Vec<String> = web_seeds.iter().map(|s| s.trim().to_string()).filter(|s| !s.is_empty()).collect();

    let mut entries: Vec<(PathBuf, Option<Vec<String>>, u64)> = Vec::new();
    let mut total_size = 0u64;

    if target_path.is_file() {
        total_size = fs::metadata(target_path).map(|m| m.len()).unwrap_or(0);
        entries.push((target_path.to_path_buf(), None, total_size));
    } else {
        let mut stack = vec![target_path.to_path_buf()];
        while let Some(dir) = stack.pop() {
            let Ok(rd) = fs::read_dir(&dir) else { continue };
            let mut kids: Vec<PathBuf> = rd.filter_map(|e| e.ok().map(|x| x.path())).collect();
            kids.sort();
            for kid in kids {
                if kid.is_dir() {
                    stack.push(kid);
                } else if kid.is_file() {
                    let sz = fs::metadata(&kid).map(|m| m.len()).unwrap_or(0);
                    let rel_parts: Vec<String> = kid
                        .strip_prefix(target_path)
                        .map(|r| r.components().map(|c| c.as_os_str().to_string_lossy().to_string()).collect())
                        .unwrap_or_default();
                    total_size += sz;
                    entries.push((kid, Some(rel_parts), sz));
                }
            }
        }
        entries.sort_by(|a, b| a.1.cmp(&b.1));
        if entries.is_empty() {
            return TorrentBuildResult {
                ok: false,
                error: Some("Selected folder contains no files.".to_string()),
                name: torrent_name,
                info_hash: String::new(),
                magnet: String::new(),
                torrent_path: String::new(),
                total_size: 0,
                piece_length: 0,
                piece_count: 0,
                file_count: 0,
                files: Vec::new(),
                trackers: clean_trackers,
                comment: comment.to_string(),
                private,
            };
        }
    }

    let plen = pick_piece_length(total_size, requested_piece_length);
    let mut pieces = Vec::new();
    let mut buf = Vec::with_capacity(plen);
    let mut hashed_bytes = 0u64;
    let mut read_buf = vec![0u8; 256 * 1024];

    for (full, _, _) in &entries {
        let Ok(mut f) = File::open(full) else {
            return TorrentBuildResult {
                ok: false,
                error: Some(format!("Failed to read {}", full.display())),
                name: torrent_name,
                info_hash: String::new(),
                magnet: String::new(),
                torrent_path: String::new(),
                total_size,
                piece_length: plen as u64,
                piece_count: 0,
                file_count: entries.len() as u64,
                files: Vec::new(),
                trackers: clean_trackers,
                comment: comment.to_string(),
                private,
            };
        };
        while let Ok(n) = f.read(&mut read_buf) {
            if n == 0 {
                break;
            }
            let mut offset = 0;
            while offset < n {
                let take = (plen - buf.len()).min(n - offset);
                buf.extend_from_slice(&read_buf[offset..offset + take]);
                offset += take;
                hashed_bytes += take as u64;
                if buf.len() == plen {
                    let digest = Sha1::digest(&buf);
                    pieces.extend_from_slice(&digest);
                    buf.clear();
                    on_progress(hashed_bytes, total_size.max(1));
                }
            }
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

    let _ = fs::create_dir_all(output_dir);
    let safe_fn: String = torrent_name
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-' | ' ') { c } else { '_' })
        .collect::<String>()
        .trim()
        .to_string();
    let fname = if safe_fn.is_empty() { "kyoko".to_string() } else { safe_fn };
    let out_path = output_dir.join(format!("{fname}.torrent"));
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
