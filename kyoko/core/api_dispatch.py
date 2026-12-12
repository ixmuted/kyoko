"""HTTP/Colab API route dispatcher for ParallelTorrentManager."""

import os
import re
import json
import time
import uuid
import shutil
import base64
import hashlib
import zipfile
import threading
import subprocess
import urllib.parse
import urllib.request
import http.client
import urllib.error
import xml.etree.ElementTree as ET
from collections import deque, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from kyoko.security import (
    scan_path_security,
    create_safe_zip,
    get_crypto,
    encrypt_e2ee_vault,
    decrypt_e2ee_vault,
    validate_safe_external_url,
    panic_wipe_traces,
)
from kyoko.config import (
    DEFAULT_SHORTCUTS,
    load_shortcuts,
    save_shortcuts,
    load_search_history,
    save_search_history,
    load_uploads,
    save_uploads,
    IN_COLAB,
    CONFIG,
    colab_drive,
    fmt_bytes,
    sanitize_filename,
    get_free_space,
    is_drive_mounted,
    find_free_port,
    parse_batch_text_inputs,
    canonical_uri_key,
    list_job_files,
    ensure_aria2_installed,
    load_settings,
    save_settings,
    list_network_interfaces,
    load_history,
    save_history,
    reset_settings_to_defaults,
)


def dispatch_api(manager, endpoint, payload):
    payload = payload or {}
    if endpoint in ("poll", "api/poll"):
        return manager.snapshot()

    if endpoint in ("settings", "api/settings"):
        if payload:
            res = manager.update_settings(payload)
            res["state"] = manager.snapshot()
            return res
        return {"ok": True, "settings": dict(manager.settings)}

    if endpoint in ("add", "api/add"):
        raw_text = payload.get("text", "")
        uploads = payload.get("files", [])
        auto_drive = payload.get("auto_drive")
        category = payload.get("category", "Default")
        tags = payload.get("tags") or []
        start_paused = payload.get("start_paused")
        if start_paused is not None:
            start_paused = bool(start_paused)
        if IN_COLAB and auto_drive and not is_drive_mounted():
            try:
                colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
            except Exception as e:
                return {"ok": False, "error": f"Drive connection failed: {e}", "state": manager.snapshot()}
        res = manager.add_batch(
            raw_text=raw_text,
            uploaded_files=uploads,
            auto_drive=bool(auto_drive) if (IN_COLAB and auto_drive is not None) else None,
            category=category,
            tags=tags,
            start_paused=start_paused,
        )
        res["state"] = manager.snapshot()
        return res

    if endpoint in ("action", "api/action"):
        act = payload.get("action")
        jid = payload.get("job_id")
        res = {"ok": False, "error": "Unknown action"}
        try:
            if act == "pause":
                res = manager.pause_job(jid)
            elif act == "resume":
                res = manager.resume_job(jid)
            elif act == "remove":
                res = manager.remove_job(jid, delete_files=payload.get("delete_files", True))
            elif act == "pause_all":
                res = manager.pause_all()
            elif act == "resume_all":
                res = manager.resume_all()
            elif act == "clear_finished":
                res = manager.clear_finished()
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
                res = manager.search_torrents_paged(
                    payload.get("query", ""),
                    source=payload.get("source", "all"),
                    page=payload.get("page", 1),
                    page_size=payload.get("page_size", 12),
                    min_seeders=payload.get("min_seeders", 0),
                    use_regex=bool(payload.get("regex", True)),
                )
            elif act == "get_history":
                res = manager.get_history(
                    query=payload.get("query", ""),
                    category=payload.get("category", "all"),
                    status=payload.get("status", "all"),
                    page=payload.get("page", 1),
                    page_size=payload.get("page_size", 15),
                    use_regex=bool(payload.get("regex", True)),
                )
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
                    name=payload.get("name", ""),
                    trackers=payload.get("trackers", ""),
                    comment=payload.get("comment", ""),
                    piece_length=payload.get("piece_length", 0),
                    private=bool(payload.get("private", False)),
                    web_seeds=payload.get("web_seeds", ""),
                    auto_seed=bool(payload.get("auto_seed", True)),
                )
            elif act == "browse_dir":
                res = manager.browse_dir(payload.get("path"), include_files=bool(payload.get("include_files", False)))
            elif act == "create_dir":
                res = manager.create_dir(payload.get("parent"), payload.get("name"))
            elif act == "bulk_action":
                res = manager.bulk_action(
                    payload.get("sub_action", ""),
                    payload.get("job_ids") or [],
                    category=payload.get("category"),
                    delete_files=payload.get("delete_files", True),
                )
            elif act == "reset_settings":
                res = manager.reset_settings()
            elif act == "add_custom_search":
                res = manager.add_custom_search_url(payload.get("name", ""), payload.get("url", ""))
            elif act == "remove_custom_search":
                res = manager.remove_custom_search_url(payload.get("id", ""))
            elif act == "set_auto_drive":
                enabled = bool(payload.get("enabled", False))
                if IN_COLAB and enabled and not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                res = manager.set_auto_drive(enabled)
            elif act == "mount_drive":
                if IN_COLAB and not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                mounted = is_drive_mounted()
                synced = manager.sync_all_unsynced().get("started", 0) if (mounted and manager.auto_drive) else 0
                res = {"ok": mounted, "synced": synced}
            elif act == "sync_drive":
                if IN_COLAB and not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                res = manager.start_drive_sync(jid, selected_path=payload.get("path"))
            elif act == "sync_all_drive":
                if IN_COLAB and not is_drive_mounted():
                    colab_drive.mount(CONFIG["DRIVE_MOUNT"], force_remount=False)
                res = manager.sync_all_unsynced()
            elif act == "prepare_zip":
                res = manager.prepare_zip(jid)
            elif act == "consume_zip_ready":
                zp = manager.consume_zip_ready(jid)
                res = {"ok": bool(zp), "path": zp}
            elif act == "force_start":
                res = manager.force_start_job(jid)
            elif act == "rename":
                res = manager.rename_job(jid, payload.get("name", ""))
            elif act == "toggle_job_sequential":
                res = manager.toggle_job_sequential(jid, payload.get("enabled"))
            elif act == "set_share_limits":
                res = manager.set_job_share_limits(jid, payload.get("seed_ratio", 0.0), payload.get("seed_time", 0))
            elif act == "recheck":
                res = manager.recheck_job(jid)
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
                res = manager.add_search_history(payload.get("scope", "global"), payload.get("query", ""))
            elif act == "delete_search_history":
                res = manager.delete_search_history(payload.get("scope", "global"), payload.get("query", ""))
            elif act == "clear_search_history":
                res = manager.clear_search_history(payload.get("scope", "all"))
            elif act == "bulk_delete_history":
                res = manager.bulk_delete_history(payload.get("entry_ids") or [])
            elif act == "zip_items":
                res = manager.zip_items(
                    paths=payload.get("paths"),
                    job_ids=payload.get("job_ids"),
                    history_ids=payload.get("history_ids"),
                    archive_name=payload.get("archive_name", "kyoko_bundle.zip"),
                    force_zip=bool(payload.get("force_zip", False)),
                )
            elif act == "scan_item":
                res = manager.scan_item(
                    job_id=jid,
                    history_id=payload.get("history_id"),
                    path=payload.get("path"),
                )
            elif act == "export_backup":
                res = manager.export_signed_backup()
            elif act == "import_backup":
                res = manager.import_signed_backup(payload.get("bundle") or {})
            elif act == "get_uploads":
                res = manager.get_uploads(
                    query=payload.get("query", ""),
                    page=payload.get("page", 1),
                    page_size=payload.get("page_size", 12),
                    use_regex=bool(payload.get("regex", True)),
                )
            elif act == "delete_upload":
                res = manager.delete_upload(payload.get("upload_id", ""), delete_file=bool(payload.get("delete_file", True)))
            elif act == "bulk_delete_uploads":
                res = manager.bulk_delete_uploads(payload.get("upload_ids") or [], delete_files=bool(payload.get("delete_files", True)))
            elif act == "search_custom_url":
                res = manager.search_custom_url(
                    url=payload.get("url", ""),
                    query=payload.get("query", ""),
                    save_source=bool(payload.get("save_source", False)),
                    source_name=payload.get("source_name", ""),
                )
            elif act == "panic_wipe":
                res = manager.panic_wipe()
            elif act == "delete_all_user_data":
                res = manager.delete_all_user_data()
            elif act == "export_e2ee_backup":
                res = manager.export_e2ee_backup(payload.get("passphrase", ""))
            elif act == "import_e2ee_backup":
                res = manager.import_e2ee_backup(payload.get("vault") or {}, payload.get("passphrase", ""))
        except Exception as e:
            res = {"ok": False, "error": str(e)}
        res["state"] = manager.snapshot()
        return res

    return {"ok": False, "error": "Unknown endpoint"}

