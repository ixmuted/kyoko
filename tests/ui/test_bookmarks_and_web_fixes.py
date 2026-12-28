import unittest
from unittest.mock import patch

from app.engine.libtorrent_config import build_speed_settings_pack
from app.engine.manager_history import HistoryUploadsMixin
from app.ui.pages.docs import render_help_page
from app.ui.pages.history import render_history_page
from app.ui.pages.workstation import build_ui_html
from app.ui.tokens import CORE_JS, CSS


class TestBookmarksAndWebFixes(unittest.TestCase):
    def _make_manager(self):
        mgr = object.__new__(HistoryUploadsMixin)
        import threading
        mgr.lock = threading.Lock()
        mgr.jobs = {}
        mgr.history = []
        mgr.settings = {"dl_ul_limit": "1K"}
        return mgr

    def test_bookmark_toggle_and_exclusive_history_filter(self):
        mgr = self._make_manager()
        ih = "a" * 40
        mag = f"magnet:?xt=urn:btih:{ih}&dn=Linux+ISO"

        with patch("app.engine.manager.save_history"):
            mgr.history.append({
                "id": "h1",
                "name": "Completed File",
                "category": "Default",
                "status": "complete",
                "size": 1024,
                "info_hash": "b" * 40,
                "magnet": f"magnet:?xt=urn:btih:{'b' * 40}",
                "finished_at": 100.0,
            })
            r_add = mgr.toggle_bookmark(name="Linux ISO", magnet=mag, info_hash=ih, size=2048, source="APIBay")
            self.assertTrue(r_add["ok"])
            self.assertTrue(r_add["bookmarked"])

            # Normal "all" history must EXCLUDE bookmarked items
            all_hist = mgr.get_history(status="all")
            self.assertTrue(all_hist["ok"])
            self.assertEqual([x["name"] for x in all_hist["items"]], ["Completed File"])

            # "bookmarked" filter must return ONLY bookmarked items
            bm_hist = mgr.get_history(status="bookmarked")
            self.assertTrue(bm_hist["ok"])
            self.assertEqual([x["name"] for x in bm_hist["items"]], ["Linux ISO"])
            self.assertEqual(bm_hist["items"][0]["status"], "bookmarked")

            # Toggling again removes the bookmark
            r_rem = mgr.toggle_bookmark(name="Linux ISO", magnet=mag, info_hash=ih)
            self.assertTrue(r_rem["ok"])
            self.assertFalse(r_rem["bookmarked"])
            self.assertEqual(mgr.get_history(status="bookmarked")["items"], [])
            self.assertEqual(len(mgr.get_history(status="all")["items"]), 1)

    def test_web_custom_url_no_clip_icon_and_left_aligned(self):
        mgr = self._make_manager()
        html = build_ui_html(8080, "tok", settings=mgr.settings)
        self.assertIn('id="sUrlBtn" type="button" title="Search a custom index or RSS feed"><span>Custom URL</span></button>', html)
        self.assertIn(".sr-tool-btn { display: inline-flex; align-items: center; justify-content: flex-start; text-align: left;", CSS)

    def test_web_search_bookmark_ui_and_animation(self):
        mgr = self._make_manager()
        html = build_ui_html(8080, "tok", settings=mgr.settings)
        self.assertIn("data-bm-idx=", html)
        self.assertIn("bookmark-filled", html)
        self.assertIn("sr-bm-btn", CSS)
        self.assertIn("@keyframes kSrBmPop", CSS)

    def test_web_history_bookmarks_tab_and_help_page(self):
        mgr = self._make_manager()
        hist_html = render_history_page(mgr, 8080, "tok")
        self.assertIn('data-lib-status="bookmarked">Bookmarks</button>', hist_html)
        self.assertIn("No bookmarked torrents", hist_html)

        help_html = render_help_page({}, 8080, "")
        self.assertIn("Search &amp; bookmarks", help_html)
        self.assertIn("Library → Bookmarks", help_html)

    def test_web_sidebar_recents_persistent_cache(self):
        self.assertIn("kyoko-sb-recents-v2", CORE_JS)
        self.assertIn("histLoaded", CORE_JS)
        self.assertIn("addEventListener('storage'", CORE_JS)

    def test_libtorrent_utp_upload_throttling_enabled(self):
        pack = build_speed_settings_pack({"dl_ul_limit": "1K", "ul_limit": "1K"})
        self.assertFalse(pack["rate_limit_utp"])
        self.assertFalse(pack["rate_limit_ip_overhead"])


if __name__ == "__main__":
    unittest.main()
