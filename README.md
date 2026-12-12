# KYOKO

A fast, local-first parallel BitTorrent workspace with a full-page Web UI, interactive Terminal TUI, Google Colab runtime with Drive sync, and a Chromium/Firefox Browser Extension.

## Features

- **Full-Page Web Workspace**: Home queue with equal-height live telemetry cards, storage breakdown, batch selection bar, sort & category filters, contextual controls, clipboard quick-paste, keyboard shortcuts (`?`), and desktop completion notifications.
- **Multi-Source Torrent Search**: Parallel search across APIBay, Internet Archive, YTS, and user-defined custom search URLs (`{query}`) with source filter pills, pagination, and lazy loading.
- **Persistent History (`/history`)**: Searchable, filterable, paginated log of past transfers with one-click re-download and magnet copy.
- **Settings & Developer Options (`/settings`)**: Live settings search, interactive Folder Picker (`Browse` + create folder), dirty-state save bar, auto-categorization rules, RSS subscriptions, JSON export/import, factory reset, and Developer Options (disk cache, max peers, DHT/PEX/LPD, protocol encryption, custom search endpoints, API token rotation, live logs).
- **Hardened Local Security**: `HttpOnly; SameSite=Strict` session cookies, strict local/extension `Origin` validation, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and live API token rotation.
- **Terminal TUI & Headless Daemon**: Interactive terminal interface with live telemetry or lightweight `--daemon` mode for browser extension pairing.
- **Browser Extension (`extension/`)**: One-click magnet interception, SVG-only queue controls, alt-speed toggle, and built-in terminal setup guide (`?`).

## Quick Start

### Local Terminal & Web UI
```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
pip install -r requirements.txt

# Launch Web Workspace in browser
python3 kyoko.py --web

# Launch interactive Terminal TUI
python3 kyoko.py

# Run headless background daemon for Browser Extension
python3 kyoko.py --daemon --port 6888
```

### Google Colab
Run these two lines in a Colab code cell:
```python
!rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko
%run kyoko/kyoko.py
```

## Browser Extension Setup
1. Start KYOKO locally: `python3 kyoko.py --daemon --port 6888`
2. Open `chrome://extensions`, enable **Developer mode**, click **Load unpacked**, and select the `extension/` folder.
3. Click the KYOKO extension icon, paste the printed API token, and connect.
