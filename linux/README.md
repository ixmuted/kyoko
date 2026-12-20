# KYOKO Linux Desktop (v1.2)

Runs KYOKO locally on Linux using libtorrent (with automatic aria2c fallback) inside a native WebKitGTK window.

## Run from source

```bash
python3 -m pip install -r linux/requirements.txt
python3 linux/launcher.py
```

## Build standalone executable

```bash
./linux/build.sh
```

## Install desktop entry and `magnet:` / `.torrent` handlers

```bash
./linux/install.sh
```
