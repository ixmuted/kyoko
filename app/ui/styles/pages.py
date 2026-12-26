from pathlib import Path

_ASSETS = Path(__file__).with_name("assets")
UI_CSS_PAGES = (_ASSETS / "pages.css").read_text(encoding="utf-8")
CSS_PAGES = UI_CSS_PAGES
CSS_EXTRA = (_ASSETS / "extra.css").read_text(encoding="utf-8")
CSS_DOCS = (_ASSETS / "docs.css").read_text(encoding="utf-8")
UI_CSS_DOCS = CSS_DOCS
