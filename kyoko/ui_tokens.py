"""Backward-compatible facade re-exporting kyoko.ui primitives."""

from kyoko.ui import (
    BASE_CSS,
    FAVICON_TAG,
    FONT_LINKS,
    ICONS,
    THEME_INIT_SCRIPT,
    THEME_TOGGLE_SCRIPT,
    icon,
    render_cookie_banner,
    render_custom_dropdown,
    render_footer,
    render_home_footer,
    render_topbar,
)

__all__ = [
    "BASE_CSS",
    "FAVICON_TAG",
    "FONT_LINKS",
    "ICONS",
    "THEME_INIT_SCRIPT",
    "THEME_TOGGLE_SCRIPT",
    "icon",
    "render_cookie_banner",
    "render_custom_dropdown",
    "render_footer",
    "render_home_footer",
    "render_topbar",
]
