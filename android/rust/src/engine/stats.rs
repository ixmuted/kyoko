use crate::engine::{EngineStatsInfo, kyoko_state_dir};
use librqbit::Session;
use std::ffi::CString;
use std::path::Path;
use std::sync::atomic::Ordering;

pub fn free_disk_bytes(path: &Path) -> u64 {
    let mut target = path.to_path_buf();
    while !target.exists() {
        match target.parent() {
            Some(parent) if !parent.as_os_str().is_empty() => target = parent.to_path_buf(),
            _ => {
                target = Path::new("/").to_path_buf();
                break;
            }
        }
    }
    let Ok(cstr) = CString::new(target.to_string_lossy().as_bytes()) else {
        return 0;
    };
    unsafe {
        let mut stat: libc::statvfs = std::mem::zeroed();
        if libc::statvfs(cstr.as_ptr(), &mut stat) == 0 {
            let block_size = if stat.f_frsize > 0 { stat.f_frsize as u64 } else { stat.f_bsize as u64 };
            return (stat.f_bavail as u64).saturating_mul(block_size);
        }
    }
    0
}

pub fn scan_dir_bytes(path: &Path, max_entries: usize) -> u64 {
    let mut total = 0u64;
    let mut seen = 0usize;
    let mut stack = vec![path.to_path_buf()];
    while let Some(dir) = stack.pop() {
        let Ok(rd) = std::fs::read_dir(&dir) else { continue };
        for entry in rd.flatten() {
            if seen >= max_entries {
                return total;
            }
            seen += 1;
            let p = entry.path();
            let Ok(meta) = std::fs::symlink_metadata(&p) else { continue };
            if meta.file_type().is_symlink() {
                continue;
            }
            if meta.is_dir() {
                stack.push(p);
            } else if meta.is_file() {
                #[cfg(unix)]
                let disk_bytes = {
                    use std::os::unix::fs::MetadataExt;
                    let blocks_bytes = meta.blocks().saturating_mul(512);
                    if blocks_bytes > 0 { blocks_bytes.min(meta.len()) } else { meta.len() }
                };
                #[cfg(not(unix))]
                let disk_bytes = meta.len();
                total = total.saturating_add(disk_bytes);
            }
        }
    }
    total
}

pub fn build_engine_stats(
    session: Option<&Session>,
    settings: &crate::config::AppSettings,
) -> EngineStatsInfo {
    let Some(sess) = session else {
        return EngineStatsInfo {
            engine: "Kyoko".to_string(),
            dht_nodes: 0,
            dht_nodes_v6: 0,
            dht_outstanding: 0,
            has_incoming_connections: false,
            upnp_enabled: settings.enable_upnp,
            // librqbit 9.1.0 only implements UPnP port forwarding, not NAT-PMP.
            natpmp_enabled: false,
            announce_all_enabled: settings.announce_to_all_trackers,
            listen_port: settings.bt_port,
            uptime_seconds: 0,
            fetched_bytes: 0,
            uploaded_bytes: 0,
        };
    };

    let dht_stats = sess.get_dht().map(|d| d.stats());
    let snap = sess.stats_snapshot();
    let incoming = sess.with_torrents(|torrents| {
        let mut found = false;
        for (_, mgr) in torrents {
            if let Some(l) = mgr.live() {
                let ps = l.per_peer_stats_snapshot(Default::default());
                if ps.peers.values().any(|p| p.counters.incoming_connections > 0) {
                    found = true;
                    break;
                }
            }
        }
        found
    });
    let _ = kyoko_state_dir;
    EngineStatsInfo {
        engine: "Kyoko".to_string(),
        dht_nodes: dht_stats.as_ref().map(|d| d.routing_table_size as u64).unwrap_or(0),
        dht_nodes_v6: dht_stats.as_ref().map(|d| d.routing_table_size_v6 as u64).unwrap_or(0),
        dht_outstanding: dht_stats.as_ref().map(|d| d.outstanding_requests as u64).unwrap_or(0),
        has_incoming_connections: incoming,
        upnp_enabled: settings.enable_upnp,
        // librqbit 9.1.0 only implements UPnP port forwarding, not NAT-PMP.
        natpmp_enabled: false,
        announce_all_enabled: settings.announce_to_all_trackers,
        listen_port: settings.bt_port,
        uptime_seconds: snap.uptime_seconds,
        fetched_bytes: snap.counters.fetched_bytes,
        uploaded_bytes: snap.counters.uploaded_bytes,
    }
}

pub fn check_ordering_hint(_state_dir: &Path) -> bool {
    let _ = Ordering::Relaxed;
    true
}
