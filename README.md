# KYOKO

Local-first BitTorrent workspace powered by `aria2c` JSON-RPC, featuring a warm editorial full-page Web UI, a Rich terminal dashboard, and a Manifest V3 browser extension.

## Features

- **Full-Page Web Workspace (`/`, `/settings`, `/help`, `/privacy`, `/terms`)**: Warm charcoal/cream theme toggle, green/red status dot, live throughput graph, category & status filters, and slide-over Torrent Inspector & Search drawers.
- **qBittorrent-Grade Engine**:
  - **Session & Settings Persistence** (`~/.kyoko/settings.json` & `~/.kyoko/queue.json`) across restarts.
  - **Selective File Picking** (`aria2.getFiles` + `select-file`), live **Peers** & **Trackers** inspector, and **Add Trackers**.
  - **Categories, Tags, Priority Reordering**, per-torrent DL/UL speed caps, and **Alt-Speed (Turtle Mode)** toggle.
  - **Seeding Rules** (ratio & seed time), **Proxy**, and **VPN Network Interface Binding** (`tun0`, `wg0`).
  - **RSS Auto-Downloader** with regex filters and **Built-in Torrent Search**.
- **Interactive Terminal TUI**: Terracotta pixel mascot, non-echo `↑`/`↓` row selection, instant hotkeys (`a`, `p`, `d`, `t`, `s`, `i`, `w`, `q`), and `/slash` commands (`/add`, `/pause`, `/resume`, `/remove`, `/category`, `/limit`, `/alt`, `/rss`, `/search`, `/pair`, `/web`, `/quit`).
- **Browser Extension (`extension/`)**: Chrome, ChromeOS, Edge, Brave, Opera, and Firefox support with right-click **Download with KYOKO**, optional magnet auto-intercept, category picker, and Alt-Speed toggle.
- **Google Colab & Drive Sync**: Embedded UI with resumable `Range`/206 device downloads and **Auto-Sync to Drive** (`MyDrive/KYOKO`).

## Quick Start

### Google Colab
```python
!rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko
%run kyoko/kyoko.py
```

### Terminal / ChromeOS Flex
```bash
git clone https://github.com/ixmuted/kyoko.git && cd kyoko
python3 kyoko.py
```

### Web UI & Browser Extension Daemon
```bash
python3 kyoko.py --web --port 6888 --token kyoko-local
# or headless:
python3 kyoko.py --daemon --port 6888 --token kyoko-local
```
Load `extension/` via `chrome://extensions` → **Developer mode** → **Load unpacked**, then enter port `6888` and token `kyoko-local`.
