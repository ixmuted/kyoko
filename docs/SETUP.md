# Setup and installation

Step-by-step installation, configuration, building, updating, automation, and troubleshooting guide for **Kyoko v1.4.0**. Pick the section for your platform — each section is self-contained.

---

## Contents

1. [System requirements matrix](#1-system-requirements-matrix)
2. [Choosing the right download asset](#2-choosing-the-right-download-asset)
3. [Web workstation (browser)](#3-web-workstation-browser)
4. [Terminal TUI and headless daemon](#4-terminal-tui-and-headless-daemon)
5. [Android](#5-android)
6. [Linux and ChromeOS Flex desktop app](#6-linux-and-chromeos-flex-desktop-app)
7. [Windows desktop app](#7-windows-desktop-app)
8. [Browser extension](#8-browser-extension)
9. [Google Colab](#9-google-colab)
10. [Auto-start on terminal open](#10-auto-start-on-terminal-open)
11. [Running as a background service](#11-running-as-a-background-service)
12. [Proxy, VPN, and Tor setup](#12-proxy-vpn-and-tor-setup)
13. [Environment variables and state paths](#13-environment-variables-and-state-paths)
14. [Migrating data between machines](#14-migrating-data-between-machines)
15. [Troubleshooting](#15-troubleshooting)
16. [Running tests and local builds](#16-running-tests-and-local-builds)
17. [Uninstalling cleanly](#17-uninstalling-cleanly)

---

## 1. System requirements matrix

| Platform | OS / runtime minimum | Primary backend | Notes |
| --- | --- | --- | --- |
| **Web workstation** | Python `3.10+` (`3.11+` recommended) | `libtorrent >= 2.1.3` (`aria2c` fallback) | Runs in Chrome, Firefox, Edge, Brave, or Safari |
| **Terminal TUI / daemon** | Python `3.10+` | `libtorrent >= 2.1.3` (`aria2c` fallback) | Uses `rich >= 15.0.0` for TUI |
| **Windows desktop** | Windows 10/11 (x64) | `libtorrent` (`aria2c.exe` bundled) | Requires Edge WebView2 Runtime (preinstalled on Windows 11) |
| **Linux / ChromeOS Flex** | 64-bit Linux (`x86_64`) | `libtorrent` (`aria2c` fallback) | Needs `libwebkit2gtk-4.1-0` for native desktop window |
| **macOS (Web/CLI)** | macOS with Python `3.10+` | `libtorrent` (`aria2c` fallback) | Run via `python3 main.py --web` |
| **Android** | Android 8.0+ (API 26) | Rust `librqbit 9.1` (UniFFI) | Supports `arm64-v8a`, `armeabi-v7a`, `x86_64` |
| **Browser extension** | Chrome / Edge / Brave (MV3) or Firefox `121+` | Local Kyoko daemon (`127.0.0.1`) | Optional WebTorrent bridge |
| **Google Colab** | Standard Colab Python runtime | `libtorrent` (`aria2c` fallback) | Optional Google Drive export |

Core Python dependencies (`requirements.txt` / `pyproject.toml`):

- `libtorrent>=2.1.3`
- `rich>=15.0.0`
- `cryptography>=51.0.1`
- `PySocks>=1.7.1`
- `defusedxml>=0.7.1`
- `argon2-cffi>=25.1.0`

Optional desktop dependencies:

- `pywebview>=6.2.1`
- `pyinstaller>=6.22.3`
- `pillow>=12.3.0`

---

## 2. Choosing the right download asset

All official builds come from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest):

| File name | Who should download it |
| --- | --- |
| `Kyoko-Web-Terminal.zip` | Users who want the browser workstation or terminal TUI without cloning Git |
| `Kyoko-Windows-x64.exe` | Windows users who want a single portable desktop executable |
| `Kyoko-Linux-x64` | Linux or ChromeOS Flex users who want a single portable desktop binary |
| `Kyoko.apk` | Android users sideloading the release build (recommended on phones) |
| `Kyoko.Debug.apk` | Developers testing debug builds (different signature from `Kyoko.apk`) |
| `Kyoko.aab` | Google Play internal testing app bundle |
| `Kyoko-Browser-Extension.zip` | Chrome, Edge, Brave, or Firefox extension users |

Note for Android: `Kyoko.apk` and `Kyoko.Debug.apk` cannot be installed over one another without uninstalling first (export an encrypted backup first if switching build types).

---

## 3. Web workstation (browser)

Starts a local HTTP server bound to `127.0.0.1:<port>` (default `6888`) and opens Kyoko in your browser.

### Option A: Quick launch (auto-installs Python dependencies)

`main.py` installs missing dependencies automatically, including on Debian, Ubuntu, and ChromeOS Python 3.12+ systems that enforce PEP 668 (`externally-managed-environment`).

When launched with `--web`, `main.py` removes unused platform and dev folders (`android/`, `windows/`, `linux/`, `docs/`, `tests/`, `.git/`) to leave a slim web/terminal/extension install. Pass `--no-prune` if you plan to keep contributing, pulling updates via Git, or building other platforms.

Linux / macOS / ChromeOS Flex:

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 main.py --web
```

Windows (PowerShell):

```powershell
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
py main.py --web
```

Keep the full repository intact:

```bash
python3 main.py --web --no-prune
```

### Option B: Virtual environment (recommended for clean isolation)

Linux / macOS / ChromeOS Flex:

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py --web --no-prune
```

If Debian/Ubuntu/ChromeOS Flex reports missing `ensurepip`:

```bash
sudo apt update && sudo apt install -y python3-venv
python3 -m venv .venv
```

Windows (PowerShell):

```powershell
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python main.py --web --no-prune
```

If PowerShell blocks `Activate.ps1`, run once for the current user:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### Option C: Install from release ZIP or source archive (no Git)

Using the minimal release ZIP (`Kyoko-Web-Terminal.zip` from GitHub Releases):

```bash
unzip Kyoko-Web-Terminal.zip -d kyoko
cd kyoko
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py --web
```

Using the GitHub `main.zip` archive:

```bash
curl -fL https://github.com/ixmuted/kyoko/archive/refs/heads/main.zip -o kyoko.zip
unzip -q kyoko.zip && mv kyoko-main kyoko && rm kyoko.zip
cd kyoko
rm -rf android windows linux
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py --web
```

Windows PowerShell equivalent:

```powershell
Invoke-WebRequest https://github.com/ixmuted/kyoko/archive/refs/heads/main.zip -OutFile kyoko.zip
Expand-Archive kyoko.zip -DestinationPath . -Force
Rename-Item kyoko-main kyoko
Remove-Item kyoko.zip
cd kyoko
Remove-Item -Recurse -Force android, windows, linux -ErrorAction SilentlyContinue
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py --web
```

### Updating an existing Web install

**Git checkout:**

```bash
cd ~/kyoko && git pull --ff-only && source .venv/bin/activate && python -m pip install -r requirements.txt && python main.py --web --no-prune
```

Windows PowerShell:

```powershell
cd ~\kyoko; git pull --ff-only; .\.venv\Scripts\Activate.ps1; python -m pip install -r requirements.txt; python main.py --web --no-prune
```

**ZIP install:** Open **Settings → About & Updates → Check for updates → Update & restart**. Kyoko verifies the release checksum and manifest, updates files in place while preserving `.venv`, `.kyoko`, and `.env`, stores the commit hash in `.kyoko_commit`, and restarts.

### Restarting or stopping a running session

Press `Ctrl+C` in the terminal running Kyoko. If running in the background:

- Linux / macOS / ChromeOS Flex:
  ```bash
  pkill -f "main.py"
  ```
- Windows PowerShell:
  ```powershell
  Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%main.py%'" | Invoke-CimMethod -MethodName Terminate
  ```

Then relaunch `python3 main.py --web` and refresh `http://127.0.0.1:6888/`. If your browser does not open automatically (common on ChromeOS Flex or SSH sessions), open the printed URL manually or pass `--no-browser`.

### Optional: Accessing from another device on your home LAN

1. Open **Settings → Network** (Advanced mode).
2. Enable `lan_enabled`, set `lan_port` (default `6888`), and restrict `lan_allowed_ips` to your trusted devices (for example, `192.168.1.25`).
3. Enable `lan_tls` or place a local TLS reverse proxy in front of port `6888` so API tokens stay encrypted on Wi-Fi.
4. Allow port `6888` on your OS firewall only on your private LAN profile.

Do not expose port `6888` directly to the public internet.

---

## 4. Terminal TUI and headless daemon

Run Kyoko directly in a terminal with zero browser tabs, or headless on a server/NAS:

| Command | Behavior |
| --- | --- |
| `python3 main.py` | Interactive Rich terminal UI + local HTTP API server |
| `python3 main.py --daemon` | Headless background daemon (ideal for servers or browser extension) |
| `python3 main.py --daemon --port 6888 --show-token` | Headless daemon printing the full API token for pairing/scripts |
| `python3 main.py "magnet:?xt=..."` | Start TUI and immediately queue a magnet URI, hash, or `.torrent` file |
| `python3 main.py file1.torrent file2.torrent --dir ~/ISOs` | Queue multiple `.torrent` files into a specific folder |

### Complete CLI flag reference

| Flag | Default | Description |
| --- | --- | --- |
| `sources` | `[]` | One or more magnet URIs, 40-char info hashes, `.torrent` URLs, or local `.torrent` paths |
| `--dir`, `-d <path>` | `settings.download_dir` | Override download destination directory |
| `--parallel`, `-p <n>` | `settings.max_parallel` | Override maximum concurrent active downloads |
| `--limit`, `-l <rate>` | `settings.dl_limit` | Override download speed limit (`5M`, `512K`, `0` = unlimited) |
| `--port <port>` | `6888` | HTTP API listening port |
| `--token <token>` | Auto-generated / saved | Use a fixed API bearer token |
| `--show-token` | `false` | Print the full API token to stdout on startup |
| `--web` | `false` | Open the browser workstation UI automatically |
| `--daemon` | `false` | Run headless without TUI or browser |
| `--no-browser` | `false` | Start server without opening a browser tab |
| `--prune-web` | Default with `--web` | Remove platform/dev folders (`android/`, `windows/`, `linux/`, `docs/`, `tests/`, `.git/`) |
| `--no-prune` | `false` | Keep all platform/dev folders when launching |

### Example: Headless daemon with fixed token for scripting

```bash
python3 main.py --daemon --port 6888 --token "$(openssl rand -hex 24)" --show-token
```

Keep the token in a password manager or `.env` file, and never commit it to Git.

---

## 5. Android

Requires **Android 8.0+ (API 26)**. Built with Kotlin, Jetpack Compose M3E, and an embedded Rust `librqbit` engine via UniFFI (`arm64-v8a`, `armeabi-v7a`, `x86_64`).

### Option A: Sideload prebuilt APK (recommended)

1. Download `Kyoko.apk` from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest) (or from the artifacts of a green `CI & Builds` run in GitHub Actions).
2. Tap `Kyoko.apk` in your browser downloads or file manager.
3. If prompted, enable **Install unknown apps** for that browser/file manager, then tap **Install**.
4. Open Kyoko:
   - Grant **Notifications** on Android 13+ so live transfer progress and completion alerts appear reliably.
   - Choose your preferred download folder under **Settings → Downloads & Queue**.
   - **Encrypted backups require zero storage permissions** because Kyoko uses Android's Storage Access Framework (`CreateDocument` / `OpenDocument`).

### Preventing Android from killing background transfers

Some device makers aggressively pause background services:

1. Open Android **Settings → Apps → Kyoko → Battery**.
2. Choose **Unrestricted** (or exclude Kyoko from battery optimization / sleeping apps).
3. Inside Kyoko, keep **Keep running in background** enabled and optionally configure **Low battery pause threshold** (`min_battery_percent`, for example `20`) so Kyoko pauses cleanly instead of draining your phone.

### Option B: Build Android from source

Required toolchain (matching `.github/workflows/ci.yml`):

- **JDK 21** (for example, Temurin 21)
- **Android SDK:** `platforms;android-37.2`, `build-tools;37.0.0`
- **Android NDK:** `29.0.14206865`
- **CMake**
- **Rust stable** with targets `aarch64-linux-android`, `armv7-linux-androideabi`, `x86_64-linux-android`
- **`cargo-ndk`** (`4.1.2`)

Step-by-step build:

```bash
# 1. Clone repo
git clone https://github.com/ixmuted/kyoko.git
cd kyoko/android/rust

# 2. Install Rust targets & cargo-ndk
rustup target add aarch64-linux-android armv7-linux-androideabi x86_64-linux-android
cargo install cargo-ndk --version 4.1.2 --locked

# 3. Build native libraries for all 3 Android ABIs
export ANDROID_NDK_HOME="${ANDROID_HOME}/ndk/29.0.14206865"
cargo ndk -t arm64-v8a -t armeabi-v7a -t x86_64 -P 26 -o ../app/src/main/jniLibs build --release

# 4. Regenerate UniFFI Kotlin bindings (only required if Rust FFI signatures changed)
cargo build --lib
cargo run --bin uniffi-bindgen -- generate \
  --library target/debug/libkyoko_core.so \
  --language kotlin \
  --out-dir ../app/src/main/java

# 5. Run unit tests & build APKs / AAB
cd ..
./gradlew :app:testSideloadDebugUnitTest :app:assembleSideloadDebug :app:assembleSideloadRelease :app:bundlePlayRelease
```

Output locations:
- Debug APK: `android/app/build/outputs/apk/sideload/debug/app-sideload-debug.apk`
- Release APK: `android/app/build/outputs/apk/sideload/release/`
- Play AAB: `android/app/build/outputs/bundle/playRelease/app-play-release.aab`

Note: to produce a signed release APK, configure `SIGNING_KEYSTORE_PATH`, `SIGNING_STORE_PASSWORD`, `SIGNING_KEY_ALIAS`, and `SIGNING_KEY_PASSWORD` in your environment. Set `KYOKO_RELEASE_CERT_SHA256` to your keystore certificate's SHA-256 fingerprint to enable startup APK tamper verification.

### Updating Android

1. Export an encrypted backup (`kyoko-backup.enc.json`) first as a precaution if changing build types.
2. Open **Settings → About → Updates** to check the latest releases (loads the latest 6 first with lazy scroll loading).
3. Download and install the newer `Kyoko.apk` over your existing sideload `Kyoko.apk` — your encrypted local data and Keystore-sealed key remain intact.

---

## 6. Linux and ChromeOS Flex desktop app

Runs Kyoko inside a native WebKitGTK window using `pywebview` and PyGObject (`gi`).

### Option A: Portable binary

1. Download `Kyoko-Linux-x64` from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest).
2. Install WebKitGTK if not already present:
   - Debian / Ubuntu / ChromeOS Flex: `sudo apt update && sudo apt install -y libwebkit2gtk-4.1-0`
   - Fedora: `sudo dnf install -y webkit2gtk4.1`
   - Arch Linux: `sudo pacman -S --needed webkit2gtk-4.1`
3. Make executable and launch:
   ```bash
   chmod +x Kyoko-Linux-x64
   ./Kyoko-Linux-x64
   ```

### Option B: Run from source

Install system dependencies:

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
- **openSUSE Tumbleweed:**
  ```bash
  sudo zypper install aria2 python3-gobject typelib-1_0-WebKit2-4_1
  ```

Create a venv with `--system-site-packages` (required so the venv can see system `python3-gi`):

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 -m venv .venv --system-site-packages
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r linux/requirements.txt
python linux/launcher.py
```

### Option C: Build standalone binary and register desktop launcher

```bash
./linux/build.sh
./linux/install.sh
```

`install.sh` installs the `.desktop` entry, registers `magnet:` and `.torrent` file associations, and copies the icon to `~/.local/share/icons/hicolor/128x128/apps/`.

---

## 7. Windows desktop app

Runs inside a native Microsoft Edge WebView2 window using `pywebview`.

### Option A: Portable executable

1. Download `Kyoko-Windows-x64.exe` from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest).
2. Double-click `Kyoko-Windows-x64.exe`.
3. Windows 11 includes WebView2 by default. On older Windows 10 machines, install the Evergreen WebView2 Runtime from Microsoft if prompted.
4. If Windows Defender SmartScreen shows an "Unknown publisher" notice for unsigned open-source builds, click **More info → Run anyway** only after confirming you downloaded directly from `github.com/ixmuted/kyoko/releases`.
5. Allow Private networks if Windows Firewall prompts for BitTorrent port `6881`.

### Option B: Run from source

```powershell
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r windows\requirements.txt
python windows\launcher.py
```

### Option C: Build executable and register `magnet:` handler

```bat
windows\build.bat
python windows\launcher.py --register-magnet
```

`build.bat` installs requirements, fetches `aria2c.exe` (verified against SHA-256 in CI), generates `app.ico` from `extension\icons\icon128.png`, and writes the portable executable to `windows\dist\`.

---

## 8. Browser extension

The Manifest V3 extension forwards `magnet:` and `.torrent` links to your local Kyoko server and adds a popup queue/search UI.

### Chrome / Edge / Brave

1. Download and extract `Kyoko-Browser-Extension.zip` (or use `extension/` from the repository).
2. Open `chrome://extensions` (Edge: `edge://extensions`, Brave: `brave://extensions`).
3. Toggle **Developer mode** on.
4. Click **Load unpacked** and select the extracted folder containing `manifest.json`.
5. Click the Kyoko icon in the toolbar → open settings → enter your local port (default `6888`) and pair with your running Kyoko server.

### Firefox (`121+`)

1. Open `about:debugging#/runtime/this-firefox`.
2. Click **Load Temporary Add-on…** and select `manifest.json`.
3. Open the popup settings and pair with your local Kyoko server.

### Verifying pairing

1. Confirm Kyoko is running locally (`curl -s http://127.0.0.1:6888/health`).
2. Test right-clicking a `magnet:` link and selecting send to Kyoko.
3. If you see `ERROR: 200001` or `ERROR: 200004`, re-pair the extension; if you see `ERROR: 200003`, confirm `KYOKO_ALLOWED_EXTENSIONS` (if set) includes your extension ID.

---

## 9. Google Colab

Run Kyoko in a browser with no local install (optional Google Drive export for finished files):

```python
# Cell 1: clone and install
!git clone https://github.com/ixmuted/kyoko.git
%cd kyoko
!pip install -q -r requirements.txt
```

```python
# Cell 2 (optional): mount Google Drive for auto-export
from google.colab import drive
drive.mount('/content/drive')
```

```python
# Cell 3: launch Kyoko (auto-detects Colab proxy bridge)
!python main.py
```

Notes for Colab:
- Default `KYOKO_WORK_DIR` is `/content/kyoko_downloads`.
- Turn on **Settings → Downloads → Auto-export to Drive** (`auto_drive`) to copy completed files into your mounted Google Drive automatically.
- In-app self-updates are intentionally disabled on Colab (`ERROR: 500005`).
- Because Colab VMs reset when disconnected, export an encrypted backup vault (`kyoko-backup.enc.json`) before closing a long session.

---

## 10. Auto-start on terminal open

Each snippet checks whether `kyoko/main.py` is already running first so opening additional terminal tabs never creates duplicate servers. Replace `python3` / `py` with your `.venv` Python binary if using a virtual environment.

### Linux and ChromeOS Flex (`~/.bashrc`)

```bash
cat << 'EOF' >> ~/.bashrc

# Kyoko auto-start
if [ -f "$HOME/kyoko/main.py" ] && ! pgrep -f "kyoko/main.py" >/dev/null 2>&1; then
  (cd "$HOME/kyoko" && nohup python3 "$HOME/kyoko/main.py" --web --no-browser >/dev/null 2>&1 &)
  echo "Kyoko started at http://127.0.0.1:6888"
fi
EOF
source ~/.bashrc
```

### macOS (`~/.zshrc`)

```zsh
cat << 'EOF' >> ~/.zshrc

# Kyoko auto-start
if [ -f "$HOME/kyoko/main.py" ] && ! pgrep -f "kyoko/main.py" >/dev/null 2>&1; then
  (cd "$HOME/kyoko" && nohup python3 "$HOME/kyoko/main.py" --web --no-browser >/dev/null 2>&1 &)
  echo "Kyoko started at http://127.0.0.1:6888"
fi
EOF
source ~/.zshrc
```

### Windows PowerShell (`$PROFILE`)

```powershell
if (!(Test-Path $PROFILE)) { New-Item -ItemType File -Path $PROFILE -Force | Out-Null }
@'

# Kyoko auto-start
$kyokoMain = Join-Path $HOME "kyoko\main.py"
if ((Test-Path $kyokoMain) -and -not (Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%kyoko%main.py%'")) {
  Start-Process py -WorkingDirectory (Join-Path $HOME "kyoko") -ArgumentList $kyokoMain, "--web", "--no-browser" -WindowStyle Hidden
  Write-Host "Kyoko started at http://127.0.0.1:6888"
}
'@ | Add-Content -Path $PROFILE
. $PROFILE
```

### Windows Git Bash / WSL

Git Bash and WSL read `~/.bashrc`, so use the Linux snippet above.

### Stopping or disabling auto-start

- Stop background process:
  - Linux / macOS / ChromeOS Flex: `pkill -f "kyoko/main.py"`
  - Windows PowerShell: `Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%kyoko%main.py%'" | Invoke-CimMethod -MethodName Terminate`
- Remove auto-start: open `~/.bashrc`, `~/.zshrc`, or `$PROFILE` and delete the `# Kyoko auto-start` block.

---

## 11. Running as a background service

### Linux (`systemd` user service)

Create `~/.config/systemd/user/kyoko.service`:

```ini
[Unit]
Description=Kyoko BitTorrent daemon
After=network-online.target

[Service]
Type=simple
WorkingDirectory=%h/kyoko
ExecStart=%h/kyoko/.venv/bin/python main.py --daemon --port 6888 --no-prune
Restart=on-failure
RestartSec=5

[Install]
WantedBy=default.target
```

Enable and start:

```bash
systemctl --user daemon-reload
systemctl --user enable --now kyoko.service
systemctl --user status kyoko.service
```

Check logs:

```bash
journalctl --user -u kyoko.service -n 50 --no-pager
```

### macOS (`launchd` user agent)

Create `~/Library/LaunchAgents/com.kyoko.daemon.plist` pointing `ProgramArguments` to your `.venv/bin/python` and `main.py --daemon --port 6888 --no-prune`, then load with:

```bash
launchctl load -w ~/Library/LaunchAgents/com.kyoko.daemon.plist
```

### Persistent terminal session (`tmux`)

```bash
tmux new -s kyoko 'cd ~/kyoko && .venv/bin/python main.py --daemon --port 6888 --no-prune'
# Detach with Ctrl+B, then D
# Reattach later with: tmux attach -t kyoko
```

---

## 12. Proxy, VPN, and Tor setup

### Tor SOCKS5 proxy

1. Install and start Tor (Linux: `sudo apt install tor && sudo systemctl enable --now tor`; macOS: `brew install tor && brew services start tor`).
2. Confirm Tor listens on `127.0.0.1:9050` (Tor Browser uses `9150`).
3. In Kyoko, enable **Advanced options** → **Privacy & Security**:
   - Set `tor_socks5_proxy` to `socks5h://127.0.0.1:9050` (note the `h` — routes DNS through Tor).
   - Enable `anonymous_mode`, `privacy_mask_ip`, `privacy_kill_switch`, `disable_dht_anon`, `disable_lpd_pex_anon`, and `strip_peer_agent`.
   - Restart the engine when prompted.

### VPN interface binding + kill switch

1. Connect your VPN (WireGuard, OpenVPN, etc.).
2. Find the VPN interface name:
   - Linux: `ip -brief addr` (often `wg0` or `tun0`)
   - macOS: `ifconfig` (often `utun*`)
   - Windows: `Get-NetAdapter`
3. Set `net_interface` to that interface name under **Settings → Network** (Advanced mode).
4. Note: if using a system VPN without a SOCKS5/HTTP proxy URL, do not enable `privacy_kill_switch` unless your VPN provides a proxy URL too (otherwise `ERROR: 100020` pauses unproxied transfers).

---

## 13. Environment variables and state paths

Copy `.env.example` to `.env` or export variables in your shell:

| Variable | Default | Purpose |
| --- | --- | --- |
| `KYOKO_WORK_DIR` | `~/Downloads/KYOKO` (`/content/kyoko_downloads` on Colab) | Default download folder |
| `KYOKO_STATE_DIR` | `~/.kyoko` (`%LOCALAPPDATA%\KYOKO` on Windows) | Encrypted state, keys, history, and logs |
| `KYOKO_ARIA2_BIN` | Auto-detected from `PATH` | Explicit path to `aria2c` |
| `KYOKO_PLATFORM` | Auto-detected | Override runtime platform (`windows`, `linux`, `web`) |
| `KYOKO_ALLOWED_EXTENSIONS` | Unset | Comma-separated extension IDs permitted to call the local API |

Example `.env` on Linux:

```ini
KYOKO_WORK_DIR=/mnt/storage/Downloads/KYOKO
KYOKO_STATE_DIR=/home/user/.kyoko
KYOKO_ARIA2_BIN=/usr/bin/aria2c
```

---

## 14. Migrating data between machines

### Recommended: Encrypted vault (`kyoko-backup.enc.json`)

1. On the source device (**Web, Windows, Linux, or Android**), open **Settings → Security & Backups → Export encrypted backup**.
2. Enter a passphrase (12+ chars) and save `kyoko-backup.enc.json`.
3. Copy the file to the destination device (USB, local share, cloud storage). Never send the passphrase alongside the file.
4. On the destination device, open **Settings → Security & Backups → Restore encrypted backup**, pick `kyoko-backup.enc.json`, and enter the passphrase.
5. Verify your settings, **Library → Bookmarks**, history, and upload metadata appear.
6. Note: active downloads (`queue.json`), search history, `.torrent` files, and downloaded media are not inside the vault; copy `download_dir` separately if you want existing media on the new device.

### Manual full-state copy (same OS only)

Stop Kyoko on both machines, then copy `KYOKO_STATE_DIR` — note that Windows DPAPI keys and Android Keystore keys are tied to the original user/device and cannot be unwrapped on a different machine. Always prefer `kyoko-backup.enc.json` when changing devices.

---

## 15. Troubleshooting

### Python and installation errors

- **`fatal: destination path 'kyoko' already exists`:** Update in place instead of cloning again: `cd ~/kyoko && git pull --ff-only`.
- **`error: externally-managed-environment` (PEP 668):** Create and activate `.venv` (`python3 -m venv .venv && source .venv/bin/activate`) or launch `python3 main.py --web`.
- **`ensurepip is not available`:** On Debian/Ubuntu/ChromeOS Flex, run `sudo apt update && sudo apt install -y python3-venv`.
- **`libtorrent` fails to install:** Install `aria2` (`sudo apt install -y aria2`) so Kyoko automatically falls back to `aria2c`.
- **Port `6888` already in use:** Stop the old instance or pass `--port 6890`.

### Linux desktop errors

- **`No module named 'gi'`:** Install `python3-gi` and `gir1.2-webkit2-4.1`, then recreate `.venv` with `--system-site-packages`.
- **Blank white desktop window / WebKit crash:** Ensure `libwebkit2gtk-4.1-0` is installed and up to date; on virtual machines without GPU acceleration, try `WEBKIT_DISABLE_COMPOSITING_MODE=1 ./Kyoko-Linux-x64`.

### Windows desktop errors

- **WebView2 missing:** Install Microsoft's Evergreen WebView2 Runtime.
- **SmartScreen warning:** Click **More info → Run anyway** only for official releases from `github.com/ixmuted/kyoko/releases`.
- **Firewall blocks peers:** Allow `Kyoko-Windows-x64.exe` on Private networks for port `6881`.

### Android issues

- **Downloads pause when screen locks:** Disable battery optimization for Kyoko and keep notifications enabled for the foreground service.
- **Cannot install `Kyoko.apk` over `Kyoko.Debug.apk`:** They use different signing keys. Export an encrypted backup vault, uninstall the old build, install the new build, and restore your vault.
- **SAF backup says file exceeds 1 MB:** Confirm you selected a real `kyoko-backup.enc.json` file.
- **Cannot open downloaded `.apk` or `.exe`:** Blocked intentionally by Kyoko's executable guard (`ERROR: 300022`).

### Transfer, search, and backup issues

- **0 peers / stuck fetching metadata:** Check DHT/PEX/trackers, test **Force reannounce**, or confirm `bt_port` (`6881`) is open.
- **Custom indexer blocked (`ERROR: 100010` / `ERROR: 100011`):** Enable `allow_lan_indexers` or `allow_loopback_indexers` only for trusted self-hosted indexers.
- **Vault fails to restore (`ERROR: 300024`):** Check passphrase spelling, file integrity, and `format: "KYOKO-E2EE-VAULT-1"`.

For every `ERROR: NNNNNN` code and step-by-step recovery playbooks, see [docs/ERROR_CODES.md](ERROR_CODES.md).

---

## 16. Running tests and local builds

```bash
# Python unit & integration tests (core, engine, server, UI, cross-platform vault)
python3 -m unittest discover -s tests -q

# Web JavaScript & browser extension syntax / DOM tests
node --test tests/js/*.test.mjs

# Android Rust core tests
cargo test --manifest-path android/rust/Cargo.toml

# Android Rust core tests with locked dependencies
cargo test --manifest-path android/rust/Cargo.toml --locked

# Dependency CVE audits
pip-audit --progress-spinner off
cargo audit --file android/rust/Cargo.lock --ignore RUSTSEC-2026-0293

# Android Kotlin / Robolectric unit tests
cd android && ./gradlew :app:testSideloadDebugUnitTest
```

Packaging archives locally (matching CI):

```bash
# Browser extension ZIP
(cd extension && zip -r ../Kyoko-Browser-Extension.zip . -x "*.py" "__pycache__/*")

# Minimal Web & Terminal ZIP
zip -r Kyoko-Web-Terminal.zip main.py requirements.txt app -x "*/__pycache__/*" "*.pyc" "*.pyo"
```

---

## 17. Uninstalling cleanly

Before uninstalling, export an encrypted backup (`kyoko-backup.enc.json`) if you want to keep your settings, bookmarks, history, or upload records.

### Web / CLI (Linux, macOS, ChromeOS Flex)

1. Stop running processes (`pkill -f "main.py"` and disable any `systemd` user service or auto-start block in `~/.bashrc` / `~/.zshrc`).
2. Delete the program folder (`rm -rf ~/kyoko`).
3. To remove encrypted settings, keys, history, and logs: `rm -rf ~/.kyoko`.
4. Optionally delete your downloads folder (`~/Downloads/KYOKO`).

### Linux desktop (`install.sh`)

Remove `~/.local/share/applications/app.desktop`, `~/.local/share/icons/hicolor/128x128/apps/`, the `Kyoko-Linux-x64` binary, `~/.kyoko`, and optionally `~/Downloads/KYOKO`.

### Windows desktop

1. Stop any running `Kyoko-Windows-x64.exe` or `main.py` process.
2. Delete `Kyoko-Windows-x64.exe` (and any source clone folder).
3. Remove any `# Kyoko auto-start` block from PowerShell `$PROFILE`.
4. To remove encrypted state and keys: delete `%LOCALAPPDATA%\KYOKO`.
5. Optionally delete `%USERPROFILE%\Downloads\KYOKO`.

### Android

1. Uninstall Kyoko from Android **Settings → Apps → Kyoko → Uninstall** (Android Keystore destroys the wrapping key automatically).
2. Delete your chosen download folder separately if you no longer want downloaded files.

### Browser extension

- Chrome / Edge / Brave: open `chrome://extensions` → click **Remove** on Kyoko.
- Firefox: temporary add-ons clear automatically on restart, or click **Remove** in `about:debugging#/runtime/this-firefox`.

---

## Post-install verification checklists

Run through these quick checks after installing on a new device to confirm everything works as expected.

### Web / CLI / Desktop checklist

1. Confirm `http://127.0.0.1:6888/health` responds (`curl -s http://127.0.0.1:6888/health`).
2. Verify **Settings → Engine** shows `libtorrent` active (or `aria2` fallback if `libtorrent` is unavailable on your CPU/OS).
3. Verify `download_dir` points to a writable drive with adequate free space.
4. Confirm `lan_enabled` is `false` unless you intentionally configured LAN access + allowlist + TLS.
5. Inspect `~/.kyoko/settings.json` (or `%LOCALAPPDATA%\KYOKO\settings.json`) and confirm `_kyoko_enc: 1` is present.
6. Run a test search (for example, `ubuntu 24.04`), click **Bookmark**, and verify it appears under **Library → Bookmarks**.
7. Export a test encrypted backup (`kyoko-backup.enc.json`) with a 12+ character passphrase and verify it is created cleanly.

### Android checklist

1. Confirm notifications permission is granted (Android 13+) so background transfers show progress reliably.
2. Set Kyoko's Android battery setting to **Unrestricted** so the OS does not kill active downloads.
3. Confirm your download folder is selected under **Settings → Downloads & Queue** and shows accurate free space.
4. Confirm **Security protection level** is `Normal` (or `Strict`) and **Deep file check** is enabled.
5. Test **Export encrypted backup** → pick a folder (no clipboard copy should happen, no storage permission dialog should appear).
6. Test **Restore encrypted backup** with that file → confirm the filename appears in the dialog and restore succeeds.

### Browser extension checklist

1. Confirm the extension icon loads without errors in `chrome://extensions` or `about:debugging`.
2. Verify popup connects to `http://127.0.0.1:6888` and pairs via `/api/ext_pair`.
3. Confirm right-clicking a `magnet:` link offers the Kyoko menu action.
4. Confirm popup search returns results from built-in indexers.

---

## Firewall port configuration

Allow BitTorrent port `6881` (TCP and UDP) on your private home network if peers struggle to connect. Only open HTTP port `6888` on LAN if you explicitly turned on `lan_enabled`.

### Ubuntu / Debian (`ufw`)

```bash
# BitTorrent peer port (TCP/UDP)
sudo ufw allow 6881/tcp
sudo ufw allow 6881/udp

# Optional: Web UI only from your private LAN subnet (if lan_enabled=true)
sudo ufw allow from 192.168.1.0/24 to any port 6888 proto tcp
```

### Fedora / RHEL (`firewalld`)

```bash
sudo firewall-cmd --permanent --add-port=6881/tcp
sudo firewall-cmd --permanent --add-port=6881/udp
sudo firewall-cmd --reload
```

### Windows PowerShell (Administrator)

```powershell
New-NetFirewallRule -DisplayName "Kyoko BitTorrent TCP" -Direction Inbound -Protocol TCP -LocalPort 6881 -Action Allow -Profile Private
New-NetFirewallRule -DisplayName "Kyoko BitTorrent UDP" -Direction Inbound -Protocol UDP -LocalPort 6881 -Action Allow -Profile Private
```

Remember to adjust the port numbers if you changed `bt_port` or `lan_port` in Kyoko Settings.

---

## Optional HTTPS reverse proxy examples (for LAN access)

If you want encrypted HTTPS access to your home Kyoko Web UI from another device on your LAN, run Caddy or nginx on the same host while keeping Kyoko bound to `127.0.0.1:6888`.

### Caddy (`Caddyfile`)

```caddyfile
kyoko.local {
    tls internal
    reverse_proxy 127.0.0.1:6888 {
        header_up Host 127.0.0.1:6888
    }
}
```

### nginx snippet

```nginx
server {
    listen 8443 ssl;
    server_name kyoko.local;

    ssl_certificate     /etc/ssl/certs/kyoko-local.crt;
    ssl_certificate_key /etc/ssl/private/kyoko-local.key;

    location / {
        proxy_pass http://127.0.0.1:6888;
        proxy_set_header Host 127.0.0.1:6888;
        proxy_set_header X-Forwarded-Proto https;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

Never expose Kyoko directly to the public internet without strong network-layer access control (such as WireGuard or Tailscale) in front of it.

---

## Headless Linux server / NAS walkthrough

If you run Kyoko on a headless home server or Raspberry Pi:

1. Install dependencies:
   ```bash
   sudo apt update && sudo apt install -y python3-venv python3-pip aria2 git
   ```
2. Clone with `--no-prune` and install into `.venv`:
   ```bash
   git clone https://github.com/ixmuted/kyoko.git ~/kyoko
   cd ~/kyoko
   python3 -m venv .venv
   .venv/bin/pip install -r requirements.txt
   ```
3. Configure `.env` with your storage mount paths:
   ```ini
   KYOKO_WORK_DIR=/srv/torrents/downloads
   KYOKO_STATE_DIR=/srv/torrents/kyoko_state
   ```
4. Start the headless daemon via `systemd` user service (Section 11) or `tmux`.
5. Access the UI securely from your laptop via an SSH tunnel (keeps `lan_enabled: false` with zero exposed ports):
   ```bash
   ssh -L 6888:127.0.0.1:6888 user@your-server
   ```
   Then open `http://127.0.0.1:6888/` in your laptop browser.

---

## GitHub Actions CI/CD workflow reference

`.github/workflows/ci.yml` defines seven jobs that run on pushes to `main`, `v*` tags, pull requests, and manual `workflow_dispatch`:

| Job | Runner | What it checks / builds | Uploaded artifact |
| --- | --- | --- | --- |
| `Test (Python 3.11 / 3.12 / 3.13)` | `ubuntu-latest` | `python -m unittest discover -s tests -v`; on 3.12 also runs `pip-audit`, JS syntax checks, and `node --test tests/js/*.test.mjs` | — |
| `Package Browser Extension` | `ubuntu-latest` | Verifies `extension/lib/webtorrent.min.js`, zips `extension/` | `Kyoko-Browser-Extension.zip` |
| `Package Web & Terminal (Minimal ZIP)` | `ubuntu-latest` | Verifies `app/static/webtorrent.min.js`, zips `main.py`, `requirements.txt`, and `app/` | `Kyoko-Web-Terminal.zip` |
| `Build Windows (x64 portable)` | `windows-latest` | Fetches SHA-256-verified `aria2c.exe`, builds icon, runs PyInstaller `--onefile` | `Kyoko-Windows-x64.exe` |
| `Build Linux (x64 portable)` | `ubuntu-latest` | Installs `aria2`, `python3-gi`, `gir1.2-webkit2-4.1`, runs PyInstaller `--onefile` | `Kyoko-Linux-x64` |
| `Test Rust Core` | `ubuntu-latest` | Runs `cargo test --manifest-path android/rust/Cargo.toml` and `cargo-audit` (ignoring pinned transitive `RUSTSEC-2026-0293`) | — |
| `Build Android (Kotlin + Rust)` | `ubuntu-latest` | Installs JDK 21, SDK 37.2, Build-Tools 37.0.0, NDK 29; compiles 3 ABI `.so` files via `cargo-ndk`; regenerates UniFFI bindings; runs `:app:testSideloadDebugUnitTest`, `:app:assembleSideloadDebug`, `:app:assembleSideloadRelease`, `:app:bundlePlayRelease` | `Kyoko Debug.apk`, `Kyoko.apk`, `Kyoko.aab` |

Note: on `v*` release tags, CI requires Android signing secrets (`SIGNING_KEYSTORE_BASE64`, `SIGNING_STORE_PASSWORD`, `SIGNING_KEY_ALIAS`, `SIGNING_KEY_PASSWORD`) so release tags never publish unsigned APKs. Optionally set `KYOKO_RELEASE_CERT_SHA256` in GitHub Secrets (colon-separated or plain 64-hex, comma-separated for multiple keys such as sideload + Play App Signing) so release APKs verify their own signing certificate on startup.

---

## Quick command cheat sheet by OS

### Linux / macOS / ChromeOS Flex

| Task | Command |
| --- | --- |
| First install & launch web UI | `git clone https://github.com/ixmuted/kyoko.git && cd kyoko && python3 main.py --web` |
| Launch keeping full repo | `cd ~/kyoko && python3 main.py --web --no-prune` |
| Launch terminal TUI | `cd ~/kyoko && python3 main.py` |
| Launch headless daemon | `cd ~/kyoko && python3 main.py --daemon --port 6888` |
| Show API token | `cd ~/kyoko && python3 main.py --daemon --port 6888 --show-token` |
| Update Git clone | `cd ~/kyoko && git pull --ff-only` |
| Stop background process | `pkill -f "main.py"` |
| Check health | `curl -s http://127.0.0.1:6888/health` |
| Run Python tests | `python3 -m unittest discover -s tests -q` |
| Run JS / extension tests | `node --test tests/js/*.test.mjs` |
| Run Rust tests | `cargo test --manifest-path android/rust/Cargo.toml` |

### Windows (PowerShell)

| Task | Command |
| --- | --- |
| First install & launch web UI | `git clone https://github.com/ixmuted/kyoko.git; cd kyoko; py main.py --web` |
| Launch keeping full repo | `cd ~\kyoko; py main.py --web --no-prune` |
| Activate venv | `cd ~\kyoko; .\.venv\Scripts\Activate.ps1` |
| Update Git clone | `cd ~\kyoko; git pull --ff-only` |
| Register `magnet:` handler | `python windows\launcher.py --register-magnet` |
| Stop background process | `Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%main.py%'" \| Invoke-CimMethod -MethodName Terminate` |
| Check health | `Invoke-RestMethod http://127.0.0.1:6888/health` |

---

## Rebuilding native Android `.so` files when Rust code changes

Whenever you edit anything under `android/rust/src/`:

1. If function signatures or `#[uniffi::Record]` types changed, rebuild both the `.so` files AND regenerate Kotlin bindings (`uniffi-bindgen`).
2. If only function bodies changed (same UniFFI signatures), regenerating Kotlin bindings is optional, though CI always regenerates both cleanly.
3. Run `cargo test --manifest-path android/rust/Cargo.toml --locked` locally before pushing; if you modified `Cargo.toml`, update `Cargo.lock` so CI's builds and `cargo-audit` stay consistent.

---

## Keeping dependencies up to date

Dependabot (`.github/dependabot.yml`) groups Python, Rust, Android/Gradle, and GitHub Actions updates so dependency PRs are easy to review together. When updating manually:

- **Python:** update `requirements.txt`, `pyproject.toml`, `linux/requirements.txt`, `windows/requirements.txt`, then run `unittest` and `pip-audit`.
- **Rust:** update `android/rust/Cargo.toml`, regenerate `Cargo.lock`, run `cargo test --locked` and `cargo-audit`.
- **Android:** update `android/gradle/libs.versions.toml`, then run `./gradlew :app:testSideloadDebugUnitTest :app:assembleSideloadDebug`.

---

## Release signature and checksum verification

When downloading release binaries from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest), you can compare the SHA-256 digest shown by GitHub against the file on disk:

**Linux / macOS / ChromeOS Flex:**

```bash
sha256sum Kyoko-Linux-x64 Kyoko-Web-Terminal.zip Kyoko-Browser-Extension.zip Kyoko.apk
```

**Windows PowerShell:**

```powershell
Get-FileHash .\Kyoko-Windows-x64.exe -Algorithm SHA256
```

Each asset on GitHub Releases exposes its SHA-256 digest directly on the release asset record (and via `gh release view v1.4.0 --json assets`).

---

## Getting help

- Features and settings: [docs/GUIDE.md](GUIDE.md)
- Privacy, encryption, and security model: [docs/PRIVACY.md](PRIVACY.md)
- Error codes (`ERROR: NNNNNN`): [docs/ERROR_CODES.md](ERROR_CODES.md)
- Source code and issue tracker: [github.com/ixmuted/kyoko](https://github.com/ixmuted/kyoko)
