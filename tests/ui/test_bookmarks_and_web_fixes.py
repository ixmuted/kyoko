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

    def test_downloading_bookmarked_torrent_preserves_bookmark_and_history_bookmark_toggle(self):
        mgr = self._make_manager()
        ih = "c" * 40
        mag = f"magnet:?xt=urn:btih:{ih}&dn=Ubuntu+ISO"

        with patch("app.engine.manager.save_history"):
            # 1. Bookmark a torrent first
            r_bm = mgr.toggle_bookmark(name="Ubuntu ISO", magnet=mag, info_hash=ih, size=4096, source="Search")
            self.assertTrue(r_bm["ok"] and r_bm["bookmarked"])

            # 2. Download, complete, and remove the same torrent — bookmark must survive
            job = {
                "id": "job1",
                "name": "Ubuntu ISO",
                "category": "Default",
                "info_hash": ih,
                "magnet": mag,
                "total_bytes": 4096,
                "done_bytes": 4096,
                "created_at": 100.0,
            }
            for ev in ("added", "complete", "removed"):
                mgr._record_history(job, event=ev)
                bm_items = mgr.get_history(status="bookmarked")["items"]
                self.assertEqual(len(bm_items), 1, f"Bookmark vanished after event={ev}")
                self.assertEqual(bm_items[0]["info_hash"], ih)

            # 3. Normal history entry should report bookmarked=True and allow toggling off/on
            all_items = mgr.get_history(status="all")["items"]
            self.assertEqual(len(all_items), 1)
            self.assertTrue(all_items[0]["bookmarked"])

            r_off = mgr.toggle_bookmark(name="Ubuntu ISO", magnet=mag, info_hash=ih, source="Library")
            self.assertTrue(r_off["ok"] and not r_off["bookmarked"])
            self.assertEqual(mgr.get_history(status="bookmarked")["items"], [])
            all_after_off = mgr.get_history(status="all")["items"]
            self.assertEqual(len(all_after_off), 1)
            self.assertFalse(all_after_off[0]["bookmarked"])

            r_on = mgr.toggle_bookmark(name="Ubuntu ISO", magnet=mag, info_hash=ih, size=4096, source="Library")
            self.assertTrue(r_on["ok"] and r_on["bookmarked"])
            self.assertEqual(len(mgr.get_history(status="bookmarked")["items"]), 1)
            self.assertTrue(mgr.get_history(status="all")["items"][0]["bookmarked"])

    def test_web_and_android_history_bookmark_actions_and_preservation(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[2]
        hist_py = (root / "app/ui/pages/history.py").read_text(encoding="utf-8")
        details_js = (root / "app/ui/scripts/assets/details.js").read_text(encoding="utf-8")
        self.assertIn("function toggleBookmark(h)", hist_py)
        self.assertIn("data-lib-det-bm", hist_py)
        self.assertIn("Remove bookmark", hist_py)
        self.assertIn("data-lib-det-bm", details_js)

        for rel in (
            "android/rust/src/engine/handle_ops.rs",
            "android/rust/src/engine/monitor.rs",
            "android/rust/src/uniffi_api.rs",
        ):
            src = (root / rel).read_text(encoding="utf-8")
            self.assertIn('existing.status == "bookmarked"', src, f"Missing bookmark guard in {rel}")

        lib_screen = (root / "android/app/src/main/java/com/kyoko/app/ui/screens/library/LibraryScreen.kt").read_text(encoding="utf-8")
        self.assertIn('if (item.status.equals("bookmarked", ignoreCase = true))', lib_screen)

        lib_sheet = (root / "android/app/src/main/java/com/kyoko/app/ui/screens/library/LibraryDetailSheet.kt").read_text(encoding="utf-8")
        self.assertIn('if (isBookmarkedInLibrary) "Remove bookmark" else "Bookmark"', lib_sheet)

    def test_deleting_bookmark_preserves_normal_history_and_vice_versa(self):
        from pathlib import Path
        with patch("app.engine.manager.save_history"):
            mgr = self._make_manager()
            mgr.logs = []
            ih = "fedcba9876543210fedcba9876543210fedcba98"
            mag = f"magnet:?xt=urn:btih:{ih}&dn=Debian+ISO"

            # Create both a normal completed history entry and a bookmark for the same info_hash
            mgr._record_history({
                "id": "job_deb1",
                "name": "Debian ISO",
                "category": "Default",
                "info_hash": ih,
                "magnet": mag,
                "source_uri": mag,
                "total_bytes": 8192,
                "done_bytes": 8192,
            }, event="complete")
            r_bm = mgr.toggle_bookmark(name="Debian ISO", magnet=mag, info_hash=ih, size=8192, source="Search")
            self.assertTrue(r_bm["ok"] and r_bm["bookmarked"])
            bm_id = r_bm["id"]

            # Deleting the bookmark by ID must keep the normal history entry intact
            mgr.delete_history_entry(bm_id)
            self.assertEqual(mgr.get_history(status="bookmarked")["items"], [])
            all_items = mgr.get_history(status="all")["items"]
            self.assertEqual(len(all_items), 1)
            self.assertEqual(all_items[0]["id"], "job_deb1")
            self.assertFalse(all_items[0]["bookmarked"])

            # Re-bookmark, then delete the normal history entry — bookmark must survive
            r_bm2 = mgr.toggle_bookmark(name="Debian ISO", magnet=mag, info_hash=ih, size=8192, source="Library")
            self.assertTrue(r_bm2["ok"] and r_bm2["bookmarked"])
            mgr.delete_history_entry("job_deb1")
            self.assertEqual(mgr.get_history(status="all")["items"], [])
            self.assertEqual(len(mgr.get_history(status="bookmarked")["items"]), 1)

            # Re-add normal history entry and clear_history() — bookmark must survive
            mgr._record_history({
                "id": "job_deb2",
                "name": "Debian ISO",
                "category": "Default",
                "info_hash": ih,
                "magnet": mag,
                "source_uri": mag,
                "total_bytes": 8192,
                "done_bytes": 8192,
            }, event="complete")
            mgr.clear_history()
            self.assertEqual(mgr.get_history(status="all")["items"], [])
            self.assertEqual(len(mgr.get_history(status="bookmarked")["items"]), 1)

        # Android Kotlin & Rust regression guards
        root = Path(__file__).resolve().parents[2]
        dialogs_kt = (root / "android/app/src/main/java/com/kyoko/app/ui/KyokoAppDialogs.kt").read_text(encoding="utf-8")
        self.assertIn('val nonBookmarks = doomed.filterNot { it.status.equals("bookmarked", ignoreCase = true) }', dialogs_kt)
        self.assertIn('!h.status.equals("bookmarked", ignoreCase = true)', dialogs_kt)
        uniffi_rs = (root / "android/rust/src/uniffi_api.rs").read_text(encoding="utf-8")
        self.assertIn('hist.retain(|h| h.status == "bookmarked")', uniffi_rs)
        self.assertIn('hist.retain(|h| h.status == "bookmarked" || h.finished_at < cutoff)', uniffi_rs)


if __name__ == "__main__":
    unittest.main()
