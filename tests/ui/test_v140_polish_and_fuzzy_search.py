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
        self.assertNotIn("bm-container-head", HISTORY_JS)
        self.assertIn("QR code", HISTORY_JS)
        self.assertIn("Share link", HISTORY_JS)
        self.assertIn("Rename", HISTORY_JS)
        self.assertIn("isBm", HISTORY_JS)
        # Bookmark kebab menu contains Add, Copy magnet, Share link, QR code, Rename, Delete (no Seed)
        idx = HISTORY_JS.index("if (h.status === 'bookmarked')")
        snippet = HISTORY_JS[idx : idx + 1800]
        self.assertIn("label: 'Add'", snippet)
        self.assertIn("label: 'Copy magnet'", snippet)
        self.assertIn("label: 'Share link'", snippet)
        self.assertIn("label: 'QR code'", snippet)
        self.assertIn("label: 'Rename'", snippet)
        self.assertIn("label: 'Delete'", snippet)
        self.assertNotIn("label: 'Seed'", snippet)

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
        self.assertNotIn("bookmarks_container_header", screen_kt)
        self.assertIn("rememberUpdatedState(localFiltered.size)", screen_kt)
        self.assertIn("rememberUpdatedState(hasMoreDown)", screen_kt)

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


class TestRound2PolishAndAdvancedSearch(unittest.TestCase):
    def test_advanced_torrent_search_operators_synonyms_and_typos(self):
        from app.engine.search_smart import analyze_smart_query, score_result_relevance

        # Operators: "exact phrase" and -exclude
        plan = analyze_smart_query('"horimiya piece" 1080p -cam -ts')
        self.assertIn("horimiya piece", plan["required_phrases"])
        self.assertIn("cam", plan["excluded"])
        self.assertGreater(score_result_relevance({"name": "Horimiya - Piece S01 1080p WEBRip", "seeders": 50}, plan), 0)
        self.assertEqual(score_result_relevance({"name": "Horimiya - Piece S01 1080p CAM", "seeders": 50}, plan), 0.0)
        self.assertEqual(score_result_relevance({"name": "Horimiya S01 1080p WEBRip", "seeders": 50}, plan), 0.0)

        # Release-tag synonyms: 4k <-> 2160p, x265 <-> hevc
        plan_syn = analyze_smart_query("dune 4k hevc")
        self.assertGreater(score_result_relevance({"name": "Dune.2021.2160p.UHD.BluRay.x265", "seeders": 120}, plan_syn), 50)

        # Typo tolerance: transposition (winodws -> windows) and 2-char typo (interstelar -> interstellar)
        plan_t1 = analyze_smart_query("winodws 11")
        self.assertGreater(score_result_relevance({"name": "Windows 11 Pro 24H2 ISO", "seeders": 40}, plan_t1), 0)
        plan_t2 = analyze_smart_query("interstelar 1080p")
        self.assertGreater(score_result_relevance({"name": "Interstellar.2014.1080p.BluRay.x264", "seeders": 80}, plan_t2), 0)

    def test_human_readable_speed_and_size_units(self):
        from app.engine.helpers import normalize_size_limit, normalize_speed_limit

        self.assertEqual(normalize_speed_limit("64 KB/s"), "64K")
        self.assertEqual(normalize_speed_limit("2 MB/s"), "2M")
        self.assertEqual(normalize_speed_limit("Off"), "0")
        self.assertEqual(normalize_size_limit("5 GB"), "5G")
        self.assertEqual(normalize_size_limit("10GB"), "10G")
        self.assertEqual(normalize_size_limit("500 MB"), "500M")
        self.assertEqual(normalize_size_limit("1 TB"), "1T")
        self.assertEqual(normalize_size_limit("Off"), "0")

    def test_android_four_apks_and_real_network_settings(self):
        gradle = Path("android/app/build.gradle.kts").read_text(encoding="utf-8")
        self.assertIn("enableAbiSplits", gradle)
        self.assertIn("isUniversalApk = true", gradle)
        ci = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
        for apk in ("Kyoko.apk", "Kyoko-arm64-v8a.apk", "Kyoko-armeabi-v7a.apk", "Kyoko-x86_64.apk"):
            self.assertIn(apk, ci)
        nn = Path("android/app/src/main/java/com/kyoko/app/ui/screens/settings/SettingsNetworkNotify.kt").read_text(encoding="utf-8")
        self.assertNotIn("NAT-PMP / PCP Port Mapping", nn)
        self.assertIn("Local Peer Discovery (LPD)", nn)
        self.assertIn("32 KB/s", nn)
        self.assertIn("5 GB", nn)
