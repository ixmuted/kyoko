# KYOKO

A fast, local-first parallel BitTorrent workspace with an editorial Web Hub, interactive Terminal TUI, Google Colab runtime with Drive sync, and a Chromium/Firefox Browser Extension.

## What's New in v2.0

- **Redesigned Web Workspace**: Built with Anthropic-inspired warm light/dark typography (`Anthropic Sans`, `Anthropic Serif`, `Anthropic Mono`) and Vercel Geist-style precision — adaptive chrome in both themes, equal-width controls, smooth non-staggered transitions, and mobile-first responsiveness.
- **4-Mode Engine Routing (`Auto` / `Normal` / `WebRTC` / `Both`)**: Choose how transfers are dispatched in Settings or directly from the Browser Extension. Defaults to `Auto` (uses your local terminal daemon when online, and seamlessly falls back to browser/extension WebRTC when offline).
- **Multi-Source Torrent Search & Fixed Custom URLs**: Pick any source from the dropdown (`All Indexes`, `Internet Archive`, `APIBay`, `YTS Movies`, saved endpoints, or a custom URL with `{q}` / `{query}`). Supports JSON, RSS/Atom, and HTML pages with both BitTorrent v1 (`btih`) and v2 (`btmh`) magnets.
- **Copy Infohash (`BTIH`), Magnet URL & QR Everywhere**: One-click copy for 40-char infohashes and magnet links across the Queue, Inspector, Torrent Search, Upload, History, Browser Extension, and Terminal TUI (`y`).
- **Redesigned Upload Page (`/upload`)**: Balanced 4-card overview grid, bespoke upload artwork, folder upload support, 24 MB batch guard, tracker presets, and instant Hash / Magnet / QR export.
- **No Extension Web Page — Direct Local Hub**: The Browser Extension opens your normal local Hub (`http://127.0.0.1:<port>/dashboard`) directly, with fixed case-insensitive **Auto-Sync**, background `chrome.alarms` badge updates, source-dropdown search, and equal Light/Dark theme buttons.
- **Google Colab Mode**: Inline Drive Mount, Auto-Sync toggle, and Sync Now bar with clean disabling of desktop-only features and direct browser file download (`colab_download`).
- **Terminal TUI v2**: Adaptive terminal colors (no hard-coded black slabs), responsive 80-column layout, two-step delete confirmation (`d`/`x`), Infohash inspector (`i`), clipboard copy (`y`), and `/mode` switching.
- **Help, Privacy, Terms & Security Docs**: Full documentation suite (`/help`, `/privacy`, `/terms`, `/security`) with live search, sticky desktop + mobile table of contents, and plain-English summaries.

## Quick Start

### Local Terminal & Web UI
```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
pip install -r requirements.txt  # PEP 668 (--break-system-packages) handled automatically by kyoko.py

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

1. Start KYOKO locally: `python3 kyoko.py --daemon --port 6888` (or `python3 kyoko.py --web`).
2. Open `chrome://extensions`, enable **Developer mode**, click **Load unpacked**, and select the `extension/` folder.
3. Click the KYOKO extension icon and press **Auto-Sync** in Settings (or let it pair automatically on first open).
4. Click **Open Hub** anytime to jump straight to your local Web Hub at `http://127.0.0.1:6888/dashboard`.

## Keyboard Shortcuts

- **Web Hub**: `n` / `a` add magnet, `/` focus search, `f` filter queue, `s` toggle alt-speed, `r` refresh, `t` cycle theme, `?` shortcut cheat sheet.
- **Terminal TUI**: `a` add magnet, `s` search, `p` pause/resume, `i` infohash inspector, `y` copy magnet/hash, `d` / `x` delete (two-step confirm), `/mode auto|normal|webtorrent|both`, `q` quit.
