# kyoko/android_mode.py — Request- and process-scoped Android app isolation flag.
# Keeps all Android UI/UX redesigns, defaults, and lifecycle behaviors strictly
# isolated to the Android WebView app without affecting the desktop/web app.

import os
import threading

_TLS = threading.local()

ANDROID_DEFAULT_OVERRIDES = {
    "ui_font": "serif",
    "categories": ["Default"],
    "android_auto_close_idle": True,
    "android_pause_low_battery": True,
    "android_wifi_only": False,
}


def set_android_request(flag):
    """Set whether the current HTTP request originated from the Android app."""
    _TLS.is_android = bool(flag)


def clear_android_request():
    """Clear the per-request Android flag after finishing a request."""
    if hasattr(_TLS, "is_android"):
        delattr(_TLS, "is_android")


def is_android_mode():
    """Return True only when serving inside the Android app runtime or WebView UA."""
    if os.environ.get("KYOKO_ANDROID") == "1":
        return True
    return bool(getattr(_TLS, "is_android", False))


def apply_android_defaults(settings):
    """Return a copy of settings with Android-only defaults applied if missing."""
    out = dict(settings or {})
    if not is_android_mode():
        return out
    if "ui_font" not in out or out.get("ui_font") not in ("serif", "sans", "system"):
        out["ui_font"] = "serif"
    for key, val in ANDROID_DEFAULT_OVERRIDES.items():
        if key not in out:
            out[key] = list(val) if isinstance(val, list) else val
    return out
