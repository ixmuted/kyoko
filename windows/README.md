# KYOKO for Windows

Standalone Windows desktop wrapper for KYOKO that opens straight to `/workstation` (skipping the marketing homepage) while keeping the full web app UI and features identical.

## Features
- Opens directly to the Workstation dashboard (routes `/` and `/home` to `/workstation`)
- Single-instance lock stored in `%LOCALAPPDATA%\Kyoko` (re-opening launches the active session)
- Native Edge WebView2 window via `pywebview` with theme-matched dark background (`#262624`)
- Automatic fallback to Edge/Chrome `--app=` standalone window or default browser
- Default downloads folder: `%USERPROFILE%\Downloads\Kyoko`
- Graceful shutdown of the HTTP server, queue manager, and `aria2c` daemon on close

## Run from Source
1. Install Python 3.10+ and ensure `aria2c.exe` is either in `PATH` or placed in `windows\aria2c.exe`.
2. Install dependencies:
   ```bat
   pip install -r windows\requirements.txt
   ```
3. Launch:
   ```bat
   python windows\kyoko_windows.py
   ```

## CLI Options
- `--port 6888` — preferred local HTTP port (falls back to a free port if busy)
- `--download-dir <path>` — override downloads directory
- `--state-dir <path>` — override state/settings directory
- `--aria2-bin <path>` — explicit path to `aria2c.exe`
- `--no-gui` — run the local server without opening a window

## Build `Kyoko.exe`
```bat
windows\build_windows.bat
```
Output is written to `windows\dist\Kyoko\Kyoko.exe`. If `windows\aria2c.exe` exists, it is bundled alongside the executable automatically.
