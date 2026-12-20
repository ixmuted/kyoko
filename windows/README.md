# KYOKO Windows Desktop (v1.2)

Runs KYOKO locally on Windows using libtorrent (with automatic aria2c fallback) inside a native Edge WebView2 window.

## Run from source

```bat
python -m pip install -r windows\requirements.txt
python windows\launcher.py
```

## Build standalone executable

```bat
windows\build.bat
```

## Register `magnet:` links

```bat
python windows\launcher.py --register-magnet
```
