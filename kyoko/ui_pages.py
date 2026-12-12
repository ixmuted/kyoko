"""Backward-compatible facade re-exporting KYOKO page renderers."""

from kyoko.ui.components import render_shell as _shell
from kyoko.ui.pages import (
    _render_legal_doc,
    render_help_page,
    render_history_page,
    render_home_page,
    render_not_found_page,
    render_privacy_page,
    render_settings_page,
    render_terms_page,
    render_upload_page,
)
from kyoko.ui.styles import PAGES_CSS

__all__ = [
    "PAGES_CSS",
    "_render_legal_doc",
    "_shell",
    "render_help_page",
    "render_history_page",
    "render_home_page",
    "render_not_found_page",
    "render_privacy_page",
    "render_settings_page",
    "render_terms_page",
    "render_upload_page",
]
