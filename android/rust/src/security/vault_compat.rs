use crate::config::{HistoryItem, UploadRecord};
use serde_json::Value;

fn value_to_i64(val: Option<&Value>) -> i64 {
    match val {
        Some(Value::Number(n)) => {
            if let Some(i) = n.as_i64() {
                i
            } else if let Some(u) = n.as_u64() {
                i64::try_from(u).unwrap_or(i64::MAX)
            } else if let Some(f) = n.as_f64() {
                if f.is_finite() && f >= (i64::MIN as f64) && f < 9_223_372_036_854_775_808.0 {
                    f.trunc() as i64
                } else {
                    0
                }
            } else {
                0
            }
        }
        Some(Value::String(s)) => s
            .trim()
            .parse::<f64>()
            .ok()
            .filter(|f| f.is_finite() && *f >= (i64::MIN as f64) && *f < 9_223_372_036_854_775_808.0)
            .map(|f| f.trunc() as i64)
            .unwrap_or(0),
        _ => 0,
    }
}

fn value_to_u64(val: Option<&Value>) -> u64 {
    match val {
        Some(Value::Number(n)) => {
            if let Some(u) = n.as_u64() {
                u
            } else if let Some(i) = n.as_i64() {
                u64::try_from(i).unwrap_or(0)
            } else if let Some(f) = n.as_f64() {
                if f.is_finite() && f >= 0.0 && f < 18_446_744_073_709_551_616.0 {
                    f.trunc() as u64
                } else {
                    0
                }
            } else {
                0
            }
        }
        Some(Value::String(s)) => s
            .trim()
            .parse::<f64>()
            .ok()
            .filter(|f| f.is_finite() && *f >= 0.0 && *f < 18_446_744_073_709_551_616.0)
            .map(|f| f.trunc() as u64)
            .unwrap_or(0),
        _ => 0,
    }
}

fn value_to_string(val: Option<&Value>) -> String {
    match val {
        Some(Value::String(s)) => s.clone(),
        _ => String::new(),
    }
}

fn value_to_nonempty_string(val: Option<&Value>) -> Option<String> {
    match val {
        Some(Value::String(s)) if !s.trim().is_empty() => Some(s.clone()),
        _ => None,
    }
}

fn value_to_string_vec(val: Option<&Value>) -> Vec<String> {
    match val {
        Some(Value::Array(arr)) => arr
            .iter()
            .filter_map(|v| v.as_str().map(String::from))
            .collect(),
        _ => Vec::new(),
    }
}

fn value_to_bool(val: Option<&Value>) -> bool {
    match val {
        Some(Value::Bool(b)) => *b,
        _ => false,
    }
}

/// Normalizes a history/bookmark entry from either Android (`HistoryItem`) or Web/Desktop format.
pub fn normalize_history_item(val: &Value) -> Result<HistoryItem, String> {
    let obj = val
        .as_object()
        .ok_or_else(|| "Invalid history entry in backup bundle: expected object.".to_string())?;

    let status = value_to_nonempty_string(obj.get("status"))
        .unwrap_or_else(|| "complete".to_string());
    let total_bytes = match obj.get("total_bytes") {
        Some(v) if !v.is_null() => {
            let n = value_to_u64(Some(v));
            if n > 0 { n } else { value_to_u64(obj.get("size")) }
        }
        _ => value_to_u64(obj.get("size")),
    };
    let done_bytes = match obj.get("done_bytes") {
        Some(v) if !v.is_null() => value_to_u64(Some(v)),
        _ if matches!(status.as_str(), "complete" | "uploaded" | "seeding") => total_bytes,
        _ => 0,
    };
    let magnet = value_to_nonempty_string(obj.get("magnet"))
        .or_else(|| {
            value_to_nonempty_string(obj.get("source_uri"))
                .filter(|u| u.trim_start().to_ascii_lowercase().starts_with("magnet:"))
        })
        .unwrap_or_default();
    let job_dir = value_to_nonempty_string(obj.get("job_dir"))
        .or_else(|| value_to_nonempty_string(obj.get("save_path")))
        .unwrap_or_default();

    let ts = value_to_i64(obj.get("ts"));
    let mut added_at = value_to_i64(obj.get("added_at"));
    if added_at == 0 && ts != 0 {
        added_at = ts;
    }
    let mut finished_at = value_to_i64(obj.get("finished_at"));
    if finished_at == 0 {
        if ts != 0 {
            finished_at = ts;
        } else if status == "bookmarked" {
            finished_at = added_at;
        }
    }

    let note = value_to_nonempty_string(obj.get("note"))
        .or_else(|| {
            let tags = value_to_string_vec(obj.get("tags"));
            let joined = tags
                .into_iter()
                .map(|t| t.trim().to_string())
                .filter(|t| !t.is_empty())
                .collect::<Vec<_>>()
                .join(", ");
            if joined.is_empty() { None } else { Some(joined) }
        })
        .unwrap_or_default();

    Ok(HistoryItem {
        id: value_to_string(obj.get("id")),
        name: crate::config::clamp_history_name(&value_to_string(obj.get("name"))),
        category: value_to_string(obj.get("category")),
        status,
        total_bytes,
        done_bytes,
        info_hash: value_to_string(obj.get("info_hash")),
        magnet,
        job_dir,
        added_at,
        finished_at,
        note,
        disk_name: value_to_string(obj.get("disk_name")),
    })
}

/// Normalizes an upload record from either Android (`UploadRecord`) or Web/Desktop format.
pub fn normalize_upload_record(val: &Value) -> Result<UploadRecord, String> {
    let obj = val
        .as_object()
        .ok_or_else(|| "Invalid upload record in backup bundle: expected object.".to_string())?;

    let total_size = match obj.get("total_size") {
        Some(v) if !v.is_null() => {
            let n = value_to_u64(Some(v));
            if n > 0 { n } else { value_to_u64(obj.get("size")) }
        }
        _ => value_to_u64(obj.get("size")),
    };
    let target_path = value_to_nonempty_string(obj.get("target_path"))
        .or_else(|| value_to_nonempty_string(obj.get("source_path")))
        .unwrap_or_default();

    Ok(UploadRecord {
        id: value_to_string(obj.get("id")),
        name: value_to_string(obj.get("name")),
        info_hash: value_to_string(obj.get("info_hash")),
        magnet: value_to_string(obj.get("magnet")),
        torrent_path: value_to_string(obj.get("torrent_path")),
        target_path,
        total_size,
        piece_length: value_to_u64(obj.get("piece_length")),
        piece_count: value_to_u64(obj.get("piece_count")),
        file_count: value_to_u64(obj.get("file_count")),
        files: value_to_string_vec(obj.get("files")),
        trackers: value_to_string_vec(obj.get("trackers")),
        comment: value_to_string(obj.get("comment")),
        private: value_to_bool(obj.get("private")),
        created_at: value_to_i64(obj.get("created_at")),
        job_id: value_to_string(obj.get("job_id")),
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;

    #[test]
    fn normalizes_web_bookmark_with_float_timestamps_and_aliases() {
        let raw = json!({
            "id": "bm_deadbeef",
            "name": "Ubuntu ISO",
            "category": "Linux",
            "tags": ["Nyaa", "HD"],
            "status": "bookmarked",
            "size": 4_294_967_296u64,
            "size_h": "4.0 GB",
            "source_uri": "magnet:?xt=urn:btih:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            "magnet": "",
            "info_hash": "a".repeat(40),
            "save_path": "/home/user/Downloads/Ubuntu",
            "added_at": 1735324000.75,
            "finished_at": 0.0,
            "ts": 1735324100.25
        });
        let item = normalize_history_item(&raw).unwrap();
        assert_eq!(item.id, "bm_deadbeef");
        assert_eq!(item.status, "bookmarked");
        assert_eq!(item.total_bytes, 4_294_967_296);
        assert_eq!(item.done_bytes, 0);
        assert_eq!(item.job_dir, "/home/user/Downloads/Ubuntu");
        assert_eq!(item.note, "Nyaa, HD");
        assert_eq!(item.added_at, 1735324000);
        assert_eq!(item.finished_at, 1735324100);
        assert!(item.magnet.starts_with("magnet:?xt=urn:btih:"));
    }

    #[test]
    fn normalizes_web_completed_history_and_upload_record() {
        let hist_raw = json!({
            "id": "job_1",
            "name": "Debian.iso",
            "category": "Software",
            "status": "complete",
            "size": 1024.0,
            "save_path": "/tmp/dl",
            "added_at": 100.9,
            "finished_at": 200.4
        });
        let hist = normalize_history_item(&hist_raw).unwrap();
        assert_eq!(hist.total_bytes, 1024);
        assert_eq!(hist.done_bytes, 1024);
        assert_eq!(hist.job_dir, "/tmp/dl");
        assert_eq!(hist.added_at, 100);
        assert_eq!(hist.finished_at, 200);

        let up_raw = json!({
            "id": "up_123",
            "name": "Release",
            "info_hash": "b".repeat(40),
            "magnet": "magnet:?xt=urn:btih:bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
            "torrent_path": "/state/up_123.torrent",
            "source_path": "/home/user/Release",
            "size": 2048,
            "created_at": 1735324222.8,
            "private": true
        });
        let up = normalize_upload_record(&up_raw).unwrap();
        assert_eq!(up.target_path, "/home/user/Release");
        assert_eq!(up.total_size, 2048);
        assert_eq!(up.created_at, 1735324222);
        assert!(up.private);
    }

    #[test]
    fn preserves_android_fields_and_rejects_non_objects() {
        let android_hist = json!({
            "id": "h_1",
            "name": "Book",
            "status": "bookmarked",
            "total_bytes": 555,
            "done_bytes": 0,
            "job_dir": "/sdcard/Download/Kyoko",
            "note": "Archive",
            "added_at": 10,
            "finished_at": 20
        });
        let h = normalize_history_item(&android_hist).unwrap();
        assert_eq!(h.total_bytes, 555);
        assert_eq!(h.job_dir, "/sdcard/Download/Kyoko");
        assert_eq!(h.note, "Archive");

        let bad_nums = json!({
            "id": "h_2",
            "size": -50,
            "added_at": "not-a-number"
        });
        let h2 = normalize_history_item(&bad_nums).unwrap();
        assert_eq!(h2.total_bytes, 0);
        assert_eq!(h2.added_at, 0);

        assert!(normalize_history_item(&json!("oops")).is_err());
        assert!(normalize_upload_record(&json!(42)).is_err());
    }
}
