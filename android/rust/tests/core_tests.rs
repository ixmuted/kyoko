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

    core.shutdown();
    let _ = fs::remove_dir_all(&dir);
}
