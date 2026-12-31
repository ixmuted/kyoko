# Features and settings guide

This guide explains every feature in Kyoko v1.4.0, how each screen works for first-time users, and every Normal and Advanced setting across Web, Windows, Linux, Google Colab, and Android.

---

## Contents

1. [First 10 minutes with Kyoko](#first-10-minutes-with-kyoko)
2. [Workstation and transfer queue](#workstation-and-transfer-queue)
3. [Transfer inspector](#transfer-inspector)
4. [Smart search and multi-variant fallback](#smart-search-and-multi-variant-fallback)
5. [Look for it web search fallback](#look-for-it-web-search-fallback)
6. [Torrent bookmarks](#torrent-bookmarks)
7. [Library, history, and uploaded records](#library-history-and-uploaded-records)
8. [Create and seed torrents](#create-and-seed-torrents)
9. [RSS auto-downloader](#rss-auto-downloader)
10. [Categories and auto-categorization rules](#categories-and-auto-categorization-rules)
11. [ZIP exports and saving files to device](#zip-exports-and-saving-files-to-device)
12. [Encrypted backup vaults (cross-platform)](#encrypted-backup-vaults-cross-platform)
13. [Android power, storage, and safety controls](#android-power-storage-and-safety-controls)
14. [Browser extension guide](#browser-extension-guide)
15. [Software updates](#software-updates)
16. [Normal vs. Advanced mode](#normal-vs-advanced-mode)
17. [Complete settings reference](#complete-settings-reference)
    - [General](#general)
    - [Appearance](#appearance)
    - [Downloads and queue](#downloads-and-queue)
    - [Speed limits, scheduler, and battery](#speed-limits-scheduler-and-battery)
    - [Engine internals](#engine-internals)
    - [Network and LAN](#network-and-lan)
    - [Notifications](#notifications)
    - [Privacy and security](#privacy-and-security)
    - [Updates, shortcuts, and Danger Zone](#updates-shortcuts-and-danger-zone)
18. [Keyboard shortcuts reference](#keyboard-shortcuts-reference)
19. [Recommended configuration presets](#recommended-configuration-presets)

---

## First 10 minutes with Kyoko

If you have never used Kyoko or a BitTorrent client before, follow this path:

1. **Launch Kyoko.**
   - Web: `python3 main.py --web` and wait for your browser to open `http://127.0.0.1:6888/`.
   - Desktop: launch `Kyoko-Windows-x64.exe` or `./Kyoko-Linux-x64`.
   - Android: open the Kyoko app and grant notification permission if you want live progress and completion alerts.
2. **Confirm your download folder.** Open **Settings → Downloads** and verify `download_dir` points to a drive with enough free space.
3. **Add your first torrent.** Click **Add** on the Workstation screen to paste a magnet link, 40-char info hash, or `.torrent` URL — or tap **Search** to look up public releases (such as Linux ISOs or Internet Archive media).
4. **Watch progress.** The transfer starts as `queued`, resolves metadata, and moves to `downloading`. Select the row anytime to check connected peers, tracker status, ETA, and individual files.
5. **Save something for later.** While browsing search results, click **Bookmark** to save an entry in **Library → Bookmarks** without starting a download.
6. **Create an encrypted backup.** Once your settings, categories, RSS feeds, or bookmarks are set up, go to **Settings → Security & Backups → Export encrypted backup**, enter a 12+ character passphrase, and save `kyoko-backup.enc.json` somewhere safe.

---

## Workstation and transfer queue

The Workstation displays every active, queued, paused, seeding, completed, and failed transfer along with live aggregate download/upload speeds and a sparkline chart.

### Adding transfers

You can add transfers in several ways:

- **Paste text:** Paste one or multiple entries separated by newlines or commas: magnet URIs (`magnet:?xt=urn:btih:...` or v2 `urn:btmh:1220...`), bare 40-character hexadecimal info hashes, or `http(s)://` `.torrent` URLs.
- **Upload `.torrent` files:** Drag and drop `.torrent` files onto the browser/desktop window, or use the file picker button on Android.
- **From Search:** Click **Add** directly on any search result.
- **From Bookmarks:** Open **Library → Bookmarks** and add any saved magnet back to the queue.
- **From CLI:** `python3 main.py "magnet:?xt=..."` queues immediately on launch.
- **From the browser extension:** Right-click a magnet link on any web page and send it to Kyoko.

Batch safety limit: up to `200` items per batch (`ERROR: 200014`) and `500` active/queued transfers (`ERROR: 200013`).

### Controlling transfers

| Control | What it does |
| --- | --- |
| **Pause / Resume** | Stops or restarts peer traffic for one transfer without losing downloaded pieces |
| **Pause all / Resume all** | Global toggle across the entire queue |
| **Force start** | Starts a queued transfer immediately, bypassing `max_parallel` |
| **Move up / down** | Changes queue priority order for waiting transfers |
| **Recheck** | Re-verifies every piece on disk against its SHA-1/SHA-256 metadata hash |
| **Force reannounce** | Asks trackers immediately for a fresh peer list |
| **Sequential toggle** | Switches this transfer between rarest-first and sequential piece ordering |
| **Super-seeding** | Initial-seeder optimization for publishing a brand-new torrent with few peers |
| **Clear finished** | Removes finished items from the Workstation list (kept in **Library** history) |
| **Remove** | Deletes the queue entry, with an option to also delete downloaded files on disk |
| **Bulk actions** | Select multiple rows to pause, resume, remove, or change categories together |

### Per-transfer options

Inside each transfer's menu or details drawer, you can override global defaults for just that item:

- **Speed caps:** Custom download and upload limits (`dl_limit`, `ul_limit`).
- **Share limits:** Custom `seed_ratio` or `seed_time`.
- **Category:** Move the transfer to another category label.
- **Rename:** Change the display name in Kyoko (rejects slashes and control characters so paths stay safe).
- **Move location** (Web/Desktop): Relocate downloaded data to another folder.
- **Add trackers:** Append extra `http://`, `https://`, or `udp://` announce URLs.

---

## Transfer inspector

Select any transfer to inspect four tabs:

### General

Shows display name, info hash, status, category, save path, total and downloaded size, piece count and size, ETA, instantaneous download/upload speed, uploaded bytes, share ratio, active backend (`libtorrent`, `aria2c`, or Android `librqbit`), and any Malware Guard or battery-pause note.

### Peers

Lists connected peers, client software names/flags, completion progress, and per-peer download/upload rates. When `privacy_mask_ip` is enabled, IP addresses are masked.

### Trackers

Shows tracker tiers, announce URLs, announce state (working, updating, failed), seed/leech counts reported by the tracker, and controls to add extra trackers or force an immediate reannounce.

### Files

Displays the directory tree inside the torrent with per-file sizes, progress bars, and priority toggles (`Skip`, `Low`, `Normal`, `High`).

- Set unneeded files to **Skip** (useful for skipping sample clips, extra languages, or unused discs in a large bundle) and click **Apply**.
- Multi-select completed files to bundle them via **ZIP & Save**.
- If files were moved or deleted externally outside Kyoko, the Files tab hides **Select all**, **Apply**, and **ZIP & Save** and displays a clear missing-files message.

---

## Smart search and multi-variant fallback

Kyoko searches multiple public torrent indexers straight from your device, cleans up messy queries, and ranks results by relevance and seeder health.

### How query analysis works (`search_smart.py` / `smart.rs`)

1. **Preserves version numbers and structured tags.** Dotted versions (`24.04`, `3.12`), years (`2024`), TV codes (`S01E02`, `2x05`), resolutions (`2160p`, `1080p`, `720p`, `480p`, `4K`, `8K`), codecs (`HEVC`, `x264`, `x265`, `H264`, `H265`, `AV1`), and `HDR`/`HDR10`/`UHD` tokens are kept intact even during normalization.
2. **Removes conversational noise.** Filler words (`please`, `find`, `show`, `looking`, `download`, `torrent`, `magnet`, `free`, `best`, `latest`, `movie`, `video`, `series`, `official`, `complete`, etc.) are stripped only if meaningful keywords remain.
3. **Caps primary queries at 8 tokens.** Indexers return better matches on short focused queries than on long sentences.
4. **Generates fallback variants.** When initial results are sparse or empty, Kyoko automatically broadens to shorter variants built from the strongest structured and longest distinctive tokens.
5. **Ranks results.** Combines exact/adjacent phrase match boosts, punctuation normalization (dots, hyphens, underscores, brackets), 1-edit typo tolerance, and log-scaled seeder counts.
6. **Deduplicates across fallback indexers.** Identical info hashes appearing from multiple indexers are merged cleanly.
7. **Circuit breaker on Android.** If a single indexer repeatedly times out or fails, Android puts that host on temporary cooldown so searches stay responsive.

### Search filters and controls

- **Source selector:** Query `all` sources or narrow to a single indexer (APIBay, Knaben, Torrents-CSV, Archive.org, YTS, SolidTorrents, Nyaa, EZTV, LinuxTracker, or your saved custom sources).
- **Minimum seeders:** Hide dead torrents below a threshold (`min_seeders_default`).
- **Regex matching** (Web/Desktop): Filter result titles using a regular expression (`regex_search_default`).
- **Safe search (`safe_search`):** Filters inappropriate results and common malware-lure torrents.
- **Custom search URLs:** Add any HTTP/HTTPS JSON API, RSS feed, or HTML page containing magnet links. Private LAN/loopback URLs require opting into `allow_lan_indexers` or `allow_loopback_indexers`.
- **Search history:** Stores recent queries encrypted at rest (`search_history.json`) with per-item delete and clear-all controls. Disabled while `ephemeral_mode` is active.

---

## Look for it web search fallback

If a torrent search returns zero results across every indexer, Kyoko displays an empty state with a **Look for it** button instead of leaving you stuck:

- **Android:** Launches `ACTION_WEB_SEARCH` targeting your device's default search engine (falling back to HTTPS Google Search if no search app handles the intent).
- **Web / Desktop:** Opens Google Search for your query in a new browser tab with `noopener,noreferrer` so the opened site cannot inspect your local Kyoko tab.

Nothing is sent until you explicitly click **Look for it**.

---

## Torrent bookmarks

Bookmarks let you save promising search results for later without adding them to your active queue or downloading metadata immediately.

- **How to save:** Click/tap **Bookmark** on any search result. The button switches to a filled **Saved** state. Click again to remove.
- **Where they live:** Exclusively under **Library → Bookmarks**. They are kept out of the default **All** transfer history filter so your completed downloads stay uncluttered.
- **What you can do with a bookmark:** Add it straight to the Workstation queue, copy its magnet link, rename the display title, or remove it.
- **Storage & backups:** Stored inside `history.json` with `status: "bookmarked"` on **Web, Windows, Linux, and Android**. Encrypted at rest with AES-256-GCM and automatically included in `kyoko-backup.enc.json` (history cap: 500 entries).
- **Cross-platform support:** Bookmarks transfer smoothly between Web/Desktop and Android — name, magnet, info hash, category, timestamps, size, path, and source label are all preserved.
- **Extension note:** The browser extension does not have a bookmarks view.

---

## Library, history, and uploaded records

The **Library** screen tracks completed, failed, removed, uploaded, and bookmarked entries.

### Filtering and sorting

- **Status tabs:** `All` (excludes bookmarks), `Bookmarks`, `Seeding`, `Complete`, `Failed` (`error`), and `Removed`.
- **Search box:** Matches display names and info hashes.
- **Category filter:** Filter by `Default`, `Videos`, `Software`, `Music`, `Uploads`, or custom categories.
- **Sort options:** Newest first, Oldest first, Name (A–Z), or Largest size.

### Managing records

- **Rename:** Edit display labels cleanly (slashes, control characters, and names over 120 chars on Android are rejected).
- **Toggle seeding:** Re-enable seeding on completed downloads or uploads whose files are still present on disk.
- **Delete / Bulk delete:** Remove single entries or multi-selected batches.
- **Delete by time range:** Clear entries finished within the last N hours (for example, last 1h, 24h, or 7 days).
- **Clear library:** Removes all history records while leaving downloaded files untouched on disk.

---

## Create and seed torrents

Use the **Upload** screen to turn local files or folders into shareable `.torrent` files and seed them directly:

1. **Choose source:** Pick a single file or a folder.
2. **Optional name:** For folders, you can specify a custom torrent name. For single-file torrents, Kyoko preserves the original filename on disk so piece verification and seeding match cleanly.
3. **Trackers:** Enter one announce URL per line (`udp://`, `http://`, or `https://`).
4. **Web seeds (optional):** Add direct HTTP/HTTPS mirror URLs if you host the files on a web server too.
5. **Comment (optional):** Short release note embedded in the `.torrent` metadata.
6. **Piece length:** Leave on auto (`0`) for recommended sizing, or choose a fixed power-of-two piece size.
7. **Private flag:** Enable for private trackers — instructs BitTorrent clients to disable DHT, PEX, and LPD for that swarm.
8. **Build and seed:** Kyoko hashes pieces (showing a live progress bar on Android), writes the `.torrent` file to `created_torrents/` (Android) or `engine/created/` (Web/Desktop), adds an `UploadRecord` to `uploads.json`, logs an `uploaded` entry in `history.json`, and starts seeding.

Deleting an upload entry cleans up unreferenced `.torrent` manifests without deleting your original files.

---

## RSS auto-downloader

Automate downloads from RSS or Atom feeds containing magnet links or `.torrent` URLs:

1. Turn on **Advanced options** in Settings and open **Downloads → RSS Feeds**.
2. Add a feed URL (`http://` or `https://`), target category, and optional regex filter (for example, `ubuntu.*24\.04.*amd64`).
3. Leave the feed enabled and set `rss_poll_minutes` (default `15`).
4. Click **Poll RSS now** to test immediately.

Safety notes:
- All feed URLs pass through SSRF checks (`ERROR: 100010`–`ERROR: 100016`).
- Duplicate info hashes already seen or queued are skipped.
- Invalid regex patterns are caught and surfaced cleanly (`ERROR: 400009`).

---

## Categories and auto-categorization rules

- **Categories:** Up to `50` custom categories alongside `Default` (normalized and deduplicated case-insensitively).
- **Auto-cat rules:** Up to `100` comma-separated extension rules that automatically tag incoming torrents. Defaults:
  - `mkv,mp4,avi,mov,webm` → `Videos`
  - `iso,dmg,exe,msi,deb,rpm,AppImage` → `Software`
  - `flac,mp3,wav,ogg,m4a` → `Music`

---

## ZIP exports and saving files to device

When accessing Kyoko through a browser (especially on a remote host or Google Colab) or bundling multiple files on Android:

- **Single file:** Downloaded directly when `save_device_zip_mode` is `multi_only` (default) or `never`.
- **Multiple files / folders:** Bundled safely into a ZIP archive when `save_device_zip_mode` is `multi_only` or `always`.
- **Compression:** `store` (default) avoids slow re-compression on media files; choose deflate if bundling text or uncompressed assets.
- **Cleanup:** `auto_cleanup_temp_zips` (default `true`) prunes temporary archives automatically.
- **Safety limits:** Symlinks are skipped, targets must stay inside allowed download roots, and selections above `10,000` files are refused (`ERROR: 400007`).

---

## Encrypted backup vaults (cross-platform)

Kyoko encrypts portable backup vaults (`kyoko-backup.enc.json`) with **AES-256-GCM + Argon2id** (`65,536 KiB`, `t=3`, `p=4`).

### What is saved inside `kyoko-backup.enc.json`

- `version` (`"1.4.0"`) and `exported_at` (Unix timestamp)
- `settings` (full configuration, sanitized on import)
- `history` (transfer history **and bookmarks**, capped at `500` items)
- `uploads` (published torrent metadata records; capped at `300` on Web import, `500` on Android)
- `shortcuts` (Web/Desktop only; ignored safely by Android)

Not included: active queue handles (`queue.json`), search history, daily usage counters, `.torrent` files on disk, downloaded media, and local encryption master keys.

### Exporting and restoring on Web / Desktop

- **Export:** **Settings → Security & Backups → Create encrypted backup** → enter a passphrase (12+ chars) → browser saves `kyoko-backup.enc.json`.
- **Restore:** **Settings → Security & Backups → Restore encrypted backup** → choose `kyoko-backup.enc.json` → enter passphrase → page reloads with restored settings, history, bookmarks, and uploads.

### Exporting and restoring on Android (SAF file-only)

- **Export:** **Settings → Security & Backups → Export encrypted backup** → enter a passphrase (12+ chars; live character counter shown while typing under 12) → tap **Encrypt** → Android's file picker opens defaulting to `kyoko-backup.enc.json`. The passphrase and temporary ciphertext are cleared from memory right after save or cancel.
- **Restore:** **Settings → Security & Backups → Restore encrypted backup** → Android's file picker opens (accepts `application/json`, `text/plain`, or `*/*`, enforcing a strict 1 MB cap) → the dialog displays the selected filename → enter passphrase → tap **Restore**. History and uploads refresh immediately on success. If the passphrase is wrong, the dialog stays open with an inline sanitized error so you can retry without re-picking the file; dismissing clears both vault JSON and passphrase from memory.

### Compatibility guarantees

- **Web/Desktop ↔ Android:** Field names (`size` ↔ `total_bytes`/`total_size`, `save_path` ↔ `job_dir`, `source_path` ↔ `target_path`, `tags` ↔ `note`) and float/integer timestamps normalize automatically in both directions.
- **Legacy PBKDF2 vaults:** Older AES-256-GCM + PBKDF2-HMAC-SHA512 vaults (`100k–500k` iterations) still decrypt.
- **Legacy Android settings-only vaults:** Older Android vaults without a top-level `"settings"` wrapper still restore settings cleanly without clearing existing history or uploads.

---

## Android power, storage, and safety controls

- **Low battery pause (`min_battery_percent`):** When unplugged and battery percentage drops to or below the threshold, active transfers pause automatically (`ERROR: 500006`) and resume once charging or recovered (unless the proxy kill switch keeps them paused).
- **Battery saver throttling (`battery_saver_throttle`):** Automatically reduces engine limits when Android Battery Saver is active.
- **Metered network throttling (`metered_throttle`):** Throttles transfers when connected to metered Wi-Fi or cellular data.
- **Storage card:** Displays used storage in your downloads folder and available free space on the device.
- **Safe executable blocking:** Attempting to open `.apk`, `.exe`, `.sh`, `.js`, `.html`, `.svg`, or files with dangerous magic bytes (`MZ`, `ELF`, `dex\n`, `#!`, disguised ZIPs) directly from Kyoko is blocked (`ERROR: 300022`).
- **VirusTotal hash check:** Off by default. Enable under **Settings → Security & Backups** to add a 1-tap SHA-512 hash lookup in file menus without uploading files.
- **No clipboard vault exposure:** Encrypted backups use SAF exclusively. Only the separate confirmed plain-JSON export touches the clipboard (marked sensitive via `EXTRA_IS_SENSITIVE`).

---

## Browser extension guide

The Manifest V3 extension (`extension/`) pairs with your local Kyoko server (`127.0.0.1` / `localhost`):

1. Start Kyoko locally (`python3 main.py --web` or `--daemon --port 6888`).
2. Open the extension popup and configure the local port.
3. Complete pairing (`/api/ext_pair`) so the extension receives a scoped `kye_` token.
4. Use the popup to add magnets, check queue status, or search public indexers directly.
5. Right-click any `magnet:` or `.torrent` link in a webpage to send it to Kyoko immediately.

Note: scoped `kye_` tokens cannot call master-only endpoints such as backups, global settings reset, or panic wipe (`ERROR: 200005`).

---

## Software updates

- **Web / Desktop:** **Settings → About & Updates → Check for updates** queries GitHub Releases. ZIP installs support **Update & restart** in place while preserving `.venv`, `.kyoko`, and `.env` (verified by URL allowlist and SHA-256 digest).
- **Android:** **Settings → About → Updates** displays the latest 6 releases first with skeleton loading placeholders and loads older releases lazily as you scroll.
- **Google Colab:** In-app updates are disabled (`ERROR: 500005`); re-run the install cell in a new notebook to pull the latest commit.

---

## Normal vs. Advanced mode

Switch on **Advanced options** in **Settings** whenever you want power-user controls:

- **Normal mode** shows everyday folder, queue count, speed cap, theme, notification, bookmark, backup, and core safety settings.
- **Advanced mode** shows schedulers, upload-while-downloading caps, storage/daily quotas, RSS feeds, auto-cat rules, custom search URLs, engine cache/allocation/timeout tuning, proxy/Tor routing, interface binding, DoH, HTTPS-only trackers, LAN access, IP allowlist, ephemeral mode, blocked extension list, rate limits, and developer diagnostics.

---

## Complete settings reference

Defaults reflect `app/core/config.py` (Web/Desktop). Restart-required engine settings trigger a clean session restart automatically when changed.

### General

| Setting | Mode | Default | Values | Description |
| --- | --- | --- | --- | --- |
| `default_sort` | Normal | `added_desc` | `added_desc`, `name_asc`, `progress_desc`, `speed_desc` | Default Workstation queue sort order |
| `time_format` | Normal | `12h` | `12h`, `24h` | Clock format for timestamps |
| `keep_running_in_background` | Normal | `true` | boolean | Keep transfers alive when closing the desktop window or backgrounding Android |
| `clear_workstation_on_complete` | Advanced | `false` | boolean | Automatically clear finished transfers from the active Workstation list |
| `ext_landing_page` | Advanced | `/` | `/`, `/workstation` | Route opened by the browser extension shortcut |
| `regex_search_default` | Advanced | `false` | boolean | Enable regex mode by default in Torrent Search |
| `auto_search_as_you_type` | Advanced | `false` | boolean | Submit search queries automatically while typing (Web/Desktop) |
| `min_seeders_default` | Advanced | `0` | integer ≥ `0` | Default minimum seeder filter in search |
| `search_source_default` | Advanced | `all` | `all` or source key | Default indexer selection in search |
| `custom_search_urls` | Advanced | `[]` | list (max `100`) | Saved custom search endpoints (`id`, `name`, `url`) |
| `developer_mode` | Advanced | `false` | boolean | Show raw API diagnostics and verbose metrics (Web/Desktop) |

### Appearance

| Setting | Mode | Default | Values | Description |
| --- | --- | --- | --- | --- |
| `theme` | Normal | `system` | `system`, `light`, `dark` | Interface color theme |
| `ui_font` | Normal | `editorial` | `editorial`, `sans`, `serif`, `system` | Font pairing across headings and body text |
| `card_detail_level` | Normal | `balanced` | `minimal`, `balanced`, `detailed` | Density of metadata shown on transfer cards |
| `show_saved_path_on_cards` | Advanced | `false` | boolean | Show destination folder path on each transfer card |
| `show_save_to_device_btn` | Advanced | `auto` | `auto`, `always`, `never` | Control browser **Save to Device** button visibility |
| `haptics_enabled` | Normal | `true` | boolean | Android only: enable haptic feedback on interactive controls |

### Downloads and queue

| Setting | Mode | Default | Values | Description |
| --- | --- | --- | --- | --- |
| `download_dir` | Normal | `~/Downloads/KYOKO` | path string | Destination directory for downloads (restarts engine when changed) |
| `max_parallel` | Normal | `4` | integer ≥ `1` | Maximum concurrent active downloads |
| `sequential` | Normal | `false` | boolean | Download pieces sequentially by default |
| `first_last_piece` | Normal | `false` | boolean | Prioritize first and last pieces of files for early preview |
| `start_paused` | Normal | `false` | boolean | Add newly submitted torrents paused for file selection |
| `seed_downloads` | Normal | `false` | boolean | Continue seeding automatically after completion |
| `seed_ratio` | Normal | `0.0` | float (`0.0` = unlimited) | Stop seeding once uploaded/downloaded ratio reaches this value |
| `seed_time` | Normal | `360` | minutes (`0` = unlimited) | Stop seeding after this duration (minutes) |
| `categories` | Normal | `['Default']` | list (max `50`) | Custom category labels |
| `auto_cat_rules` | Advanced | Videos / Software / Music | list (max `100`) | Extension-to-category rules (`ext`, `category`) |
| `rss_feeds` | Advanced | `[]` | list (max `100`) | RSS feed definitions (`id`, `url`, `category`, `filter_regex`, `enabled`) |
| `rss_poll_minutes` | Advanced | `15` | integer minutes | Polling interval for enabled RSS feeds |
| `dedupe_downloads` | Advanced | `true` | boolean | Skip duplicate magnets matching an existing queue info hash |
| `auto_drive` | Advanced | `false` | boolean | Google Colab only: copy finished files to mounted Google Drive |
| `save_device_zip_mode` | Advanced | `multi_only` | `multi_only`, `always`, `never` | ZIP bundling rule for browser downloads |
| `zip_compression_level` | Advanced | `store` | `store`, deflate | ZIP compression level for multi-file bundles |
| `auto_cleanup_temp_zips` | Advanced | `true` | boolean | Delete temporary ZIP exports automatically |

### Speed limits, scheduler, and battery

| Setting | Mode | Default | Values | Description |
| --- | --- | --- | --- | --- |
| `dl_limit` | Normal | `0` | `0` or `<n>K`/`<n>M` | Global download cap (`0` = unlimited) |
| `ul_limit` | Normal | `0` | `0` or `<n>K`/`<n>M` | Global upload cap (`0` = unlimited) |
| `dl_ul_limit` | Advanced | `64K` | `0` or `<n>K`/`<n>M` | Upload rate cap while actively downloading |
| `max_storage_limit` | Advanced | `0` | `0` or `<n>M`/`<n>G`/`<n>T` | Ceiling on stored download volume (`0` = unlimited, max 100 TB) |
| `daily_data_limit` | Advanced | `0` | `0` or `<n>M`/`<n>G`/`<n>T` | Daily transfer quota (`0` = unlimited) |
| `alt_speed_enabled` | Normal | `false` | boolean | Activate alternative speed caps immediately (shortcut `a`) |
| `alt_dl_limit` | Normal | `2M` | `0` or `<n>K`/`<n>M` | Download limit while Alternative Speed is active |
| `alt_ul_limit` | Normal | `512K` | `0` or `<n>K`/`<n>M` | Upload limit while Alternative Speed is active |
| `alt_schedule_enabled` | Advanced | `false` | boolean | Automatically enable Alternative Speed on a daily schedule |
| `alt_schedule_start` | Advanced | `09:00` | `HH:MM` (24h) | Schedule start time |
| `alt_schedule_end` | Advanced | `23:00` | `HH:MM` (24h) | Schedule end time |
| `min_battery_percent` | Normal | `0` | `0`–`100` | Pause transfers when unplugged at or below this percentage (`0` = off) |
| `battery_saver_on_battery` | Advanced | `false` | boolean | Web/Desktop battery saver throttling toggle |
| `battery_saver_throttle` | Normal | `true` (Android) | boolean | Android: reduce limits when OS Battery Saver is enabled |
| `metered_throttle` | Normal | `true` (Android) | boolean | Android: reduce limits on metered Wi-Fi or cellular data |

### Engine internals

| Setting | Mode | Default | Values | Description |
| --- | --- | --- | --- | --- |
| `engine_backend` | Normal | `libtorrent` | `libtorrent`, `aria2` | Primary backend on Web/Desktop (Android always uses `librqbit`) |
| `torrent_engine_mode` | Advanced | `auto` | `auto` / explicit | Auto-select backend with fallback or force mode |
| `disk_cache_mb` | Advanced | `64` | integer MB | In-memory disk read/write cache size |
| `file_allocation` | Advanced | `trunc` | `trunc`, `prealloc`, `falloc`, `none` | How files are allocated on disk before pieces finish |
| `bt_max_open_files` | Advanced | `256` | integer | Maximum open file descriptors kept by engine |
| `bt_metadata_timeout` | Advanced | `90` | seconds | Timeout waiting for magnet link metadata |
| `auto_refresh_trackers` | Normal | `true` | boolean | Periodically inject healthy public trackers into public torrents |
| `announce_to_all_trackers` | Advanced | `true` | boolean | Announce across all tracker tiers simultaneously |
| `optimize_concurrent_downloads` | Advanced | `true` | boolean | Dynamically tune active download slots |
| `auto_recheck_missing` | Advanced | `true` | boolean | Periodically scan active transfers for deleted files and trigger recheck |
| `save_metadata` | Advanced | `true` | boolean | Save resolved `.torrent` metadata files alongside downloads |
| `check_integrity` | Advanced | `false` | boolean | Re-verify piece hashes upon completion |
| `allow_overwrite` | Advanced | `true` | boolean | Overwrite existing destination files on re-download |
| `max_connections_per_server` | Advanced | `16` | integer | Connection count for `aria2c` fallback |
| `split_count` | Advanced | `16` | integer | HTTP/download segmentation for `aria2c` fallback |
| `min_split_size` | Advanced | `1M` | size string | Minimum split chunk size for `aria2c` fallback |
| `piece_retry_wait` | Advanced | `2` | seconds | Backoff delay before retrying failed pieces |
| `max_tries` | Advanced | `8` | integer | Retry attempts before erroring |
| `connect_timeout` | Advanced | `15` | seconds | Outbound TCP/HTTP connection timeout |
| `tracker_timeout` | Advanced | `15` | seconds | Tracker announce request timeout |
| `bt_request_peer_speed_limit` | Advanced | `auto` | `auto` or rate | Threshold for requesting more peers |
| `reuse_uri` | Advanced | `true` | boolean | Reuse HTTP connections across requests |
| `user_agent` | Advanced | `KYOKO/2.0` | string | HTTP user agent for metadata/tracker requests |

### Network and LAN

| Setting | Mode | Default | Values | Description |
| --- | --- | --- | --- | --- |
| `bt_port` | Normal | `6881` | `1`–`65535` | Incoming TCP/UDP BitTorrent listening port (restarts engine) |
| `max_peers` | Normal | `auto` | `auto` or integer | Maximum connected peers per torrent |
| `enable_dht` | Normal | `true` | boolean | Enable IPv4 Distributed Hash Table (restarts engine) |
| `enable_dht6` | Normal | `true` | boolean | Enable IPv6 Distributed Hash Table (restarts engine) |
| `enable_pex` | Normal | `true` | boolean | Enable Peer Exchange |
| `enable_lpd` | Advanced | `true` | boolean | Enable Local Peer Discovery on LAN (restarts engine) |
| `enable_upnp` | Normal | `true` | boolean | Automatic router port forwarding via UPnP (restarts engine) |
| `enable_natpmp` | Normal | `true` | boolean | Automatic router port forwarding via NAT-PMP |
| `require_crypto` | Normal | `false` | boolean | Require encrypted peer protocol connections |
| `proxy_url` | Advanced | `""` | proxy URL | HTTP/HTTPS/SOCKS4/SOCKS5 proxy URL (restarts engine) |
| `net_interface` | Advanced | `""` | interface name | Bind BitTorrent traffic to a specific interface (`wg0`, `tun0`, etc.) |
| `peer_exchange_interval` | Advanced | `60` | seconds | Interval between PEX updates |
| `webtorrent_enabled` | Advanced | `false` | boolean | Enable optional WebTorrent bridge (Web/Extension) |
| `lan_enabled` | Advanced | `false` | boolean | Expose Web/Desktop HTTP server to local LAN |
| `lan_tls` | Advanced | `false` | boolean | Require TLS when LAN mode is enabled |
| `lan_port` | Advanced | `6888` | `1`–`65535` | Listening port when LAN mode is active |
| `lan_allowed_ips` | Advanced | `""` | comma-separated IPs/CIDRs | Optional allowlist restricting LAN clients |

### Notifications

| Setting | Mode | Default | Values | Description |
| --- | --- | --- | --- | --- |
| `notify_on_complete` | Normal | `true` | boolean | Alert when a download completes |
| `notify_on_error` | Normal | `true` | boolean | Alert when a transfer encounters an error |
| `notify_on_upload` | Normal | `true` | boolean | Alert when a torrent creation/upload completes |
| `notify_toasts` | Normal | `true` | boolean | Show transient in-app toast banners |
| `notify_browser_desktop` | Normal | `false` | boolean | Send OS / browser desktop notifications |
| `notify_sound` | Normal | `false` | boolean | Play an audio chime on alert events |
| `notify_custom_sound_name` / `notify_custom_sound_b64` | Advanced | `""` | filename / base64 | Custom notification audio clip (Web/Desktop) |
| `notify_badge` | Advanced | `false` | boolean | Display active transfer count badge |

### Privacy and security

| Setting | Mode | Default | Values | Description |
| --- | --- | --- | --- | --- |
| `safe_search` | Normal | `false` | boolean | Hide inappropriate results and malware lures in search |
| `security_protection_level` | Normal | `normal` | `off`, `normal`, `strict` | Malware scanning and download hardening level |
| `malware_guard` | Normal | `true` | boolean | Flag suspicious extensions and disguised executables |
| `malware_magic_scan` | Normal | `true` | boolean | Inspect leading file bytes against executable signatures |
| `blocked_extensions` | Advanced | `.exe,.bat,.cmd,.scr,.vbs,.ps1,.msi,.com,.pif` | comma-separated list | Extensions flagged by Malware Guard (Web/Desktop) |
| `auto_sha512_verify` | Advanced | `true` | boolean | Compute SHA-512 checksums on completed downloads |
| `anonymous_mode` | Normal | `false` | boolean | Minimize client metadata sent to swarms (restarts engine) |
| `privacy_mask_ip` | Normal | `false` | boolean | Mask IP addresses in UI and exported logs (restarts engine) |
| `privacy_kill_switch` | Normal | `false` | boolean | Pause transfers if proxy/VPN interface drops (restarts engine) |
| `tor_socks5_proxy` | Advanced | `""` | SOCKS5 URL | Fallback Tor endpoint (`socks5h://127.0.0.1:9050`) |
| `disable_dht_anon` | Advanced | `true` | boolean | Disable DHT/DHT6 while Anonymous mode is active |
| `disable_lpd_pex_anon` | Advanced | `true` | boolean | Disable LPD/PEX while Anonymous mode is active |
| `strip_peer_agent` | Advanced | `true` | boolean | Strip version strings from BitTorrent peer user-agent |
| `doh_enabled` | Advanced | `false` | boolean | Resolve search/indexer hostnames via DNS-over-HTTPS |
| `https_trackers_only` | Advanced | `false` | boolean | Restrict announces to HTTPS tracker URLs |
| `allow_lan_indexers` | Advanced | `false` | boolean | Allow custom search/RSS endpoints on private LAN IPs |
| `allow_loopback_indexers` | Advanced | `false` | boolean | Allow custom search/RSS endpoints on `localhost`/`127.0.0.1` |
| `ip_blocklist_enabled` | Advanced | `false` | boolean | Enable IP blocklist filtering |
| `ephemeral_mode` | Advanced | `false` | boolean | Avoid saving search history and persistent queue/history updates |
| `strict_origin_guard` | Advanced | `true` | boolean | Enforce strict `Origin` header validation on local API |
| `csp_strict` | Advanced | `true` | boolean | Enable nonce-based Content Security Policy headers |
| `rsa_sign_responses` | Advanced | `true` | boolean | Sign sensitive Web/Desktop API responses with RSA-2048 |
| `search_rate_limit` | Advanced | `1000` | integer | Per-window search request ceiling (Web/Desktop) |
| `api_rate_limit` | Advanced | `5000` | integer | Per-window HTTP API request ceiling (Web/Desktop) |
| `e2ee_backup_enabled` | Advanced | `true` | boolean | Enable passphrase-encrypted vault export/import |
| `security_audit_enabled` | Advanced | `true` | boolean | Record local security events in `security.log` |

### Updates, shortcuts, and Danger Zone

- **`auto_update_check` (`true`):** Check GitHub Releases automatically on startup/open.
- **`auto_update_install` (`false`):** Never install updates silently unless explicitly enabled.
- **View logs:** Inspect recent sanitized diagnostic messages.
- **Reset settings:** Restore factory defaults without deleting downloads or Library records.
- **Clear downloaded files:** Permanently remove files inside `download_dir` (requires typing `DELETE`).
- **Delete all data:** Clear history, bookmarks, search history, uploads metadata, temp ZIPs, and created torrent manifests (requires typing `DELETE`).
- **Wipe local traces (Panic wipe):** Stop transfers and erase queue state, history, bookmarks, searches, uploads metadata, caches, UI prefs, and logs (requires typing `WIPE`).

---

## Keyboard shortcuts reference

Defaults stored in `shortcuts.json` (Web/Desktop):

| Key ID | Default | Action |
| --- | --- | --- |
| `focus_search` | `/` | Focus the queue filter box |
| `command_palette` | `ctrl+k` | Open quick command palette |
| `open_torrent_search` | `ctrl+shift+f` | Open Torrent Search modal |
| `add_torrent` | `n` | Open Add transfer dialog |
| `toggle_alt_speed` | `a` | Toggle Alternative Speed caps |
| `toggle_theme` | `t` | Switch light / dark theme |
| `select_all` | `ctrl+a` | Select all visible queue/library rows |
| `go_home` | `g h` | Navigate to Home (`/`) |
| `go_hub` | `g d` | Navigate to Workstation (`/workstation`) |
| `go_upload` | `g u` | Navigate to Upload (`/upload`) |
| `go_history` | `g y` | Navigate to Library (`/history`) |
| `go_settings` | `g s` | Navigate to Settings (`/settings`) |
| `go_help` | `g ?` | Navigate to Docs / Help (`/docs`) |
| `close_modal` | `escape` | Close active modal, sheet, or drawer |

To reset customized bindings, click **Reset shortcuts** in Settings (or invoke API action `reset_shortcuts`).

---

## Recommended configuration presets

### Everyday home desktop

- `security_protection_level`: `"normal"`, `malware_guard`: `true`, `malware_magic_scan`: `true`
- `max_parallel`: `4`, `dl_limit`: `"0"`, `ul_limit`: `"0"`
- `auto_refresh_trackers`: `true`, `enable_dht`: `true`, `enable_pex`: `true`, `enable_upnp`: `true`
- `seed_ratio`: `1.0`, `seed_downloads`: `true` (if you want to give back to public swarms)

### Video streaming / previewing

- `sequential`: `true`
- `first_last_piece`: `true`
- `zip_compression_level`: `"store"`
- Start media files with `start_paused: true` when downloading multi-episode packs so you can prioritize episode 1 first.

### Android mobile / battery-friendly

- `min_battery_percent`: `20`
- `battery_saver_throttle`: `true`, `metered_throttle`: `true`
- `max_parallel`: `2`
- `seed_downloads`: `false` (or short `seed_time`)
- `security_protection_level`: `"normal"`, opt into **VirusTotal hash check** if desired.

### Privacy / Tor / VPN

- `anonymous_mode`: `true`, `privacy_mask_ip`: `true`, `privacy_kill_switch`: `true`
- `disable_dht_anon`: `true`, `disable_lpd_pex_anon`: `true`, `strip_peer_agent`: `true`
- `require_crypto`: `true`, `doh_enabled`: `true`, `https_trackers_only`: `true`
- `tor_socks5_proxy`: `"socks5h://127.0.0.1:9050"` (or VPN proxy in `proxy_url` / interface in `net_interface`)

### Private tracker member

- `enable_dht`: `false`, `enable_dht6`: `false`, `enable_pex`: `false`, `enable_lpd`: `false`
- `auto_refresh_trackers`: `false`
- `seed_downloads`: `true`, `seed_ratio`: `0.0` (or tracker minimum), `seed_time`: `0` (or tracker requirement)
- `dedupe_downloads`: `true`

---

## Android Settings screen map

If you are using the Android app, settings are organized into six sub-pages plus one global toggle:

| Settings tile | What lives inside |
| --- | --- |
| **Appearance** | Theme (`System`, `Light`, `Dark`), font preset (`Editorial`, `Sans`, `Serif`, `System`), card detail level, saved-path visibility, time format (`12h`/`24h`), haptics toggle |
| **Downloads & Queue** | Download folder picker (SAF / All files access), storage usage card, max parallel transfers, start paused, sequential, first/last piece, auto-recheck missing, seed downloads, seed ratio, seed time, categories, auto-categorization rules, RSS feeds & polling interval, Poll RSS now, ZIP mode & compression |
| **Network & Power** | Global download/upload caps, Alternative Speed toggle/limits/schedule, BitTorrent listening port, max peers, DHT/DHT6/PEX/LPD/UPnP/NAT-PMP, require crypto, proxy URL, Tor SOCKS5 proxy, anonymous mode, IP masking, kill switch, DoH, HTTPS-only trackers, low battery pause threshold, battery saver throttling, metered network throttling |
| **Notifications** | Complete/error/upload alerts, notification permission button (Android 13+), in-app toast toggle, sound toggle |
| **Security & Backups** | Safe Search, Security protection level (`Off`, `Normal`, `Strict`), Deep file check (magic-byte scan), VirusTotal hash check (opt-in), Ephemeral mode, Skip duplicates, **Export encrypted backup** (SAF), **Restore encrypted backup** (SAF), **Copy settings JSON** (unencrypted warning dialog), **View logs**, **Danger Zone** (Reset settings, Clear downloaded files, Delete all data, Wipe local traces) |
| **About** | App version (`1.4.0`), Software Updates (lazy-loaded 6 releases + infinite scroll), Privacy Policy, Terms, Security Notes, Help & GitHub links |
| **Advanced options** (toggle on root page) | Shows a confirmation dialog before enabling extra queue, proxy, port, and torrent creation controls (piece size, custom trackers, private tracker flag) |

---

## Understanding file priorities, piece sizes, and ratios

### File priorities

When downloading a multi-file torrent (for example, an ISO archive with documentation, checksums, and extra mirrors):

- **Skip:** Kyoko does not request pieces belonging exclusively to this file (note that boundary pieces shared with a wanted file may still download partially to verify the shared piece hash).
- **Low:** Downloaded after `Normal` and `High` files once bandwidth is free.
- **Normal (default):** Standard scheduling priority.
- **High:** Requested before `Normal` and `Low` files (useful for subtitles, readme files, or episode 1).

### Piece length when creating `.torrent` files

Leaving piece length on auto (`0`) picks a balanced size automatically. If choosing manually:

| Total content size | Typical piece size | Trade-off |
| --- | --- | --- |
| Under `50 MB` | `32 KB` – `128 KB` | Small `.torrent` file, quick piece verification |
| `50 MB` – `500 MB` | `256 KB` – `512 KB` | Good balance of overhead and swarming |
| `500 MB` – `4 GB` | `1 MB` – `2 MB` | Keeps `.torrent` metadata compact |
| Over `4 GB` | `4 MB` – `8 MB` | Prevents bloated `.torrent` metadata on large folders |

Too small a piece size creates a huge `.torrent` file; too large delays piece verification and early playback.

### Share ratio and seeding time

- **Ratio `0.0`:** No ratio limit (keeps seeding unless `seed_time` stops it or `seed_downloads` is off).
- **Ratio `1.0`:** Uploads as many bytes as you downloaded before stopping.
- **Ratio `2.0`:** Uploads twice what you downloaded (common courtesy target on public releases).
- **`seed_time` (`360` default):** Minutes to seed after completion (`0` = no time limit). Whichever limit is hit first stops seeding on that transfer.

---

## Built-in search indexers and custom endpoint formats

### Built-in indexers

| Key | Display name | Notes |
| --- | --- | --- |
| `all` | All sources | Merges, deduplicates, and ranks results across healthy indexers |
| `apibay` | APIBay | JSON API (`apibay.org`) |
| `knaben` | Knaben | Multi-indexer JSON API (`api.knaben.org`) |
| `torrentscsv` | Torrents-CSV | Open CSV-backed torrent search (`torrents-csv.com`) |
| `archive` | Internet Archive | Public-domain media, software, books (`archive.org`) |
| `yts` | YTS | Movie releases with mirror fallback (`yts.lt`, `yts.am`, `yts.bz`, `yts.mx`) |
| `solidtorrents` | SolidTorrents | General torrent index (`solidtorrents.to`) |
| `nyaa` | Nyaa | Anime and East Asian releases (`nyaa.si`, `nyaa.land`) |
| `eztv` | EZTV | Television releases (`eztvx.to`, `eztv.re`) |
| `linuxtracker` | LinuxTracker | Linux distributions and open-source ISOs (`linuxtracker.org`) |

### Custom search source formats

When adding a custom search URL under **Settings → General → Custom search URLs** (or via `search_custom_url`), Kyoko supports:

- **RSS / Atom XML feeds:** Extracts `<item>` / `<entry>` titles, magnet links or `.torrent` links, sizes, and seeder counts when present.
- **JSON APIs:** Parses standard torrent search JSON structures (such as YTS-style `api/v2/list_movies.json` or magnet lists).
- **HTML listing pages:** Scans anchor tags for `magnet:?xt=...` links and visible titles.

All custom URLs must use `http://` or `https://` and pass SSRF checks (turn on `allow_lan_indexers` or `allow_loopback_indexers` only for trusted self-hosted indexers).

---

## Complete Web/Desktop API action reference

All actions below are dispatched by `app/engine/dispatch.py` on authenticated `POST /api` requests:

### Queue and transfer actions

| Action | Description |
| --- | --- |
| `resume` | Resume a paused transfer |
| `remove` | Remove a transfer (optionally delete files) |
| `pause_all` | Pause all active/queued transfers |
| `resume_all` | Resume all paused transfers |
| `clear_finished` | Remove completed entries from Workstation queue |
| `bulk_action` | Apply pause/resume/remove/category actions to multiple job IDs |
| `move_job` | Move a transfer up/down in queue order |
| `force_start` | Start a queued transfer ignoring `max_parallel` |
| `recheck` | Re-verify piece hashes against disk |
| `force_reannounce` | Request fresh peer lists from trackers |
| `toggle_super_seeding` | Toggle super-seeding mode on a transfer |
| `toggle_job_seed` | Enable or disable seeding for a transfer |
| `toggle_job_sequential` | Toggle sequential piece download on one transfer |
| `rename` | Change a transfer's display name |
| `move_location` | Move a transfer's files to another folder |

### Limits, metadata, and inspection

| Action | Description |
| --- | --- |
| `set_parallel` | Change `max_parallel` |
| `set_speed_limit` | Change global download limit (`dl_limit`) |
| `set_ul_limit` | Change global upload limit (`ul_limit`) |
| `toggle_alt_speed` | Toggle Alternative Speed caps |
| `set_sequential` | Toggle default sequential mode |
| `set_job_limits` | Set per-transfer download/upload limits |
| `set_job_meta` | Update per-transfer category/tags/metadata |
| `set_share_limits` | Set per-transfer `seed_ratio` / `seed_time` |
| `select_files` | Apply per-file priority selections |
| `add_trackers` | Append custom tracker URLs to a transfer |
| `get_details` | Fetch full General/Peers/Trackers/Files payload |
| `engine_stats` | Fetch aggregate throughput, memory, and session metrics |

### Search, RSS, and bookmarks

| Action | Description |
| --- | --- |
| `search` | Run smart torrent search across built-in/custom sources |
| `search_custom_url` | Query one custom endpoint directly (optionally saving it) |
| `add_custom_search` | Save a custom search endpoint |
| `remove_custom_search` | Delete a custom search endpoint |
| `get_search_history` | List saved search queries |
| `add_search_history` | Record a search query (skipped in Ephemeral mode) |
| `delete_search_history` | Delete one saved search query |
| `clear_search_history` | Clear saved search queries |
| `bookmark_torrent` | Toggle a bookmark inside `history.json` (`status: "bookmarked"`) |
| `add_rss` | Add an RSS feed subscription |
| `remove_rss` | Delete an RSS feed subscription |
| `poll_rss` | Trigger immediate RSS feed polling |

### Library, uploads, and file tools

| Action | Description |
| --- | --- |
| `get_history` | Query history and bookmarks with search, category, status, sort, and pagination |
| `get_history_details` | Inspect details and disk presence for a history entry |
| `rename_history` | Rename a history or bookmark entry |
| `delete_history` | Delete one history entry |
| `bulk_delete_history` | Delete multiple history entries |
| `delete_history_range` | Delete entries within a time range |
| `clear_history` | Clear all history records |
| `toggle_history_seed` | Start or stop seeding a completed history entry |
| `create_torrent` | Build a `.torrent` manifest from local files/folders |
| `get_uploads` | List published upload records |
| `get_upload_details` | Inspect details for one upload record |
| `toggle_upload_seed` | Start or stop seeding a published upload |
| `rename_upload` | Rename an upload record |
| `delete_upload` | Delete one upload record |
| `bulk_delete_uploads` | Delete multiple upload records |
| `browse_dir` | Browse allowed local directories |
| `create_dir` | Create a subfolder inside allowed roots |
| `open_in_folder` | Reveal a download in the OS file manager |
| `prepare_zip` / `consume_zip_ready` | Prepare and consume a browser ZIP export |
| `zip_items` | Bundle selected paths safely into a ZIP |
| `scan_item` | Run Malware Guard + magic-byte scan + SHA-512 hash |

### Settings, backups, security, updates, and Colab

| Action | Description |
| --- | --- |
| `update_settings` | Validate, encrypt, save, and apply settings |
| `reset_settings` | Reset settings to factory defaults |
| `export_settings` / `import_settings` | Unencrypted plain JSON settings export/import |
| `export_backup` / `import_backup` | RSA-signed backup bundle export/import (includes `search_history`) |
| `export_e2ee_backup` / `import_e2ee_backup` | AES-256-GCM + Argon2id cross-platform encrypted vault |
| `get_shortcuts` / `save_shortcuts` / `reset_shortcuts` | Manage keyboard shortcut bindings |
| `get_logs` | Read recent redacted diagnostic logs |
| `clear_downloaded_files` | Delete files inside `download_dir` |
| `delete_all_user_data` | Erase history, searches, uploads metadata, temp archives |
| `panic_wipe` | Erase history, bookmarks, searches, uploads, queue, fastresume, caches, and logs |
| `check_update` / `apply_update` / `update_progress` | Check, verify, and apply updates |
| `set_auto_drive` / `mount_drive` / `sync_drive` / `sync_all_drive` | Google Colab Drive integration |

---

## Everyday feature FAQ

**Where did my bookmarks go after closing the tab or restarting Kyoko?**
Bookmarks are persisted inside `history.json` (`status: "bookmarked"`), encrypted at rest. Open **Library → Bookmarks** (they are intentionally hidden from the **All** tab so history stays focused on transfers).

**If I export a backup on Android and import it on Windows, will my bookmarks keep their size and source label?**
Yes. Both platforms normalize field names (`total_bytes` ↔ `size`, `job_dir` ↔ `save_path`, `note` ↔ `tags`, `target_path` ↔ `source_path`) and timestamp types automatically.

**Will restoring a backup overwrite my downloaded media files?**
No. Backups contain only metadata (settings, history/bookmarks, upload records, and shortcuts on Web/Desktop). Existing media files on disk are never deleted or modified by a vault restore.

**Why does my uploaded torrent still need the original file on disk?**
Seeding serves pieces directly from your source file/folder. Moving or deleting the source stops seeding until the file is restored or re-checked.

**Can I run both the Web UI and Terminal TUI at the same time?**
Yes. Running `python3 main.py` launches the Rich TUI in the terminal while serving the local HTTP UI on `http://127.0.0.1:6888/` simultaneously.

**What does "Ephemeral mode" change on daily use?**
When `ephemeral_mode` is enabled, Kyoko skips persisting new search queries and skips saving ongoing queue/history updates to disk. It does not erase data saved before you turned it on — use **Delete all data** or **Panic wipe** for that.

**What is the difference between `export_backup` (signed) and `export_e2ee_backup` (encrypted)?**
`export_backup` is signed with your local RSA-2048 key (proves authenticity on Web/Desktop) and includes `search_history`, but it is **not** encrypted with a passphrase. `export_e2ee_backup` (`kyoko-backup.enc.json`) is encrypted end-to-end with AES-256-GCM + Argon2id, works across Web, Desktop, and Android, and is the recommended format for storing backups anywhere.

**How do I see only completed items vs bookmarks on Library?**
Use the status filter tabs at the top of **Library**: **All** shows transfer history (complete, seeding, failed, removed, uploaded) without bookmarks; **Bookmarks** shows saved search results only.

**Why does **Look for it** only appear on empty search results?**
It is a fallback when torrent indexers return zero matches, letting you check regular web search without leaving Kyoko prematurely.

**Can I adjust the speed limits temporarily without forgetting my normal caps?**
Yes. Configure `alt_dl_limit` and `alt_ul_limit`, then toggle **Alternative Speed** (shortcut `a` on Web/Desktop) whenever you want to temporarily throttle traffic during video calls or gaming.

**Why does the Files tab hide the Apply and Zip buttons sometimes?**
When files have been moved or deleted from disk outside Kyoko, the Files tab disables actions that would fail and shows a status note so you can recheck or clean up the entry.

**Does renaming a history entry rename my file on disk?**
No. Renaming in Library or Workstation changes only the display label inside Kyoko so existing seeding paths and OS file references never break.

**What happens when `seed_ratio` and `seed_time` are both set?**
Whichever limit is reached first stops seeding for that transfer. Set either value to `0` to disable that specific condition.

**Why are some settings grayed out or hidden until I enable Advanced options?**
Normal mode intentionally exposes only the everyday settings most users need. Toggle **Advanced options** in Settings at any time to reveal scheduler, proxy, port, RSS, LAN, and engine parameters.

---

## Data object schemas inside backups and config

Developers and power users inspecting decrypted backups or writing automation against the local API can expect these schemas.

### `E2eeBackupBundle` (decrypted inner JSON)

| Field | Type | Present on | Notes |
| --- | --- | --- | --- |
| `version` | string | All | `"1.4.0"` |
| `exported_at` | integer or float | All | Unix timestamp in seconds |
| `settings` | object | All | Full `AppSettings` dict (sanitized on import) |
| `history` | array of objects | All | Transfer history and bookmarks (`status: "bookmarked"`), capped at `500` |
| `uploads` | array of objects | All | Published upload metadata records |
| `shortcuts` | object | Web/Desktop | Keymap bindings (`shortcuts.json`); ignored on Android |

### `HistoryItem` (Android & Web/Desktop union)

| Field | Android name | Web/Desktop name | Type | Description |
| --- | --- | --- | --- | --- |
| Identifier | `id` | `id` | string | Unique record ID (`bm_...` for bookmarks, `up_...` for uploads) |
| Title | `name` | `name` | string | Display name |
| Category | `category` | `category` | string | Category label (`Default`, `Videos`, `Software`, `Music`, `Uploads`, etc.) |
| Status | `status` | `status` | string | `complete`, `seeding`, `error`, `removed`, `uploaded`, or `bookmarked` |
| Total size | `total_bytes` | `size` (+ `size_h`) | integer | Total payload size in bytes |
| Done size | `done_bytes` | — | integer | Downloaded bytes (filled automatically on Web → Android for finished items) |
| Info hash | `info_hash` | `info_hash` | string | 40-char (v1) or 64-char (v2) info hash |
| Magnet URI | `magnet` | `magnet` / `source_uri` | string | Magnet link for re-adding |
| Folder path | `job_dir` | `save_path` | string | Destination folder path (sanitized on Web import) |
| Added time | `added_at` | `added_at` / `ts` | number | Unix timestamp (int on Android, float on Web) |
| Finished time | `finished_at` | `finished_at` / `ts` | number | Completion/bookmark timestamp |
| Note / tags | `note` | `tags` (array) | string / array | Source label (for example, bookmark source `"Nyaa"`) |

### `UploadRecord` (Android & Web/Desktop union)

| Field | Android name | Web/Desktop name | Type | Description |
| --- | --- | --- | --- | --- |
| Identifier | `id` | `id` | string | Unique upload ID (`up_...`) |
| Name | `name` | `name` | string | Torrent display name |
| Info hash | `info_hash` | `info_hash` | string | Generated torrent info hash |
| Magnet URI | `magnet` | `magnet` | string | Canonical magnet URI |
| Manifest path | `torrent_path` | `torrent_path` | string | Saved `.torrent` path (validated/stripped on Web import if unsafe) |
| Source path | `target_path` | `source_path` | string | Original local file/folder path |
| Total size | `total_size` | `size` (+ `size_h`) | integer | Total payload size in bytes |
| Piece info | `piece_length`, `piece_count`, `file_count` | optional | integer | Torrent piece layout metadata |
| File list | `files` | optional | array of strings | Relative paths inside torrent |
| Trackers | `trackers` | optional | array of strings | Announce URLs embedded in manifest |
| Comment | `comment` | optional | string | Optional release comment |
| Private flag | `private` | `private` | boolean | Whether DHT/PEX/LPD are disabled for the torrent |
| Created time | `created_at` | `created_at` | number | Unix timestamp |
| Job ID | `job_id` | optional | string | Active seeding job ID if currently seeding |

### `RssFeed`

```json
{
  "id": "rss_a1b2c3d4",
  "url": "https://example.org/releases.rss",
  "category": "Software",
  "filter_regex": "ubuntu.*24\\.04.*amd64",
  "enabled": true
}
```

### `CustomSearchSource`

```json
{
  "id": "src_1234abcd",
  "name": "My Indexer",
  "url": "https://example.org/search?q={query}"
}
```

### `AutoCatRule`

```json
{
  "ext": "mkv,mp4,avi,mov,webm",
  "category": "Videos"
}
```

---

## RSS regex filter examples

Regex filters match against entry titles (case-insensitive depending on pattern). Test simple patterns before combining alternatives:

| Goal | Example `filter_regex` |
| --- | --- |
| Only Ubuntu 24.04 amd64 ISO | `ubuntu.*24\.04.*amd64` |
| Only 1080p releases | `\b1080p\b` |
| Either 1080p or 2160p | `\b(1080p\|2160p\|4k)\b` |
| Specific TV show season 2 | `show\.name.*s02e\d{2}` |
| Exclude `sample` or `cam` using negative lookahead | `^(?!.*(sample\|cam)).*1080p` |
| Only FLAC audio albums | `\bflac\b` |
| Only `.iso` or `.img` images | `\.(iso\|img)$` |

Remember to escape literal dots (`\.`) so `.` does not match arbitrary characters.

---

## Auto-categorization rule examples

Add custom rules under **Settings → Downloads → Auto-categorization rules** (Advanced mode):

| Extensions (`ext`) | Category |
| --- | --- |
| `pdf,epub,mobi,azw3,cbz,cbr` | `Books` |
| `mkv,mp4,avi,mov,webm` | `Videos` (default) |
| `iso,dmg,exe,msi,deb,rpm,AppImage` | `Software` (default) |
| `flac,mp3,wav,ogg,m4a` | `Music` (default) |
| `zip,7z,tar,gz,xz,rar` | `Archives` |
| `srt,ass,vtt,sub` | `Subtitles` |

Rules are evaluated against torrent file extensions when items are added.

---

## Smart Search token rules

For reference, `app/engine/search_smart.py` preserves tokens matching this structured pattern even when stripping filler words:

- Years: `19xx`, `20xx`
- TV episodes / seasons: `S01E02`, `S02`, `1x04`
- Resolutions: `2160p`, `1080p`, `720p`, `480p`, `4k`, `8k`
- Codecs and HDR flags: `hdr`, `hdr10`, `uhd`, `hevc`, `x264`, `x265`, `h264`, `h265`, `av1`
- Dotted version numbers: `24.04`, `v3.12.1`, `1.4.0`

Examples of words stripped as filler only when other meaningful tokens exist:

- Conversational words: `please`, `pls`, `hey`, `hi`, `need`, `want`, `looking`, `search`, `find`, `get`, `give`, `show`, `help`
- Generic media/torrent words: `download`, `torrent`, `torrents`, `magnet`, `link`, `file`, `free`, `full`, `watch`, `online`, `stream`, `best`, `good`, `latest`, `newest`, `fast`, `safe`, `high`, `quality`, `movie`, `film`, `video`, `series`, `episode`, `season`, `game`, `song`, `music`, `album`, `book`, `software`, `app`, `version`, `release`, `official`, `complete`

---

## Speed and storage size syntax

Where Kyoko expects speed caps (`dl_limit`, `ul_limit`, `dl_ul_limit`, `alt_dl_limit`, `alt_ul_limit`) or size quotas (`max_storage_limit`, `daily_data_limit`):

| Input | Parsed value | Notes |
| --- | --- | --- |
| `0` or empty | Unlimited | Disables the limit or quota |
| `512K` | `512 KB/s` | Kilobytes per second (speed fields) |
| `2M` | `2 MB/s` (or `2 MB`) | Megabytes |
| `50G` | `50 GB` | Storage/data quotas |
| `1T` | `1 TB` | Storage/data quotas (max ceiling `100 TB`) |

Units are case-insensitive (`5m` and `5M` behave the same).

---

## Glossary of UI labels across platforms

| Label on Web/Desktop | Equivalent label on Android | Meaning |
| --- | --- | --- |
| Workstation (`/workstation`) | Workstation tab | Live transfer queue |
| Library (`/history`) | Library tab | Past transfers + Bookmarks |
| Library → Bookmarks | Library → Bookmarks chip | Saved search results (`status: "bookmarked"`) |
| Create torrent (`/upload`) | Upload tab | Build and seed `.torrent` files |
| Details drawer | Transfer Details sheet | General / Peers / Trackers / Files tabs |
| Create encrypted backup | Export encrypted backup | Generates `kyoko-backup.enc.json` (Argon2id) |
| Restore encrypted backup | Restore encrypted backup | Decrypts and restores vault (SAF on Android) |
| Panic wipe | Wipe local traces | Clears history, bookmarks, searches, uploads metadata, caches, and logs |
| Malware Guard | Security protection level + Deep file check | Extension, spoofing, and magic-byte scanner |
| About & Updates | About → Updates | Release checker (lazy-loaded 6 releases + scroll on Android) |

---

## Where to find common settings quickly

| What you want to change | Web / Desktop | Android |
| --- | --- | --- |
| Download folder | Settings → Downloads → `download_dir` | Settings → Downloads & Queue |
| Pause when battery is low | Settings → Downloads → `min_battery_percent` (Advanced) | Settings → Network & Power |
| Throttle on mobile data | N/A | Settings → Network & Power → Metered network throttling |
| Switch Light / Dark / System theme | Settings → Appearance (or press `t`) | Settings → Appearance |
| Turn on sequential video preview | Settings → Downloads → `sequential` & `first_last_piece` | Settings → Downloads & Queue |
| Add a custom search site | Settings → General → Custom search URLs (Advanced) | Settings → Downloads & Queue / Search sheet |
| Allow local Jackett / Prowlarr | Settings → Privacy & Security → `allow_lan_indexers` (Advanced) | Settings → Security & Backups (Advanced) |
| Set up Tor / SOCKS5 proxy | Settings → Privacy & Security → `tor_socks5_proxy` (Advanced) | Settings → Network & Power (Advanced) |
| Turn on Malware strict mode | Settings → Privacy & Security → `security_protection_level` | Settings → Security & Backups → Security protection level |
| Turn on VirusTotal hash check | SHA-512 verify in Privacy & Security | Settings → Security & Backups → VirusTotal hash check |
| Export encrypted backup | Settings → Backups → Create encrypted backup | Settings → Security & Backups → Export encrypted backup |
| Restore encrypted backup | Settings → Backups → Restore encrypted backup | Settings → Security & Backups → Restore encrypted backup |
| View saved bookmarks | Library → Bookmarks | Library → Bookmarks |
| Check for updates | Settings → About & Updates | Settings → About → Updates |
| Clear all local traces | Settings → Danger Zone → Panic wipe | Settings → Security & Backups → Wipe local traces |

---

## Understanding Smart Search fallback waves on Android

To keep mobile search responsive on slower connections:

1. **Wave 1 (fast core indexers):** Queries `knaben`, `apibay`, `yts`, `nyaa`, and `solidtorrents` (plus `archive`/`eztv`/`linuxtracker` in subsequent waves).
2. **Waves 2 and 3 (lazy pagination):** Only fetched when you scroll further or request more results (`more_available`).
3. **Per-host circuit breaker:** If an indexer repeatedly fails or times out, Android temporarily skips that host so remaining healthy indexers finish fast.
4. **Zero-result fallback:** If all waves return zero matches, the **Look for it** button appears so you can launch your device's default search engine with one tap.

---

## Related documentation

- [README.md](../README.md) — project overview, quick start, API examples, and architecture.
- [SETUP.md](SETUP.md) — platform installation, Android NDK builds, background services, and troubleshooting.
- [PRIVACY.md](PRIVACY.md) — encryption specifications, key storage, threat model, and network disclosures.
- [ERROR_CODES.md](ERROR_CODES.md) — complete `ERROR: NNNNNN` diagnostic reference and recovery playbooks.
