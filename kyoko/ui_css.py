# kyoko/ui_css.py — Aggregator for modular Claude 2026 UI stylesheets.

from kyoko.ui_css_base import CSS_BASE
from kyoko.ui_css_components import CSS_COMPONENTS
from kyoko.ui_css_pages import CSS_PAGES

CSS = CSS_BASE + "\n" + CSS_COMPONENTS + "\n" + CSS_PAGES
