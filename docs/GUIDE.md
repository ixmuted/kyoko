# Features & Settings Guide

KYOKO separates everyday controls from power-user options using a **Normal / Advanced** mode switch in the workstation and Settings pages. This guide documents every feature and every configurable setting.

---

## Core Features

### Workstation & Transfer Queue
- **Batch Ingestion**: Paste multiple magnet URIs, 40-character info hashes, `.torrent` URLs, or drag-and-drop `.torrent` files at once.
- **Queue Controls**: Pause, resume, force-start, recheck integrity, re-announce trackers, move queue priority, or remove tasks (with or without deleting downloaded files).
- **Per-File Selection**: Inspect the file tree of any torrent and set individual file priorities (`Skip`, `Low`, `Normal`, `High`).
- **Sequential & First/Last Piece Mode**: Download media files in order and prioritize header/footer pieces so video files can be previewed before completion.

### Torrent Inspector
Select any torrent in the workstation to inspect:
- **General**: Info hash, save path, piece count/size, progress, ETA, ratio, and active engine (`libtorrent` or `aria2c`).
- **Peers**: Connected peers, client flags, download/upload rates, and IP masking when privacy mode is enabled.
- **Trackers**: Active tracker tiers, announce status, seed/leech counts, and one-click tracker list refresh.
- **Files**: Directory tree with per-file progress bars and priority controls.

### Search, RSS & Auto-Categorization
- **Built-in Torrent Search**: Query configured torrent sources with minimum seeder filters and optional regex matching.
- **RSS Auto-Downloader**: Poll RSS feeds on a configurable interval and automatically queue matching releases.
- **Auto-Categorization**: Automatically assign categories (`Movies`, `Software`, `Music`, or custom rules) based on file extensions.

### Create & Seed Torrents
- Build standard `.torrent` files from local files or folders with custom tracker lists, private flags, and piece sizes, then seed immediately.

### Backup & History
- View completed download history, re-download or copy magnet links, and export/import end-to-end encrypted (`E2EE`) configuration backups.

---

## Normal vs. Advanced UI Mode

- **Normal Mode** shows the core controls needed for fast, reliable downloads: download directory, parallel limits, speed caps, theme, notifications, and basic privacy toggles.
- **Advanced Mode** unlocks full BitTorrent protocol tuning, proxy/Tor routing, LAN access, RSS automation, engine internals, security auditing, and developer diagnostics.

---

## Settings Reference

### General
| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `default_sort` | Normal | `added_desc` | Default sort order for the transfer queue (`added_desc`, `name_asc`, `progress_desc`, `speed_desc`). |
| `time_format` | Normal | `12h` | Timestamp display format (`12h` or `24h`). |
| `keep_running_in_background` | Normal | `true` | Keep active transfers running when the desktop window is closed to tray. |
| `ext_landing_page` | Advanced | `/` | Page opened when clicking the browser extension shortcut (`/` or `/workstation`). |
| `regex_search_default` | Advanced | `false` | Enable regular-expression matching by default in Torrent Search. |
| `min_seeders_default` | Advanced | `0` | Hide search results with fewer seeders than this threshold. |
| `search_source_default` | Advanced | `all` | Default source filter for Torrent Search. |
| `custom_search_urls` | Advanced | `[]` | Additional search endpoints queried alongside built-in sources. |
| `developer_mode` | Advanced | `false` | Expose raw API diagnostics and verbose internal metrics. |

### Appearance
| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `theme` | Normal | `system` | Color theme (`system`, `light`, or `dark`). |
| `ui_font` | Normal | `editorial` | Interface typography pairing (`editorial`, `sans`, `serif`, or `system`). |
| `card_detail_level` | Normal | `balanced` | Transfer row density (`compact`, `balanced`, or `detailed`). |
| `show_saved_path_on_cards` | Advanced | `false` | Display the local destination path directly on each transfer card. |
| `show_save_to_device_btn` | Advanced | `auto` | Control visibility of the browser "Save to Device" download button (`auto`, `always`, `never`). |

### Downloads
| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `download_dir` | Normal | `~/Downloads/KYOKO` | Destination folder for completed and in-progress downloads. |
| `max_parallel` | Normal | `4` | Maximum number of simultaneously active downloads. |
| `dl_limit` / `ul_limit` | Normal | `0` / `0` | Global download and upload speed caps (`0` = unlimited; supports `K` / `M` suffixes). |
| `alt_speed_enabled` | Normal | `false` | Toggle alternative (throttled) speed limits immediately. |
| `alt_dl_limit` / `alt_ul_limit` | Normal | `2M` / `512K` | Speed caps applied when Alternative Speed mode is active. |
| `alt_schedule_enabled` | Advanced | `false` | Automatically activate Alternative Speed limits during a daily time window. |
| `alt_schedule_start` / `alt_schedule_end` | Advanced | `09:00` / `23:00` | Daily start and end times for scheduled Alternative Speed limits. |
| `sequential` | Normal | `false` | Download pieces sequentially from start to finish. |
| `first_last_piece` | Normal | `false` | Prioritize the first and last pieces of each file for instant media previewing. |
| `start_paused` | Normal | `false` | Queue newly added torrents in a paused state so files can be selected first. |
| `seed_ratio` / `seed_time` | Normal | `0.0` / `0` | Automatically stop seeding after reaching this share ratio or duration (minutes; `0` = unlimited). |
| `categories` | Normal | `['Default']` | User-defined category tags for organizing transfers. |
| `auto_cat_rules` | Advanced | Movies / Software / Music | File-extension rules that automatically tag incoming torrents. |
| `rss_feeds` / `rss_poll_minutes` | Advanced | `[]` / `15` | RSS feed URLs and polling interval for automatic torrent ingestion. |
| `dedupe_downloads` | Advanced | `true` | Prevent adding duplicate torrents with matching info hashes. |
| `auto_drive` | Advanced | `false` | Automatically copy completed downloads to Google Drive when running in Google Colab. |
| `save_device_zip_mode` | Advanced | `multi_only` | Packaging mode for browser downloads (`multi_only`, `always`, `never`). |
| `zip_compression_level` | Advanced | `store` | Compression level for multi-file ZIP exports (`store` for fastest speed, or deflate). |
| `auto_cleanup_temp_zips` | Advanced | `true` | Delete temporary export ZIP archives immediately after transfer. |

### Engine
| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `engine_backend` | Normal | `libtorrent` | Active BitTorrent engine (`libtorrent` primary or `aria2` fallback). |
| `torrent_engine_mode` | Advanced | `auto` | Automatic backend selection (`auto`) or forced mode. |
| `disk_cache_mb` | Advanced | `64` | In-memory read/write disk cache size in megabytes. |
| `file_allocation` | Advanced | `trunc` | Disk pre-allocation strategy (`trunc`, `prealloc`, `falloc`, or `none`). |
| `bt_max_open_files` | Advanced | `256` | Maximum file descriptors kept open simultaneously by the engine. |
| `bt_metadata_timeout` | Advanced | `90` | Seconds to wait for magnet link metadata before timing out. |
| `auto_refresh_trackers` | Normal | `true` | Periodically inject healthy public trackers into public torrents. |
| `announce_to_all_trackers` | Advanced | `true` | Announce simultaneously to all tracker tiers for faster peer discovery. |
| `optimize_concurrent_downloads` | Advanced | `true` | Dynamically tune active slots based on measured throughput. |
| `save_metadata` | Advanced | `true` | Save resolved `.torrent` metadata files alongside downloads. |
| `check_integrity` | Advanced | `false` | Re-verify piece hashes automatically on completion. |
| `allow_overwrite` | Advanced | `true` | Overwrite existing destination files when re-downloading. |
| `max_connections_per_server` / `split_count` / `min_split_size` | Advanced | `16` / `16` / `1M` | Connection and segmentation settings used by the `aria2c` fallback backend. |
| `piece_retry_wait` / `max_tries` / `connect_timeout` / `tracker_timeout` | Advanced | `2` / `8` / `15` / `15` | Retry backoff and network timeout thresholds (in seconds). |
| `bt_request_peer_speed_limit` | Advanced | `auto` | Minimum peer speed threshold for requesting additional peers. |
| `reuse_uri` / `user_agent` | Advanced | `true` / `KYOKO/2.0` | Connection reuse and HTTP user-agent string for metadata/tracker requests. |

### Network
| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `bt_port` | Normal | `6881` | Incoming TCP/UDP listening port for BitTorrent peers. |
| `max_peers` | Normal | `auto` | Maximum peers per torrent (`auto` scales with available bandwidth). |
| `enable_dht` / `enable_dht6` | Normal | `true` / `true` | Distributed Hash Table (IPv4 and IPv6) for trackerless peer discovery. |
| `enable_pex` | Normal | `true` | Peer Exchange (PEX) to share peer lists with connected swarm members. |
| `enable_lpd` | Advanced | `true` | Local Peer Discovery (LPD) to find peers on the same local network. |
| `enable_upnp` / `enable_natpmp` | Normal | `true` / `true` | Automatic router port forwarding via UPnP and NAT-PMP. |
| `require_crypto` | Normal | `false` | Require protocol encryption for all incoming and outgoing peer connections. |
| `proxy_url` | Advanced | `""` | HTTP or SOCKS5 proxy URL for tracker and peer traffic. |
| `net_interface` | Advanced | `""` | Bind BitTorrent traffic to a specific network interface (e.g., `wg0`, `tun0`). |
| `peer_exchange_interval` | Advanced | `60` | Interval (seconds) between Peer Exchange updates. |
| `webtorrent_enabled` | Advanced | `false` | Enable optional WebTorrent bridge support. |
| `lan_enabled` / `lan_port` / `lan_allowed_ips` | Advanced | `false` / `6888` / `""` | Expose the web UI on your local LAN with an optional IP allowlist. |

### Notifications
| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `notify_on_complete` / `notify_on_error` / `notify_on_upload` | Normal | `true` | Trigger alerts on download completion, transfer errors, or upload/export events. |
| `notify_toasts` | Normal | `true` | Show non-intrusive in-app toast notifications. |
| `notify_browser_desktop` | Normal | `false` | Send native OS / browser desktop notifications. |
| `notify_sound` | Normal | `false` | Play an audio chime on notification events (supports custom uploaded sound). |
| `notify_badge` | Advanced | `false` | Display active transfer count on the browser tab/extension badge. |

### Privacy & Security
| Setting | Mode | Default | Description |
| --- | --- | --- | --- |
| `anonymous_mode` | Normal | `false` | Minimize identifying client metadata sent to peers and trackers. |
| `disable_dht_anon` / `disable_lpd_pex_anon` | Advanced | `true` / `true` | Automatically disable DHT, LPD, and PEX while Anonymous Mode is active. |
| `privacy_kill_switch` | Normal | `false` | Pause all transfers if the configured VPN interface or proxy disconnects. |
| `tor_socks5_proxy` | Advanced | `""` | Dedicated Tor SOCKS5 proxy endpoint (e.g., `socks5h://127.0.0.1:9050`). |
| `privacy_mask_ip` | Normal | `false` | Mask IP addresses in the workstation UI and exported logs. |
| `strip_peer_agent` | Advanced | `true` | Remove identifying version strings from the BitTorrent peer user-agent. |
| `doh_enabled` | Advanced | `false` | Resolve tracker hostnames via DNS-over-HTTPS. |
| `https_trackers_only` | Advanced | `false` | Restrict tracker announces to encrypted HTTPS endpoints. |
| `ip_blocklist_enabled` | Advanced | `false` | Filter known malicious or unwanted peer IP ranges. |
| `ephemeral_mode` | Advanced | `false` | Keep session history in memory only; wipe transfer history on exit. |
| `malware_guard` / `malware_magic_scan` | Normal | `true` / `true` | Warn or block suspicious executable extensions and inspect file magic bytes. |
| `blocked_extensions` | Advanced | `.exe,.bat,.cmd,.scr,.vbs,.ps1,.msi,.com,.pif` | Comma-separated extensions flagged by Malware Guard. |
| `auto_sha512_verify` | Advanced | `true` | Compute SHA-512 checksums on completed downloads for integrity verification. |
| `strict_origin_guard` / `csp_strict` | Advanced | `true` / `true` | Enforce strict `Origin` header validation and Content Security Policy on the local API. |
| `rsa_sign_responses` | Advanced | `true` | Cryptographically sign sensitive API responses. |
| `search_rate_limit` / `api_rate_limit` | Advanced | `1000` / `5000` | Per-window request caps protecting local endpoints from runaway scripts. |
| `e2ee_backup_enabled` | Advanced | `true` | Encrypt exported settings backups with a user passphrase. |
| `security_audit_enabled` | Advanced | `true` | Record local security events (blocked origins, malware flags) in the audit log. |

### Updates, Shortcuts & Danger Zone
- **Updates (`auto_update_check`, `auto_update_install`)**: Check for new KYOKO releases automatically or manually; auto-install is off by default.
- **Shortcuts**: View and use keyboard shortcuts for quick adding, pausing/resuming, searching, and switching tabs.
- **Danger Zone**: Reset settings to factory defaults, clear download history, or wipe local state files.
