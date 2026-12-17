# KYOKO for Linux

Standalone Linux desktop wrapper for KYOKO that opens straight to `/workstation` (skipping the marketing homepage) while keeping the full web app UI and features identical.

## Features
- Opens directly to the Workstation dashboard (routes `/` and `/home` to `/workstation`)
- Single-instance lock stored in `$XDG_STATE_HOME/kyoko` (defaults to `~/.local/state/kyoko`)
- Native WebKitGTK window via `pywebview` with theme-matched dark background (`#262624`)
- Automatic fallback to Chromium/Chrome/Brave/Edge `--app=` standalone window or `xdg-open`
- Default downloads folder: `$XDG_DOWNLOAD_DIR/Kyoko` (defaults to `~/Downloads/Kyoko`)
- Graceful shutdown of the HTTP server, queue manager, and `aria2c` daemon on close

## System Dependencies
Install `aria2` and (for the native WebKitGTK window) GTK/WebKit bindings:
```bash
# Debian / Ubuntu / ChromeOS Linux
sudo apt install -y aria2 python3-gi gir1.2-webkit2-4.1

# Fedora
sudo dnf install -y aria2 python3-gobject webkit2gtk4.1

# Arch
sudo pacman -S --needed aria2 python-gobject webkit2gtk-4.1
```

## Run from Source
```bash
pip install -r linux/requirements.txt
python3 linux/kyoko_linux.py
```

## Desktop Launcher Entry
```bash
chmod +x linux/install_desktop.sh
./linux/install_desktop.sh
```
Installs `~/.local/share/applications/kyoko.desktop` (uses the compiled binary if present, otherwise runs `kyoko_linux.py`).

## CLI Options
- `--port 6888` — preferred local HTTP port (falls back to a free port if busy)
- `--download-dir <path>` — override downloads directory
- `--state-dir <path>` — override state/settings directory
- `--aria2-bin <path>` — explicit path to `aria2c`
- `--no-gui` — run the local server without opening a window

## Build Standalone Binary
```bash
chmod +x linux/build_linux.sh
./linux/build_linux.sh
```
Output is written to `linux/dist/kyoko/kyoko`.
