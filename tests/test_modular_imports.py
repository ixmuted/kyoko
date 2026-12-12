"""Verify modular package structure and backward-compatible top-level facades."""

from __future__ import annotations

import unittest


class TestModularImports(unittest.TestCase):
    def test_core_facade_matches_package(self) -> None:
        from kyoko import engine
        from kyoko.core import Aria2Engine, ParallelTorrentManager, dispatch_api

        self.assertIs(engine.Aria2Engine, Aria2Engine)
        self.assertIs(engine.ParallelTorrentManager, ParallelTorrentManager)
        self.assertIs(engine.dispatch_api, dispatch_api)

    def test_http_facade_matches_package(self) -> None:
        from kyoko import server
        from kyoko.http import KyokoHttpServer

        self.assertIs(server.KyokoHttpServer, KyokoHttpServer)

    def test_ui_facades_match_package(self) -> None:
        from kyoko import ui_pages, ui_tokens, web_ui
        from kyoko.ui import BASE_CSS, HUB_CSS, ICONS, PAGES_CSS, icon, render_shell
        from kyoko.ui.pages import (
            build_ui_html,
            render_help_page,
            render_history_page,
            render_home_page,
            render_not_found_page,
            render_privacy_page,
            render_settings_page,
            render_terms_page,
            render_upload_page,
        )

        self.assertIs(ui_tokens.ICONS, ICONS)
        self.assertIs(ui_tokens.icon, icon)
        self.assertIs(ui_tokens.BASE_CSS, BASE_CSS)
        self.assertIs(ui_pages.PAGES_CSS, PAGES_CSS)
        self.assertIs(ui_pages._shell, render_shell)
        self.assertIs(web_ui.build_ui_html, build_ui_html)
        self.assertIs(web_ui.HUB_CSS, HUB_CSS)
        self.assertIs(ui_pages.render_home_page, render_home_page)
        self.assertIs(ui_pages.render_upload_page, render_upload_page)
        self.assertIs(ui_pages.render_history_page, render_history_page)
        self.assertIs(ui_pages.render_settings_page, render_settings_page)
        self.assertIs(ui_pages.render_help_page, render_help_page)
        self.assertIs(ui_pages.render_privacy_page, render_privacy_page)
        self.assertIs(ui_pages.render_terms_page, render_terms_page)
        self.assertIs(ui_pages.render_not_found_page, render_not_found_page)

    def test_manager_mixin_composition(self) -> None:
        from kyoko.core.manager import ParallelTorrentManager

        expected_methods = (
            "add_batch",
            "update_settings",
            "get_history",
            "get_shortcuts",
            "get_uploads",
            "create_torrent",
            "consume_zip_ready",
            "shutdown",
        )
        for name in expected_methods:
            self.assertTrue(
                callable(getattr(ParallelTorrentManager, name, None)),
                f"ParallelTorrentManager missing method: {name}",
            )


if __name__ == "__main__":
    unittest.main()
