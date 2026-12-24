# Setup & Installation

This guide covers installing and running **KYOKO v1.2.0** across Prebuilt Releases, Web/CLI, Windows Desktop, Linux & ChromeOS Flex, Android, Google Colab, and the companion browser extension.

---

## Quick Start (Prebuilt Releases)

If you don't need to run from source, download the latest release from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest):

| Platform | File | How to Run |
| --- | --- | --- |
| **Windows (x64)** | `kyoko.exe` | Double-click `kyoko.exe` |
| **Linux / ChromeOS Flex (x64)** | `kyoko-linux-x64` | `chmod +x kyoko-linux-x64 && ./kyoko-linux-x64` |
| **Android** | `Kyoko.apk` | Install the APK on your device (allow unknown apps if prompted) |
| **Browser Extension** | `kyoko-extension.zip` | Unzip and load unpacked in `chrome://extensions` (see [Browser Extension](#6-browser-extension)) |

> On Linux/ChromeOS Flex, the portable binary requires WebKitGTK (`sudo apt install -y libwebkit2gtk-4.1-0` on Debian/Ubuntu) if you use the native desktop window.

---

## Requirements (From Source)

- **Python**: 3.11+ recommended (3.9+ minimum)
- **Primary Engine**: `libtorrent >= 2.1.3` (installed automatically via `requirements.txt` on supported platforms)
- **Fallback Engine** *(optional)*: `aria2c >= 1.36` — used automatically if `libtorrent` is unavailable or selected in **Settings**

---

## 1. Web Workstation & CLI

Always install inside a virtual environment (`.venv`) to avoid system Python conflicts (`externally-managed-environment` / PEP 668 on Debian, Ubuntu, and ChromeOS Flex).

### Linux / macOS / ChromeOS Flex

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

> If `python3 -m venv .venv` reports that `ensurepip` or `venv` is missing on Debian/Ubuntu/ChromeOS Flex, install it once and rerun:
> ```bash
> sudo apt update && sudo apt install -y python3-venv
> ```

### Windows (PowerShell)

```powershell
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Launch Modes

Activate your environment (`source .venv/bin/activate` or `.\.venv\Scripts\Activate.ps1`), then start KYOKO:

| Command | Mode |
| --- | --- |
| `python main.py --web` | Local web workstation (opens browser automatically) |
| `python main.py --web --no-browser` | Local web workstation without opening a browser tab |
| `python main.py` | Interactive terminal TUI alongside the local web server |
| `python main.py --daemon` | Headless background daemon for the browser extension |

### CLI Options

- `sources` — One or more magnet URIs, 40-character info hashes, `.torrent` URLs, or local `.torrent` paths to queue on startup.
- `--dir, -d <path>` — Override the download directory.
- `--parallel, -p <n>` — Override maximum concurrent active downloads.
- `--limit, -l <rate>` — Override download speed limit (e.g., `5M`, `512K`, `0` for unlimited).
- `--port <port>` — Bind the local HTTP server to a specific port.
- `--token <token>` — Use a fixed API bearer token instead of a randomly generated session token.

---

## 2. Windows Desktop

KYOKO runs inside a native Edge WebView2 window via `pywebview`.

### Run from Source

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r windows\requirements.txt
python windows\launcher.py
```

### Build Standalone Executable

```bat
windows\build.bat
```

The build script installs dependencies, fetches `aria2c.exe` as a fallback binary, generates the application icon from `extension\icons\icon128.png`, and outputs the standalone build to `windows\dist\`.

### Register `magnet:` Links

```bat
python windows\launcher.py --register-magnet
```

---

## 3. Linux Desktop & ChromeOS Flex

KYOKO runs inside a native WebKitGTK window via `pywebview` and PyGObject (`gi`).

### System Dependencies

- **Debian / Ubuntu / ChromeOS Flex**:
  ```bash
  sudo apt update && sudo apt install -y aria2 python3-venv python3-gi gir1.2-webkit2-4.1
  ```
- **Fedora**:
  ```bash
  sudo dnf install -y aria2 python3-gobject webkit2gtk4.1
  ```
- **Arch Linux**:
  ```bash
  sudo pacman -S --needed aria2 python-gobject webkit2gtk-4.1
  ```

### Run from Source

Use `--system-site-packages` so the virtual environment can access the system `python3-gi` bindings:

```bash
python3 -m venv .venv --system-site-packages
source .venv/bin/activate
python -m pip install -r linux/requirements.txt
python linux/launcher.py
```

### Build & Install Desktop Entry

```bash
./linux/build.sh
./linux/install.sh
```

`install.sh` installs the `app.desktop` launcher, registers `magnet:` and `.torrent` MIME handlers, and copies the icon into `~/.local/share/icons/hicolor/128x128/apps/`.

---

## 4. Android App

KYOKO includes a native Android app built with Jetpack Compose (Kotlin) and a Rust BitTorrent core bridged via UniFFI (`android/`).

### Install Prebuilt APK

Download `Kyoko.apk` from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest) (or the latest workflow artifacts on [GitHub Actions](https://github.com/ixmuted/kyoko/actions)) and install it on Android 8.0+.

### Build from Source

Requires **JDK 21**, **Android SDK + NDK**, **Rust**, and **cargo-ndk**:

```bash
cd android/rust
cargo ndk -t arm64-v8a -o ../app/src/main/jniLibs build --release
cd ..
./gradlew assembleDebug
```

The debug APK is written to `android/app/build/outputs/apk/debug/`.

---

## 5. Google Colab

KYOKO automatically detects the Google Colab runtime when executed inside a notebook:

```python
!git clone https://github.com/ixmuted/kyoko.git
%cd kyoko
!pip install -q -r requirements.txt
!python main.py
```

In Colab mode, KYOKO exposes the workstation through Colab's proxy bridge and supports automatic export of completed downloads to Google Drive (**Settings → Downloads → Auto-export to Drive**).

---

## 6. Browser Extension

The Manifest V3 extension intercepts `magnet:` links and `.torrent` files and sends them directly to your local KYOKO instance.

### Chrome / Edge / Brave

1. Open `chrome://extensions` (or `edge://extensions`).
2. Enable **Developer mode**.
3. Click **Load unpacked** and select the `extension/` folder (or the extracted `kyoko-extension.zip` folder).
4. Click the KYOKO icon, open **Settings**, and enter your local port and API token (printed in the terminal on startup or visible in the workstation).

### Firefox

1. Open `about:debugging#/runtime/this-firefox`.
2. Click **Load Temporary Add-on…** and select `extension/manifest.json`.
3. Configure the local port and API token in the extension popup.

---

## 7. Environment Variables

Copy `.env.example` to `.env` or export variables in your shell to override defaults:

| Variable | Default | Description |
| --- | --- | --- |
| `KYOKO_WORK_DIR` | `~/Downloads/KYOKO` (`/content/kyoko_downloads` on Colab) | Default download directory |
| `KYOKO_STATE_DIR` | `~/.kyoko` (`%LOCALAPPDATA%\KYOKO` on Windows) | Directory for settings, session history, and logs |
| `KYOKO_ARIA2_BIN` | Auto-detected from `PATH` | Explicit path to `aria2c` for fallback engine execution |
| `KYOKO_PLATFORM` | Auto-detected | Optional platform override (`windows`, `linux`, `web`) |

---

## 8. Troubleshooting

- **`error: externally-managed-environment` (PEP 668):** Run inside a virtual environment (`python3 -m venv .venv && source .venv/bin/activate`) instead of system `pip`.
- **`No module named 'gi'` on Linux Desktop:** Install `python3-gi` and `gir1.2-webkit2-4.1` via your package manager and recreate the venv with `python3 -m venv .venv --system-site-packages`.
- **`libtorrent` wheel fails to install:** Install `aria2` (`sudo apt install -y aria2`) — KYOKO automatically falls back to `aria2c`.

---

## 9. Running Tests

```bash
# Python test suite (inside .venv)
python -m unittest discover -s tests -q

# Rust core test suite (Android/native core)
cargo test --manifest-path android/rust/Cargo.toml
```
