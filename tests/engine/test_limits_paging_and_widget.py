import re
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.core import config as cfg
from app.core import guards
from app.engine import manager_history as mh
from app.engine.manager_history import HistoryUploadsMixin
from app.engine.manager_rss import RssSecurityMixin


class _DummyManager(HistoryUploadsMixin, RssSecurityMixin):
    def __init__(self):
        import threading
        self.lock = threading.Lock()
        self.history = []
        self.jobs = {}
        self.logs = []
        self.settings = dict(cfg.DEFAULT_SETTINGS)

    def update_settings(self, s):
        self.settings.update(s)


class TestLimitsPagingAndWidget(unittest.TestCase):
    def test_100k_constants_consistent(self):
        self.assertEqual(cfg.MAX_HISTORY_ENTRIES, 100_000)
        self.assertEqual(cfg.MAX_BOOKMARKS_ENTRIES, 100_000)
        self.assertEqual(cfg.MAX_UPLOADS_ENTRIES, 100_000)
        self.assertEqual(guards.MAX_HISTORY_ITEMS, 100_000)
        self.assertEqual(guards.MAX_UPLOADS_HISTORY, 100_000)

    def test_history_and_bookmark_caps_never_drop_existing(self):
        mgr = _DummyManager()
        with patch.object(mh, "MAX_HISTORY_ENTRIES", 2), \
             patch.object(mh, "MAX_BOOKMARKS_ENTRIES", 2), \
             patch.object(mh, "_mgr_call", return_value=None):
            mgr._record_history({"id": "h1", "name": "One", "info_hash": "a" * 40}, event="complete")
            mgr._record_history({"id": "h2", "name": "Two", "info_hash": "b" * 40}, event="complete")
            # Third distinct history entry must NOT evict h1 or h2
            mgr._record_history({"id": "h3", "name": "Three", "info_hash": "c" * 40}, event="complete")
            non_bm = [h for h in mgr.history if h.get("status") != "bookmarked"]
            self.assertEqual({h["id"] for h in non_bm}, {"h1", "h2"})
            self.assertTrue(any("limit reached" in log["msg"].lower() for log in mgr.logs))

            # Bookmarks have their own independent cap of 2 and must reject cleanly
            r1 = mgr.toggle_bookmark(name="BM1", info_hash="1" * 40)
            r2 = mgr.toggle_bookmark(name="BM2", info_hash="2" * 40)
            r3 = mgr.toggle_bookmark(name="BM3", info_hash="3" * 40)
            self.assertTrue(r1["ok"] and r1["bookmarked"])
            self.assertTrue(r2["ok"] and r2["bookmarked"])
            self.assertFalse(r3["ok"])
            self.assertIn("limit reached", r3["error"].lower())
            bms = [h for h in mgr.history if h.get("status") == "bookmarked"]
            self.assertEqual(len(bms), 2)

    def test_e2ee_backup_rejects_oversized_without_truncating(self):
        mgr = _DummyManager()
        fake_vault = {
            "ok": True,
            "data": {
                "history": [{"id": f"h{i}", "status": "complete", "name": f"Item {i}"} for i in range(4)],
                "uploads": [],
            },
        }
        with patch("app.engine.manager_rss.decrypt_e2ee_vault", return_value=fake_vault), \
             patch.object(cfg, "MAX_HISTORY_ENTRIES", 2):
            res = mgr.import_e2ee_backup({"blob": "x"}, "pw")
        self.assertFalse(res["ok"])
        self.assertIn("history", res["error"].lower())

    def test_get_history_and_uploads_offset_paging_and_fast_search(self):
        mgr = _DummyManager()
        mgr.history = [
            {
                "id": f"h{i}",
                "name": f"Ubuntu Release {i}" if i % 2 == 0 else f"Fedora Live {i}",
                "category": "Software",
                "status": "complete",
                "size": i * 1000,
                "info_hash": f"{i:040x}",
                "finished_at": float(1000 + i),
            }
            for i in range(60)
        ]
        mgr.history.append({
            "id": "bm_top",
            "name": "Pinned Ubuntu",
            "category": "Software",
            "status": "bookmarked",
            "info_hash": f"{0:040x}",
            "finished_at": 9999.0,
        })
        p0 = mgr.get_history(offset=0, page_size=25, sort="newest")
        self.assertTrue(p0["ok"])
        self.assertEqual(len(p0["items"]), 25)
        self.assertEqual(p0["offset"], 0)
        self.assertEqual(p0["total"], 60)
        self.assertTrue(p0["has_more"])
        self.assertFalse(p0["has_prev"])
        self.assertEqual(p0["history_count"], 60)
        self.assertEqual(p0["bookmark_count"], 1)

        p1 = mgr.get_history(offset=25, page_size=25, sort="newest")
        self.assertEqual(p1["offset"], 25)
        self.assertTrue(p1["has_more"])
        self.assertTrue(p1["has_prev"])

        p2 = mgr.get_history(offset=50, page_size=25, sort="newest")
        self.assertEqual(len(p2["items"]), 10)
        self.assertFalse(p2["has_more"])
        self.assertTrue(p2["has_prev"])

        q = mgr.get_history(query="ubuntu 42", offset=0, page_size=25)
        self.assertGreaterEqual(q["total"], 1)
        self.assertEqual(q["items"][0]["id"], "h42")

        # Over 2,000 entries uses fast zero-regex token matching (no fuzzy Damerau-Levenshtein)
        mgr.history = [
            {
                "id": f"big{i}",
                "name": f"Archive Item {i}",
                "category": "Software",
                "status": "complete",
                "size": i,
                "info_hash": f"{i:040x}",
                "finished_at": float(i),
            }
            for i in range(2500)
        ]
        q_big = mgr.get_history(query="archive 1732", offset=0, page_size=25)
        self.assertEqual(q_big["total"], 1)
        self.assertEqual(q_big["items"][0]["id"], "big1732")

        sample_ups = [
            {
                "id": f"u{i}",
                "name": f"Release Pack {i}",
                "info_hash": f"{i:040x}",
                "source_path": f"/tmp/pack_{i}",
            }
            for i in range(40)
        ]
        with patch.object(mh, "load_uploads", return_value=sample_ups), \
             patch("app.engine.helpers.annotate_upload_seeding", side_effect=lambda _m, chunk: chunk):
            u0 = mgr.get_uploads(offset=0, page_size=25)
            self.assertEqual(len(u0["items"]), 25)
            self.assertTrue(u0["has_more"])
            self.assertFalse(u0["has_prev"])
            u1 = mgr.get_uploads(offset=25, page_size=25)
            self.assertEqual(len(u1["items"]), 15)
            self.assertFalse(u1["has_more"])
            self.assertTrue(u1["has_prev"])
            uq = mgr.get_uploads(query="pack 17", offset=0, page_size=25)
            self.assertGreaterEqual(uq["total"], 1)
            self.assertEqual(uq["items"][0]["id"], "u17")

    def test_web_infinite_scroll_and_no_upload_pager(self):
        repo = Path(__file__).resolve().parents[2]
        hist_py = (repo / "app/ui/pages/history.py").read_text(encoding="utf-8")
        up_py = (repo / "app/ui/pages/upload.py").read_text(encoding="utf-8")
        base_css = (repo / "app/ui/styles/assets/base.css").read_text(encoding="utf-8")

        self.assertIn('id="libTopSentinel"', hist_py)
        self.assertIn('id="libSentinel"', hist_py)
        self.assertIn('id="libTopBtn"', hist_py)
        self.assertIn("WINDOW_MAX = 100", hist_py)
        self.assertIn("TOP_BTN_THRESHOLD = 100", hist_py)

        self.assertNotIn("upPager", up_py)
        self.assertNotIn("upPrev", up_py)
        self.assertNotIn("upNext", up_py)
        self.assertIn('id="upTopSentinel"', up_py)
        self.assertIn('id="upSentinel"', up_py)
        self.assertIn('id="upTopBtn"', up_py)
        self.assertIn("UP_MAX_WINDOW = 100", up_py)
        self.assertIn(".ky-top-btn", base_css)

    def test_widget_no_stretch_and_silent_startup_check(self):
        repo = Path(__file__).resolve().parents[2]
        widget_xml = (repo / "android/app/src/main/res/layout/widget_kyoko_downloads.xml").read_text(encoding="utf-8")
        for view_id in ("widget_title_img", "widget_row_1_name_img", "widget_row_2_name_img", "widget_row_3_name_img"):
            m = re.search(rf'android:id="@\+id/{view_id}"[^>]+>', widget_xml)
            self.assertIsNotNone(m, f"Missing {view_id}")
            block = m.group(0)
            self.assertIn('android:layout_width="wrap_content"', block, f"{view_id} must use wrap_content to prevent stretching")
            self.assertNotIn('android:layout_weight="1"', block, f"{view_id} must not be directly weighted")

        snap_rs = (repo / "android/rust/src/engine/session_snapshot.rs").read_text(encoding="utf-8")
        self.assertIn('if !jm.show_verify_status', snap_rs)
        self.assertIn('if jm.show_verify_status', snap_rs)
        self.assertIn('j.last_note.clear();', snap_rs)
        self.assertIn('self.persist_queue();', snap_rs)


if __name__ == "__main__":
    unittest.main()
