import re
import socket
import urllib.error

from app.core.config import CONFIG, IN_COLAB, colab_drive, is_drive_mounted
from app.core.guards import MAX_BATCH_IDS, sanitize_search_query

_PROXY_CRED_RE = re.compile(r"([a-zA-Z][a-zA-Z0-9+.-]*://)([^/\s:@]+):([^/\s@]+)@")


def _friendly_error(exc):
    if isinstance(exc, (TimeoutError, socket.timeout)):
        return "Request timed out — please try again."
    if isinstance(exc, urllib.error.HTTPError):
        return f"Remote server returned HTTP {exc.code}."
    if isinstance(exc, (urllib.error.URLError, socket.gaierror, ConnectionError)):
        return "No internet connection — will work automatically once online."
    msg = str(exc or "").strip()
    low = msg.lower()
    if any(k in low for k in (
        "temporary failure in name resolution", "nodename nor servname",
        "getaddrinfo failed", "network is unreachable", "no route to host",
        "connection refused",
    )):
        return "No internet connection — will work automatically once online."
    if "timed out" in low or "timeout" in low:
        return "Request timed out — please try again."
    msg = _PROXY_CRED_RE.sub(r"\1\2:***@", msg)
    msg = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]+", " ", msg).strip()
    return msg[:300] or "Operation failed."


def _cap_ids(raw_list):
    if not isinstance(raw_list, (list, tuple)):
        return []
    return list(raw_list[:MAX_BATCH_IDS])


def dispatch_api(manager, endpoint, payload):
    payload = payload or {}
    if endpoint in ("poll", "api/poll"):
        return manager.snapshot(force_storage=bool(payload.get("refresh_storage")))

    if endpoint in ("settings", "api/settings"):
        if payload:
            try:
                res = manager.update_settings(payload)
            except Exception as e:
                res = {"ok": False, "error": _friendly_error(e)}
            res["state"] = manager.snapshot()
            return res
        snap_settings = manager.snapshot().get("settings", {})
        return {"ok": True, "settings": snap_settings}

    if endpoint in ("add", "api/add"):
        try:
            raw_text = payload.get("text", "")
            uploads = payload.get("files", [])
            auto_drive = payload.get("auto_drive")
            category = payload.get("category", "Default")
            tags = payload.get("tags") or []
            start_paused = bool(payload.get("start_paused", False))
            if IN_COLAB and auto_drive and not is_drive_mounted():
                try:
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                except Exception as e:
                    return {"ok": False, "error": f"Drive connection failed: {_friendly_error(e)}", "state": manager.snapshot()}
            res = manager.add_batch(
                raw_text=raw_text,
                uploaded_files=uploads,
                auto_drive=bool(auto_drive) if (IN_COLAB and auto_drive is not None) else None,
                category=category,
                tags=tags,
                start_paused=start_paused,
                allow_local_paths=False,
            )
            res["state"] = manager.snapshot()
            return res
        except Exception as e:
            return {"ok": False, "error": _friendly_error(e), "state": manager.snapshot()}

    if endpoint in ("action", "api/action"):
        act = payload.get("action")
        jid = payload.get("job_id")
        res = {"ok": False, "error": "Unknown action"}
        skip_snapshot = False
        try:
            if act == "pause":
                res = manager.pause_job(jid)
            elif act == "resume":
                res = manager.resume_job(jid, force_battery=bool(payload.get("force_battery", False)), force_malware=bool(payload.get("force_malware", False)))
            elif act == "remove":
                res = manager.remove_job(jid, delete_files=bool(payload.get("delete_files", False)))
            elif act == "pause_all":
                res = manager.pause_all()
            elif act == "resume_all":
                res = manager.resume_all(force_battery=bool(payload.get("force_battery", False)), force_malware=bool(payload.get("force_malware", False)))
            elif act == "clear_finished":
                res = manager.clear_finished(delete_files=bool(payload.get("delete_files", False)))
            elif act == "set_parallel":
                res = manager.set_max_parallel(payload.get("count", 4))
            elif act == "set_speed_limit":
                res = manager.set_speed_limit(payload.get("limit", "0"))
            elif act == "set_ul_limit":
                res = manager.set_ul_limit(payload.get("limit", "0"))
            elif act == "toggle_alt_speed":
                res = manager.toggle_alt_speed(payload.get("enabled"))
            elif act == "set_sequential":
                res = manager.set_sequential(payload.get("enabled", False))
            elif act == "update_settings":
                res = manager.update_settings(payload.get("settings") or {})
            elif act == "get_details":
                res = manager.get_job_details(jid)
            elif act == "select_files":
                res = manager.select_files(jid, payload.get("indices") or [])
            elif act == "set_job_limits":
                res = manager.set_job_limits(jid, payload.get("dl_limit", "0"), payload.get("ul_limit", "0"))
            elif act == "set_job_meta":
                res = manager.set_job_meta(
                    jid,
                    category=payload.get("category"),
                    tags=payload.get("tags"),
                    sequential=payload.get("sequential"),
                )
            elif act == "add_trackers":
                res = manager.add_trackers(jid, payload.get("trackers", ""))
            elif act == "move_job":
                res = manager.move_job(jid, payload.get("direction", "up"))
            elif act == "add_rss":
                res = manager.add_rss_feed(
                    payload.get("name", ""),
                    payload.get("url", ""),
                    payload.get("pattern", ""),
                    payload.get("category", "Default"),
                    payload.get("enabled", True),
                )
            elif act == "remove_rss":
                res = manager.remove_rss_feed(payload.get("feed_id", ""))
            elif act == "poll_rss":
                res = manager.poll_rss_feeds()
            elif act == "search":
                skip_snapshot = True
                res = manager.search_torrents_paged(
                    sanitize_search_query(payload.get("query", "")),
                    source=payload.get("source", "all"),
                    page=payload.get("page", 1),
                    page_size=payload.get("page_size", 12),
                    min_seeders=payload.get("min_seeders", 0),
                    max_seeders=payload.get("max_seeders", 0),
                    seeders_mode=payload.get("seeders_mode", "auto"),
                    use_regex=bool(payload.get("regex", False)),
                    sort_by=payload.get("sort_by", "default"),
                    no_cache=bool(payload.get("no_cache", False)),
                )
            elif act == "get_history":
                res = manager.get_history(
                    query=payload.get("query", ""),
                    category=payload.get("category", "all"),
                    status=payload.get("status", "all"),
                    page=payload.get("page", 1),
                    page_size=payload.get("page_size", 15),
                    use_regex=bool(payload.get("regex", False)),
                    sort=payload.get("sort", "newest"),
                    offset=payload.get("offset"),
                )
            elif act == "bookmark_torrent":
                res = manager.toggle_bookmark(
                    name=payload.get("name", ""),
                    magnet=payload.get("magnet", ""),
                    info_hash=payload.get("info_hash", ""),
                    size=payload.get("size", 0),
                    category=payload.get("category", "Default"),
                    source=payload.get("source", ""),
                )
            elif act == "rename_history":
                res = manager.rename_history_entry(payload.get("entry_id", ""), payload.get("name", ""))
            elif act == "delete_history":
                res = manager.delete_history_entry(payload.get("entry_id", ""))
            elif act == "delete_history_range":
                res = manager.delete_history_range(payload.get("start_ts"), payload.get("end_ts"))
            elif act == "clear_history":
                res = manager.clear_history()
            elif act == "open_in_folder":
                res = manager.open_in_folder(path=payload.get("path"), job_id=jid)
            elif act == "create_torrent":
                res = manager.create_torrent(
                    target_path=payload.get("path", ""),
                    uploaded_files=payload.get("files"),
                    upload_batch=payload.get("upload_batch", ""),
                    name=payload.get("name", ""),
                    trackers=payload.get("trackers", ""),
                    comment=payload.get("comment", ""),
                    piece_length=payload.get("piece_length", 0),
                    private=bool(payload.get("private", False)),
                    web_seeds=payload.get("web_seeds", ""),
                    auto_seed=bool(payload.get("auto_seed", False)),
                )
            elif act == "browse_dir":
                res = manager.browse_dir(payload.get("path"), include_files=bool(payload.get("include_files", False)))
            elif act == "create_dir":
                res = manager.create_dir(payload.get("parent"), payload.get("name"))
            elif act == "bulk_action":
                res = manager.bulk_action(
                    payload.get("sub_action", ""),
                    _cap_ids(payload.get("job_ids")),
                    category=payload.get("category"),
                    delete_files=bool(payload.get("delete_files", False)),
                    force_battery=bool(payload.get("force_battery", False)),
                    force_malware=bool(payload.get("force_malware", False)),
                )
            elif act == "reset_settings":
                res = manager.reset_settings()
            elif act == "add_custom_search":
                res = manager.add_custom_search_url(payload.get("name", ""), payload.get("url", ""))
            elif act == "remove_custom_search":
                res = manager.remove_custom_search_url(payload.get("id", ""))
            elif act in ("set_auto_drive", "mount_drive", "sync_drive", "sync_all_drive") and not IN_COLAB:
                res = {"ok": False, "error": "Google Drive integration is only available in Google Colab."}
            elif act == "set_auto_drive":
                enabled = bool(payload.get("enabled", False))
                if enabled and not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                res = manager.set_auto_drive(enabled)
            elif act == "mount_drive":
                if not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                mounted = is_drive_mounted()
                synced = manager.sync_all_unsynced().get("started", 0) if (mounted and manager.auto_drive) else 0
                res = {"ok": mounted, "synced": synced}
            elif act == "sync_drive":
                if not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                res = manager.start_drive_sync(jid, selected_path=payload.get("path"))
            elif act == "sync_all_drive":
                if not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                res = manager.sync_all_unsynced()
            elif act == "prepare_zip":
                res = manager.prepare_zip(jid)
            elif act == "consume_zip_ready":
                zp = manager.consume_zip_ready(jid)
                res = {"ok": bool(zp), "path": zp}
            elif act == "force_start":
                res = manager.force_start_job(jid, force_battery=bool(payload.get("force_battery", False)), force_malware=bool(payload.get("force_malware", False)))
            elif act == "rename":
                res = manager.rename_job(jid, payload.get("name", ""))
            elif act == "toggle_job_sequential":
                res = manager.toggle_job_sequential(jid, payload.get("enabled"))
            elif act == "set_share_limits":
                res = manager.set_job_share_limits(jid, payload.get("seed_ratio", 0.0), payload.get("seed_time", 0))
            elif act == "recheck":
                res = manager.recheck_job(jid)
            elif act == "force_reannounce":
                res = manager.force_reannounce_job(jid)
            elif act == "toggle_super_seeding":
                res = manager.toggle_super_seeding(jid, payload.get("enabled"))
            elif act == "toggle_job_seed":
                res = manager.toggle_job_seed(jid, payload.get("enable"))
            elif act == "engine_stats":
                res = manager.get_engine_stats()
            elif act == "move_location":
                res = manager.move_job_location(jid, payload.get("path", ""))
            elif act == "get_logs":
                res = manager.get_logs()
            elif act == "export_settings":
                res = manager.export_settings_json()
            elif act == "import_settings":
                res = manager.import_settings_json(payload.get("config") or {})
            elif act == "get_shortcuts":
                res = manager.get_shortcuts()
            elif act == "save_shortcuts":
                res = manager.save_shortcuts_map(payload.get("shortcuts") or {})
            elif act == "reset_shortcuts":
                res = manager.reset_shortcuts_map()
            elif act == "get_search_history":
                res = manager.get_search_history(payload.get("scope", "all"))
            elif act == "add_search_history":
                res = manager.add_search_history(payload.get("scope", "global"), sanitize_search_query(payload.get("query", "")))
            elif act == "delete_search_history":
                res = manager.delete_search_history(payload.get("scope", "global"), payload.get("query", ""))
            elif act == "clear_search_history":
                res = manager.clear_search_history(payload.get("scope", "all"))
            elif act == "bulk_delete_history":
                res = manager.bulk_delete_history(_cap_ids(payload.get("entry_ids")))
            elif act == "get_history_details":
                res = manager.get_history_details(payload.get("entry_id", ""))
            elif act == "zip_items":
                res = manager.zip_items(
                    paths=payload.get("paths"),
                    job_ids=_cap_ids(payload.get("job_ids")),
                    history_ids=_cap_ids(payload.get("history_ids")),
                    archive_name=payload.get("archive_name", "kyoko_bundle.zip"),
                    force_zip=bool(payload.get("force_zip", False)),
                )
            elif act == "scan_item":
                res = manager.scan_item(
                    job_id=jid,
                    history_id=payload.get("history_id"),
                    path=payload.get("path"),
                )
            elif act == "start_scan":
                skip_snapshot = True
                res = manager.start_scan_job(
                    job_id=jid,
                    history_id=payload.get("history_id"),
                    path=payload.get("path"),
                )
            elif act == "get_scan_status":
                skip_snapshot = True
                res = manager.get_scan_status(
                    scan_key=payload.get("scan_key"),
                    job_id=jid,
                    history_id=payload.get("history_id"),
                    path=payload.get("path"),
                )
            elif act == "export_backup":
                res = manager.export_signed_backup()
            elif act == "import_backup":
                res = manager.import_signed_backup(
                    payload.get("bundle") or {},
                    allow_unsigned=bool(payload.get("allow_unsigned", False)),
                )
            elif act == "get_uploads":
                res = manager.get_uploads(
                    query=payload.get("query", ""),
                    page=payload.get("page", 1),
                    page_size=payload.get("page_size", 12),
                    use_regex=bool(payload.get("regex", False)),
                    offset=payload.get("offset"),
                )
            elif act == "get_upload_details":
                res = manager.get_upload_details(payload.get("upload_id", ""))
            elif act == "toggle_upload_seed":
                from app.engine.helpers import toggle_upload_seed
                res = toggle_upload_seed(manager, payload.get("upload_id", ""), enable=payload.get("enable"), hours=payload.get("hours"))
            elif act == "toggle_history_seed":
                from app.engine.helpers import toggle_history_seed
                res = toggle_history_seed(manager, payload.get("entry_id", ""), enable=payload.get("enable"))
            elif act == "rename_upload":
                res = manager.rename_upload(payload.get("upload_id", ""), payload.get("name", ""))
            elif act == "delete_upload":
                res = manager.delete_upload(payload.get("upload_id", ""), delete_file=bool(payload.get("delete_file", True)))
            elif act == "bulk_delete_uploads":
                res = manager.bulk_delete_uploads(_cap_ids(payload.get("upload_ids")), delete_files=bool(payload.get("delete_files", True)))
            elif act == "search_custom_url":
                skip_snapshot = True
                res = manager.search_custom_url(
                    url=payload.get("url", ""),
                    query=sanitize_search_query(payload.get("query", "")),
                    save_source=bool(payload.get("save_source", False)),
                    source_name=payload.get("source_name", ""),
                )
            elif act == "panic_wipe":
                skip_snapshot = True
                res = manager.panic_wipe()
            elif act == "clear_downloaded_files":
                res = manager.clear_downloaded_files()
            elif act == "delete_all_user_data":
                skip_snapshot = True
                res = manager.delete_all_user_data()
            elif act == "export_e2ee_backup":
                res = manager.export_e2ee_backup(payload.get("passphrase", ""))
            elif act == "import_e2ee_backup":
                res = manager.import_e2ee_backup(payload.get("vault") or {}, payload.get("passphrase", ""))
            elif act == "check_update":
                from app.core.updater import check_update
                res = check_update(force=bool(payload.get("force", True)))
            elif act == "apply_update":
                skip_snapshot = True
                from app.core.updater import apply_update

                def _stop_before_update():
                    try:
                        manager.shutdown()
                    except Exception:
                        pass
                    try:
                        if getattr(manager, "engine", None):
                            manager.engine.stop()
                    except Exception:
                        pass

                res = apply_update(payload.get("asset_url", ""), payload.get("asset_name", ""), on_before_exit=_stop_before_update)
            elif act == "update_progress":
                from app.core.updater import get_update_progress
                res = get_update_progress()
        except Exception as e:
            res = {"ok": False, "error": _friendly_error(e)}
        if not skip_snapshot:
            res["state"] = manager.snapshot()
        return res

    return {"ok": False, "error": "Unknown endpoint"}
