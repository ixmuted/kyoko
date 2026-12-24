# Setup & Installation

Complete, copy-paste setup guide for **KYOKO v1.2.0**. Pick your platform below — each section is self-contained.

### Contents

1. [Web Workstation (Browser)](#1-web-workstation-browser)
2. [Terminal Only (TUI & Headless CLI)](#2-terminal-only-tui--headless-cli)
3. [Mobile (Android)](#3-mobile-android)
4. [Linux & ChromeOS Flex (Desktop App)](#4-linux--chromeos-flex-desktop-app)
5. [Windows (Desktop App)](#5-windows-desktop-app)
6. [Browser Extension](#6-browser-extension)
7. [Environment Variables](#7-environment-variables)
8. [Troubleshooting](#8-troubleshooting)
9. [Running Tests](#9-running-tests)

> **Requirements (from source):** Python `3.11+` recommended (`3.9+` minimum). `libtorrent >= 2.1.3` installs automatically via `requirements.txt` on supported platforms; `aria2c >= 1.36` is an optional fallback engine.

---

## 1. Web Workstation (Browser)

Runs KYOKO locally and opens the full web UI in Chrome, Firefox, Edge, or Brave.

### Option A: Fastest Setup (Auto-Installs Missing Dependencies)

`main.py` automatically installs any missing packages (`libtorrent`, `rich`, and `aria2c` fallback) safely even on Debian/Ubuntu/ChromeOS Python 3.12+ (PEP 668) systems — no manual `pip install` needed. When launched with `--web`, KYOKO also automatically trims non-web/terminal/extension folders (pass `--no-prune` to keep everything):

**Linux / macOS / ChromeOS Flex:**
```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 main.py --web
```

**Windows (PowerShell):**
```powershell
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
py main.py --web
```

### Option A2: Install Inside a Virtual Environment (Isolated)

#### First-Time Setup & Launch (Linux / macOS / ChromeOS Flex)

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py --web
```

> If `python3 -m venv .venv` says `ensurepip` is missing on Debian/Ubuntu/ChromeOS Flex, install it once and rerun:
> ```bash
> sudo apt update && sudo apt install -y python3-venv
> ```

#### First-Time Setup & Launch (Windows PowerShell)

```powershell
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py --web
```

#### Update an Existing Git Install (Safe — Won't Fail with `already exists`)

If you already cloned `kyoko`, don't re-run `git clone` — pull the latest changes in place instead (or click **Settings → About & Updates → Update & restart** inside the web UI):

**Linux / macOS / ChromeOS Flex:**
```bash
cd ~/kyoko && git pull --ff-only && source .venv/bin/activate && python -m pip install -r requirements.txt && python main.py --web
```

**Windows (PowerShell):**
```powershell
cd ~\kyoko; git pull --ff-only; .\.venv\Scripts\Activate.ps1; python -m pip install -r requirements.txt; python main.py --web
```

---

### Option B: Install from Source ZIP (No Git Needed — Slim Web Install)

Use this if you don't want Git or want a lighter browser-only install.

**Linux / macOS / ChromeOS Flex:**
```bash
curl -fL https://github.com/ixmuted/kyoko/archive/refs/heads/main.zip -o kyoko.zip
unzip -q kyoko.zip && mv kyoko-main kyoko && rm kyoko.zip
cd kyoko
rm -rf android windows linux
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py --web
```

**Windows (PowerShell):**
```powershell
Invoke-WebRequest https://github.com/ixmuted/kyoko/archive/refs/heads/main.zip -OutFile kyoko.zip
Expand-Archive kyoko.zip -DestinationPath . -Force
Rename-Item kyoko-main kyoko
Remove-Item kyoko.zip
cd kyoko
Remove-Item -Recurse -Force android, windows, linux -ErrorAction SilentlyContinue
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py --web
```

#### Updating a ZIP Install (In-App Update Button)

Open **Settings → About & Updates → Check for updates → Update & restart**. KYOKO automatically:
- Downloads the latest `main` source archive from GitHub and updates your files in place (preserving `.venv`, `.kyoko`, and `.env`).
- Skips and deletes unused `android/`, `windows/`, and `linux/` folders to keep the browser install slim.
- Saves the installed commit SHA to `.kyoko_commit` (so future checks know when a newer commit is available) and restarts KYOKO.

---

### Run Again Later (1-Line Copy-Paste)

**Linux / macOS / ChromeOS Flex:**
```bash
cd ~/kyoko && source .venv/bin/activate && python main.py --web
```

**Windows (PowerShell):**
```powershell
cd ~\kyoko; .\.venv\Scripts\Activate.ps1; python main.py --web
```

> If your browser doesn't open automatically (common on ChromeOS Flex), open the `http://127.0.0.1:<port>` link printed in your terminal. Use `python main.py --web --no-browser` to start the web server without launching a tab.

### Google Colab (Browser, No Local Install)

Run inside a Google Colab notebook cell:

```python
!git clone https://github.com/ixmuted/kyoko.git
%cd kyoko
!pip install -q -r requirements.txt
!python main.py
```

KYOKO detects Colab automatically, exposes the workstation via Colab's proxy bridge, and supports auto-exporting finished downloads to Google Drive (**Settings → Downloads → Auto-export to Drive**).

---

## 2. Terminal Only (TUI & Headless CLI)

Use KYOKO directly in your terminal with the Rich TUI or as a headless background daemon — no browser required.

### First-Time Setup (if not already cloned)

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Launch Modes

| Command | What It Does |
| --- | --- |
| `python main.py` | Interactive terminal TUI (also runs the local API server) |
| `python main.py --daemon` | Headless background daemon (ideal for servers or the browser extension) |
| `python main.py "magnet:?xt=..."` | Start TUI and immediately queue a magnet link, info hash, or `.torrent` file |

### Example: Queue a Transfer with Limits

```bash
cd ~/kyoko && source .venv/bin/activate
python main.py "magnet:?xt=urn:btih:..." --dir ~/Downloads/KYOKO --parallel 3 --limit 5M
```

### CLI Options

| Flag | Description |
| --- | --- |
| `sources` | One or more magnet URIs, 40-char info hashes, `.torrent` URLs, or local `.torrent` paths |
| `--dir`, `-d <path>` | Override the download directory |
| `--parallel`, `-p <n>` | Maximum concurrent active downloads |
| `--limit`, `-l <rate>` | Download speed limit (e.g., `5M`, `512K`, `0` for unlimited) |
| `--port <port>` | Bind the local HTTP server to a specific port |
| `--token <token>` | Use a fixed API bearer token instead of a random session token |
| `--no-prune` | Keep platform/dev folders (`android/`, `windows/`, `linux/`, `docs/`, `tests/`, `.git/`) when running `--web` |

---

## 3. Mobile (Android)

KYOKO's Android app is native Kotlin (Jetpack Compose) powered by an embedded Rust BitTorrent core (`android/`). Requires **Android 8.0+**.

### Option A: Install Prebuilt APK (Recommended)

1. Download `Kyoko.apk` from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest) (or from the latest green run in [GitHub Actions](https://github.com/ixmuted/kyoko/actions)).
2. Tap the downloaded APK on your phone.
3. Allow **Install unknown apps** for your browser/file manager if prompted, then tap **Install**.

### Option B: Build from Source

Requires **JDK 21**, **Android SDK & NDK**, **Rust**, and **cargo-ndk**:

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko/android/rust
cargo ndk -t arm64-v8a -o ../app/src/main/jniLibs build --release
cd ..
./gradlew assembleDebug
```

The built APK is saved to `android/app/build/outputs/apk/debug/`.

---

## 4. Linux & ChromeOS Flex (Desktop App)

Runs KYOKO in a native WebKitGTK desktop window via `pywebview` and PyGObject (`gi`).

### Option A: Portable Binary (Easiest)

1. Download `kyoko-linux-x64` from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest).
2. On Debian / Ubuntu / ChromeOS Flex, make sure WebKitGTK is installed:
   ```bash
   sudo apt update && sudo apt install -y libwebkit2gtk-4.1-0
   ```
3. Make it executable and run:
   ```bash
   chmod +x kyoko-linux-x64
   ./kyoko-linux-x64
   ```

### Option B: Run Desktop App from Source

1. Install system dependencies:
   - **Debian / Ubuntu / ChromeOS Flex:**
     ```bash
     sudo apt update && sudo apt install -y aria2 python3-venv python3-gi gir1.2-webkit2-4.1
     ```
   - **Fedora:**
     ```bash
     sudo dnf install -y aria2 python3-gobject webkit2gtk4.1
     ```
   - **Arch Linux:**
     ```bash
     sudo pacman -S --needed aria2 python-gobject webkit2gtk-4.1
     ```
2. Clone and create a venv with `--system-site-packages` (required so the venv can import system `python3-gi`):
   ```bash
   git clone https://github.com/ixmuted/kyoko.git
   cd kyoko
   python3 -m venv .venv --system-site-packages
   source .venv/bin/activate
   python -m pip install --upgrade pip
   python -m pip install -r linux/requirements.txt
   python linux/launcher.py
   ```

### Option C: Build Standalone Binary & Install App Launcher

```bash
./linux/build.sh
./linux/install.sh
```

`install.sh` adds the desktop launcher (`app.desktop`), registers `magnet:` and `.torrent` file associations, and installs the icon into `~/.local/share/icons/hicolor/128x128/apps/`.

---

## 5. Windows (Desktop App)

Runs KYOKO in a native Edge WebView2 desktop window via `pywebview`.

### Option A: Portable Executable (Easiest)

1. Download `kyoko.exe` from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest).
2. Double-click `kyoko.exe` to launch.

### Option B: Run Desktop App from Source

```powershell
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r windows\requirements.txt
python windows\launcher.py
```

### Option C: Build Standalone Executable & Register `magnet:` Links

```bat
windows\build.bat
```

`build.bat` installs dependencies, downloads `aria2c.exe` as a fallback binary, builds the icon from `extension\icons\icon128.png`, and writes the standalone executable to `windows\dist\`.

To register KYOKO as your default `magnet:` handler:

```bat
python windows\launcher.py --register-magnet
```

---

## 6. Browser Extension

The Manifest V3 extension sends `magnet:` links and `.torrent` files straight to your local KYOKO instance.

### Chrome / Edge / Brave

1. Open `chrome://extensions` (or `edge://extensions`).
2. Turn on **Developer mode**.
3. Click **Load unpacked** and select `extension/` (or the unzipped `kyoko-extension.zip` folder).
4. Click the KYOKO extension icon → **Settings**, and enter your local port and API token (shown in the terminal on startup or in the workstation).

### Firefox

1. Open `about:debugging#/runtime/this-firefox`.
2. Click **Load Temporary Add-on…** and choose `extension/manifest.json`.
3. Set your local port and API token in the extension popup.

---

## 7. Environment Variables

Copy `.env.example` to `.env` or export variables in your shell to override defaults:

| Variable | Default | Description |
| --- | --- | --- |
| `KYOKO_WORK_DIR` | `~/Downloads/KYOKO` (`/content/kyoko_downloads` on Colab) | Default download directory |
| `KYOKO_STATE_DIR` | `~/.kyoko` (`%LOCALAPPDATA%\KYOKO` on Windows) | Settings, session history, and logs directory |
| `KYOKO_ARIA2_BIN` | Auto-detected from `PATH` | Explicit path to `aria2c` for fallback engine execution |
| `KYOKO_PLATFORM` | Auto-detected | Optional platform override (`windows`, `linux`, `web`) |

---

## 8. Troubleshooting

- **`fatal: destination path 'kyoko' already exists`:** You already cloned the repo. Update in place instead of re-cloning: `cd ~/kyoko && git pull --ff-only`.
- **`error: externally-managed-environment` (PEP 668):** Always install inside a virtual environment (`python3 -m venv .venv && source .venv/bin/activate`) rather than system `pip`.
- **`ensurepip` / `venv` not found on Debian / Ubuntu / ChromeOS Flex:** Run `sudo apt update && sudo apt install -y python3-venv` and recreate `.venv`.
- **`No module named 'gi'` on Linux Desktop:** Install `python3-gi` and `gir1.2-webkit2-4.1`, then recreate your venv with `python3 -m venv .venv --system-site-packages`.
- **`libtorrent` fails to install:** Install `aria2` (`sudo apt install -y aria2`) — KYOKO automatically falls back to `aria2c`.

---

## 9. Running Tests

```bash
# Python test suite (inside .venv)
python -m unittest discover -s tests -q

# Rust core test suite (Android/native core)
cargo test --manifest-path android/rust/Cargo.toml
```
