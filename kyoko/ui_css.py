# kyoko/ui_css.py — Aggregator for modular KYOKO UI stylesheets.

from kyoko.ui_css_base import UI_CSS_BASE, UI_TOKENS_CSS
from kyoko.ui_css_components import UI_CSS_COMPONENTS
from kyoko.ui_css_docs import UI_CSS_DOCS
from kyoko.ui_css_mobile import UI_CSS_MOBILE
from kyoko.ui_css_mobile_anim import UI_CSS_MOBILE_ANIM
from kyoko.ui_css_mobile_pages import UI_CSS_MOBILE_PAGES
from kyoko.ui_css_pages import UI_CSS_PAGES

UI_CSS = (
    UI_CSS_BASE
    + "\n"
    + UI_CSS_COMPONENTS
    + "\n"
    + UI_CSS_PAGES
    + "\n"
    + UI_CSS_DOCS
    + "\n"
    + UI_CSS_MOBILE
    + "\n"
    + UI_CSS_MOBILE_PAGES
    + "\n"
    + UI_CSS_MOBILE_ANIM
)
CSS = UI_CSS
