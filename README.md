# KYOKO

**A local-first BitTorrent and WebRTC workspace built on Python's standard library, `aria2c`, a distraction-free web interface, native Android, Windows, and Linux apps, a terminal TUI, and a Manifest V3 browser companion.**

KYOKO brings desktop torrent orchestration, browser-based WebRTC fallback, torrent creation and seeding, federated index search, SHA-512 safety scanning, and Google Colab / Drive integration into one self-contained tool—with zero third-party web frameworks, zero build steps, and zero telemetry.

---

## Table of Contents

1. [Architecture and Core Philosophy](#1-architecture-and-core-philosophy)
2. [Key Capabilities](#2-key-capabilities)
3. [Requirements and Installation](#3-requirements-and-installation)
4. [Running KYOKO (CLI, Web, Daemon, and TUI)](#4-running-kyoko-cli-web-daemon-and-tui)
5. [Web Workspace Guide](#5-web-workspace-guide)
6. [Browser Extension (Manifest V3)](#6-browser-extension-manifest-v3)
   - 6.5 [Android App (`com.kyoko.app`) & Release APK Signing](#65-android-app-comkyokoapp--release-apk-signing)
   - 6.6 [Desktop Apps (Windows & Linux)](#66-desktop-apps-windows--linux)
7. [Google Colab and Google Drive Integration](#7-google-colab-and-google-drive-integration)
8. [Security and Privacy Architecture](#8-security-and-privacy-architecture)
9. [HTTP and JSON API Reference](#9-http-and-json-api-reference)
10. [Configuration, State Files, and Module Layout](#10-configuration-state-files-and-module-layout)
11. [Development, Testing, and Troubleshooting](#11-development-testing-and-troubleshooting)

---

## 1. Architecture and Core Philosophy

KYOKO is engineered around four foundational principles:

- **Local-First by Default:** Every control surface binds to loopback (`127.0.0.1`) and stores state exclusively on the local machine (`~/.kyoko/`). No external analytics, crash reporters, or cloud accounts are required.
- **Zero-Framework, Zero-Build Delivery:** The entire web workspace, HTTP server, API dispatcher, bencode torrent creator, and security layer run directly on Python 3.10+ standard library modules with vanilla HTML, CSS, and ES6+ JavaScript.
- **Modular 500-Line Discipline:** Every source file across `kyoko/`, `extension/`, and `tests/` is intentionally factored into focused modules capped at 500 lines, enforced automatically by the test suite.
- **Editorial Precision Interface:** The web UI and browser extension follow a calm, high-contrast neutral aesthetic with warm carbon dark and warm parchment light palettes, `Anthropic Sans` / `Anthropic Serif` / `Anthropic Mono` typography, monochrome primary actions, progressive disclosure, and WCAG 2.1 AA keyboard and focus standards.

### System Overview

```text
+--------------------+   +--------------------+   +--------------------+
|   Web Workspace    |   |  Browser Extension |   |  Terminal TUI /    |
|  (Hub, Upload,     |   |  (MV3 Popup, CS,   |   |  Plain REPL /      |
|  Library, Settings)|   |   Offscreen WebRTC)|   |  Google Colab RPC  |
+---------+----------+   +---------+----------+   +---------+----------+
          |                        |                        |
          | HTTP/JSON (Loopback)   | X-Kyoko-Token          | Direct / Callback
          v                        v                        v
+----------------------------------------------------------------------+
|                KyokoHttpServer + Security Middleware                 |
|  IP/CIDR Filter · Origin Guard · Rate Limiter · Token Auth · Jail    |
+----------------------------------+-----------------------------------+
                                   |
                                   v
+----------------------------------------------------------------------+
|                  Unified JSON API Dispatcher                         |
|                  kyoko/engine_parts/dispatch.py                      |
+----------------------------------+-----------------------------------+
                                   |
                                   v
+----------------------------------------------------------------------+
|                    ParallelTorrentManager                            |
|  Queue · Batch · Search · RSS · History · Uploads · Drive · Scanner  |
+-----------------+----------------------------------+-----------------+
                  |                                  |
                  v                                  v
       +---------------------+            +---------------------+
       |     Aria2Engine     |            |     WebRTC Hub      |
       |  (Native BitTorrent |            |  (Browser Swarm     |
       |   JSON-RPC Daemon)  |            |   Fallback Engine)  |
       +---------------------+            +---------------------+
```

---

## 2. Key Capabilities

### Multi-Engine Transfer Orchestration
- **Hybrid Engine Routing:** Choose between `auto`, `normal` (local `aria2c`), `webtorrent` (browser WebRTC swarm), or `both` directly from Settings or the extension popup.
- **Parallel Queue Management:** Configure 1–16 concurrent transfers, global and per-job download/upload speed caps, alternate speed schedules, sequential piece downloading, start-paused defaults, and share ratio/time limits.
- **Flexible Input Ingestion:** Accept magnet URIs (BitTorrent v1 SHA-1 `btih` and v2 SHA-256 `btmh`), bare 40/64-character infohashes, remote `.torrent` URLs, local `.torrent` files via drag-and-drop, and multi-line bulk pastes.

### Editorial Web Workspace
- **Workstation (`/workstation`, legacy `/dashboard`):** Page header with Search torrents, an add-transfer composer (Paste / Import / Add), a live stats strip (download with sparkline, upload, active, disk free), status filter tabs with sort, a visible **Select** mode that swaps the toolbar for bulk Pause / Resume / Save as zip / Remove, a grouped queue (Downloading, Waiting, Completed, Needs attention), a 7-item kebab menu, and a 4-tab Inspect slide-over drawer.
- **Federated Index Search:** Slide-over search drawer supporting public indexes, custom index URL scraping with v1/v2 infohash extraction, minimum-seeder filtering, regex matching, and deduplicated search history with per-chip removal.
- **Torrent Creation & Seeding (`/upload`):** Single-column stacked workflow (Create a torrent card, then the Published list with search, multi-select and bulk stop-seeding) for packaging local files or folders into `.torrent` files with optional piece sizing, private flag, tracker lists, web seeds, and instant seeding.
- **Library (`/history`):** Date-grouped archive (`Today`, `Yesterday`, calendar dates) with filter tabs, search and sort, a **Select** mode for bulk re-add, copy links and delete, and **Clear history** in the page header with a time range (last hour, 24 hours, 7 days, older than 30 days, all time).
- **Two-Pane Settings (`/settings`):** Sticky category rail, floating live search popover with character-match highlighting, instant auto-save controls, inline Local Hub session table, Standard vs. Advanced mode toggle, and a dedicated Keyboard Shortcuts reference and rebinding view.

### Companion Surfaces
- **Terminal TUI & REPL:** Interactive terminal workspace powered by `rich` when installed, with automatic fallback to a zero-dependency interactive REPL.
- **Manifest V3 Browser Extension:** Auto-pairs with your local Hub, intercepts magnet links on web pages, provides live queue controls and unified search from a compact `380x560` popup, and falls back to offscreen WebRTC when offline.
- **Google Colab Native Mode:** Embeds directly inside notebook output cells with native Colab RPC callbacks, one-click browser downloads, and automated Google Drive sync.

---

## 3. Requirements and Installation

### Prerequisites

| Component | Requirement | Notes |
| :--- | :--- | :--- |
| **Python** | `3.10` or newer | Standard library runs the Web UI, HTTP server, API, and daemon with zero `pip` packages. |
| **aria2c** | Recommended | Required for native BitTorrent (`normal` / `auto` mode). Without it, KYOKO falls back to WebRTC mode. |
| **rich** | Optional | Enables the full-screen Terminal TUI layout. Plain REPL works without it. |
| **Browser** | Chromium / Firefox | Required for Web Workspace and Manifest V3 extension (`Firefox >= 109` via Gecko ID). |

### Installing `aria2c`

```bash
# Debian / Ubuntu / ChromeOS Linux (Crostini)
sudo apt update && sudo apt install -y aria2

# macOS (Homebrew)
brew install aria2

# Arch Linux
sudo pacman -S aria2

# Fedora
sudo dnf install -y aria2

# Windows (winget)
winget install aria2.aria2
```

### Installing KYOKO

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko

# Launch the Web Workspace immediately (zero pip packages required)
python3 kyoko.py --web
```

### Optional Terminal TUI Dependencies (PEP 668 Safe)

Modern Debian, Ubuntu, and ChromeOS Python installations mark the system interpreter as `EXTERNALLY-MANAGED` (PEP 668). KYOKO detects this automatically and avoids unsafe global `pip` invocations. Install optional `rich` support using any of the following methods:

```bash
# Option 1: System package (Debian / Ubuntu / ChromeOS Linux)
sudo apt install -y python3-rich

# Option 2: Automatic local virtual environment bootstrap
python3 kyoko.py --install-deps
.venv/bin/python kyoko.py

# Option 3: Manual virtual environment (all operating systems)
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python kyoko.py
```

---

## 4. Running KYOKO (CLI, Web, Daemon, and TUI)

### Command-Line Interface Reference

```text
python3 kyoko.py [sources ...] [options]
```

| Argument / Flag | Default | Description |
| :--- | :--- | :--- |
| `sources` | *(none)* | Zero or more magnet URIs, infohashes, `.torrent` URLs, or local `.torrent` file paths to enqueue immediately on startup. |
| `--dir`, `-d PATH` | Saved setting / `~/Downloads/kyoko` | Target directory for completed and in-progress downloads. |
| `--parallel`, `-p N` | Saved setting (`4`) | Maximum concurrent active downloads (`1` to `16`). |
| `--limit`, `-l RATE` | Saved setting (`0`) | Global download speed cap (e.g., `0` for unlimited, `5M`, `10M`, `500K`). |
| `--port PORT` | `6888` | Preferred local HTTP/API listening port. |
| `--token TOKEN` | Auto-generated | Fixed API authentication token for persistent extension or script pairing. |
| `--web` | `False` | Start the local HTTP server and open the KYOKO Web Workspace in your default browser. |
| `--daemon` | `False` | Run headless in the background for Browser Extension and API clients without opening a browser window. |
| `--no-browser` | `False` | Combined with `--web`, starts the web server without launching a browser tab. |
| `--install-deps` | `False` | Safely creates `.venv/` and installs optional Terminal TUI dependencies (`rich`). |

### Common Launch Modes

```bash
# 1. Open Web Workspace in your browser
python3 kyoko.py --web

# 2. Run headless daemon on a fixed port and token for the Browser Extension
python3 kyoko.py --daemon --port 6888 --token my-persistent-token

# 3. Launch Web Workspace without auto-opening a tab and enqueue a magnet
python3 kyoko.py --web --no-browser "magnet:?xt=urn:btih:..."

# 4. Launch the interactive Terminal TUI (falls back to REPL if rich is absent)
python3 kyoko.py --dir ~/Downloads/torrents --parallel 6 --limit 15M
```

### Startup Banner

In `--web` and `--daemon` modes, KYOKO prints direct local entry points and the active extension token:

```text
  * KYOKO — Web Workspace
    Bind:      127.0.0.1:6888
    Home:      http://127.0.0.1:6888/
    Hub:       http://127.0.0.1:6888/dashboard
    Upload:    http://127.0.0.1:6888/upload
    History:   http://127.0.0.1:6888/history
    Settings:  http://127.0.0.1:6888/settings
    Ext Token: <generated-token>
    Directory: /path/to/downloads
    Press Ctrl+C to stop.
```

### Terminal TUI & Plain REPL Commands

When launched without `--web` or `--daemon`, KYOKO opens its terminal interface while still serving the local web and extension API in the background:

- **Navigation (TUI):** `↑` / `↓` move selection, `:` or `/` opens the command prompt, `y` copies the selected transfer's magnet URI or infohash to the system clipboard (`pbcopy`, `clip`, `wl-copy`, `xclip`, or `xsel`).
- **Slash Commands (TUI & REPL):**
  - `/add <uri>` — Enqueue a magnet link, infohash, or `.torrent` path
  - `/pause [id|all]` — Pause a specific transfer or all active transfers
  - `/resume [id|all]` — Resume a specific transfer or all paused transfers
  - `/remove <id>` — Remove a transfer (prompts for confirmation in TUI)
  - `/mode <auto|normal|webtorrent|both>` — Switch the active engine routing mode
  - `/alt` — Toggle alternate speed limits
  - `/status` — Print aggregate download/upload speeds and job progress table
  - `/quit` — Gracefully shut down transfers, `aria2c`, and the local HTTP server

---

## 5. Web Workspace Guide

### Chrome and Layout Architecture

KYOKO enforces strict visual separation between application workspaces, the landing page, and documentation:

| Route Group | Routes | Chrome Layout |
| :--- | :--- | :--- |
| **App Workspace** | `/dashboard`, `/upload`, `/history`, `/settings` | Persistent collapsible left sidebar (`248px` expanded / `52px` collapsed, persisted in `kyoko_sb_collapsed`) with live `Recent transfers` list and bottom Local Hub status pill. No fixed top header and no page footer. |
| **Homepage** | `/`, `/home` | Minimal borderless editorial top navigation bar, centered editorial hero, 3-column feature bento grid, live local status strip, and a dark `#141413` 4-column footer with `Privacy choices`. |
| **Help & Legal** | `/help`, `/privacy`, `/terms`, `/security` | Minimal `60px` utility bar (brand, Help / Privacy / Terms / Security links, `Open Workstation`), documentation/editorial layout, and a subtle legal footer strip. |

### Workstation (`/workstation`)

- **Live Stats Strip:** Download speed with an inline SVG sparkline and peak rate, upload speed with session total, active vs. total transfers with peer and queue counts, and free disk space.
- **Add-Transfer Composer (`.composer`):** One bar with the magnet/hash input and equal-height **Paste**, **Import** (`.torrent` picker) and **Add** buttons. Dragging `.torrent` files onto the workspace or pasting multi-line magnet lists enqueues them automatically using your configured defaults from Settings (`sequential`, `start_paused`, `torrent_engine_mode`).
- **Filter Tabs & Quiet Queue List:** Underlined status tabs (`All`, `Active`, `Paused`, `Completed`, `Errors`) paired with a clean magnifying-glass filter field. Each transfer renders as a flat hairline-separated row with a semantic status dot, monospace telemetry (`progress · size · speed · ETA · peers`), a `2px` progress track on active items, and hover-reveal actions (`Pause/Resume`, `Inspect`, and `...`).
- **Streamlined 7-Item Kebab Menu:**
  - *Files & View:* `Inspect & files`, `Open folder`, `Save to device`
  - *Manage:* `Copy magnet`, `Rename`, `Recheck integrity`
  - *Destructive:* `Remove` (opens confirmation dialog with optional file deletion)
- **4-Tab Inspect Slide-Over Drawer:**
  - **Overview:** Live telemetry grid, download path with copy button, infohash with copy button, and inline QR code sharing.
  - **Files:** Selective file priority checkboxes and per-file download links.
  - **Peers & Trackers:** Live peer/tracker status and inline tracker addition.
  - **Actions & Safety:** Queue ordering (`Move up`, `Move down`), `Force start`, `Recheck integrity`, and on-demand **SHA-512 & Malware Safety Scan**.

### Search Torrents Drawer

- **Clean Search Bar:** Empty magnifying-glass input with Enter-to-submit, inline clear button, source selector (`All`, public indexes, Archive, custom indexes), sort selector, and minimum-seeder filter.
- **Intentional Search History:** Queries (`>= 2` characters, deduplicated, capped at 8) are persisted in `kyoko_search_hist_v1` only on explicit submission or result interaction—never on intermediate typing keystrokes. Every history chip includes an individual `×` delete button alongside `Clear all`.

### Upload & Seeding (`/upload`)

- **Single-Column Stacked Flow (`720px` max width):** Keeps torrent creation above and published torrents below, separated by a crisp hairline divider.
- **Create Torrent:** Drag-and-drop zone with `Choose file` / `Choose folder` triggers, `Source path`, `Name`, and a collapsible `Advanced options` accordion (piece length, private flag, tracker announce URLs, web seeds, comment), finalized by a monochrome `Create & seed` action.
- **Published Torrents:** Flat hairline list with inline filter and hover-reveal `Copy magnet`, `Download .torrent`, `QR`, and `Remove` actions.

### Library (`/history`)

- **Date-Grouped Archive:** Organizes completed, removed, and failed transfers under chronological headers (`Today`, `Yesterday`, `Weekday D Mon`).
- **Quick Filtering:** Empty magnifying-glass search (`Ctrl+F`), underlined status tabs (`All`, `Completed`, `Removed`, `Failed`), sort control, JSON export, and typed-confirmation history clearing.

### Settings (`/settings`)

- **Two-Pane Navigation:** Sticky `224px` left rail grouped into core preferences (`General`, `Appearance`, `Downloads`, `Engine`), connectivity (`Network`, `Notifications`, `Shortcuts`, `Privacy & Security`), and `Advanced` / `Danger Zone`.
- **Live Search Popover (`#settingsSearchPopover`):** Typing into the rail search field opens a floating dropdown highlighting matched characters in blue (`--accent-focus`), supporting `↑` / `↓` / `Enter` / `Esc` navigation that switches categories, scrolls smoothly to the target setting, and flashes the row.
- **Standard vs. Advanced Mode:** Hides low-level protocol, RPC, and security-tuning controls by default; toggleable at any time via `Switch to Advanced settings`.
- **Keyboard Shortcuts Section:** Dedicated two-column shortcut reference and rebinding interface inside Settings.

### Default Keyboard Shortcuts

| Shortcut | Scope | Action |
| :--- | :--- | :--- |
| `Ctrl+K` / `⌘K` | Global | Open Command Palette (`All`, `Transfers`, `Pages`, `Settings`, `Actions`) |
| `[` | App Workspace | Collapse or expand the left navigation sidebar |
| `N` | Workstation | Focus the one-liner magnet/hash composer |
| `/` | Workstation | Open the Search Torrents slide-over drawer |
| `Ctrl+F` | Library | Focus the Library search input |
| `Space` | Workstation | Pause or resume the selected transfer |
| `Esc` | Global | Close the active modal, drawer, popover, or command palette |

### Help Center & Legal Pages

- **Help Center (`/help`):** Centered serif hero with live-filtering search bar, 6 collection cards (`Getting Started`, `Engine & Speed`, `Browser Extension`, `Creating & Seeding`, `Privacy & Security`, `Troubleshooting`), and a 3-column documentation layout with a sticky `On this page` scroll-spy TOC.
- **Legal & Security (`/privacy`, `/terms`, `/security`):** `720px` editorial serif prose, 5-column hairline metadata strip (`Effective`, `Type`, `Audience`, `Scope`, `Print page`), sticky numbered section dropdown TOC, Cookie & Local Storage purpose table, and `Manage cookie preferences` modal trigger.

### Design System, Typography, and Accessibility

Both the Web Workspace and Browser Extension share a unified token system defined in `kyoko/ui_css_base.py` and `extension/popup.css`:

| Token Role | Dark Mode (Warm Carbon) | Light Mode (Warm Parchment) | Usage |
| :--- | :--- | :--- | :--- |
| **Canvas** | `#141413` | `#FAF9F5` | Primary workspace background |
| **Sidebar / Rail** | `#191918` | `#F5F4ED` | Persistent navigation rail |
| **Surface** | `#1F1F1D` | `#FFFFFF` | Composer bar, modals, popovers |
| **Primary Ink** | `#ECEBE6` | `#141413` | Headings, active labels, body copy |
| **Secondary Ink** | `#A3A198` | `#5E5D57` | Subtitles, metadata, inactive nav |
| **Primary CTA** | `#FAF9F5` / `#141413` ink | `#141413` / `#FAF9F5` ink | Monochrome primary buttons |
| **Brand Accent** | `#D97757` | `#C6613F` | Brand mark, progress fill, sparkline |
| **Focus Accent** | `#5B9CF6` | `#2563EB` | Focus rings, active switches, search match highlights |

- **Typography:** Pairs `Anthropic Serif` for editorial titles and legal prose with `Anthropic Sans` for UI controls and `Anthropic Mono` (`tabular-nums`) for speeds, ports, percentages, and infohashes, with matched offline system fallbacks.
- **Accessibility (WCAG 2.1 AA):** Enforces high-contrast ink ratios, explicit `:focus-visible` outlines, native `<input type="checkbox" role="switch">` toggles, `tablist` / `menu` / `listbox` ARIA roles, `aria-live="polite"` toast regions, and full `@media (prefers-reduced-motion: reduce)` support.

---

## 6. Browser Extension (Manifest V3)

The `extension/` directory ships a Manifest V3 companion extension compatible with Chrome, Edge, Brave, Chromium, and Firefox (`109+`).

### Extension Features

- **One-Click Auto-Sync:** Automatically discovers your local KYOKO Hub via `GET /api/ext_pair` on loopback and stores the port, auth token, and engine mode.
- **Magnet Interception & Context Menus:** `content.js` detects `magnet:` links on web pages and routes clicks to KYOKO when auto-intercept is enabled; right-click context menus allow sending any link directly to the Hub.
- **Compact `380x560` Popup:**
  - **Queue Tab:** One-liner quick-add bar, live `st.jobs` list with progress hairlines, inline `Pause` / `Resume` / `Remove` actions via `POST /api/action`, and live monospace footer telemetry (`agg_dl` / `agg_ul`).
  - **Search Tab:** Single unified smart search bar (automatically detects `http://` or `https://` custom index URLs vs. keyword searches across public indexes including Archive), Enter-to-submit, and one-click `+ Add`.
  - **Settings Tab:** Local Hub port and token configuration with visibility toggle, `Auto-Sync` button, 4-mode Engine selector (`Auto`, `Normal`, `WebRTC`, `Both`), magnet auto-intercept switch, and Light/Dark theme sync.
- **Offline WebRTC Offscreen Engine:** Uses `offscreen.html` and `offscreen.js` to keep browser-based WebRTC transfers alive when the local Python daemon is offline.

### Loading the Extension Locally

#### Chrome / Brave / Edge
1. Open `chrome://extensions` (or `brave://extensions` / `edge://extensions`).
2. Enable **Developer mode** in the top-right corner.
3. Click **Load unpacked** and select the `extension/` directory inside this repository.
4. Start KYOKO locally (`python3 kyoko.py --web` or `--daemon`), open the extension popup, go to **Settings**, and click **Auto-Sync**.

#### Firefox (`>= 109.0`)
1. Open `about:debugging#/runtime/this-firefox`.
2. Click **Load Temporary Add-on...** and select `extension/manifest.json`.

### Extension Permissions Scope

| Permission | Purpose |
| :--- | :--- |
| `storage` | Persists Hub port, auth token, theme preference, and engine mode locally. |
| `contextMenus` | Adds "Send to KYOKO" right-click actions on magnet and `.torrent` links. |
| `notifications` | Surfaces completion and connection status alerts. |
| `alarms` | Schedules lightweight background Hub health checks. |
| `offscreen` | Hosts the browser WebRTC swarm runtime when operating without the local daemon. |
| `host_permissions` | Strictly scoped to `http://127.0.0.1/*` and `http://localhost/*`—no remote hosts. |

### Extension Component Responsibilities

| File | Role |
| :--- | :--- |
| `extension/background.js` | Service worker managing `/api/ext_pair` discovery, context menu dispatch, badge state, and tab navigation to `/dashboard`. |
| `extension/content.js` | Lightweight content script that intercepts `magnet:` anchor clicks when auto-intercept is enabled. |
| `extension/popup.html` / `.css` / `.js` | Fixed `380x560` popup implementing the `HubAPI` adapter (`/api/poll`, `/api/action`, `/api/settings`), Queue, Smart Search, and Settings views. |
| `extension/offscreen.html` / `.js` | Manifest V3 offscreen document hosting WebRTC peer connections when the local Python daemon is offline. |

---

## 6.5 Android App (`com.kyoko.app`) & Release APK Signing

KYOKO includes a native Android app (`android/`, package ID `com.kyoko.app`) on `main` (and `android-apk`) that embeds Python 3.13 via **Chaquopy** together with an in-app local KYOKO server, native `Theme.SplashScreen` startup, direct-to-Workstation mobile routing (skipping the marketing homepage), Android 15+ edge-to-edge inset handling, dynamic theme syncing via `KyokoNative.setTheme()`, WebView security hardening, and R8 code/resource shrinking.

### Building a Signed Release APK Locally

1. **Generate a release keystore** (keep this `.jks` file private and never commit it):
   ```bash
   keytool -genkeypair -v -keystore kyoko-release.jks -alias kyoko \
     -keyalg RSA -keysize 2048 -validity 10000
   ```
2. **Export the signing environment variables** and assemble the release APK:
   ```bash
   export KEYSTORE_PATH=/absolute/path/to/kyoko-release.jks
   export KEYSTORE_PASSWORD="your-store-password"
   export KEY_ALIAS="kyoko"
   export KEY_PASSWORD="your-key-password"

   cd android
   ./gradlew :app:assembleRelease
   ```
   The signed APK is output to `android/app/build/outputs/apk/release/app-release.apk`. (If the signing variables are omitted, Gradle falls back to debug signing for local testing.)

### Configuring GitHub Actions Automated APK Builds

To have `.github/workflows/build-all.yml` automatically build and sign release APKs on every push or workflow dispatch:

1. **Base64-encode your keystore** (single line, no line breaks):
   ```bash
   base64 -w 0 kyoko-release.jks
   # macOS: base64 -i kyoko-release.jks | tr -d '\n'
   ```
2. Open your GitHub repository → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**, and add these 4 secrets:
   - `SIGNING_KEYSTORE_BASE64`: the single-line base64 string from step 1
   - `SIGNING_STORE_PASSWORD`: your keystore password
   - `SIGNING_KEY_ALIAS`: your key alias (e.g. `kyoko`)
   - `SIGNING_KEY_PASSWORD`: your key password
3. Trigger the **Build Kyoko (Android, Windows & Linux)** workflow from the **Actions** tab (or push to `main` / `android-apk`) and download the `Kyoko` APK artifact.

---

## 6.6 Desktop Apps (Windows & Linux)

KYOKO includes lightweight standalone desktop wrappers in `windows/` and `linux/` that keep the full web UI and features identical while routing `/` and `/home` straight to **`/workstation`** (skipping the marketing homepage). Instead of bundling Electron or a second browser engine, both wrappers run the local Python server + `aria2c` daemon and reuse the OS WebView (`pywebview` with Edge WebView2 on Windows, WebKitGTK on Linux), falling back cleanly to a standalone Edge/Chrome/Chromium/Brave `--app=` window when needed.

Shared features across both desktop apps:
- **Direct-to-Workstation routing** with identical `/workstation`, `/upload`, `/history`, `/settings`, and `/help` views
- **Theme-matched startup background** (`#FAF9F5` light / `#262624` dark) synced from your saved theme setting
- **Single-instance locking** and automatic free-port selection (re-opening focuses/opens the active session)
- **Graceful shutdown** of the HTTP server, queue manager, and `aria2c` daemon on window close, `SIGINT`, or `SIGTERM`
- **CLI flags:** `--port`, `--download-dir`, `--state-dir`, `--aria2-bin`, and `--no-gui`

### Windows (`windows/`)

- **Default paths:** Downloads in `%USERPROFILE%\Downloads\Kyoko`, state/settings in `%LOCALAPPDATA%\Kyoko`
- **Run from source:**
  ```bat
  pip install -r windows\requirements.txt
  python windows\kyoko_windows.py
  ```
- **Build `Kyoko.exe`:**
  ```bat
  windows\build_windows.bat
  ```
  Automatically installs dependencies (including Pillow), generates a multi-size `kyoko.ico` from `extension\icons\icon128.png`, downloads official `aria2c.exe` if missing, and outputs `windows\dist\Kyoko\Kyoko.exe`.

### Linux (`linux/`)

- **Default paths:** Downloads in `$XDG_DOWNLOAD_DIR/Kyoko` (default `~/Downloads/Kyoko`), state/settings in `$XDG_STATE_HOME/kyoko` (default `~/.local/state/kyoko`)
- **Run from source:**
  ```bash
  pip install -r linux/requirements.txt
  python3 linux/kyoko_linux.py
  ```
- **Install desktop launcher & auto-install missing dependencies:**
  ```bash
  chmod +x linux/install_desktop.sh
  ./linux/install_desktop.sh
  ```
  Checks for missing `aria2` and WebKitGTK bindings (`python3-gi`, `gir1.2-webkit2-4.1` on Debian/Ubuntu/ChromeOS; Fedora and Arch equivalents), installs them via the system package manager, installs the app icon, and writes `~/.local/share/applications/kyoko.desktop`.
- **Build standalone binary:**
  ```bash
  chmod +x linux/build_linux.sh
  ./linux/build_linux.sh
  ```
  Bundles `aria2c`, `kyoko.png`, and `install_desktop.sh` into `linux/dist/kyoko/`.

### Automated Desktop Builds (GitHub Actions)

`.github/workflows/build-all.yml` automatically runs the unit tests and builds both **`Kyoko-Windows.zip`** (with bundled `aria2c.exe` and `.ico`) and **`Kyoko-Linux.tar.gz`** (with bundled `aria2c`, `kyoko.png`, and `install_desktop.sh`) on pushes to `main`, pull requests, and manual dispatch.

---

## 7. Google Colab and Google Drive Integration

KYOKO runs directly inside Google Colab notebooks without needing external tunnels or manual port forwarding.

### Two-Line Colab Launch

```python
!rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko
%run kyoko/kyoko.py
```

### How Colab Mode Works

- **Automatic Environment Detection:** `kyoko/config.py` detects `google.colab` (`IN_COLAB`) and automatically switches `kyoko.py` into `main_colab()`.
- **Native RPC Callback Bridge:** Registers `kyoko.poll`, `kyoko.add`, `kyoko.action`, `kyoko.settings`, and `kyoko.colab_download` via `google.colab.output.register_callback`, allowing the embedded iframe Hub UI to communicate directly with the Python kernel without exposed public URLs.
- **Google Drive Sync:** Supports mounting Google Drive (`mount_drive`), syncing individual completed jobs (`sync_drive`), syncing all unsynced items (`sync_all_drive`), and automatic post-completion Drive uploads (`drive_auto_sync`, configurable target `drive_folder`).
- **Browser Download & ZIP Bundling:** Packages multi-file transfers into safe ZIP archives (`prepare_zip`, `zip_items`) and triggers direct browser downloads via `google.colab.files.download`.
- **Colab Guardrails:** Settings that do not apply in ephemeral Colab runtimes (such as local LAN binding or OS folder opening) are cataloged in `COLAB_UNSUPPORTED_SETTINGS` and handled gracefully.

### RSS Feed Automation and Custom Search Indexes

Beyond interactive Hub and extension searches, KYOKO supports automated feed monitoring and custom index endpoints:

- **RSS Feed Rules (`add_rss`, `remove_rss`, `poll_rss`):** Register RSS/Atom feed URLs with regex match patterns and target categories. KYOKO polls enabled feeds and automatically enqueues matching releases without duplicating already-seen items.
- **Custom Index Scraping (`search_custom_url`, `add_custom_search`):** Supply any search URL template containing `{q}` (for example, `https://index.example/search?q={q}`) or a direct page URL. `kyoko/engine_parts/search_custom.py` validates the URL against SSRF rules, fetches the page, and extracts both BitTorrent v1 (`urn:btih:<40-hex>`) and v2 (`urn:btmh:1220<64-hex>`) magnets and hashes cleanly.

---

## 8. Security and Privacy Architecture

KYOKO treats every torrent payload, tracker URL, and local API request as untrusted input. Security controls are implemented in `kyoko/server_middleware.py`, `kyoko/server_routes.py`, `kyoko/security.py`, and `kyoko/security_crypto.py`.

### Network & Access Controls
- **Loopback-Only Binding:** `KyokoHttpServer` binds strictly to `127.0.0.1` by default. Optional LAN access requires explicit opt-in and enforces CIDR allowlist validation (`lan_allowlist`).
- **Token Authentication:** Every `POST` API call and file download requires a valid high-entropy token passed via `X-Kyoko-Token`, query parameter, or `HttpOnly` session cookie. Tokens can be rotated live via `POST /api/rotate_token`.
- **Origin & CSRF Guard:** Rejects cross-origin `POST` requests unless they originate from loopback or an authorized `chrome-extension://` / `moz-extension://` context.
- **Per-IP Rate Limiting:** Enforces separate sliding-window rate limits for general API requests (`api_rate_limit`) and index searches (`search_rate_limit`), returning HTTP `429` with `retry_after`.
- **Loopback-Only Extension Pairing:** `GET /api/ext_pair` only responds to loopback clients with no origin or a browser-extension origin.

### Filesystem & Content Safety
- **Realpath Symlink & Traversal Jail:** File download endpoints resolve `os.path.realpath()` and verify that the target stays strictly within `WORK_DIR` or `STATE_DIR`, logging blocked traversal attempts to the security audit log.
- **SHA-512 Integrity & Malware Scanner (`scan_path_security`):**
  - Streams SHA-512 digests for single files or directory manifests (up to 500 files).
  - Flags dangerous executable/script extensions (`DANGEROUS_EXTENSIONS`), double-extension spoofing (e.g., `document.pdf.exe` via `BENIGN_MASK_EXTENSIONS`), and executable magic-byte headers (`MAGIC_SIGNATURES` such as MZ/PE, ELF, Mach-O, shebang scripts).
  - Signs scan digests cryptographically with `KyokoCrypto.sign_sha512`.
- **Safe ZIP Extraction & Bundling:** Guards archive creation and extraction against zip-slip path traversal and oversized payloads.
- **SSRF Protection:** Validates custom index search URLs before outbound requests to prevent requests against private/internal network ranges.

### Cryptography, Vault Backups & Panic Wipe
- **RSA / HMAC Crypto (`KyokoCrypto`):** Generates and stores local key material with private file permissions (`0600`), supports live key rotation (`POST /api/rotate_rsa`), and signs exported configuration backups.
- **Passphrase-Protected E2EE Vaults:** Export and import encrypted configuration and state vaults (`export_e2ee_backup` / `import_e2ee_backup`).
- **Panic Wipe & Data Erasure:** `panic_wipe` and `delete_all_user_data` (gated behind typed confirmation in Settings → Danger Zone) purge active jobs, history, search logs, and local state cleanly.

---

## 9. HTTP and JSON API Reference

All `POST` requests require `Content-Type: application/json` and authentication via `X-Kyoko-Token: <token>` (or the session cookie issued on HTML page visits). Maximum request body size is `32 MB`.

### GET Endpoints

| Endpoint | Auth | Description |
| :--- | :--- | :--- |
| `GET /health` | None | Returns `{"ok": true, "app": "KYOKO", "port": 6888}`. |
| `GET /api/ext_pair` | Loopback + Ext | Returns `{ok, app, port, token, torrent_engine_mode}` for automatic extension pairing. |
| `GET /`, `/dashboard`, `/upload`, `/history`, `/settings` | Loopback | Serves the Web Workspace pages and sets the local auth cookie. |
| `GET /help`, `/privacy`, `/terms`, `/security` | Loopback | Serves Help Center and Legal/Security documentation. |
| `GET /download?p=<b64_path>` | Token / Cookie | Streams a jailed local file from `WORK_DIR` or `STATE_DIR`. |

### POST Endpoints

| Endpoint | Purpose |
| :--- | :--- |
| `POST /api/poll` | Returns the full live `manager.snapshot()` (`jobs`, `agg_dl`, `agg_ul`, `active_cnt`, `done_cnt`, `settings`). |
| `POST /api/add` | Enqueues magnets/hashes/files: `{text, files, category, tags, start_paused, auto_drive}`. |
| `POST /api/settings` | Reads (`{}`) or updates settings key-value pairs and returns updated `state`. |
| `POST /api/action` | Unified action dispatcher accepting `{action, job_id, ...}` and returning `{ok, ..., state}`. |
| `POST /api/security_info` | Returns bind host, port, token preview/full, LAN status, rate limits, and public crypto info. |
| `POST /api/security_logs` | Returns recent security audit entries (`BLOCKED_ORIGIN`, `UNAUTHORIZED_API`, `RATE_LIMIT`, `PATH_TRAVERSAL_BLOCKED`). |
| `POST /api/rotate_token` | Rotates the API token and updates the session cookie. |
| `POST /api/rotate_rsa` | Rotates the local RSA signing keypair. |

### `/api/action` Action Matrix

| Category | Supported `action` Values |
| :--- | :--- |
| **Transfer Control** | `pause`, `resume`, `remove`, `pause_all`, `resume_all`, `clear_finished`, `force_start`, `recheck`, `bulk_action` |
| **Queue & Metadata** | `get_details`, `select_files`, `set_parallel`, `set_speed_limit`, `set_ul_limit`, `toggle_alt_speed`, `set_sequential`, `toggle_job_sequential`, `set_job_limits`, `set_job_meta`, `set_share_limits`, `add_trackers`, `move_job`, `rename`, `move_location`, `open_in_folder` |
| **Search & RSS** | `search`, `search_custom_url`, `add_custom_search`, `remove_custom_search`, `get_search_history`, `add_search_history`, `delete_search_history`, `clear_search_history`, `add_rss`, `remove_rss`, `poll_rss` |
| **History & Uploads** | `get_history`, `delete_history`, `delete_history_range`, `bulk_delete_history`, `clear_history`, `create_torrent`, `get_uploads`, `delete_upload`, `bulk_delete_uploads`, `browse_dir`, `create_dir` |
| **Drive & Archives** | `set_auto_drive`, `mount_drive`, `sync_drive`, `sync_all_drive`, `prepare_zip`, `consume_zip_ready`, `zip_items` |
| **Settings & Security** | `update_settings`, `reset_settings`, `export_settings`, `import_settings`, `get_shortcuts`, `save_shortcuts`, `reset_shortcuts`, `get_logs`, `scan_item`, `export_backup`, `import_backup`, `export_e2ee_backup`, `import_e2ee_backup`, `panic_wipe`, `delete_all_user_data` |

### Example `curl` Requests

```bash
# Check local Hub health
curl -s http://127.0.0.1:6888/health

# Poll live transfer snapshot
curl -s -X POST http://127.0.0.1:6888/api/poll \
  -H "Content-Type: application/json" \
  -H "X-Kyoko-Token: YOUR_TOKEN" \
  -d '{}'

# Enqueue a magnet link
curl -s -X POST http://127.0.0.1:6888/api/add \
  -H "Content-Type: application/json" \
  -H "X-Kyoko-Token: YOUR_TOKEN" \
  -d '{"text":"magnet:?xt=urn:btih:0123456789abcdef0123456789abcdef01234567","start_paused":false}'

# Pause a specific transfer
curl -s -X POST http://127.0.0.1:6888/api/action \
  -H "Content-Type: application/json" \
  -H "X-Kyoko-Token: YOUR_TOKEN" \
  -d '{"action":"pause","job_id":"JOB_ID"}'

# Search public indexes
curl -s -X POST http://127.0.0.1:6888/api/action \
  -H "Content-Type: application/json" \
  -H "X-Kyoko-Token: YOUR_TOKEN" \
  -d '{"action":"search","query":"ubuntu 24.04","source":"all","page":1}'
```

### Live Snapshot Payload Schema (`POST /api/poll`)

```json
{
  "jobs": [
    {
      "id": "job_01",
      "name": "Ubuntu 24.04 LTS Desktop",
      "status": "downloading",
      "pct": 64.2,
      "dl_speed": 8808038,
      "ul_speed": 1258291,
      "total_bytes": 2372969472,
      "done_bytes": 1523446400,
      "peers": 18,
      "eta": 92,
      "info_hash": "0123456789abcdef0123456789abcdef01234567",
      "category": "Default",
      "sequential": false
    }
  ],
  "agg_dl": 8808038,
  "agg_ul": 1258291,
  "active_cnt": 1,
  "done_cnt": 0,
  "settings": {
    "torrent_engine_mode": "auto",
    "max_parallel": 4,
    "theme": "dark"
  }
}
```

---

## 10. Configuration, State Files, and Module Layout

### Local State Directory (`~/.kyoko/`)

KYOKO stores all persistent state inside `~/.kyoko/` (with private permissions on sensitive files):

- `settings.json` — Persisted user configuration and shortcut overrides
- `history.json` — Transfer library records
- `uploads.json` & `created/` — Metadata and generated `.torrent` files from `/upload`
- `api_token` & key files — Local authentication token and `KyokoCrypto` key material (`chmod 600`)
- `security_audit.log` — Local audit log for blocked origins, rate limits, and traversal attempts

### Key Settings Reference (`kyoko/config_defaults.py`)

| Group | Key Settings |
| :--- | :--- |
| **Appearance** | `theme` (`dark`, `light`, `system`), `time_format` (`12h`, `24h`), `card_detail_level`, `show_saved_path_on_cards`, `show_save_to_device_btn` |
| **Downloads** | `download_dir`, `max_parallel` (`1–16`), `sequential`, `start_paused`, `categories`, `seed_ratio`, `seed_time` |
| **Engine** | `torrent_engine_mode` (`auto`, `normal`, `webtorrent`, `both`), `webtorrent_enabled`, `webtorrent_fallback` |
| **Network** | `dl_limit`, `ul_limit`, `alt_dl_limit`, `alt_ul_limit`, `lan_enabled`, `lan_port`, `lan_allowlist`, `custom_search_urls`, `search_source_default`, `min_seeders_default` |
| **Notifications** | `notify_on_complete`, `notify_on_error`, `notify_toasts`, `notify_sound`, `notify_custom_sound_name`, `notify_browser_desktop` |
| **Drive & Colab** | `drive_auto_sync`, `drive_folder` |
| **Security** | `api_rate_limit`, `search_rate_limit`, `blocked_extensions`, `magic_byte_scan` |

### Repository & Module Structure

```text
kyoko/
├── kyoko.py                      # Main CLI, Web, Daemon, TUI, and Colab entry point
├── pyproject.toml                # Project metadata, ruff lint config, pytest config
├── requirements.txt              # Optional TUI dependency (rich)
├── extension/                    # Manifest V3 Browser Extension
│   ├── manifest.json             # MV3 manifest (Chrome/Edge/Brave/Firefox)
│   ├── background.js             # Service worker: auto-pair, context menus, routing
│   ├── content.js                # Magnet link detection and interception
│   ├── offscreen.html / .js      # Offscreen WebRTC swarm runtime
│   ├── popup.html / .css / .js   # 380x560 popup UI (Queue, Search, Settings)
│   ├── build_icons.py            # Extension icon generator
│   └── icons/                    # 16, 32, 48, 128px PNG icons
├── kyoko/                        # Core Python package
│   ├── config.py                 # Runtime paths, PEP 668 guard, tracker fetcher, settings I/O
│   ├── config_defaults.py        # Default settings schema & Colab compatibility map
│   ├── engine.py                 # ParallelTorrentManager mixin assembly & exports
│   ├── engine_parts/             # Modular engine mixins
│   │   ├── aria2.py              # aria2c daemon lifecycle & JSON-RPC client
│   │   ├── dispatch.py           # Unified JSON API endpoint dispatcher
│   │   ├── drive_zip.py          # Google Drive sync & safe ZIP bundling
│   │   ├── helpers.py            # Shared formatting & engine utilities
│   │   ├── history_uploads.py    # Library history & published torrent registry
│   │   ├── jobs_batch.py         # Magnet/hash/.torrent ingestion & batch creation
│   │   ├── jobs_control.py       # Pause, resume, remove, rename, recheck, limits
│   │   ├── monitor.py            # Live polling loop & snapshot aggregation
│   │   ├── rss_security.py       # RSS feed polling, safety scans, vaults, panic wipe
│   │   ├── search_core.py        # Federated public torrent index search
│   │   ├── search_custom.py      # Custom index URL scraper (v1/v2 hash extraction)
│   │   └── settings_queue.py     # Settings persistence, shortcuts, queue ordering
│   ├── server.py                 # Threaded loopback HTTP server lifecycle
│   ├── server_middleware.py      # IP/CIDR filter, Origin check, token auth, rate limiter
│   ├── server_routes.py          # GET/HEAD/POST routing & download path jail
│   ├── security.py               # SHA-512 scanner, safe ZIP, E2EE vault, SSRF, panic wipe
│   ├── security_crypto.py        # Token storage, RSA/HMAC signing, magic-byte signatures
│   ├── torrent_maker.py          # Pure-Python bencode .torrent file generator
│   ├── tui.py / tui_render.py    # Interactive Terminal TUI & plain REPL
│   ├── assets.py                 # Embedded brand assets
│   ├── ui_tokens.py              # Page shell, sidebar, homepage nav/footer, docs bar
│   ├── ui_icons.py               # Standardized 1.5px stroke inline SVG icon system
│   ├── ui_css.py                 # Stylesheet assembler
│   ├── ui_css_base.py            # Design tokens, dark/light themes, resets, controls
│   ├── ui_css_components.py      # Sidebar, popovers, modals, drawers, command palette
│   ├── ui_css_pages.py           # Hub, Upload, Library, Settings, Home, Docs layouts
│   ├── ui_css_extra.py           # Extended editorial, legal, and responsive rules
│   ├── ui_js.py / ui_js_core.py  # Core fetch/API client and DOM helpers
│   ├── ui_js_widgets.py          # Toasts, theme sync, dialogs, Cookie Preferences modal
│   ├── ui_js_extras.py           # Command Palette (Ctrl+K), sidebar state, shortcuts
│   ├── ui_pages.py               # Page renderer exports & 404 handler
│   ├── page_home.py              # Editorial Homepage (/)
│   ├── web_ui.py                 # Workstation (/workstation) HTML & Colab bar
│   ├── web_ui_js.py              # Hub JS assembler
│   ├── web_ui_js_queue.py        # Queue rows, 7-item kebab menu, 4-tab Inspect drawer
│   ├── web_ui_js_drawers.py      # Composer, Search drawer, search history state machine
│   ├── web_ui_webrtc.py          # Browser WebRTC swarm client
│   ├── page_upload.py            # Stacked Upload & Seeding page (/upload)
│   ├── page_history.py           # Date-grouped Library page (/history)
│   ├── ui_settings.py            # Two-pane Settings layout & rail
│   ├── ui_settings_schema.py     # Settings sections, field definitions, Shortcuts table
│   ├── ui_settings_js.py         # Live search popover highlighting & auto-save logic
│   └── ui_docs.py                # Help Center (/help) & Legal/Security pages
└── tests/                        # Automated test suite
    ├── test_http_middleware.py   # Loopback, CIDR allowlist, and rate limiter tests
    ├── test_modular_imports.py   # Module imports, mixin contract, and 500-line cap test
    ├── test_ui_pages.py          # Page rendering, chrome separation, and UI contract tests
    └── test_v2_features.py       # Extension, docs, custom hash extraction, live HTTP tests
```

---

## 11. Development, Testing, and Troubleshooting

### Running the Test Suite

```bash
# Run all tests with Python's built-in unittest runner (zero dependencies)
python3 -m unittest discover -s tests -v

# Or run with pytest if installed
pytest

# Lint Python code with ruff
ruff check kyoko tests kyoko.py

# Validate browser extension JavaScript syntax
node --check extension/popup.js extension/background.js extension/content.js
```

### Architectural Guardrails for Contributors

1. **500-Line Module Cap:** `tests/test_modular_imports.py` verifies that no `.py`, `.js`, `.css`, or `.html` file exceeds 500 lines. Split cohesive logic into dedicated sub-modules rather than growing monolithic files.
2. **Zero External Web Dependencies:** Do not introduce npm build pipelines, CSS frameworks, or external JS UI libraries into `kyoko/` or `extension/`.
3. **Accessibility & Motion:** Preserve `:focus-visible` outlines, keyboard navigation (`Tab`, `Arrow` keys, `Enter`, `Esc`), ARIA roles (`tablist`, `menu`, `switch`, `listbox`), and `@media (prefers-reduced-motion: reduce)` across all views.
4. **Loopback & Security Invariants:** Never bypass token authentication, Origin validation, or the download realpath jail when adding new routes or actions.

### Troubleshooting

| Symptom | Cause | Resolution |
| :--- | :--- | :--- |
| **`aria2c` not found / downloads stay in WebRTC mode** | `aria2` binary is not installed or not on `PATH`. | Install `aria2` via your package manager (`sudo apt install aria2`, `brew install aria2`, or `winget install aria2.aria2`) and restart KYOKO. |
| **Extension shows `401 Unauthorized` or disconnected** | Auth token rotated or port changed since last pairing. | Open the extension popup → **Settings** → click **Auto-Sync**, or copy the current token from **Settings → Privacy & Security** (or the terminal startup banner). |
| **Port `6888` already in use** | Another KYOKO instance or local service is bound to `6888`. | Launch with `--port 6890` (or update `lan_port` in Settings) and re-sync the extension. |
| **`error: externally-managed-environment` on Linux/ChromeOS** | System Python enforces PEP 668 against global `pip install`. | Run `python3 kyoko.py --web` directly (no `pip` needed), or install `rich` via `sudo apt install python3-rich` or `python3 kyoko.py --install-deps`. |
| **Public index search returns no results** | Upstream public tracker index is rate-limiting or blocked by ISP/DNS. | Switch sources in the Search drawer, add a custom index URL in **Settings → Network**, or paste a magnet URI / infohash directly into the Hub composer. |
| **Downloads cannot be saved in Google Colab** | Local Drive is not mounted yet. | Click **Mount Drive** in the Colab bar or enable `drive_auto_sync` in Settings to mirror completed transfers to Google Drive automatically. |

---

## License

KYOKO is open-source software. See the repository license terms and local legal documentation (`/terms`, `/privacy`, `/security`) for usage, security disclosure, and distribution details.
