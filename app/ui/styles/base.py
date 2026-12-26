from pathlib import Path

_ASSETS = Path(__file__).with_name("assets")
UI_TOKENS_CSS = (_ASSETS / "tokens.css").read_text(encoding="utf-8")
UI_CSS_BASE = (_ASSETS / "base.css").read_text(encoding="utf-8")
CSS_BASE = UI_CSS_BASE
