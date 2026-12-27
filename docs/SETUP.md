# Setup and installation

Installation instructions for **Kyoko v1.4.0**. Each platform section can be followed independently.

## Contents

1. [Web workstation (browser)](#1-web-workstation-browser)
2. [Terminal TUI and headless daemon](#2-terminal-tui-and-headless-daemon)
3. [Android](#3-android)
4. [Linux and ChromeOS Flex desktop app](#4-linux-and-chromeos-flex-desktop-app)
5. [Windows desktop app](#5-windows-desktop-app)
6. [Browser extension](#6-browser-extension)
7. [Auto-start on terminal open](#7-auto-start-on-terminal-open)
8. [Environment variables](#8-environment-variables)
9. [Troubleshooting](#9-troubleshooting)
10. [Running tests](#10-running-tests)

Requirements when running from source: Python `3.10+` (`3.11+` recommended). `requirements.txt` installs `libtorrent >= 2.1.3`, `rich`, `cryptography`, `PySocks`, `defusedxml`, and `argon2-cffi`. `aria2c >= 1.36` is an optional fallback engine.

## 1. Web workstation (browser)

Starts the local server on `http://127.0.0.1:<port>/` and opens the UI in your default browser.

### Direct launch (auto-installs Python dependencies)

`main.py` installs missing packages automatically, including on Debian, Ubuntu, and ChromeOS Python 3.12+ (PEP 668) systems. With `--web`, it also deletes unused platform and dev folders (`android/`, `windows/`, `linux/`, `docs/`, `tests/`, `.git/`). Pass `--no-prune` to keep them.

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

### Virtual environment (isolated)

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

If `python3 -m venv .venv` reports missing `ensurepip` on Debian/Ubuntu/ChromeOS Flex, run `sudo apt update && sudo apt install -y python3-venv` once and retry.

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

### Source ZIP (no Git)

You can download `Kyoko-Web-Terminal.zip` from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest) or fetch `main.zip`:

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

### Updating an existing install

From a Git checkout:

```bash
cd ~/kyoko && git pull --ff-only && source .venv/bin/activate && python -m pip install -r requirements.txt && python main.py --web
```

From a ZIP install, open **Settings → About & Updates → Check for updates → Update & restart**. Kyoko updates files in place while preserving `.venv`, `.kyoko`, and `.env`, and records the installed commit in `.kyoko_commit`.

### Restarting a running session

Press `Ctrl+C` in the terminal running Kyoko, or stop it directly:

- Linux / macOS / ChromeOS Flex: `pkill -f "main.py"`
- Windows (PowerShell): `Get-CimInstance Win32_Process -Filter "CommandLine LIKE '%main.py%'" | Invoke-CimMethod -MethodName Terminate`

Relaunch `python3 main.py --web` (or activate `.venv` first) and refresh `http://127.0.0.1:6888`. If the browser does not open automatically, copy the URL printed in the terminal. Pass `--no-browser` to suppress opening a tab.

### Google Colab

```python
!git clone https://github.com/ixmuted/kyoko.git
%cd kyoko
!pip install -q -r requirements.txt
!python main.py
```

Colab is detected automatically. To copy completed downloads to Google Drive, enable **Settings → Downloads → Auto-export to Drive**.

## 2. Terminal TUI and headless daemon

| Command | Behavior |
| --- | --- |
| `python main.py` | Interactive Rich terminal UI + local HTTP API server |
| `python main.py --daemon` | Headless background daemon for servers or the browser extension |
| `python main.py "magnet:?xt=..."` | Start and queue a magnet URI, info hash, or `.torrent` file |

Example with directory and speed limits:

```bash
python main.py "magnet:?xt=urn:btih:..." --dir ~/Downloads/KYOKO --parallel 3 --limit 5M
```

CLI flags:

| Flag | Description |
| --- | --- |
| `sources` | One or more magnet URIs, 40-char info hashes, `.torrent` URLs, or local `.torrent` paths |
| `--dir`, `-d <path>` | Override download directory |
| `--parallel`, `-p <n>` | Maximum concurrent active downloads |
| `--limit`, `-l <rate>` | Download speed cap (for example, `5M`, `512K`, `0` for unlimited) |
| `--port <port>` | Bind the local HTTP server to a specific port |
| `--token <token>` | Set a fixed API bearer token instead of generating one per session |
| `--show-token` | Print the full API token to stdout |
| `--no-browser` | Do not open a browser tab on launch |
| `--prune-web` | Remove unused platform/dev folders (default with `--web`) |
| `--no-prune` | Keep `android/`, `windows/`, `linux/`, `docs/`, `tests/`, and `.git/` |

## 3. Android

Requires **Android 8.0+ (API 26)**. The app combines a Kotlin/Jetpack Compose UI with an embedded Rust `librqbit` core connected via UniFFI.

### Prebuilt APK

1. Download `Kyoko.apk` from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest) (or from a workflow run in [GitHub Actions](https://github.com/ixmuted/kyoko/actions)).
2. Open the APK on your device, allow **Install unknown apps** if prompted, and install.

### Build from source

Requires **JDK 21**, **Android SDK (compileSdk 37.2, build-tools 37.0.0)**, **NDK 29**, **Rust**, and **cargo-ndk**:

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko/android/rust
rustup target add aarch64-linux-android armv7-linux-androideabi x86_64-linux-android
cargo ndk -t arm64-v8a -t armeabi-v7a -t x86_64 -P 26 -o ../app/src/main/jniLibs build --release
cargo build --lib
cargo run --bin uniffi-bindgen -- generate --library target/debug/libkyoko_core.so --language kotlin --out-dir ../app/src/main/java
cd ..
./gradlew :app:assembleSideloadDebug
```

The debug APK is written to `android/app/build/outputs/apk/sideload/debug/`.

## 4. Linux and ChromeOS Flex desktop app

Runs the UI inside a native WebKitGTK window via `pywebview` and PyGObject.

### Portable binary

1. Download `Kyoko-Linux-x64` from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest).
2. On Debian / Ubuntu / ChromeOS Flex, install WebKitGTK if missing:
   ```bash
   sudo apt update && sudo apt install -y libwebkit2gtk-4.1-0
   ```
3. Run:
   ```bash
   chmod +x Kyoko-Linux-x64
   ./Kyoko-Linux-x64
   ```

### Run from source

Install system packages:

- Debian / Ubuntu / ChromeOS Flex: `sudo apt update && sudo apt install -y aria2 python3-venv python3-gi gir1.2-webkit2-4.1`
- Fedora: `sudo dnf install -y aria2 python3-gobject webkit2gtk4.1`
- Arch Linux: `sudo pacman -S --needed aria2 python-gobject webkit2gtk-4.1`

Create a virtual environment with `--system-site-packages` so `gi` is visible:

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 -m venv .venv --system-site-packages
source .venv/bin/activate
python -m pip install -r linux/requirements.txt
python linux/launcher.py
```

### Build and install desktop launcher

```bash
./linux/build.sh
./linux/install.sh
```

`install.sh` registers `magnet:` and `.torrent` associations, the desktop entry, and the application icon under `~/.local/share/`.

## 5. Windows desktop app

Runs inside an Edge WebView2 window via `pywebview`.

### Portable executable

Download `Kyoko-Windows-x64.exe` from [GitHub Releases](https://github.com/ixmuted/kyoko/releases/latest) and run it.

### Run from source

```powershell
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r windows\requirements.txt
python windows\launcher.py
```

### Build executable and register `magnet:` links

```bat
windows\build.bat
python windows\launcher.py --register-magnet
```

`build.bat` installs dependencies, bundles `aria2c.exe` as a fallback, generates the icon, and outputs to `windows\dist\`.

## 6. Browser extension

The Manifest V3 extension forwards `magnet:` links and `.torrent` files to your local Kyoko server.

- **Chrome / Edge / Brave:** Open `chrome://extensions` (or `edge://extensions`), enable **Developer mode**, click **Load unpacked**, and pick `extension/` (or the extracted `Kyoko-Browser-Extension.zip`). Open the popup settings and enter your local port and API token.
- **Firefox:** Open `about:debugging#/runtime/this-firefox`, click **Load Temporary Add-on**, choose `extension/manifest.json`, and configure port and token in the popup.

## 7. Auto-start on terminal open

Each snippet checks for an existing `kyoko/main.py` process first so opening additional tabs does not spawn duplicates. Replace `python3` / `py` with your `.venv` Python path if using a virtual environment.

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

To disable auto-start, remove the `# Kyoko auto-start` block from `~/.bashrc`, `~/.zshrc`, or `$PROFILE`.

## 8. Environment variables

Copy `.env.example` to `.env` or export variables in your shell:

| Variable | Default | Description |
| --- | --- | --- |
| `KYOKO_WORK_DIR` | `~/Downloads/KYOKO` (`/content/kyoko_downloads` on Colab) | Default download directory |
| `KYOKO_STATE_DIR` | `~/.kyoko` (`%LOCALAPPDATA%\KYOKO` on Windows) | Encrypted state, history, keys, and logs directory |
| `KYOKO_ARIA2_BIN` | Auto-detected from `PATH` | Explicit path to `aria2c` |
| `KYOKO_PLATFORM` | Auto-detected | Platform override (`windows`, `linux`, `web`) |

## 9. Troubleshooting

- `fatal: destination path 'kyoko' already exists`: update in place with `cd ~/kyoko && git pull --ff-only`.
- `error: externally-managed-environment` (PEP 668): install inside `.venv` rather than system `pip`.
- Missing `ensurepip` on Debian/Ubuntu/ChromeOS Flex: `sudo apt update && sudo apt install -y python3-venv`.
- `No module named 'gi'` on Linux desktop: install `python3-gi` and `gir1.2-webkit2-4.1`, then recreate `.venv` with `--system-site-packages`.
- `libtorrent` fails to install: install `aria2` (`sudo apt install -y aria2`) so Kyoko falls back to `aria2c`.

## 10. Running tests

```bash
python3 -m unittest discover -s tests -q                 # Python
node --test tests/js/*.test.mjs                          # Web JS & extension
cargo test --manifest-path android/rust/Cargo.toml       # Android Rust core
cd android && ./gradlew :app:testSideloadDebugUnitTest   # Android Kotlin/Robolectric
```
