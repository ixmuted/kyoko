use kyoko_core::search::custom::extract_torrents_from_feed_or_html;
use kyoko_core::security::{
    create_safe_zip, decrypt_e2ee_vault, encrypt_e2ee_vault, scan_path_security,
    validate_safe_external_url,
};
use kyoko_core::torrent::build_torrent_from_path;
use kyoko_core::util::{
    build_canonical_magnet, extract_info_hash, format_eta, generate_qr_matrix, parse_batch_inputs,
    parse_speed_bytes,
};
use std::fs;
use std::path::PathBuf;

#[test]
fn test_magnet_v1_v2_and_base32_parsing() {
    let hex40 = "a1b2c3d4e5f60718293a4b5c6d7e8f9011223344";
    assert_eq!(
        extract_info_hash(&format!("magnet:?xt=urn:btih:{hex40}&dn=Ubuntu")),
        Some(hex40.to_string())
    );
    let b32 = "MFRGGZDFMZTWQ2LKNNWG23TPOBYXE43U";
    let decoded = extract_info_hash(&format!("magnet:?xt=urn:btih:{b32}"));
    assert_eq!(decoded.as_ref().map(|s| s.len()), Some(40));

    let v2 = "b".repeat(64);
    assert_eq!(
        extract_info_hash(&format!("magnet:?xt=urn:btmh:1220{v2}&dn=Sample")),
        Some(v2.clone())
    );
    assert!(build_canonical_magnet(&v2, "Sample", &[]).contains(&format!("urn:btmh:1220{v2}")));
}

#[test]
fn test_speed_eta_and_batch_helpers() {
    assert_eq!(parse_speed_bytes("2M"), Some(2 * 1024 * 1024));
    assert_eq!(parse_speed_bytes("512K"), Some(512 * 1024));
    assert_eq!(parse_speed_bytes("0"), Some(0));
    assert_eq!(format_eta(Some(3665)), "1h 01m");
    assert_eq!(format_eta(Some(45)), "45s");
    assert_eq!(
        parse_batch_inputs("magnet:?xt=urn:btih:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\nbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb,cccc"),
        vec![
            "magnet:?xt=urn:btih:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
            "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
            "cccc"
        ]
    );
}

#[test]
fn test_torrent_builder_scanner_vault_zip_and_qr() {
    let dir = std::env::temp_dir().join(format!("kyoko_rust_test_{}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    let src = dir.join("payload");
    fs::create_dir_all(&src).unwrap();
    fs::write(src.join("movie.mkv"), b"sample video data").unwrap();
    fs::write(src.join("invoice.pdf.exe"), b"MZmalicious").unwrap();

    let out_dir = dir.join("torrents");
    let built = build_torrent_from_path(
        &src,
        &out_dir,
        Some("TestBundle"),
        &["udp://tracker.opentrackr.org:1337/announce".to_string()],
        "Unit test comment",
        0,
        true,
        &[],
        |_, _| {},
    );
    assert!(built.ok);
    assert_eq!(built.info_hash.len(), 40);
    assert_eq!(built.file_count, 2);
    assert!(built.private);
    assert!(PathBuf::from(&built.torrent_path).exists());

    let scan = scan_path_security(&src, "", true, false);
    assert!(scan.ok);
    assert!(!scan.safe);
    assert_eq!(scan.risk, "high");
    assert_eq!(scan.sha512.len(), 128);

    let vault = encrypt_e2ee_vault("{\"theme\":\"dark\"}", "correct-horse-battery").unwrap();
    let plain = decrypt_e2ee_vault(&vault, "correct-horse-battery").unwrap();
    assert_eq!(plain, "{\"theme\":\"dark\"}");
    assert!(decrypt_e2ee_vault(&vault, "wrong-pass").is_err());

    let zip_res = create_safe_zip(
        &[src.to_string_lossy().to_string(), "/etc/passwd".to_string()],
        &[dir.clone()],
        &dir.join("zips"),
        "safe_bundle",
        "fast",
    );
    assert!(zip_res.ok);
    assert_eq!(zip_res.files_count, 2);

    let qr = generate_qr_matrix(&built.magnet).unwrap();
    assert!(qr.size >= 21);
    assert_eq!(qr.modules.len(), (qr.size * qr.size) as usize);

    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn test_ssrf_and_feed_extractor() {
    assert!(validate_safe_external_url("http://127.0.0.1:8080/feed").is_err());
    assert!(validate_safe_external_url("http://192.168.1.10/rss.xml").is_err());
    assert!(validate_safe_external_url("file:///etc/passwd").is_err());
    assert!(validate_safe_external_url("https://nyaa.si/?page=rss").is_ok());

    let rss = r#"<rss><channel><item><title>Ubuntu 26.04 ISO</title><link>magnet:?xt=urn:btih:aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa</link><seeders>42</seeders></item></channel></rss>"#;
    let res = extract_torrents_from_feed_or_html(rss, "Test", "Linux", "ubuntu");
    assert_eq!(res.len(), 1);
    assert_eq!(res[0].seeders, 42);
}

fn offline_core(dir: &std::path::Path) -> std::sync::Arc<kyoko_core::KyokoCore> {
    let downloads = dir.join("downloads");
    fs::create_dir_all(&downloads).unwrap();
    let core = kyoko_core::KyokoCore::new(
        dir.join("state").to_string_lossy().to_string(),
        downloads.to_string_lossy().to_string(),
    );
    // CI runners and sandboxes may block discovery, which these tests do not need.
    let mut settings = core.snapshot().settings;
    settings.enable_dht = false;
    settings.enable_dht6 = false;
    settings.enable_upnp = false;
    settings.enable_natpmp = false;
    settings.enable_lpd = false;
    let applied = core.update_settings(settings, true);
    assert!(applied.ok, "{:?}", applied.error);
    core
}

// One test, because the engine keeps its state directory in a process-wide cell.
#[test]
fn test_seeding_existing_files_and_adding_trackers() {
    let dir = std::env::temp_dir().join(format!("kyoko_seed_test_{}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    let core = offline_core(&dir);

    let folder = dir.join("downloads").join("album");
    fs::create_dir_all(folder.join("disc1")).unwrap();
    fs::write(folder.join("cover.bin"), vec![1u8; 40 * 1024]).unwrap();
    fs::write(folder.join("disc1").join("track.bin"), vec![2u8; 90 * 1024]).unwrap();
    let single = dir.join("downloads").join("sample.bin");
    fs::write(&single, vec![7u8; 64 * 1024]).unwrap();

    let share = |path: &std::path::Path, name: &str| {
        let built = core.create_and_seed_torrent(
            path.to_string_lossy().to_string(),
            name.to_string(),
            vec!["udp://tracker.example.com:1337/announce".to_string()],
            String::new(),
            0,
            false,
            Vec::new(),
        );
        assert!(built.ok);
        core.snapshot()
            .jobs
            .into_iter()
            .find(|j| j.info_hash == built.info_hash)
            .expect("seeding job")
    };
    let album = share(&folder, "Renamed album");
    let file = share(&single, "Renamed file");

    // Every piece must verify against the files already on disk.
    for id in [&album.id, &file.id] {
        let mut complete = false;
        for _ in 0..100 {
            let details = core.get_job_details(id.clone());
            if !details.files.is_empty() && details.files.iter().all(|f| f.done == f.size) {
                complete = true;
                break;
            }
            std::thread::sleep(std::time::Duration::from_millis(100));
        }
        assert!(complete, "seed did not verify: {:?}", core.get_job_details(id.clone()).files);
    }
    assert_eq!(fs::read_dir(&folder).unwrap().count(), 2, "no stray files in the shared folder");

    let extra = "http://tracker.example.org/announce";
    let res = core.add_trackers(file.id.clone(), extra.to_string());
    assert!(res.ok, "{:?}", res.error);
    assert_eq!(res.count, 1);

    let details = core.get_job_details(file.id.clone());
    assert!(details.trackers.iter().any(|t| t == extra));
    assert!(details.trackers.iter().any(|t| t.starts_with("udp://tracker.example.com")));
    assert_eq!(details.files.len(), 1);
    assert_eq!(fs::read(&single).unwrap(), vec![7u8; 64 * 1024]);
    assert!(!core.add_trackers(file.id.clone(), extra.to_string()).ok);
    assert!(!core.add_trackers(file.id.clone(), "not-a-url".to_string()).ok);

    let mut ks_cfg = core.snapshot().settings;
    ks_cfg.privacy_kill_switch = true;
    ks_cfg.proxy_url = String::new();
    let _ = core.update_settings(ks_cfg, false);
    let k_res = core.verify_threat_api_key("virustotal".to_string(), "a".repeat(64));
    assert!(!k_res.ok, "Kill Switch without proxy must block threat API verification");

    core.shutdown();
    let _ = fs::remove_dir_all(&dir);
}

#[test]
fn test_compressed_tar_rar_nested_zip_and_quarantine() {
    use kyoko_core::security::deep_inspect::{
        compute_risk_score, inspect_pe_bytes, inspect_pe_file, inspect_raw_archive_peek,
        inspect_tar_headers, inspect_zip_deep, quarantine_path,
    };
    use std::io::Write;

    let dir = std::env::temp_dir().join(format!("kyoko_sec_hardening_{}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    let state_dir = dir.join("state");
    let dl_dir = dir.join("downloads");
    fs::create_dir_all(&state_dir).unwrap();
    fs::create_dir_all(&dl_dir).unwrap();

    // 1. Gzip-compressed TAR (.tar.gz) with unsafe path traversal
    let mut tar_raw = vec![0u8; 1024];
    let name = b"../evil.exe";
    tar_raw[..name.len()].copy_from_slice(name);
    let sz = b"00000000000\0";
    tar_raw[124..124 + sz.len()].copy_from_slice(sz);
    tar_raw[257..262].copy_from_slice(b"ustar");
    let tgz_path = dl_dir.join("bundle.tar.gz");
    {
        let f = fs::File::create(&tgz_path).unwrap();
        let mut gz = flate2::write::GzEncoder::new(f, flate2::Compression::fast());
        gz.write_all(&tar_raw).unwrap();
        gz.finish().unwrap();
    }
    let tar_hits = inspect_tar_headers(&tgz_path, "bundle.tar.gz");
    assert!(!tar_hits.is_empty(), "gzip tar must be inspected");

    // 2. RAR5 encrypted header check
    let mut rar5 = b"Rar!\x1a\x07\x01\x00".to_vec();
    rar5.extend_from_slice(&[0, 0, 0, 0, 2, 4, 0]);
    let rar_path = dl_dir.join("locked.rar");
    fs::write(&rar_path, &rar5).unwrap();
    let (enc_r, _) = inspect_raw_archive_peek(&rar_path, &rar5, "locked.rar");
    assert!(enc_r, "RAR5 encrypted header must be detected");

    // 3. Nested ZIP depth=2 detection
    let inner_zip = {
        let mut cur = std::io::Cursor::new(Vec::new());
        {
            let mut zw = zip::ZipWriter::new(&mut cur);
            zw.start_file("payload.vbs", zip::write::SimpleFileOptions::default()).unwrap();
            zw.write_all(b"WScript.Echo 1").unwrap();
            zw.finish().unwrap();
        }
        cur.into_inner()
    };
    let outer_zip_path = dl_dir.join("outer.zip");
    {
        let f = fs::File::create(&outer_zip_path).unwrap();
        let mut zw = zip::ZipWriter::new(f);
        zw.start_file("nested.zip", zip::write::SimpleFileOptions::default()).unwrap();
        zw.write_all(&inner_zip).unwrap();
        zw.finish().unwrap();
    }
    let (_, z_hits) = inspect_zip_deep(&outer_zip_path, "outer.zip", ".zip", "normal");
    assert!(
        z_hits.iter().any(|h| h.file.contains("nested.zip!/payload.vbs")),
        "nested ZIP payload must be detected: {z_hits:?}"
    );

    // 4. PE false-positive check (ShellExecute + IsDebuggerPresent) & >2MB UPX1 section check
    let mut benign_pe = vec![0u8; 0x600];
    benign_pe[0..2].copy_from_slice(b"MZ");
    benign_pe[0x3C..0x40].copy_from_slice(&0x80u32.to_le_bytes());
    benign_pe[0x80..0x84].copy_from_slice(b"PE\0\0");
    benign_pe[0x86..0x88].copy_from_slice(&1u16.to_le_bytes());
    benign_pe[0x94..0x96].copy_from_slice(&0xE0u16.to_le_bytes());
    benign_pe[0x98..0x9A].copy_from_slice(&0x10Bu16.to_le_bytes());
    let api_s = b"ShellExecute\0IsDebuggerPresent\0";
    benign_pe[0x400..0x400 + api_s.len()].copy_from_slice(api_s);
    let b_hits = inspect_pe_bytes(&benign_pe, "setup.exe", "normal");
    let pairs: Vec<(&str, &str)> = b_hits.iter().map(|h| (h.severity, h.category)).collect();
    assert_eq!(compute_risk_score(&pairs), 100);

    let big_pe_path = dl_dir.join("big_packed.exe");
    let mut big_pe = vec![0u8; 2_300_000];
    big_pe[0..2].copy_from_slice(b"MZ");
    big_pe[0x3C..0x40].copy_from_slice(&0x80u32.to_le_bytes());
    big_pe[0x80..0x84].copy_from_slice(b"PE\0\0");
    big_pe[0x86..0x88].copy_from_slice(&1u16.to_le_bytes());
    big_pe[0x94..0x96].copy_from_slice(&0xE0u16.to_le_bytes());
    big_pe[0x98..0x9A].copy_from_slice(&0x10Bu16.to_le_bytes());
    let sec_off = 0x98 + 0xE0;
    big_pe[sec_off..sec_off + 4].copy_from_slice(b"UPX1");
    big_pe[sec_off + 16..sec_off + 20].copy_from_slice(&4096u32.to_le_bytes());
    big_pe[sec_off + 20..sec_off + 24].copy_from_slice(&2_250_000u32.to_le_bytes());
    fs::write(&big_pe_path, &big_pe).unwrap();
    let big_hits = inspect_pe_file(&big_pe_path, "big_packed.exe", "normal", &[]);
    assert!(big_hits.iter().any(|h| h.reason.to_ascii_lowercase().contains("upx1")));

    // 5. Quarantine
    let q_res = quarantine_path(&big_pe_path, &state_dir, &["big_packed.exe".to_string()], "Test threat");
    assert!(q_res.is_some());
    assert!(!big_pe_path.exists());

    let _ = fs::remove_dir_all(&dir);
}
