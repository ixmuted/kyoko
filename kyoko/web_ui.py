"""Backward-compatible facade re-exporting the Hub renderer."""

from kyoko.ui.pages.hub import build_ui_html
from kyoko.ui.styles import HUB_CSS

__all__ = ["HUB_CSS", "build_ui_html"]
