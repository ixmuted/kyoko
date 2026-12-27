# Features and settings reference

Kyoko splits settings between **Normal** and **Advanced** views. Normal mode keeps everyday download, theme, notification, and privacy options visible. Advanced mode exposes protocol, proxy, scheduler, LAN, RSS, and engine tuning.

## Features

### Workstation and queue

- **Batch input:** Add multiple magnet URIs, 40-character info hashes, `.torrent` URLs, or local `.torrent` files in one step.
- **Queue controls:** Pause, resume, force-start, recheck integrity, reannounce trackers, reorder queue priority, or remove tasks (optionally deleting downloaded files).
- **File selection:** Inspect a torrent's file tree and set per-file priorities (`Skip`, `Low`, `Normal`, `High`).
- **Sequential downloads:** Fetch pieces in order (`sequential`) and prioritize first/last pieces (`first_last_piece`) for early media preview.

### Transfer inspector

Selecting a transfer shows:

- **General:** Info hash, save path, piece count and size, progress, ETA, ratio, and active backend.
- **Peers:** Connected peers, client flags, rates, and IP masking when enabled.
- **Trackers:** Tier status, announce state, peer counts, and tracker refresh.
- **Files:** Per-file progress and ZIP export (hidden automatically if files are missing on disk).

### Smart search, bookmarks, and web fallback

- **Query cleanup:** Strips conversational filler words while keeping years, resolutions, `SxxExx` tags, and version numbers.
- **Multi-variant fallback:** Broadens long queries to core keywords when initial results are sparse, with typo tolerance and seeder-weighted ranking.
- **Look for it:** When no torrents match, Android opens the device's default search engine via `ACTION_WEB_SEARCH` (falling back to Google Search) and Web opens Google Search in a new tab (`noopener,noreferrer`).
- **Bookmarks:** Save any search result under **Library → Bookmarks** without starting a download. Bookmarks are stored in `history.json` (`status: "bookmarked"`) and included in encrypted backups.

### RSS, categories, and publishing

- **RSS auto-downloader:** Poll configured feeds on an interval (`rss_poll_minutes`) and queue matching items.
- **Auto-categorization:** Assign categories from file-extension rules.
- **Create and seed:** Build `.torrent` files from local files or folders with custom trackers, piece sizes, and private flags, then seed them directly.

### Encrypted backup vaults

Exported vaults (`kyoko-backup.enc.json`) use AES-256-GCM + Argon2id with a 12-character minimum passphrase. Legacy PBKDF2-HMAC-SHA512 vaults remain readable.

- **Included:** `settings`, `history` (including bookmarks, capped at 500 entries), `uploads` metadata, and `shortcuts` (Web/Desktop only).
- **Not included:** Active queue (`queue.json`), search history, `.torrent` files, and downloaded media.
- **Cross-platform transfer:** Web/Desktop and Android normalize field names and timestamp formats (`float` vs integer) in both directions on import, so backups move between phone and computer without losing bookmark labels, sizes, or paths. Older Android settings-only vaults still restore without clearing history or uploads.
- **Android SAF:** Export and restore use Android's file picker (`CreateDocument` / `OpenDocument`) with a 1 MB size cap and no clipboard use.

## Settings reference

Defaults reflect `app/core/config.py` (Web/Desktop). Android-only keys are noted where applicable.

### General

| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `default_sort` | Normal | `added_desc` | Queue sort order (`added_desc`, `name_asc`, `progress_desc`, `speed_desc`). |
| `time_format` | Normal | `12h` | Timestamp display (`12h` or `24h`). |
| `keep_running_in_background` | Normal | `true` | Keep transfers running when the desktop window closes to tray. |
| `clear_workstation_on_complete` | Advanced | `false` | Clear finished transfers from the active Workstation list. |
| `ext_landing_page` | Advanced | `/` | Page opened by the browser extension shortcut. |
| `regex_search_default` | Advanced | `false` | Enable regex filtering in Torrent Search by default. |
| `auto_search_as_you_type` | Advanced | `false` | Run search automatically while typing. |
| `min_seeders_default` | Advanced | `0` | Hide search results below this seeder count. |
| `search_source_default` | Advanced | `all` | Default search source filter. |
| `custom_search_urls` | Advanced | `[]` | Additional search endpoints queried alongside built-in sources. |
| `developer_mode` | Advanced | `false` | Expose raw API diagnostics and verbose metrics. |

### Appearance

| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `theme` | Normal | `system` | Color scheme (`system`, `light`, or `dark`). |
| `ui_font` | Normal | `editorial` | Font pairing (`editorial`, `sans`, `serif`, or `system`). |
| `card_detail_level` | Normal | `balanced` | Row density (`minimal`, `balanced`, or `detailed`). |
| `show_saved_path_on_cards` | Advanced | `false` | Show the destination path on each transfer card. |
| `show_save_to_device_btn` | Advanced | `auto` | Visibility of the browser download button (`auto`, `always`, `never`). |
| `haptics_enabled` | Normal | `true` | Android only: enable tactile feedback on controls. |

### Downloads and automation

| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `download_dir` | Normal | `~/Downloads/KYOKO` | Destination folder for downloads. |
| `max_parallel` | Normal | `4` | Maximum concurrent active downloads. |
| `dl_limit` / `ul_limit` | Normal | `0` / `0` | Global download and upload limits (`0` = unlimited; `K`/`M` suffixes). |
| `dl_ul_limit` | Advanced | `64K` | Upload limit applied while actively downloading. |
| `max_storage_limit` / `daily_data_limit` | Advanced | `0` / `0` | Storage cap and daily transfer quota (`0` = unlimited). |
| `alt_speed_enabled` | Normal | `false` | Enable alternative speed caps immediately. |
| `alt_dl_limit` / `alt_ul_limit` | Normal | `2M` / `512K` | Speed caps used when Alternative Speed is active. |
| `alt_schedule_enabled` | Advanced | `false` | Turn on Alternative Speed during a daily window. |
| `alt_schedule_start` / `alt_schedule_end` | Advanced | `09:00` / `23:00` | Daily Alternative Speed start and end times. |
| `min_battery_percent` | Normal | `0` | Pause transfers on battery below this percent (`0` = disabled). |
| `battery_saver_on_battery` | Advanced | `false` | Throttle transfers when running on battery power. |
| `sequential` | Normal | `false` | Download pieces in order from start to finish. |
| `first_last_piece` | Normal | `false` | Prioritize first and last pieces for media preview. |
| `start_paused` | Normal | `false` | Add new torrents paused for file selection. |
| `seed_downloads` | Normal | `false` | Continue seeding after completion. |
| `seed_ratio` / `seed_time` | Normal | `0.0` / `360` | Stop seeding at this ratio or duration in minutes (`0` = unlimited). |
| `categories` | Normal | `['Default']` | Custom categories for organizing transfers. |
| `auto_cat_rules` | Advanced | Videos / Software / Music | Extension rules assigning categories automatically. |
| `rss_feeds` / `rss_poll_minutes` | Advanced | `[]` / `15` | RSS feed list and polling interval (minutes). |
| `dedupe_downloads` | Advanced | `true` | Skip duplicate magnets matching an existing info hash. |
| `auto_drive` | Advanced | `false` | Copy finished downloads to Google Drive in Colab. |
| `save_device_zip_mode` | Advanced | `multi_only` | ZIP bundling mode for browser downloads (`multi_only`, `always`, `never`). |
| `zip_compression_level` | Advanced | `store` | ZIP compression level (`store` or deflate). |
| `auto_cleanup_temp_zips` | Advanced | `true` | Delete temporary export ZIP archives after transfer. |

### Engine

| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `engine_backend` | Normal | `libtorrent` | Active backend (`libtorrent` or `aria2` fallback). Android uses `librqbit`. |
| `torrent_engine_mode` | Advanced | `auto` | Automatic backend selection or forced mode. |
| `disk_cache_mb` | Advanced | `64` | Disk read/write cache size in MB. |
| `file_allocation` | Advanced | `trunc` | Allocation mode (`trunc`, `prealloc`, `falloc`, or `none`). |
| `bt_max_open_files` | Advanced | `256` | Maximum open file descriptors for the engine. |
| `bt_metadata_timeout` | Advanced | `90` | Seconds to wait for magnet metadata. |
| `auto_refresh_trackers` | Normal | `true` | Inject public trackers into public torrents. |
| `announce_to_all_trackers` | Advanced | `true` | Announce to all tracker tiers simultaneously. |
| `optimize_concurrent_downloads` | Advanced | `true` | Adjust active slots based on throughput. |
| `auto_recheck_missing` | Advanced | `true` | Recheck jobs when downloaded files are missing on disk. |
| `save_metadata` | Advanced | `true` | Keep resolved `.torrent` metadata files. |
| `check_integrity` | Advanced | `false` | Re-verify piece hashes on completion. |
| `allow_overwrite` | Advanced | `true` | Overwrite existing files when re-downloading. |
| `max_connections_per_server` / `split_count` / `min_split_size` | Advanced | `16` / `16` / `1M` | Connection and split tuning for the `aria2c` fallback. |
| `piece_retry_wait` / `max_tries` / `connect_timeout` / `tracker_timeout` | Advanced | `2` / `8` / `15` / `15` | Retry backoff and network timeouts (seconds). |
| `bt_request_peer_speed_limit` | Advanced | `auto` | Threshold for requesting additional peers. |
| `reuse_uri` / `user_agent` | Advanced | `true` / `KYOKO/2.0` | Connection reuse and HTTP user-agent string. |

### Network

| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `bt_port` | Normal | `6881` | Incoming TCP/UDP BitTorrent port. |
| `max_peers` | Normal | `auto` | Maximum peers per torrent. |
| `enable_dht` / `enable_dht6` | Normal | `true` / `true` | IPv4 and IPv6 DHT for trackerless discovery. |
| `enable_pex` | Normal | `true` | Peer Exchange (PEX). |
| `enable_lpd` | Advanced | `true` | Local Peer Discovery (LPD). |
| `enable_upnp` / `enable_natpmp` | Normal | `true` / `true` | Router port forwarding via UPnP / NAT-PMP. |
| `require_crypto` | Normal | `false` | Require encrypted peer connections. |
| `proxy_url` | Advanced | `""` | HTTP or SOCKS5 proxy URL (`socks5h://` recommended for remote DNS). |
| `net_interface` | Advanced | `""` | Bind traffic to one interface (for example, `wg0` or `tun0`). |
| `peer_exchange_interval` | Advanced | `60` | Seconds between PEX updates. |
| `webtorrent_enabled` | Advanced | `false` | Enable optional WebTorrent bridge support. |
| `lan_enabled` / `lan_port` / `lan_allowed_ips` | Advanced | `false` / `6888` / `""` | Expose the web UI on your LAN with an optional IP allowlist. |

### Notifications

| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `notify_on_complete` / `notify_on_error` / `notify_on_upload` | Normal | `true` | Alerts for completion, errors, and uploads. |
| `notify_toasts` | Normal | `true` | In-app toast messages. |
| `notify_browser_desktop` | Normal | `false` | Native OS / browser desktop notifications. |
| `notify_sound` | Normal | `false` | Play a chime on events (supports custom uploaded audio). |
| `notify_badge` | Advanced | `false` | Show active count on the tab or extension badge. |

### Privacy and security

| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `safe_search` | Normal | `false` | Filter inappropriate and lure results in search. |
| `security_protection_level` | Normal | `normal` | Download protection mode (`off`, `normal`, or `strict`). |
| `anonymous_mode` | Normal | `false` | Minimize client metadata sent to peers and trackers. |
| `disable_dht_anon` / `disable_lpd_pex_anon` | Advanced | `true` / `true` | Disable DHT, LPD, and PEX while Anonymous mode is active. |
| `privacy_kill_switch` | Normal | `false` | Pause transfers if the configured VPN interface or proxy drops. |
| `tor_socks5_proxy` | Advanced | `""` | Dedicated Tor SOCKS5 proxy (for example, `socks5h://127.0.0.1:9050`). |
| `privacy_mask_ip` | Normal | `false` | Mask IP addresses in the UI and exported logs. |
| `strip_peer_agent` | Advanced | `true` | Omit identifying version strings from peer user-agent. |
| `doh_enabled` | Advanced | `false` | Resolve tracker hostnames over DNS-over-HTTPS. |
| `https_trackers_only` | Advanced | `false` | Restrict announces to HTTPS trackers. |
| `allow_lan_indexers` / `allow_loopback_indexers` | Advanced | `false` / `false` | Explicitly allow custom search/RSS endpoints on LAN or loopback. |
| `ip_blocklist_enabled` | Advanced | `false` | Filter blocked peer IP ranges. |
| `ephemeral_mode` | Advanced | `false` | Avoid persisting search and transfer history. |
| `malware_guard` / `malware_magic_scan` | Normal | `true` / `true` | Flag suspicious extensions and scan file headers. |
| `blocked_extensions` | Advanced | `.exe,.bat,.cmd,.scr,.vbs,.ps1,.msi,.com,.pif` | Extensions flagged by Malware Guard. |
| `auto_sha512_verify` | Advanced | `true` | Compute SHA-512 checksums on completed downloads. |
| `strict_origin_guard` / `csp_strict` | Advanced | `true` / `true` | Enforce `Origin` checks and strict CSP on the local API. |
| `rsa_sign_responses` | Advanced | `true` | Sign sensitive local API responses. |
| `search_rate_limit` / `api_rate_limit` | Advanced | `1000` / `5000` | Request caps protecting local endpoints. |
| `e2ee_backup_enabled` | Advanced | `true` | Enable passphrase-encrypted vault backups. |
| `security_audit_enabled` | Advanced | `true` | Record local security events in the audit log. |

### Updates, shortcuts, and danger zone

- **Updates (`auto_update_check`, `auto_update_install`):** Check GitHub Releases manually or on startup. On Android, the Updates view loads the latest 6 releases first and fetches more on scroll.
- **Shortcuts:** Keyboard shortcuts for adding, pausing, searching, and navigating on Web/Desktop.
- **Danger Zone:** Reset settings, clear downloaded files, delete all user data, or run Panic wipe.
