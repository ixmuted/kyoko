from pathlib import Path

_ASSETS = Path(__file__).with_name("assets")
UI_CSS_COMPONENTS = (_ASSETS / "components.css").read_text(encoding="utf-8")
CSS_COMPONENTS = UI_CSS_COMPONENTS
