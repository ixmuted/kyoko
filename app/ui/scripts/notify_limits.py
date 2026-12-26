from pathlib import Path

_ASSETS = Path(__file__).with_name("assets")
NOTIFY_LIMITS_CSS = (_ASSETS / "notify_limits.css").read_text(encoding="utf-8")
NOTIFY_LIMITS_JS = (_ASSETS / "notify_limits.js").read_text(encoding="utf-8")
