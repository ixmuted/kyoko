from app.ui.styles.base import UI_CSS_BASE, UI_TOKENS_CSS
from app.ui.styles.components import UI_CSS_COMPONENTS
from app.ui.styles.pages import UI_CSS_DOCS, UI_CSS_PAGES

UI_CSS = UI_CSS_BASE + "\n" + UI_CSS_COMPONENTS + "\n" + UI_CSS_PAGES + "\n" + UI_CSS_DOCS
CSS = UI_CSS
