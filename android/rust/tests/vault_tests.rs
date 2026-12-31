use kyoko_core::config::{
    load_json_vec, load_settings_file, save_json_vec, AppSettings, HistoryItem, UploadRecord,
};
use kyoko_core::security::{decrypt_e2ee_vault, encrypt_e2ee_vault, VAULT_BUNDLE_VERSION};
use std::fs;

#[test]
fn test_kyoko_core_full_vault_backup_and_legacy_fallback() {
    let dir = std::env::temp_dir().join(format!("kyoko_vault_test_{}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    let state_dir = dir.join("state");
    let downloads = dir.join("downloads");
    fs::create_dir_all(&state_dir).unwrap();
    fs::create_dir_all(&downloads).unwrap();

    let seeded_history: Vec<HistoryItem> = (0..10_005)
        .map(|i| HistoryItem {
            id: format!("hist_{i}"),
            name: format!("Archive-{i}"),
            category: "Linux".to_string(),
            status: "complete".to_string(),
            total_bytes: 1024 + i as u64,
            done_bytes: 1024 + i as u64,
            info_hash: format!("{i:040x}"),
            ..HistoryItem::default()
        })
        .collect();
    let seeded_uploads = vec![UploadRecord {
        id: "up_seed_1".to_string(),
        name: "MySharedRelease".to_string(),
        info_hash: "f".repeat(40),
        total_size: 4096,
        ..UploadRecord::default()
    }];
    save_json_vec(&state_dir, "history.json", &seeded_history).unwrap();
    save_json_vec(&state_dir, "uploads.json", &seeded_uploads).unwrap();

    let core = kyoko_core::KyokoCore::new(
        state_dir.to_string_lossy().to_string(),
        downloads.to_string_lossy().to_string(),
    );
    let mut cfg = core.get_settings();
    cfg.enable_dht = false;
    cfg.enable_dht6 = false;
    cfg.enable_upnp = false;
    cfg.enable_natpmp = false;
    cfg.enable_lpd = false;
    cfg.theme = "light".to_string();
    cfg.safe_search = false;
    assert!(core.update_settings(cfg, true).ok);

    let pass = "my-strong-vault-passphrase-42";
    let exported = core.export_e2ee_backup(pass.to_string());
    assert!(exported.ok, "{:?}", exported.error);

    // Inspect decrypted bundle schema directly.
    let decrypted = decrypt_e2ee_vault(&exported.text, pass).unwrap();
    let json: serde_json::Value = serde_json::from_str(&decrypted).unwrap();
    assert_eq!(json["version"], VAULT_BUNDLE_VERSION);
    assert!(json["exported_at"].as_u64().unwrap() > 0);
    assert_eq!(json["settings"]["theme"], "light");
    assert_eq!(json["history"].as_array().unwrap().len(), 10_000);
    assert_eq!(json["uploads"].as_array().unwrap().len(), 1);

    // Wrong passphrase must fail without mutating state.
    let bad = core.import_e2ee_backup(exported.text.clone(), "wrong-passphrase-999".to_string());
    assert!(!bad.ok);

    // Wipe local state and reset settings before restoring full vault.
    assert!(core.delete_all_user_data().ok);
    let mut def = core.reset_settings();
    def.enable_dht = false;
    def.enable_dht6 = false;
    def.enable_upnp = false;
    def.enable_natpmp = false;
    def.enable_lpd = false;
    assert!(core.update_settings(def, true).ok);
    assert!(core.list_history(String::new(), "all".into(), "all".into(), "newest".into()).is_empty());
    assert!(core.list_uploads().is_empty());
    assert_ne!(core.get_settings().theme, "light");

    // Restore full bundle and confirm both in-memory and encrypted on-disk state.
    let restored = core.import_e2ee_backup(exported.text, pass.to_string());
    assert!(restored.ok, "{:?}", restored.error);
    assert_eq!(core.get_settings().theme, "light");
    assert!(!core.get_settings().safe_search);
    let hist_after = core.list_history(String::new(), "all".into(), "all".into(), "newest".into());
    assert_eq!(hist_after.len(), 10_000);
    let ups_after = core.list_uploads();
    assert_eq!(ups_after.len(), 1);
    assert_eq!(ups_after[0].id, "up_seed_1");

    let disk_settings = load_settings_file(&state_dir, &downloads.to_string_lossy());
    assert_eq!(disk_settings.theme, "light");
    let disk_hist: Vec<HistoryItem> = load_json_vec(&state_dir, "history.json");
    assert_eq!(disk_hist.len(), 10_000);
    let disk_ups: Vec<UploadRecord> = load_json_vec(&state_dir, "uploads.json");
    assert_eq!(disk_ups.len(), 1);
    assert_eq!(disk_ups[0].name, "MySharedRelease");

    let raw_hist_file = fs::read_to_string(state_dir.join("history.json")).unwrap();
    let raw_ups_file = fs::read_to_string(state_dir.join("uploads.json")).unwrap();
    assert!(!raw_hist_file.contains("Archive-0"), "history.json must stay encrypted at rest");
    assert!(!raw_ups_file.contains("MySharedRelease"), "uploads.json must stay encrypted at rest");

    // Legacy settings-only vault should update settings while preserving history and uploads.
    let mut legacy_settings = AppSettings::default();
    legacy_settings.enable_dht = false;
    legacy_settings.enable_dht6 = false;
    legacy_settings.enable_upnp = false;
    legacy_settings.enable_natpmp = false;
    legacy_settings.enable_lpd = false;
    legacy_settings.theme = "dark".to_string();
    let legacy_json = serde_json::to_string(&legacy_settings).unwrap();
    let legacy_vault = encrypt_e2ee_vault(&legacy_json, pass).unwrap();
    let legacy_res = core.import_e2ee_backup(legacy_vault, pass.to_string());
    assert!(legacy_res.ok, "{:?}", legacy_res.error);
    assert_eq!(core.get_settings().theme, "dark");
    assert_eq!(core.list_history(String::new(), "all".into(), "all".into(), "newest".into()).len(), 10_000);
    assert_eq!(core.list_uploads().len(), 1);

    core.shutdown();
    let _ = fs::remove_dir_all(&dir);
}
