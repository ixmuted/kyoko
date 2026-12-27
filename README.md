<p align="center">
  <img src="app/static/app.svg" width="76" height="76" alt="Kyoko logo">
</p>

<h1 align="center">Kyoko</h1>

<p align="center">
  Self-hosted BitTorrent client with a web workstation, native desktop apps, Android app, and browser extension.
</p>

<p align="center">
  <a href="https://github.com/ixmuted/kyoko/releases/latest"><img src="https://img.shields.io/badge/release-v1.4.0-D97757?style=flat-square" alt="Release v1.4.0"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?style=flat-square" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/android-8.0%2B-3DDC84?style=flat-square" alt="Android 8.0+">
  <img src="https://img.shields.io/badge/license-MIT-4C9A2A?style=flat-square" alt="MIT License">
</p>

Kyoko runs on your own device with no account requirement and no telemetry. On Web, Windows, Linux, and Google Colab it uses `libtorrent` with an automatic `aria2c` fallback. On Android it embeds a Rust engine built on `librqbit` behind a Kotlin and Jetpack Compose interface.

## Platforms

| Platform | Runtime | Prebuilt asset |
| --- | --- | --- |
| Web & Terminal TUI | Python 3.10+ (`libtorrent` / `aria2c`) | `Kyoko-Web-Terminal.zip` |
| Windows | WebView2 desktop wrapper (PyInstaller) | `Kyoko-Windows-x64.exe` |
| Linux | WebKitGTK desktop wrapper (PyInstaller) | `Kyoko-Linux-x64` |
| Android | Kotlin + Compose + Rust (`librqbit`) | `Kyoko.apk`, `Kyoko.aab` |
| Browser extension | Manifest V3 (Chrome, Edge, Brave, Firefox) | `Kyoko-Browser-Extension.zip` |
| Google Colab | Browser UI with optional Drive export | Run from source notebook |

Prebuilt binaries are published on the [Releases page](https://github.com/ixmuted/kyoko/releases/latest).

## What it does

- **Transfers and inspection.** Batch-add magnet URIs, info hashes, `.torrent` URLs, or local `.torrent` files. Control per-file priorities, sequential mode, first/last piece ordering, queue position, rechecks, trackers, and peers. Create and seed new `.torrent` files from local files or folders.
- **Search, bookmarks, and RSS.** Search configured sources with natural-language query cleanup, multi-variant fallback, typo tolerance, and seeder weighting. When no torrents match, a "Look for it" button opens your default search engine (Android) or Google Search (Web). Save results to **Library → Bookmarks** without starting a download, and automate ingestion with RSS feeds and extension-based category rules.
- **Encrypted storage and cross-platform backups.** Local state files (`settings.json`, `history.json`, `uploads.json`, `search_history.json`, `queue.json`, and `shortcuts.json`) are encrypted at rest with AES-256-GCM using Android Keystore on Android, DPAPI on Windows, or a `0600` key file on POSIX. Encrypted backup vaults (`kyoko-backup.enc.json`) use AES-256-GCM + Argon2id, keep compatibility with legacy PBKDF2-HMAC-SHA512 vaults, and transfer settings, history, bookmarks, and upload records across Web, Desktop, and Android. On Android, export and restore use the Storage Access Framework directly instead of the clipboard.
- **Local API and privacy controls.** The HTTP server binds to `127.0.0.1` by default and uses a session bearer token, `Origin` checks, and strict CSP headers. Settings include anonymous mode, proxy and Tor (`socks5h`) routing, kill switch, DNS-over-HTTPS, HTTPS-only trackers, malware extension and magic-byte scanning, SHA-512 checks, and redacted logs.
- **Normal and Advanced views.** Everyday controls stay concise by default; Advanced mode exposes port, DHT/PEX/LPD, disk cache, scheduler, proxy, LAN allowlist, and engine parameters.

## Quick start

```bash
git clone https://github.com/ixmuted/kyoko.git
cd kyoko
python3 main.py --web
```

`main.py` installs missing Python dependencies (`libtorrent`, `rich`, `cryptography`, `PySocks`, `defusedxml`, `argon2-cffi`) and looks for `aria2c` as a fallback. When launched with `--web`, it also removes unused platform and dev folders (`android/`, `windows/`, `linux/`, `docs/`, `tests/`, `.git/`) unless you pass `--no-prune`.

To run inside a virtual environment instead:

```bash
git clone https://github.com/ixmuted/kyoko.git && cd kyoko
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python main.py --web --no-prune
```

Other launch modes:

```bash
python3 main.py                                  # Terminal TUI + local web server
python3 main.py --daemon --port 6888             # Headless daemon for the browser extension
python3 main.py "magnet:?xt=urn:btih:..." --dir ~/Downloads/Kyoko
```

Platform installers, Android builds, Colab usage, and terminal auto-start snippets are in [docs/SETUP.md](docs/SETUP.md).

## Repository layout

```text
.
├── main.py          CLI and web entry point
├── app/             Python core, libtorrent/aria2c engine, HTTP API, desktop launcher, web UI
├── android/         Android Kotlin/Compose app and embedded Rust engine (librqbit + UniFFI)
├── windows/         Windows WebView2 launcher and PyInstaller build script
├── linux/           Linux WebKitGTK launcher, build script, and XDG installer
├── extension/       Manifest V3 browser extension
├── docs/            Setup, feature/settings reference, privacy policy, and error codes
└── tests/           Python unit tests and Node.js web/extension tests
```

## Documentation

- [Setup and installation](docs/SETUP.md) for Web, CLI, Android, Windows, Linux, Colab, browser extension, environment variables, and troubleshooting.
- [Features and settings reference](docs/GUIDE.md) covering Normal and Advanced options.
- [Privacy and security](docs/PRIVACY.md) detailing local encryption, network requests, and data deletion.
- [Error codes](docs/ERROR_CODES.md) listing `KY-xxxx` diagnostics shown in the UI.

## Tests

```bash
python3 -m unittest discover -s tests -q                 # Python tests
node --test tests/js/*.test.mjs                          # Web JS and extension tests
cargo test --manifest-path android/rust/Cargo.toml       # Android Rust core tests
cd android && ./gradlew :app:testSideloadDebugUnitTest   # Android unit tests
```

## License

[MIT](LICENSE)
