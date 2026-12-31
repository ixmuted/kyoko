<p align="center">
  <img src="app/static/app.svg" width="80" height="80" alt="Kyoko logo">
</p>

<h1 align="center">Kyoko</h1>

<p align="center">
  Self-hosted BitTorrent client for Web, Terminal, Windows, Linux, Android, ChromeOS Flex, and Google Colab.
</p>

<p align="center">
  <a href="https://github.com/ixmuted/kyoko/releases/latest"><img src="https://img.shields.io/badge/release-v1.4.0-D97757?style=flat-square" alt="Release v1.4.0"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/android-8.0%2B-3DDC84?style=flat-square" alt="Android 8.0+">
  <img src="https://img.shields.io/badge/rust-librqbit%209.1-DEA584?style=flat-square" alt="Rust librqbit 9.1">
  <img src="https://img.shields.io/badge/license-MIT-4C9A2A?style=flat-square" alt="MIT License">
</p>

Kyoko runs on your own machine or phone with no user account, no cloud database, and no telemetry. On Web, Windows, Linux, and Google Colab it uses `libtorrent` with an automatic `aria2c` fallback. On Android it embeds a Rust engine built on `librqbit` behind a native Kotlin and Jetpack Compose interface.

All local state files are encrypted at rest with AES-256-GCM. Manual backups use passphrase-encrypted AES-256-GCM + Argon2id vaults that transfer settings, history, bookmarks, and upload records across Web, Desktop, and Android.

---

## Contents

1. [Who this is for](#who-this-is-for)
2. [BitTorrent basics in plain language](#bittorrent-basics-in-plain-language)
3. [Supported platforms and downloads](#supported-platforms-and-downloads)
4. [How Kyoko is built](#how-kyoko-is-built)
5. [Core features](#core-features)
6. [Privacy and security model](#privacy-and-security-model)
7. [Quick start by platform](#quick-start-by-platform)
8. [Everyday walkthroughs](#everyday-walkthroughs)
9. [Normal vs. Advanced interface](#normal-vs-advanced-interface)
10. [Backup vaults and cross-platform migration](#backup-vaults-and-cross-platform-migration)
11. [Keyboard shortcuts](#keyboard-shortcuts)
12. [CLI flags and environment variables](#cli-flags-and-environment-variables)
13. [Local HTTP API overview](#local-http-api-overview)
14. [Repository and state directory layout](#repository-and-state-directory-layout)
15. [Testing and CI pipeline](#testing-and-ci-pipeline)
16. [Common problems and quick fixes](#common-problems-and-quick-fixes)
17. [Documentation index](#documentation-index)
18. [License](#license)

---

## Who this is for

Kyoko is designed for people who want one consistent BitTorrent interface across devices without setting up accounts, paying for cloud storage, or leaving background services exposed to the internet.

- **New users** can leave Normal mode enabled, paste a magnet link or run a search, pick files, and download with malware checks and encrypted local storage turned on by default.
- **Desktop and laptop users** can run a standalone Windows executable, a Linux binary, a browser tab bound to `127.0.0.1`, or an interactive terminal UI.
- **Android users** get a native app with background transfer handling, battery pause thresholds, metered-network throttling, Storage Access Framework (SAF) backups, and VirusTotal hash lookup links.
- **Privacy-conscious users** can switch to Advanced mode for SOCKS5/Tor routing (`socks5h://` remote DNS), interface binding, a kill switch, DNS-over-HTTPS, HTTPS-only trackers, ephemeral history mode, and panic wipe.
- **Developers and tinkerers** can inspect the local HTTP API, pair the Manifest V3 browser extension, run Kyoko headless as a daemon, or add custom search and RSS endpoints.

---

## BitTorrent basics in plain language

If you have never used a BitTorrent client before, these terms explain what you see in the interface:

| Term | Plain meaning |
| --- | --- |
| **Torrent** | A metadata package describing a file or folder (names, sizes, and cryptographic piece hashes) so your device can verify every downloaded chunk. |
| **`.torrent` file** | A small file holding that metadata package. You can drag and drop it into Kyoko or create one yourself to share files. |
| **Magnet link** | A short URL starting with `magnet:?xt=urn:btih:...` that identifies a torrent by its hash without needing the `.torrent` file beforehand. |
| **Info hash** | The unique 40-character hexadecimal (v1) or 64-character (v2) fingerprint of a torrent. |
| **Piece** | A fixed-size chunk of a torrent (for example, 256 KB to 4 MB). Kyoko downloads pieces from peers and verifies each piece hash against the metadata. |
| **Peer** | Another device in the swarm sharing or receiving pieces of the same torrent. |
| **Seeder** | A peer that already has 100% of the torrent and is uploading pieces to others. More seeders usually means faster downloads. |
| **Leecher** | A peer that does not have 100% yet and is downloading (and usually uploading the pieces it already has). |
| **Swarm** | All seeders and leechers participating in the same torrent. |
| **Tracker** | A server that helps peers find each other in a swarm. Public trackers can be refreshed automatically inside Kyoko. |
| **DHT / PEX / LPD** | Ways to find peers without relying solely on a central tracker: Distributed Hash Table (internet-wide), Peer Exchange (from peers you already know), and Local Peer Discovery (same Wi-Fi/LAN). |
| **Ratio** | Total bytes uploaded divided by total bytes downloaded (for example, `1.0` means you shared as much as you downloaded). |
| **Sequential download** | Fetching pieces in file order from beginning to end instead of rarest-first. Useful when previewing video or audio before completion. |
| **First/last piece priority** | Downloading the opening and closing pieces first so media players can read headers and seek tables right away. |
| **Encrypted vault** | A single passphrase-locked JSON file (`kyoko-backup.enc.json`) storing your Kyoko settings, transfer history, bookmarks, and upload records. |

---

## Supported platforms and downloads

Download prebuilt releases from the [GitHub Releases page](https://github.com/ixmuted/kyoko/releases/latest). Every build is produced by GitHub Actions CI.

| Platform | Runtime / UI | Release asset | Minimum version |
| --- | --- | --- | --- |
| **Web workstation** | Python HTTP server + browser UI | `Kyoko-Web-Terminal.zip` | Python 3.10+ (3.11+ recommended) |
| **Terminal TUI / daemon** | Python + Rich terminal interface | `Kyoko-Web-Terminal.zip` | Python 3.10+ |
| **Windows desktop** | Native Edge WebView2 via `pywebview` | `Kyoko-Windows-x64.exe` | Windows 10/11 (x64) |
| **Linux / ChromeOS Flex** | Native WebKitGTK via `pywebview` + `gi` | `Kyoko-Linux-x64` | `libwebkit2gtk-4.1-0` |
| **Android (sideload)** | Kotlin + Jetpack Compose M3E + Rust `librqbit` | `Kyoko.apk` (release) / `Kyoko.Debug.apk` | Android 8.0 (API 26) |
| **Android (Play bundle)** | Signed/unsigned AAB package | `Kyoko.aab` | Android 8.0 (API 26) |
| **Browser extension** | Manifest V3 popup, context menu, content script | `Kyoko-Browser-Extension.zip` | Chrome / Edge / Brave / Firefox 121+ |
| **Google Colab** | Browser workstation via Colab proxy bridge | Run directly from GitHub | Colab Python runtime |

### Differences between platforms

Most features are shared across Web, Windows, Linux, and Android. A few platform-specific behaviors are listed below:

| Capability | Web / Colab | Windows / Linux Desktop | Android | Browser Extension |
| --- | --- | --- | --- | --- |
| BitTorrent engine | `libtorrent` (`aria2c` fallback) | `libtorrent` (`aria2c` fallback) | Rust `librqbit` (via UniFFI) | Connects to local server (optional WebTorrent bridge) |
| At-rest master key storage | `0600` file (POSIX) / DPAPI (Win) | DPAPI (Win) / `0600` file (Linux) | Android Keystore (StrongBox / TEE) | Browser extension storage |
| Encrypted vault export/import | File download / upload | File save / open dialog | SAF `CreateDocument` / `OpenDocument` | N/A |
| Keyboard shortcuts | Yes (`shortcuts.json`) | Yes (`shortcuts.json`) | Touch UI | Popup controls |
| Torrent bookmarks | Yes (`Library → Bookmarks`) | Yes (`Library → Bookmarks`) | Yes (`Library → Bookmarks`) | No |
| Battery / metered throttling | Battery threshold setting | Battery threshold setting | Full battery saver & metered detection | N/A |
| VirusTotal hash link | SHA-512 verification in UI | SHA-512 verification in UI | Optional 1-tap hash lookup link | N/A |
| Software updates | In-app source ZIP / git pull | Release checker | Lazy-loaded GitHub Releases browser | Manual reload / release zip |

---

## How Kyoko is built

```text
Web / Windows / Linux / Colab
+-------------------------------------------------------------------+
|  Browser UI (HTML/CSS/JS)   or   pywebview Desktop   or   Rich TUI |
+-------------------------------------------------------------------+
                |  127.0.0.1 HTTP API (Bearer token + Origin + CSP)
+-------------------------------------------------------------------+
|  app/server/ (routes, middleware, rate limits, ECDH ext pairing)  |
|  app/engine/ (dispatcher, queue, search, RSS, history, uploads)   |
|  app/engine/libtorrent.py  ---> fallback --->  app/engine/aria2.py |
|  app/core/security*.py (AES-256-GCM at rest, Argon2id vault, SSRF)|
+-------------------------------------------------------------------+
                |  Atomic writes (0600 POSIX / DPAPI Windows)
+-------------------------------------------------------------------+
|  STATE_DIR (~/.kyoko or %LOCALAPPDATA%\KYOKO) + WORK_DIR          |
+-------------------------------------------------------------------+

Android
+-------------------------------------------------------------------+
|  Kotlin / Jetpack Compose M3E UI (Workstation, Upload, Library,   |
|  Settings, Search sheet, Transfer details, SAF pickers)           |
+-------------------------------------------------------------------+
                |  UniFFI bindings (libkyoko_core.so)
+-------------------------------------------------------------------+
|  android/rust/ (librqbit engine, smart search, RSS, ZIP builder,  |
|  malware magic scanner, SSRF guard, AES-256-GCM + Argon2id vault) |
+-------------------------------------------------------------------+
                |  Key sealed via Android Keystore (StrongBox/TEE)
+-------------------------------------------------------------------+
|  App-private internal state_dir + user-selected download folder   |
+-------------------------------------------------------------------+
```

### Why two native backends exist

- On **desktop and server Python**, `libtorrent` handles peer connections, piece verification, DHT/PEX/LPD, protocol encryption, and sequential scheduling. If `libtorrent` cannot be installed or loaded on a system, Kyoko automatically falls back to `aria2c`.
- On **Android**, compiling `libtorrent` and Python would produce a bulky runtime that fights Android lifecycle rules. Embedding `librqbit` in Rust (`arm64-v8a`, `armeabi-v7a`, `x86_64`) keeps the APK compact, avoids a local HTTP server loop on the phone, and links directly to Kotlin through UniFFI.

---

## Core features

### Workstation and transfer queue

The Workstation is the main screen where active, queued, paused, seeding, completed, and failed transfers live.

- **Multiple input formats in one box:** Paste one or many magnet URIs, bare 40-character info hashes, `.torrent` HTTP/HTTPS URLs, or drag and drop `.torrent` files (up to 200 items per batch).
- **Queue ordering and bulk actions:** Pause, resume, pause all, resume all, force-start, recheck piece hashes, force tracker reannounce, clear finished entries, move items up or down in the queue, or apply bulk actions across selected transfers.
- **Per-transfer overrides:** Change download/upload speed caps, category, name, sequential mode, share ratio/time limits, and super-seeding individually without altering global defaults.
- **Duplicate detection:** With `dedupe_downloads` enabled (default on), magnets whose info hash already exists in the queue are skipped.
- **Safe deletion:** Removing a transfer gives you the choice between removing only the entry from Kyoko or deleting its downloaded files from disk as well.
- **Android background lifecycle:** `KyokoService` runs active transfers inside a foreground service with optional low-battery pausing (`min_battery_percent`) and throttling on battery saver or metered mobile data.

### Transfer inspector

Click or tap any transfer to inspect its state in four tabs:

1. **General:** Display name, info hash, save path, size, progress, ETA, download/upload speeds, share ratio, piece count and size, active backend (`libtorrent`, `aria2c`, or `librqbit`), and any Malware Guard notes.
2. **Peers:** Currently connected peers, client software flags, progress, and per-peer transfer rates. When `privacy_mask_ip` is turned on, IP addresses are masked in the UI and exported logs.
3. **Trackers:** Active tracker URLs organized by tier, announce status, seed/leech counts, custom tracker insertion, and one-tap tracker refresh/reannounce.
4. **Files:** Directory tree with per-file progress bars, individual priorities (`Skip`, `Low`, `Normal`, `High`), multi-select **ZIP & Save**, and open/share actions. If files were moved or deleted externally, the Files tab hides the ZIP/selection controls and displays a clear missing-files notice instead of failing.

### Smart search and multi-variant fallback

Kyoko includes a built-in search engine across Python and Rust that queries public indexers directly from your device (plus any custom endpoints you add).

- **Natural-language cleanup:** Conversational filler words (such as `please`, `find`, `download`, `torrent`, `movie`, `latest`, `free`, `best`, `watch`, `online`) are stripped when meaningful keywords remain.
- **Structured token preservation:** Years (`2024`), episode tags (`S01E02`, `1x04`), resolutions (`2160p`, `1080p`, `720p`, `4K`), codecs (`HEVC`, `x265`, `AV1`, `HDR`), and dotted version numbers (`24.04`, `3.12`) are preserved intact.
- **Fallback expansion:** Long queries are capped at 8 high-signal tokens for the primary lookup. If indexers return sparse or zero results, Kyoko automatically tries narrower fallback variants built from the strongest tokens.
- **Relevance ranking:** Titles and queries are normalized across dots, underscores, hyphens, and brackets. Exact/adjacent phrase matches, 1-edit typo tolerance, and log-scaled seeder counts determine ranking order.
- **Filters and sorting:** Filter by source (`all` or a specific indexer), minimum seeders, and optional regex matching (Web/Desktop). Sort by relevance, seeders, size, or date.
- **Safe search and malware filtering:** Hides inappropriate results and common malware-lure torrents when `safe_search` is enabled.
- **Deduplication and wave loading:** Duplicate results across fallback indexers are merged cleanly, and Android fetches indexers in lazy waves with per-host circuit breakers so a single slow indexer does not stall the whole search.

### Built-in search indexers

Kyoko queries these public endpoints only when you run a search:

| Source | Domain(s) | Typical content |
| --- | --- | --- |
| APIBay | `apibay.org` | General |
| Knaben | `api.knaben.org` | Multi-source aggregator |
| Torrents-CSV | `torrents-csv.com` | Open CSV torrent index |
| Internet Archive | `archive.org` | Public-domain media, software, books |
| YTS | `yts.lt`, `yts.am`, `yts.bz`, `yts.mx` | Movies |
| SolidTorrents | `solidtorrents.to` | General |
| Bitsearch | `bitsearch.eu` | General (extension host permission) |
| Nyaa | `nyaa.si`, `nyaa.land` | Anime and East Asian media |
| EZTV | `eztvx.to`, `eztv.re` | TV episodes |
| LinuxTracker | `linuxtracker.org` | Linux ISO releases |

You can add your own custom HTTP/HTTPS search endpoints (JSON APIs, RSS feeds, or HTML listing pages). Requests to private LAN, loopback, or cloud metadata IPs are blocked by SSRF protection unless you explicitly enable `allow_lan_indexers` or `allow_loopback_indexers`.

### "Look for it" web search fallback

When a torrent search returns zero results, Kyoko renders an empty state with a **Look for it** button instead of a dead end:

- On **Android**, tapping **Look for it** sends an `ACTION_WEB_SEARCH` intent to your device's default search engine (with an HTTPS fallback to Google Search).
- On **Web/Desktop**, clicking **Look for it** opens Google Search in a new tab using `noopener,noreferrer`.

### Torrent bookmarks

Bookmark any search result without adding it to your download queue:

- Tap **Bookmark** on a search result to save its name, magnet link, info hash, size, category, and source label.
- View saved items under **Library → Bookmarks**, kept separate from the main **All** transfer history tab.
- Re-add a bookmarked torrent straight to your Workstation queue, copy its magnet link, rename it, or remove the bookmark at any time.
- Bookmarks are stored inside `history.json` with `status: "bookmarked"` on **Web, Windows, Linux, and Android**, encrypted at rest, and included inside encrypted backup vaults. (The browser extension does not have bookmarks.)

### Library, history, and uploads

The Library tab consolidates completed downloads, failed attempts, removed records, published uploads, and bookmarks:

- Search by name or info hash, filter by status (`All`, `Bookmarks`, `Seeding`, `Complete`, `Failed`, `Removed`), and sort by newest, oldest, name, or largest size.
- Delete individual entries, bulk-delete selected items, prune by time range (for example, last hour / day), or clear the library.
- Toggle seeding back on for completed entries or uploads whose files are still present on disk.
- Rename entries for cleaner display without risking path traversal (slashes and control characters are rejected).

### Create and seed torrents

Build standard `.torrent` files directly from local files or folders:

- Choose a single file or directory, optional display name (preserved automatically for single-file torrents so seeding matches disk), custom tracker list, web seeds, comment, piece length (auto or manual), and the **private** flag (disables DHT/PEX/LPD on private trackers).
- Hash progress streams live in the UI while pieces are generated.
- Generated manifests are saved in `created_torrents/` (Android) or `engine/created/` (Web/Desktop), recorded in `uploads.json` and `history.json` (`status: "uploaded"`), and can start seeding immediately.
- Deleting an upload record removes unreferenced `.torrent` manifests without deleting your original source files.

### RSS auto-downloader and auto-categorization

- **RSS feeds:** Add feed URLs with a target category, optional regex filter, and enable/disable toggle. Kyoko polls every `rss_poll_minutes` (default `15`) and lets you trigger **Poll RSS now** manually.
- **Categories:** Create custom categories (up to 50) beyond `Default`.
- **Extension rules:** Automatically route incoming torrents by file extension. Default rules map video extensions to `Videos`, software/installer extensions to `Software`, and audio extensions to `Music`.

### Multi-file ZIP exports and browser downloads

When running Kyoko on a remote box, Colab, or headless server, the browser UI lets you pull files down directly via **Save to Device**:

- `save_device_zip_mode`: `multi_only` (single files download raw; folders bundle as ZIP), `always`, or `never`.
- `zip_compression_level`: `store` (fastest, zero re-compression for video/archives) or deflate.
- `auto_cleanup_temp_zips`: removes temporary ZIP bundles right after download or cleanup.
- ZIP generation rejects symlinks, `..` traversal paths, state directory files, and selections above 10,000 files.

### Browser extension (Manifest V3)

The companion extension in `extension/` pairs with a local Kyoko server (`127.0.0.1` / `localhost`):

- Adds a popup with quick add, transfer status, and torrent search.
- Registers a right-click context menu for sending `magnet:` links and `.torrent` links to Kyoko.
- Detects magnet links on web pages via `content/content.js`.
- Uses ECDH / proof-of-possession pairing (`/api/ext_pair`) to issue scoped `kye_` tokens rather than storing your master server token everywhere.
- Works on Chrome, Edge, Brave, and Firefox 121+.

### Terminal TUI and headless daemon

Running `python3 main.py` without `--web` launches an interactive Rich terminal interface showing live transfer bars, speeds, peers, and log status while also serving the local HTTP API. Passing `--daemon` runs headless with no terminal UI or browser tab, suitable for servers, NAS boxes, or pairing with the browser extension.

### Google Colab and Drive export

When launched in a Google Colab notebook, Kyoko detects the environment automatically, serves the workstation through Colab's proxy bridge, disables in-app updates (`ERROR: 500005`), and supports copying completed downloads into your mounted Google Drive (`auto_drive`).

### Updates and changelog viewer

- **Web/Desktop:** Open **Settings → About & Updates** to check GitHub Releases or update a ZIP checkout in place while preserving `.venv`, `.kyoko`, and `.env`. Release artifacts are checked against expected URLs and SHA-256 checksums (`ERROR: 500001`–`ERROR: 500004`).
- **Android:** **Settings → About → Updates** fetches the latest 6 releases first with skeleton loading placeholders and loads older releases lazily as you scroll.

---

## Privacy and security model

Kyoko protects both stored state and network boundaries by default. Full technical specifications are documented in [docs/PRIVACY.md](docs/PRIVACY.md).

### Encryption at rest (AES-256-GCM)

All user-data JSON files (`settings.json`, `history.json`, `uploads.json`, `search_history.json`, `queue.json`, and `shortcuts.json`) are wrapped in an authenticated AES-256-GCM envelope (`_kyoko_enc: 1`, `alg: "AES-256-GCM"`):

- Fresh 96-bit CSPRNG nonce on every write.
- 256-bit local master key.
- Associated data (AAD) bound to file context so ciphertext from one file cannot be substituted for another.
- Atomic temp-file write + `fsync` + rename (`0600` permissions on POSIX).
- Automatic migration from legacy plaintext JSON files on first read.
- Master key protection:
  - **Android:** sealed inside hardware-backed **Android Keystore** (StrongBox when available, TEE fallback) at `.kyoko_aes256.key.sealed`, wiping any legacy plaintext key file.
  - **Windows:** sealed via **DPAPI** (`KYOKO-AT-REST-DPAPI-V1`).
  - **Linux / macOS:** stored in `security/keys/.kyoko_aes256.key` with mode `0600`.

### End-to-end encrypted backup vaults

- Format: `KYOKO-E2EE-VAULT-1` (`kyoko-backup.enc.json`).
- Encryption: **AES-256-GCM + Argon2id** (`65,536 KiB` memory, `3` iterations, `4` parallelism) with AAD `KYOKO-E2EE-V1` and SHA-512 ciphertext digest.
- Backward compatibility: decrypts legacy **PBKDF2-HMAC-SHA512** (`100,000`–`500,000` iterations, default `210,000`) vaults and older Android settings-only vaults.
- Minimum passphrase length: `12` characters. Maximum vault size: `1 MB` (`1,048,576` bytes).
- On Android, export and restore are **file-only** via the Storage Access Framework — vault JSON never touches the clipboard, zero new storage permissions are requested, and temporary vault/passphrase strings are cleared from memory immediately on save, success, cancel, or dismiss.

### Network privacy and API protection

- **No telemetry or accounts.** Outbound traffic only goes to peers, trackers, search sources, RSS feeds, or GitHub update checks that you use or enable.
- **Anonymous mode & kill switch.** Minimizes client metadata, optionally disables DHT/PEX/LPD (`disable_dht_anon`, `disable_lpd_pex_anon`), strips identifying version strings (`strip_peer_agent`), masks IPs in UI/logs (`privacy_mask_ip`), and pauses all transfers if your VPN interface or proxy drops (`privacy_kill_switch`).
- **DNS leak prevention.** Coerces Tor/SOCKS5 privacy routing to `socks5h://` so hostnames resolve through the proxy rather than local DNS, with optional DNS-over-HTTPS (`doh_enabled`) and HTTPS-only trackers (`https_trackers_only`).
- **Local HTTP server hardening.** Loopback bind (`127.0.0.1`), random session bearer token (`HttpOnly; SameSite=Strict` cookie + `X-Kyoko-Token`), lockout for 60 seconds after repeated failed auth attempts, `Origin`/`Host`/CSRF validation, strict CSP with per-response nonces, `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Permissions-Policy`, and optional RSA-2048-PSS-SHA512 response signing.
- **SSRF defense.** Blocks private LAN, loopback (including Kyoko's own port), link-local, cloud metadata, `.internal` hosts, non-HTTP(S) schemes, and unsafe cross-host redirects on search and RSS fetches, including NAT64 RFC 6052/8215 unwrapping.
- **Malware guard and file safety.** Protection levels (`off`, `normal`, `strict`) check double extensions, dangerous script/executable extensions, and 11 binary magic headers (PE `MZ`, `.lnk`, `.dex`, `.odex`, `ELF`, Mach-O, Java class, OLE2, shebang `#!`). Android blocks opening executables directly and offers an opt-in VirusTotal SHA-512 lookup link (hash only — never uploads files).
- **Log hygiene.** Redacts `user:pass@` URLs, `socks5://`/`socks5h://`/`socks4://` proxy URLs, proxy settings, bearer/API/extension tokens, passphrases, and query parameters (`q`, `query`, `token`, `key`, `secret`, `pass`, `dn`) across Python, Rust, and Kotlin, including panic hooks.

---

## Quick start by platform

Full step-by-step instructions are in [docs/SETUP.md](docs/SETUP.md).

### Web workstation (fastest)

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 main.py --web
```

`main.py` installs missing dependencies automatically (including on PEP 668 Debian/Ubuntu/ChromeOS Python 3.12+ systems) and opens the UI at `http://127.0.0.1:<port>/`. With `--web`, it removes unused platform and dev folders (`android/`, `windows/`, `linux/`, `docs/`, `tests/`, `.git/`). Pass `--no-prune` to keep the full checkout.

### Web workstation (virtual environment)

```bash
git clone https://github.com/ixmuted/kyoko.git && cd kyoko
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py --web --no-prune
```

Windows PowerShell:

```powershell
git clone https://github.com/ixmuted/kyoko.git; cd kyoko
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py --web --no-prune
```

### Terminal TUI and headless daemon

```bash
python3 main.py                                           # Rich TUI + HTTP API
python3 main.py --daemon --port 6888                      # Headless daemon
python3 main.py "magnet:?xt=urn:btih:..." --dir ~/Downloads/Kyoko --limit 5M
```

### Windows desktop

Download `Kyoko-Windows-x64.exe` from [Releases](https://github.com/ixmuted/kyoko/releases/latest) and run it. To register `magnet:` links from source:

```powershell
python windows\launcher.py --register-magnet
```

### Linux and ChromeOS Flex desktop

Download `Kyoko-Linux-x64` from [Releases](https://github.com/ixmuted/kyoko/releases/latest):

```bash
sudo apt update && sudo apt install -y libwebkit2gtk-4.1-0
chmod +x Kyoko-Linux-x64
./Kyoko-Linux-x64
```

### Android

Download `Kyoko.apk` from [Releases](https://github.com/ixmuted/kyoko/releases/latest), open it, allow **Install unknown apps** if prompted, and install. Requires Android 8.0+ (API 26). No storage permissions are needed for encrypted SAF backups.

### Browser extension

1. Extract `Kyoko-Browser-Extension.zip` (or use `extension/` from the repo).
2. Chrome / Edge / Brave: open `chrome://extensions`, enable **Developer mode**, click **Load unpacked**, and select the folder.
3. Firefox: open `about:debugging#/runtime/this-firefox`, click **Load Temporary Add-on**, and select `manifest.json`.
4. Open the extension popup settings and pair it with your local Kyoko port and token.

### Google Colab

```python
!git clone https://github.com/ixmuted/kyoko.git
%cd kyoko
!pip install -q -r requirements.txt
!python main.py
```

---

## Everyday walkthroughs

### Add a torrent and download only one file

1. In **Settings → Downloads**, turn on **Start paused** (or choose the option in the Add dialog).
2. Click **Add**, paste your magnet link or drop a `.torrent` file, and confirm.
3. Wait a few seconds for metadata to resolve, then select the transfer.
4. Open the **Files** tab, set unneeded files to **Skip**, keep the file you want on **Normal** or **High**, and click **Apply**.
5. Resume the transfer.

### Watch or preview media before it finishes

1. Select the transfer and turn on **Sequential download**.
2. In **Settings → Downloads**, enable **First/last piece priority** (`first_last_piece`).
3. Wait until the opening few percent complete, then open the file from your download folder in a media player that handles partial files (such as VLC or mpv).

### Search for a torrent and bookmark it for later

1. Open **Search torrents** (or press `Ctrl+Shift+F` on Web/Desktop).
2. Type a plain title (for example, `ubuntu 24.04 desktop`) or a descriptive query.
3. Filter by minimum seeders if needed.
4. Tap **Bookmark** on any result you want to keep.
5. Later, go to **Library → Bookmarks** to start it, copy the magnet link, or remove it.

### Route traffic through Tor or a SOCKS5 proxy with kill switch

1. Switch on **Advanced options** in Settings.
2. Open **Privacy & Security**.
3. Enter your proxy in `proxy_url` or Tor in `tor_socks5_proxy` (use `socks5h://127.0.0.1:9050` so DNS resolves over Tor).
4. Enable **Anonymous mode** and **Proxy kill switch** (`privacy_kill_switch`).
5. Confirm **Disable DHT in anonymous mode** and **Disable LPD/PEX in anonymous mode** stay enabled.
6. Restart the engine when prompted.

### Move your backup between phone and computer

**Export from Android:**
1. Open **Settings → Security & Backups → Export encrypted backup**.
2. Enter a passphrase of at least 12 characters and tap **Encrypt**.
3. Pick a save location in Android's file picker (`kyoko-backup.enc.json`).

**Import on Web/Desktop:**
1. Open **Settings → Security & Backups → Restore encrypted backup**.
2. Select `kyoko-backup.enc.json`.
3. Enter the same passphrase and click **Restore**.

Settings, transfer history, bookmarks (including size, path, and source label), and upload metadata carry over in both directions automatically. See [Backup vaults and cross-platform migration](#backup-vaults-and-cross-platform-migration) for exact field details.

### Set up an RSS feed for automatic downloads

1. Open **Settings → Downloads → RSS Feeds** (Advanced mode).
2. Add the feed URL, choose a destination category, and optionally enter a regex filter (for example, `1080p|24\.04`).
3. Set `rss_poll_minutes` (default `15`).
4. Click **Poll RSS now** to test matching immediately.

### Create and seed a `.torrent` file

1. Go to the **Upload** tab.
2. Select a local file or folder.
3. Add one or more tracker announce URLs, an optional comment, and toggle **Private** if uploading to a private tracker.
4. Leave piece size on auto (or pick manually) and start creating.
5. Share the resulting `.torrent` file or magnet link while Kyoko seeds it.

### Emergency local cleanup

If you share a device or want local traces gone immediately:

1. Open **Settings → Security & Backups → Danger Zone**.
2. Choose **Wipe local traces** (Panic wipe).
3. Type `WIPE` to confirm.

Kyoko stops active transfers and deletes queue state, history, bookmarks, search history, uploads metadata, temporary ZIP caches, created torrent records, and engine logs.

---

## Normal vs. Advanced interface

Kyoko hides specialized controls by default so the main settings screens stay readable:

| Area | Normal mode | Added in Advanced mode |
| --- | --- | --- |
| General | Sort order, time format, keep running in background | Default search source, min seeders, regex default, auto-search as you type, custom search URLs, extension landing page, developer mode |
| Appearance | Theme (`system`/`light`/`dark`), UI font, card density, Android haptics | Show saved path on cards, browser Save to Device button visibility |
| Downloads | Folder, max parallel, speed caps, alt speed toggle, sequential, first/last piece, start paused, seed toggle/ratio/time, categories, battery threshold | Upload cap while downloading, storage/daily caps, alt speed schedule, auto-categorization rules, RSS feeds, dedupe toggle, Colab Drive export, ZIP mode/compression/cleanup |
| Engine | Active backend, auto-refresh trackers | Forced backend mode, disk cache, file allocation, open files limit, metadata timeout, announce-all, auto-recheck missing, integrity check, overwrite, `aria2c` split tuning, retry/timeout values, user agent |
| Network | Port, max peers, DHT/DHT6, PEX, UPnP/NAT-PMP, require crypto | LPD, proxy URL, interface binding, PEX interval, WebTorrent bridge, LAN exposure and IP allowlist |
| Notifications | Complete/error/upload alerts, toasts, desktop alerts, sound | Tab/extension badge count |
| Privacy & Security | Safe search, protection level (`off`/`normal`/`strict`), anonymous mode, kill switch, IP masking, malware guard, magic scan | Disable DHT/LPD/PEX in anon mode, Tor SOCKS5 proxy, strip peer agent, DoH, HTTPS-only trackers, LAN/loopback indexer allow flags, IP blocklist, ephemeral mode, blocked extension list, SHA-512 verify, strict origin/CSP, RSA signing, rate limits, vault toggle, audit log |

---

## Backup vaults and cross-platform migration

What is inside `kyoko-backup.enc.json`:

```json
{
  "version": "1.4.0",
  "exported_at": 1735324000,
  "settings": { "...": "AppSettings object" },
  "history": [ "...up to 500 items, including status='bookmarked'..." ],
  "uploads": [ "...upload metadata records..." ],
  "shortcuts": { "...Web/Desktop only; ignored on Android..." }
}
```

### What is NOT inside the backup vault

- Active/queued transfer handles (`queue.json` and `fastresume/`).
- Search query history (`search_history.json`).
- Daily bandwidth counters (`daily_usage.json`).
- Generated `.torrent` files on disk (`created_torrents/` / `engine/created/`).
- Downloaded media/files inside `download_dir`.
- Device-local encryption master keys or RSA keys.

### Cross-platform field normalization

Web/Desktop and Android store a few history and upload fields under different names and timestamp types (Python floats vs. Rust integers). Both importers normalize automatically without changing local disk schemas:

| Concept | Web/Desktop field | Android field | Behavior on cross-platform import |
| --- | --- | --- | --- |
| History size | `size` (+ `size_h`) | `total_bytes` / `done_bytes` | Mapped both ways; `size_h` regenerated on Web, `done_bytes` populated for complete/uploaded/seeding entries on Android |
| History path | `save_path` | `job_dir` | Mapped both ways; unsafe paths stripped on Web via `_sanitize_imported_records` |
| Bookmark / entry note | `tags` (list) | `note` (string) | Joined with `", "` on Android import; split into `tags` on Web import (skips `"Published"` on uploads) |
| Magnet fallback | `source_uri` | `magnet` | Falls back cleanly when one is empty |
| Timestamps | float (`added_at`, `finished_at`, `ts`, `created_at`) | integer (`i64`) | Finite floats accepted and truncated safely on Android; coerced safely to `float` on Web |
| Upload size | `size` (+ `size_h`) | `total_size` | Mapped both ways |
| Upload source path | `source_path` | `target_path` | Mapped both ways; unsafe paths stripped on Web |

Older Android settings-only vaults (no top-level `"settings"` object) continue to restore via the legacy fallback without erasing existing history or uploads.

---

## Keyboard shortcuts

Available on Web, Windows, and Linux Desktop (`shortcuts.json`). Shortcuts can be customized in Settings.

| Action | Default shortcut |
| --- | --- |
| Focus queue filter/search | `/` |
| Open command palette | `Ctrl+K` |
| Open Torrent Search | `Ctrl+Shift+F` |
| Add new torrent | `n` |
| Toggle Alternative Speed | `a` |
| Toggle light/dark theme | `t` |
| Select all visible items | `Ctrl+A` |
| Go to Home | `g h` |
| Go to Workstation | `g d` |
| Go to Upload | `g u` |
| Go to Library | `g y` |
| Go to Settings | `g s` |
| Go to Help / Docs | `g ?` |
| Close open modal or drawer | `Escape` |

---

## CLI flags and environment variables

### CLI flags (`python3 main.py [flags] [sources...]`)

| Flag | Description |
| --- | --- |
| `sources` | One or more magnet URIs, 40-char info hashes, `.torrent` URLs, or local `.torrent` paths |
| `--dir`, `-d <path>` | Override download directory |
| `--parallel`, `-p <n>` | Maximum concurrent active downloads |
| `--limit`, `-l <rate>` | Download speed limit (for example, `5M`, `512K`, `0` = unlimited) |
| `--port <port>` | Bind local HTTP server to a specific port (default `6888`) |
| `--token <token>` | Set a fixed API bearer token instead of generating one per session |
| `--show-token` | Print the full API token to stdout |
| `--web` | Launch web UI in your default browser |
| `--daemon` | Run headless without TUI or browser |
| `--no-browser` | Start server without opening a browser tab |
| `--prune-web` | Remove platform/dev folders in web/terminal mode (default with `--web`) |
| `--no-prune` | Keep `android/`, `windows/`, `linux/`, `docs/`, `tests/`, and `.git/` |

### Environment variables (`.env.example`)

| Variable | Default | Purpose |
| --- | --- | --- |
| `KYOKO_WORK_DIR` | `~/Downloads/KYOKO` (`/content/kyoko_downloads` on Colab) | Default download folder |
| `KYOKO_STATE_DIR` | `~/.kyoko` (`%LOCALAPPDATA%\KYOKO` on Windows) | Encrypted state, keys, history, and logs |
| `KYOKO_ARIA2_BIN` | Auto-detected from `PATH` | Explicit path to `aria2c` executable |
| `KYOKO_PLATFORM` | Auto-detected | Platform override (`windows`, `linux`, `web`) |
| `KYOKO_ALLOWED_EXTENSIONS` | Unset | Comma-separated browser extension IDs allowed to access the local API |

---

## Local HTTP API overview

The Web/Desktop server listens on `http://127.0.0.1:<port>/` and authenticates requests with `X-Kyoko-Token: <token>` or the `kyoko_session` `HttpOnly` cookie. Main routes:

| Route | Purpose |
| --- | --- |
| `GET /` , `/workstation` , `/upload` , `/history` , `/settings` , `/docs` | Workstation web pages |
| `GET /health` | Liveness check |
| `GET /api/ext_pair` | Browser extension ECDH/PoP pairing endpoint |
| `GET /download_file` , `/download_zip` , `/thumb` | Authenticated file download, ZIP stream, and media thumbnail |
| `POST /api/...` | Action dispatcher (`app/engine/dispatch.py`) |

Action groups in `app/engine/dispatch.py`:

| Group | Actions |
| --- | --- |
| Queue & transfer control | `resume`, `remove`, `pause_all`, `resume_all`, `clear_finished`, `bulk_action`, `move_job`, `force_start`, `recheck`, `force_reannounce`, `toggle_super_seeding`, `toggle_job_seed`, `toggle_job_sequential`, `rename`, `move_location` |
| Limits & metadata | `set_parallel`, `set_speed_limit`, `set_ul_limit`, `toggle_alt_speed`, `set_sequential`, `set_job_limits`, `set_job_meta`, `set_share_limits`, `select_files`, `add_trackers`, `get_details`, `engine_stats` |
| Search & bookmarks | `search`, `search_custom_url`, `add_custom_search`, `remove_custom_search`, `get_search_history`, `add_search_history`, `delete_search_history`, `clear_search_history`, `bookmark_torrent` |
| RSS | `add_rss`, `remove_rss`, `poll_rss` |
| Library & history | `get_history`, `get_history_details`, `rename_history`, `delete_history`, `bulk_delete_history`, `delete_history_range`, `clear_history`, `toggle_history_seed` |
| Uploads & files | `create_torrent`, `get_uploads`, `get_upload_details`, `toggle_upload_seed`, `rename_upload`, `delete_upload`, `bulk_delete_uploads`, `browse_dir`, `create_dir`, `open_in_folder`, `prepare_zip`, `consume_zip_ready`, `zip_items`, `scan_item` |
| Settings, backups & security | `update_settings`, `reset_settings`, `export_settings`, `import_settings`, `export_backup`, `import_backup`, `export_e2ee_backup`, `import_e2ee_backup`, `get_shortcuts`, `save_shortcuts`, `reset_shortcuts`, `get_logs`, `clear_downloaded_files`, `delete_all_user_data`, `panic_wipe` |
| Updates & Colab Drive | `check_update`, `apply_update`, `update_progress`, `set_auto_drive`, `mount_drive`, `sync_drive`, `sync_all_drive` |

---

## Repository and state directory layout

### Repository layout

```text
.
├── main.py                      Entry point for CLI, TUI, daemon, and web mode
├── app/
│   ├── core/                    Config, state paths, AES-256-GCM, RSA, Argon2id vault, SSRF, updater
│   ├── engine/                  libtorrent/aria2c wrappers, queue manager, smart search, RSS, dispatch
│   ├── server/                  HTTP server, routes, CSP/Origin middleware, rate limits, ext pairing
│   ├── desktop/                 Shared pywebview desktop window launcher
│   ├── cli/                     Argument parsing and Rich terminal UI
│   ├── ui/                      Server-rendered pages, CSS tokens, modular JS scripts
│   └── static/                  Brand SVG and bundled webtorrent.min.js
├── android/
│   ├── app/                     Kotlin / Jetpack Compose M3E UI, service, SAF, Keystore sealer, JUnit tests
│   └── rust/                    librqbit engine, UniFFI API, smart search, scanner, vault & compat tests
├── windows/                     Windows WebView2 launcher, requirements, PyInstaller build.bat
├── linux/                       Linux WebKitGTK launcher, requirements, build.sh, XDG install.sh
├── extension/                   Manifest V3 browser extension (popup, content script, background worker)
├── docs/                        SETUP.md, GUIDE.md, PRIVACY.md, ERROR_CODES.md
├── tests/                       Python unittest suites and Node.js web/extension test suites
├── .github/workflows/ci.yml     Automated test, audit, package, and multi-platform build pipeline
├── .env.example                 Optional environment variable template
├── pyproject.toml               Python package metadata (v1.4.0, requires-python >=3.10)
└── requirements.txt             Core Python dependencies
```

### Runtime state directory (`STATE_DIR`)

```text
STATE_DIR/
├── settings.json                Encrypted at rest (AES-256-GCM)
├── shortcuts.json               Encrypted at rest (Web/Desktop only)
├── data/
│   ├── queue.json               Encrypted at rest
│   ├── history.json             Encrypted at rest (includes bookmarks)
│   ├── uploads.json             Encrypted at rest
│   ├── search/search_history.json  Encrypted at rest
│   └── usage/daily_usage.json   Encrypted at rest (Web/Desktop only)
├── engine/
│   ├── sessions/                DHT state, libtorrent/aria2 session files
│   ├── fastresume/              Fast-resume data for active torrents
│   ├── torrents/                Stored .torrent metadata
│   └── created/                 User-created .torrent manifests
├── security/
│   ├── keys/                    Master AES key (0600 or sealed), auth token, RSA-2048 keypair
│   └── logs/security.log        Redacted security audit events
├── logs/aria2.log               Fallback engine log
└── cache/                       Temporary ZIP bundles and staged uploads
```

---

## Testing and CI pipeline

Run the test suites locally:

```bash
# Python unit & integration tests (core, engine, server, UI, cross-platform vault)
python3 -m unittest discover -s tests -q

# Web JavaScript & browser extension syntax/DOM tests
node --test tests/js/*.test.mjs

# Android Rust core unit & integration tests
cargo test --manifest-path android/rust/Cargo.toml

# Android Rust tests using locked dependencies
cargo test --manifest-path android/rust/Cargo.toml --locked

# Android Kotlin / Robolectric unit tests
cd android && ./gradlew :app:testSideloadDebugUnitTest
```

GitHub Actions (`.github/workflows/ci.yml`) runs on pushes to `main`, `v*` tags, and pull requests:

1. **Test (Python 3.11, 3.12, 3.13):** Runs `unittest`, `pip-audit` CVE scanning, JS syntax checks, and `node --test tests/js/*.test.mjs`.
2. **Package Browser Extension:** Packages `Kyoko-Browser-Extension.zip`.
3. **Package Web & Terminal:** Packages `Kyoko-Web-Terminal.zip`.
4. **Build Windows (x64 portable):** Bundles `Kyoko-Windows-x64.exe` with `aria2c.exe` verified by SHA-256.
5. **Build Linux (x64 portable):** Bundles `Kyoko-Linux-x64` with `aria2c` and WebKitGTK support.
6. **Test Rust Core:** Runs `cargo test` and `cargo-audit`.
7. **Build Android (Kotlin + Rust):** Installs SDK 37.2 / Build-Tools 37.0.0 / NDK 29, builds `libkyoko_core.so` for `arm64-v8a`, `armeabi-v7a`, and `x86_64`, regenerates UniFFI Kotlin bindings, runs `:app:testSideloadDebugUnitTest`, and produces `Kyoko Debug.apk`, `Kyoko.apk`, and `Kyoko.aab`.

---

## Common problems and quick fixes

| Symptom | Likely cause | Fix |
| --- | --- | --- |
| `externally-managed-environment` during `pip install` | PEP 668 system Python restriction | Use `python3 -m venv .venv` and install inside `.venv`, or launch `python3 main.py --web` |
| `destination path 'kyoko' already exists` | Repository already cloned | Run `cd ~/kyoko && git pull --ff-only` instead of re-cloning |
| `No module named 'gi'` on Linux desktop | Missing PyGObject or venv isolation | Install `python3-gi` and `gir1.2-webkit2-4.1`, recreate `.venv` with `--system-site-packages` |
| `ERROR: 100020` transfers stuck paused | Proxy kill switch enabled without active proxy/VPN | Configure a working `proxy_url` / `tor_socks5_proxy` or disable kill switch |
| `ERROR: 100010` / `ERROR: 100011` on custom indexer | SSRF protection blocked LAN/localhost URL | Enable `allow_lan_indexers` or `allow_loopback_indexers` only for trusted local endpoints |
| `ERROR: 300024` vault restore fails | Wrong passphrase or modified file | Re-enter the passphrase carefully; verify the `.enc.json` file was not truncated or edited |
| Backup file rejected as too large on Android | Exceeds 1 MB (`MAX_VAULT_JSON_BYTES`) | Export a normal Kyoko vault (`kyoko-backup.enc.json`), not an arbitrary large file |
| Zero peers on a torrent | Dead torrent, firewall, or DHT disabled | Wait for metadata, try **Force reannounce**, or confirm `bt_port` / UPnP / DHT settings |
| Android stops downloads when screen locks | OS battery optimization | Exclude Kyoko from battery optimization and keep foreground service notifications allowed |

For full diagnosis of every `ERROR: NNNNNN` error code, see [docs/ERROR_CODES.md](docs/ERROR_CODES.md).

---

## Documentation index

| Document | Purpose |
| --- | --- |
| [docs/SETUP.md](docs/SETUP.md) | Step-by-step installation, building from source, Colab, browser extension pairing, terminal auto-start, troubleshooting, and uninstall instructions |
| [docs/GUIDE.md](docs/GUIDE.md) | Walkthrough of every feature, workflow, keyboard shortcut, and complete Normal/Advanced settings reference |
| [docs/PRIVACY.md](docs/PRIVACY.md) | Encryption formats, key storage, vault specification, threat model, network disclosures, SSRF/API security, malware scanning, and log redaction |
| [docs/ERROR_CODES.md](docs/ERROR_CODES.md) | Complete `ERROR: NNNNNN` error code reference with causes and fixes |
| [.env.example](.env.example) | Environment variable template |

---

## License

Kyoko is released under the [MIT License](LICENSE).

To report a bug or submit a fix, open an issue or pull request on [GitHub](https://github.com/ixmuted/kyoko) and include the relevant `ERROR: NNNNNN` code and sanitized logs (never include unredacted proxy credentials, passphrases, or API tokens).

---

## Screen-by-screen interface guide

New users can navigate Kyoko using the same core layout across Web, Desktop, and Android.

### Web and Desktop pages

| Route | Page | What you do here |
| --- | --- | --- |
| `/` | Home | Quick overview, add-torrent entry point, recent transfers, search box, and status indicators |
| `/workstation` | Workstation | Full live transfer queue, batch controls, speed chart, category/status filters, search modal, and Transfer Inspector drawer |
| `/upload` | Upload | Build `.torrent` files from local files/folders, manage published entries, download `.torrent` manifests, and toggle seeding |
| `/history` | Library | Browse past downloads, failed/removed items, uploaded records, and **Bookmarks** (`status: "bookmarked"`), search/filter/sort, rename, delete, or re-seed |
| `/settings` | Settings | Configure General, Appearance, Downloads, Engine, Network, Notifications, Privacy & Security, Shortcuts, Updates, Backups, and Danger Zone |
| `/docs` | In-app Docs | Built-in feature notes, keyboard shortcut list, and bookmark guide |

### Android tabs and sheets

| Screen / sheet | Purpose |
| --- | --- |
| **Workstation tab** | Live transfer cards, aggregate speed sparkline, category chips, Add button, Search button, Engine Stats dialog, and bulk selection mode |
| **Upload tab** | Pick local files or folders via Android file picker, configure trackers/comment/piece size/private flag, watch live hashing progress, and manage published records |
| **Library tab** | Filter chips (`All`, `Bookmarks`, `Seeding`, `Complete`, `Failed`, `Removed`), search bar, sort selector, time-range cleanup, rename, re-seed, and delete |
| **Settings tab** | Sub-pages for **Appearance**, **Downloads & Queue**, **Network & Power**, **Notifications**, **Security & Backups**, **About**, plus the **Advanced options** toggle and Help dialog |
| **Search Torrents sheet** | Smart search input, source pills, minimum seeders filter, sorting, **Bookmark** button per result, **Add** action, and **Look for it** empty-state web fallback |
| **Transfer Details sheet** | General, Peers, Trackers, and Files tabs; security scan button; VirusTotal hash link (when opted in); ZIP & Save; Open/Share; add trackers; recheck; force start; remove |
| **Software Updates dialog** | Fetches the latest 6 GitHub releases immediately with skeleton loading placeholders, then fetches older releases as you scroll |

---

## Understanding transfer statuses

| Status | Meaning | Common next step |
| --- | --- | --- |
| `queued` | Waiting for a free active download slot (`max_parallel`) | Wait for an active transfer to finish, pause another transfer, or raise `max_parallel` |
| `downloading` | Actively fetching pieces from peers | Use **Files** to skip unneeded files, or inspect **Peers** / **Trackers** if speed is low |
| `seeding` | 100% downloaded and currently uploading pieces to peers | Leave running to help the swarm, or stop once `seed_ratio` / `seed_time` is reached |
| `paused` | Stopped manually, added with `start_paused`, blocked by malware scan, or paused by battery/kill-switch rule | Check any note on the card (battery, kill switch, or malware warning) before resuming |
| `complete` | Finished downloading and no longer actively seeding | Open, share, ZIP, or toggle seeding back on from **Library** |
| `error` | Stopped due to disk space, missing files, tracker/network failure, or invalid metadata | Check the `ERROR: NNNNNN` error code in [docs/ERROR_CODES.md](docs/ERROR_CODES.md) |
| `removed` | Entry retained in Library after removal from the Workstation queue | Re-add from magnet/history or delete the Library record |
| `uploaded` | Created by you from local files via the **Upload** screen | Share the `.torrent` or magnet link while keeping source files in place for seeding |
| `bookmarked` | Saved from **Search torrents** without starting a download | Found under **Library → Bookmarks** (excluded from the default **All** history filter) |

---

## Practical HTTP API examples (`curl`)

The Web/Desktop server prints its session port and token on startup (pass `--show-token` on the CLI to display the full token). Replace `<TOKEN>` below with your session token.

### Check server health

```bash
curl -s http://127.0.0.1:6888/health
```

### Read engine stats

```bash
curl -s -X POST http://127.0.0.1:6888/api \
  -H "Content-Type: application/json" \
  -H "X-Kyoko-Token: <TOKEN>" \
  -d '{"action":"engine_stats"}'
```

### Search torrents from the terminal

```bash
curl -s -X POST http://127.0.0.1:6888/api \
  -H "Content-Type: application/json" \
  -H "X-Kyoko-Token: <TOKEN>" \
  -d '{"action":"search","query":"ubuntu 24.04 desktop","source":"all","sort_by":"seeders","min_seeders":5}'
```

### Bookmark a torrent result

```bash
curl -s -X POST http://127.0.0.1:6888/api \
  -H "Content-Type: application/json" \
  -H "X-Kyoko-Token: <TOKEN>" \
  -d '{"action":"bookmark_torrent","name":"Ubuntu 24.04","magnet":"magnet:?xt=urn:btih:0123456789abcdef0123456789abcdef01234567","category":"Software","source":"LinuxTracker"}'
```

### Export an encrypted backup vault to a file

```bash
curl -s -X POST http://127.0.0.1:6888/api \
  -H "Content-Type: application/json" \
  -H "X-Kyoko-Token: <TOKEN>" \
  -d '{"action":"export_e2ee_backup","passphrase":"correct-horse-battery-staple"}' \
  > kyoko-backup.enc.json
```

### Restore an encrypted backup vault

```bash
curl -s -X POST http://127.0.0.1:6888/api \
  -H "Content-Type: application/json" \
  -H "X-Kyoko-Token: <TOKEN>" \
  -d "$(jq -n --slurpfile v kyoko-backup.enc.json --arg p 'correct-horse-battery-staple' '{action:"import_e2ee_backup", vault:($v[0].vault // $v[0]), passphrase:$p}')"
```

### List history or bookmarks

```bash
curl -s -X POST http://127.0.0.1:6888/api \
  -H "Content-Type: application/json" \
  -H "X-Kyoko-Token: <TOKEN>" \
  -d '{"action":"get_history","status":"bookmarked","page":1,"page_size":20}'
```

### Trigger RSS polling immediately

```bash
curl -s -X POST http://127.0.0.1:6888/api \
  -H "Content-Type: application/json" \
  -H "X-Kyoko-Token: <TOKEN>" \
  -d '{"action":"poll_rss"}'
```

---

## Smart search examples

How Kyoko cleans up everyday queries before sending them to indexers:

| What you type | What Smart Search keeps | Why |
| --- | --- | --- |
| `please find ubuntu 24.04 desktop torrent` | `ubuntu 24.04 desktop` | Strips filler (`please`, `find`, `torrent`); preserves dotted version `24.04` |
| `best 1080p sci fi movie 2024 download` | `1080p sci fi 2024` | Keeps resolution `1080p` and year `2024`; drops noise (`best`, `movie`, `download`) |
| `show name S02E05 x265 hdr` | `show name s02e05 x265 hdr` | Preserves structured episode (`s02e05`), codec (`x265`), and HDR tokens |
| Long descriptive sentence with 12+ words | Top 8 meaningful tokens + shorter fallback variants | Prevents indexers from returning 0 matches on overly specific queries |
| Minor 1-character typo in a word | Ranked via 1-edit tolerance | Surfaces close matches instead of an empty screen |

If all indexers still return zero results, the **Look for it** button appears so you can jump to your default web search engine with one tap.

---

## Performance tuning tips

### Slow downloads on healthy torrents

1. Confirm there are active seeders in the **Peers** tab or search results.
2. Check whether **Alternative Speed** (`alt_speed_enabled`, shortcut `a`) is accidentally turned on.
3. Verify `bt_port` (`6881`) is not blocked by a local firewall, and keep `enable_upnp` / `enable_natpmp` on if you are behind a home router.
4. Keep `auto_refresh_trackers` enabled for public torrents so dead tracker lists are supplemented with active public trackers.
5. On desktop, check `disk_cache_mb` (default `64`) and `max_parallel` (default `4`); lowering `max_parallel` to `2`–`3` often improves total throughput on slower disks or Wi-Fi links.

### Saving battery and mobile data on Android

- Set **Low battery pause threshold** (`min_battery_percent`) to `15`–`25` so transfers pause automatically when unplugged and low on battery, then resume after charging.
- Enable **Battery saver throttling** and **Metered network throttling** under **Network & Power**.
- Set global download/upload limits (`dl_limit` / `ul_limit`) or use Alternative Speed limits while on mobile data.
- Disable **Seeding** after completion if you do not want continuous background upload traffic on battery.

### Large multi-file torrents

- Enable **Start paused** (`start_paused`) when adding large packs so you can deselect unneeded files in the **Files** tab before allocating disk space.
- Use `file_allocation: "trunc"` (default) for fast sparse creation on modern filesystems; use `falloc` only if you want space reserved upfront.
- When exporting folders from the browser UI, keep `zip_compression_level` on `store` (default) so already-compressed video, audio, or archive files bundle without burning CPU.

### Private trackers

- Disable `enable_dht`, `enable_dht6`, `enable_pex`, and `enable_lpd` on private torrents (marking a torrent **Private** when creating it sets the private flag automatically).
- Keep `auto_refresh_trackers` off for private torrents if your tracker forbids third-party tracker lists.
- Leave `seed_downloads` enabled with your tracker's required `seed_ratio` or `seed_time`.

---

## Appearance and accessibility

Kyoko ships with matching visual controls across platforms:

- **Themes:** `system` (follows OS light/dark setting), `light`, and `dark`.
- **Typography presets:** `editorial` (default pairing), `sans`, `serif`, and `system`.
- **Card density:** `minimal` (compact rows), `balanced` (default), and `detailed` (extra counters and metadata).
- **Time format:** `12h` or `24h`.
- **Saved path display:** Off by default (`show_saved_path_on_cards`) to keep rows clean and avoid exposing filesystem paths during screen sharing.
- **Android haptics:** Tactile feedback on toggles and segmented controls (`haptics_enabled`).
- **Reduced visual clutter:** Normal mode hides specialized engine, proxy, and developer settings behind one explicit **Advanced options** switch.

---

## Example decrypted backup bundle

An exported `kyoko-backup.enc.json` is encrypted ciphertext on disk. Once decrypted with your passphrase, the inner JSON payload follows this structure:

```json
{
  "version": "1.4.0",
  "exported_at": 1735324000,
  "settings": {
    "download_dir": "/home/user/Downloads/KYOKO",
    "theme": "dark",
    "ui_font": "editorial",
    "max_parallel": 4,
    "dl_limit": "0",
    "ul_limit": "0",
    "safe_search": true,
    "security_protection_level": "normal",
    "malware_guard": true,
    "malware_magic_scan": true,
    "ephemeral_mode": false
  },
  "history": [
    {
      "id": "bm_a1b2c3d4",
      "name": "Ubuntu 24.04 Desktop amd64",
      "category": "Software",
      "status": "bookmarked",
      "total_bytes": 6123683840,
      "done_bytes": 0,
      "info_hash": "0123456789abcdef0123456789abcdef01234567",
      "magnet": "magnet:?xt=urn:btih:0123456789abcdef0123456789abcdef01234567",
      "job_dir": "",
      "added_at": 1735324000,
      "finished_at": 1735324000,
      "note": "LinuxTracker"
    }
  ],
  "uploads": [
    {
      "id": "up_12ab34cd",
      "name": "SampleArchive",
      "info_hash": "fedcba9876543210fedcba9876543210fedcba98",
      "magnet": "magnet:?xt=urn:btih:fedcba9876543210fedcba9876543210fedcba98",
      "torrent_path": "",
      "target_path": "/home/user/Downloads/SampleArchive",
      "total_size": 1048576,
      "created_at": 1735324050,
      "private": false
    }
  ]
}
```

When Web/Desktop imports this file, it automatically fills `size`, `size_h`, `save_path`, `source_path`, `source_uri`, `tags`, and `ts`. When Android imports a Web/Desktop backup containing `size`, `save_path`, `source_path`, `tags`, and floating-point timestamps, `vault_compat.rs` maps every field cleanly into `HistoryItem` and `UploadRecord`.

---

## Versioning and upgrade notes

### Upgrading from v1.3.0 to v1.4.0

- **Automatic encryption migration:** Existing plaintext `settings.json`, `history.json`, `uploads.json`, `search_history.json`, `queue.json`, and `shortcuts.json` files are read normally and rewritten as AES-256-GCM envelopes on save. No manual export or reset is required.
- **Android Keystore sealing:** Legacy raw `.kyoko_aes256.key` files are automatically sealed into `.kyoko_aes256.key.sealed` and wiped on launch.
- **Legacy backups still work:** Both older PBKDF2-HMAC-SHA512 vaults and older Android settings-only vaults continue to decrypt and restore cleanly.
- **Android backup UX change:** Encrypted backups now use the Android file picker (`kyoko-backup.enc.json`) instead of copying ciphertext to the clipboard.
- **Python requirement:** `pyproject.toml` requires Python `>=3.10` (`3.11+` recommended).

---

## Contributing

1. Fork the repository and create a branch from `main`.
2. Keep changes focused and run the relevant test suites before opening a pull request:
   - Python: `python3 -m unittest discover -s tests -q`
   - JS / Extension: `node --test tests/js/*.test.mjs`
   - Rust: `cargo test --manifest-path android/rust/Cargo.toml`
   - Android unit tests: `cd android && ./gradlew :app:testSideloadDebugUnitTest`
3. If you touch `android/rust/Cargo.toml`, update `android/rust/Cargo.lock` so `--locked` checks stay green.
4. Keep documentation accurate whenever CLI flags, defaults, release asset names, or `ERROR: NNNNNN` error codes change.
