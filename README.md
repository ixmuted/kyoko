<p align="center">
  <img src="app/static/app.svg" width="84" height="84" alt="KYOKO">
</p>

<h1 align="center">KYOKO</h1>

<p align="center">
  High-speed, local-first BitTorrent workstation powered by <strong>libtorrent</strong> with automatic <strong>aria2c</strong> fallback.<br>
  Built for Web, Windows, Linux, and Google Colab.
</p>

<p align="center">
  <img src="https://img.shields.io/badge/version-1.2.0-D97757?style=flat-square" alt="Version 1.2.0">
  <img src="https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat-square" alt="Python 3.9+">
  <img src="https://img.shields.io/badge/platforms-Web%20%7C%20Windows%20%7C%20Linux%20%7C%20Colab-2F3136?style=flat-square" alt="Platforms">
  <img src="https://img.shields.io/badge/license-MIT-4C9A2A?style=flat-square" alt="MIT License">
</p>

---

## Overview

KYOKO wraps **libtorrent** (with automatic fallback to **aria2c**) inside a clean, self-hosted BitTorrent workstation. It runs locally on `127.0.0.1` with zero telemetry, offering a Normal/Advanced UI toggle so everyday downloads stay uncluttered while full protocol, peer, tracker, and privacy controls remain one click away.

### Key Capabilities

- **Dual-Engine Architecture** — Uses `libtorrent` by default for high-throughput swarming, DHT/PEX/LPD, sequential streaming, first/last piece priority, and fine-grained peer/tracker control; seamlessly falls back to `aria2c` when `libtorrent` is unavailable.
- **Normal & Advanced Modes** — Clean workstation interface for daily use, with an expandable Advanced mode exposing speed schedulers, disk cache, protocol encryption, proxy/Tor routing, RSS rules, and engine tuning.
- **Full Torrent Workstation** — Live transfer queue, file-level priority selection, peer/tracker/piece inspectors, built-in torrent search, RSS auto-downloader, auto-categorization rules, `.torrent` creation, and a terminal TUI.
- **Desktop, Web, Colab & Extension** — Run in any browser, launch as a native Windows (WebView2) or Linux (WebKitGTK) desktop app, run in Google Colab with Drive export, or pair with the companion browser extension.
- **Local-First Security & Privacy** — Session-scoped API tokens, strict origin guard, CSP headers, anonymous mode, kill switch, SOCKS5/Tor proxy support, malware extension/magic-byte scanning, SHA-512 verification, and E2EE settings backups.

---

## Quick Start

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 main.py --web
```

> **Zero manual setup & slim web install:** `main.py` automatically installs any missing packages (`libtorrent`, `rich`, and `aria2c` fallback) — including on Debian, Ubuntu, and ChromeOS Python 3.12+ (PEP 668) systems — so you don't need to run `pip install` manually. When launched with `--web`, KYOKO also automatically removes unused platform/dev folders (`android/`, `windows/`, `linux/`, `docs/`, `tests/`, `.git/`) so only files needed for the web app, terminal TUI, and browser extension remain (pass `--no-prune` to keep the full repo).

Prefer an isolated virtual environment?

```bash
git clone https://github.com/ixmuted/kyoko.git && cd kyoko
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python main.py --web
```

KYOKO starts a local server on `http://127.0.0.1:<port>/` and opens the workstation in your default browser.

### Run Again or Restart a Web Session

Already installed? Relaunch from inside your `kyoko` folder:

```bash
# Linux / macOS / ChromeOS Flex (default auto-install)
cd ~/kyoko && python3 main.py --web

# If installed inside a virtual environment (.venv)
cd ~/kyoko && source .venv/bin/activate && python main.py --web
```

To restart a running session, press **Ctrl + C** in the terminal running KYOKO (or run `pkill -f "main.py"` on Linux/macOS/ChromeOS Flex), then relaunch and refresh `http://127.0.0.1:6888`. Want KYOKO to start automatically whenever you open your terminal? See **[Auto-Start on Terminal Open](docs/SETUP.md#7-auto-start-on-terminal-open-all-platforms)**.

### Other Launch Modes

```bash
# Interactive terminal TUI + local web server
python3 main.py

# Headless daemon for the browser extension
python3 main.py --daemon --port 6888

# Add magnets or .torrent files directly from the CLI
python3 main.py "magnet:?xt=urn:btih:..." --dir ~/Downloads/Torrents
```

For native Windows/Linux desktop installers, Android app builds, Google Colab, and browser extension setup, see **[Setup Guide](docs/SETUP.md)**.

---

## Project Structure

```text
.
├── main.py                # Primary CLI & web entrypoint
├── app/
│   ├── core/              # Config, persistence, security, trackers, updates
│   ├── engine/            # libtorrent & aria2c backends, parallel manager
│   ├── server/            # Local HTTP/REST API server & route handlers
│   ├── desktop/           # Shared native desktop launcher (pywebview)
│   ├── cli/               # CLI entrypoint & Rich terminal TUI
│   ├── ui/                # Styles, scripts, tokens, and workstation pages
│   └── static/            # Brand asset (app.svg)
├── android/               # Native Android Kotlin (Compose M3E) + Pure Rust engine
├── windows/               # Windows WebView2 launcher & PyInstaller build
├── linux/                 # Linux WebKitGTK launcher, build & XDG installer
├── extension/             # Manifest V3 browser extension (Chrome/Edge/Firefox)
├── docs/                  # Setup, Feature & Settings Guide, Privacy Policy
├── tests/                 # Unit test suite (core, engine, server, ui)
├── .env.example           # Environment variable reference
├── pyproject.toml         # Package metadata & dependencies (v1.2.0)
└── requirements.txt       # Python dependencies
```

---

## Documentation

- **[Setup & Installation](docs/SETUP.md)** — Web, CLI, Android (Kotlin + Rust), Windows Desktop, Linux Desktop, Google Colab, Browser Extension, Auto-Start on Terminal Open, and engine dependencies.
- **[Features & Settings Guide](docs/GUIDE.md)** — Detailed walkthrough of every workstation feature and every Normal and Advanced setting.
- **[Privacy Policy](docs/PRIVACY.md)** — Local-first data handling, network disclosures, and built-in security controls.
- **[Environment Variables](.env.example)** — Optional overrides for download paths, state storage, and fallback binaries.

---

## Verification

Run the unit test suite from the repository root:

```bash
python3 -m unittest discover -s tests -q
```

---

## License

Released under the [MIT License](LICENSE).
