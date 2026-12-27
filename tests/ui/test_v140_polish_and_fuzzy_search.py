"""Regression tests for v1.4.0 polish, typo-tolerant fuzzy search, bookmarks UI, and Android checks."""

import unittest
from pathlib import Path

from app.engine.helpers import _regex_or_words, fuzzy_score
from app.ui.pages.history import HISTORY_JS
from app.ui.pages.settings import SECTIONS
from app.ui.pages.upload import UPLOAD_JS
from app.ui.scripts.core import CORE_JS

ROOT = Path(__file__).resolve().parents[2]


class TestFuzzySearchEngine(unittest.TestCase):
    def test_minor_spelling_error_matches_window_vs_windo(self):
        self.assertGreater(fuzzy_score("Window", "Windo 11 Pro ISO"), 0.0)
        self.assertGreater(fuzzy_score("Windo", "Windows 11 Pro ISO"), 0.0)
        self.assertGreater(fuzzy_score("windws", "Windows_11_x64.iso"), 0.0)

    def test_transposition_and_diacritics_match(self):
        self.assertGreater(fuzzy_score("ubutnu", "Ubuntu 24.04 LTS Desktop"), 0.0)
        self.assertGreater(fuzzy_score("cafe", "Café Soundtrack FLAC"), 0.0)

    def test_exact_ranks_higher_than_fuzzy(self):
        exact = fuzzy_score("window", "Window Manager ISO")
        fuzzy = fuzzy_score("window", "Windo Manager ISO")
        self.assertGreater(exact, fuzzy)
        self.assertGreater(fuzzy, 0.0)

    def test_unrelated_query_does_not_match(self):
        self.assertEqual(fuzzy_score("kubernetes", "Ubuntu 24.04 LTS"), 0.0)
        self.assertEqual(fuzzy_score("xyzzy", "Windo 11 Pro"), 0.0)

    def test_regex_or_words_supports_fuzzy_and_regex(self):
        self.assertTrue(_regex_or_words("Window")("Windo 11 Pro"))
        self.assertTrue(_regex_or_words("/windo\\s+11/i")("Windo 11 Pro"))
        self.assertFalse(_regex_or_words("kubernetes")("Windo 11 Pro"))


class TestWebUiPolish(unittest.TestCase):
    def test_history_bookmarks_container_and_kebab_menu(self):
        self.assertIn("bm-container", HISTORY_JS)
        self.assertIn("isBm", HISTORY_JS)
        # Bookmark kebab menu only contains Add and Delete
        idx = HISTORY_JS.index("if (h.status === 'bookmarked')")
        snippet = HISTORY_JS[idx : idx + 600]
        self.assertIn("label: 'Add'", snippet)
        self.assertIn("label: 'Delete'", snippet)
        self.assertNotIn("label: 'Seed'", snippet)
        self.assertNotIn("label: 'Rename'", snippet)

    def test_history_bookmark_readd_prevents_duplication(self):
        self.assertIn("readdBusy", HISTORY_JS)
        self.assertIn("Already in Workstation", HISTORY_JS)

    def test_history_delete_dialog_only_mentions_seeding_when_active(self):
        self.assertIn("h.seeding", HISTORY_JS)
        self.assertIn("removed from your bookmarks", HISTORY_JS)

    def test_history_lazy_loading_checks_viewport_and_mobile_scroll(self):
        self.assertIn("checkLazySentinel", HISTORY_JS)
        self.assertIn("mSheetScroll", HISTORY_JS)

    def test_upload_mobile_select_all_wired(self):
        self.assertIn("mbSelToggleAll", UPLOAD_JS)
        self.assertIn("is-selecting", UPLOAD_JS)

    def test_ephemeral_mode_description_updated(self):
        flat = str(SECTIONS)
        self.assertIn("Ephemeral mode", flat)
        self.assertIn("without writing them to disk", flat)

    def test_js_search_bars_use_fuzzy_score(self):
        core1 = (ROOT / "app/ui/scripts/assets/core_part1.js").read_text(encoding="utf-8")
        core3 = (ROOT / "app/ui/scripts/assets/core_part3.js").read_text(encoding="utf-8")
        settings_js = (ROOT / "app/ui/scripts/assets/settings.js").read_text(encoding="utf-8")
        self.assertIn("window.fuzzyScore", core1)
        self.assertIn("fuzzyScore", core3)
        self.assertIn("fuzzyScore", settings_js)
        self.assertIn("fuzzyScore", CORE_JS)


class TestAndroidPolishStaticChecks(unittest.TestCase):
    def test_play_flavor_version_code_base_matches_v140(self):
        gradle = (ROOT / "android/app/build.gradle.kts").read_text(encoding="utf-8")
        self.assertIn("14000", gradle)
        self.assertNotIn("13000", gradle)

    def test_android_fuzzy_search_and_14_day_update_notifier_exist(self):
        fuzzy_kt = (ROOT / "android/app/src/main/java/com/kyoko/app/util/FuzzySearch.kt").read_text(encoding="utf-8")
        notifier_kt = (ROOT / "android/app/src/main/java/com/kyoko/app/util/UpdateNotifier.kt").read_text(encoding="utf-8")
        self.assertIn("fun score(", fuzzy_kt)
        self.assertIn("14L * 24L * 60L * 60L * 1000L", notifier_kt)

    def test_android_bookmarks_container_menu_and_lazy_load_fix(self):
        sheet_kt = (
            ROOT / "android/app/src/main/java/com/kyoko/app/ui/screens/library/LibraryDetailSheet.kt"
        ).read_text(encoding="utf-8")
        screen_kt = (
            ROOT / "android/app/src/main/java/com/kyoko/app/ui/screens/library/LibraryScreen.kt"
        ).read_text(encoding="utf-8")
        self.assertIn("item.status.equals(\"bookmarked\", ignoreCase = true)", sheet_kt)
        self.assertIn("bookmarks_container_header", screen_kt)
        self.assertIn("rememberUpdatedState(filtered.size)", screen_kt)

    def test_android_notification_sound_and_update_channel(self):
        helper_kt = (
            ROOT / "android/app/src/main/java/com/kyoko/app/service/NotificationHelper.kt"
        ).read_text(encoding="utf-8")
        self.assertIn("kyoko_events_sound_v2", helper_kt)
        self.assertIn("USAGE_NOTIFICATION", helper_kt)
        self.assertIn("fun postUpdateNotification(", helper_kt)
        self.assertIn("fun playPreviewSound(", helper_kt)


if __name__ == "__main__":
    unittest.main()
