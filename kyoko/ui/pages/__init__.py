"""KYOKO page renderers."""

from kyoko.ui.pages.hub import build_ui_html
from kyoko.ui.pages.help import render_help_page
from kyoko.ui.pages.history import render_history_page
from kyoko.ui.pages.home import render_home_page
from kyoko.ui.pages.legal import (
    _render_legal_doc,
    render_not_found_page,
    render_privacy_page,
    render_terms_page,
)
from kyoko.ui.pages.settings import render_settings_page
from kyoko.ui.pages.upload import render_upload_page

__all__ = [
    "_render_legal_doc",
    "build_ui_html",
    "render_help_page",
    "render_history_page",
    "render_home_page",
    "render_not_found_page",
    "render_privacy_page",
    "render_settings_page",
    "render_terms_page",
    "render_upload_page",
]
