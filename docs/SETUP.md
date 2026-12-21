# Setup & Installation

This guide covers installing and running KYOKO v1.2.0 across Web/CLI, Windows Desktop, Linux Desktop, Google Colab, and the companion browser extension.

---

## Requirements

- **Python**: 3.9 or newer
- **Primary Engine**: `libtorrent >= 2.1.3` (installed automatically via `requirements.txt` on supported platforms)
- **Fallback Engine** *(optional)*: `aria2c` (`>= 1.36`) — automatically used if `libtorrent` is unavailable or explicitly selected in Settings

---

## 1. Web Workstation & CLI

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
```

> On Linux/ChromeOS distributions with `externally-managed-environment` (PEP 668), run inside a virtual environment:
> `python3 -m venv .venv && source .venv/bin/activate`

Start KYOKO in your preferred mode:

| Command | Mode |
| --- | --- |
| `python3 main.py --web` | Local web workstation (opens browser automatically) |
| `python3 main.py --web --no-browser` | Local web workstation without opening a browser tab |
| `python3 main.py` | Interactive terminal TUI alongside the local web server |
| `python3 main.py --daemon` | Headless background daemon for the browser extension |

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

```bat
python -m pip install -r windows\requirements.txt
python windows\launcher.py
```

### Build Standalone Executable

```bat
windows\build.bat
```

The build script installs dependencies, fetches `aria2c.exe` as an automatic fallback binary, generates the application icon from `extension\icons\icon128.png`, and packages the standalone build in `windows\dist\`.

### Register `magnet:` Links

```bat
python windows\launcher.py --register-magnet
```

---

## 3. Linux Desktop

KYOKO runs inside a native WebKitGTK window via `pywebview` and PyGObject.

### System Dependencies

- **Debian / Ubuntu**: `sudo apt-get install -y aria2 python3-gi gir1.2-webkit2-4.1`
- **Fedora**: `sudo dnf install -y aria2 python3-gobject webkit2gtk4.1`
- **Arch Linux**: `sudo pacman -S --needed aria2 python-gobject webkit2gtk-4.1`

### Run from Source

```bash
python3 -m pip install -r linux/requirements.txt
python3 linux/launcher.py
```

### Build & Install Desktop Entry

```bash
./linux/build.sh
./linux/install.sh
```

`install.sh` installs the `app.desktop` launcher, registers `magnet:` and `.torrent` MIME handlers, and installs the application icon into `~/.local/share/icons/hicolor/128x128/apps/`.

---

## 4. Google Colab

KYOKO automatically detects the Google Colab runtime when executed inside a notebook:

```python
!git clone https://github.com/ixmuted/kyoko.git
%cd kyoko
!pip install -q -r requirements.txt
!python main.py
```

In Colab mode, KYOKO exposes the workstation through Colab's proxy bridge and supports automatic export of completed downloads to Google Drive (configurable under **Settings → Downloads → Auto-export to Drive**).

---

## 5. Browser Extension

The Manifest V3 extension intercepts magnet links and `.torrent` files and sends them directly to your local KYOKO instance.

### Chrome / Edge / Brave

1. Open `chrome://extensions` (or `edge://extensions`).
2. Enable **Developer mode**.
3. Click **Load unpacked** and select the `extension/` directory.
4. Click the KYOKO icon, open **Settings**, and enter your local port and API token (printed in the terminal on startup or visible in the workstation).

### Firefox

1. Open `about:debugging#/runtime/this-firefox`.
2. Click **Load Temporary Add-on…** and select `extension/manifest.json`.
3. Configure the local port and API token in the extension popup.

---

## 6. Environment Variables

Copy `.env.example` or export variables in your shell to customize runtime paths:

| Variable | Description |
| --- | --- |
| `KYOKO_WORK_DIR` | Default download directory |
| `KYOKO_STATE_DIR` | Directory for settings, session history, and logs |
| `KYOKO_ARIA2_BIN` | Explicit path to `aria2c` for fallback engine execution |
| `KYOKO_PLATFORM` | Optional platform override (`windows`, `linux`, `web`) |

---

## 7. Running Tests

```bash
python3 -m unittest discover -s tests -q
```
