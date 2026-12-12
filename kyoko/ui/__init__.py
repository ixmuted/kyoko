"""KYOKO modular UI package."""

from kyoko.ui.components import (
    FAVICON_TAG,
    FONT_LINKS,
    render_cookie_banner,
    render_custom_dropdown,
    render_footer,
    render_home_footer,
    render_shell,
    render_topbar,
)
from kyoko.ui.icons import ICONS, icon
from kyoko.ui.scripts import THEME_INIT_SCRIPT, THEME_TOGGLE_SCRIPT
from kyoko.ui.styles import BASE_CSS, HUB_CSS, PAGES_CSS

__all__ = [
    "BASE_CSS",
    "HUB_CSS",
    "FAVICON_TAG",
    "FONT_LINKS",
    "ICONS",
    "PAGES_CSS",
    "THEME_INIT_SCRIPT",
    "THEME_TOGGLE_SCRIPT",
    "icon",
    "render_cookie_banner",
    "render_custom_dropdown",
    "render_footer",
    "render_home_footer",
    "render_shell",
    "render_topbar",
]
