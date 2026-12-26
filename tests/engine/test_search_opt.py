import time
import unittest

from app.engine import search as search_mod
from app.ui.pages.workstation import build_ui_html


class TestSearchOptimization(unittest.TestCase):
    def setUp(self):
        search_mod._clear_host_health()

    def tearDown(self):
        search_mod._clear_host_health()

    def test_race_mirrors_prefers_fastest_and_trips_circuit_breaker(self):
        def slow_fail():
            time.sleep(0.25)
            raise RuntimeError("mirror down")

        def fast_ok():
            return [{"name": "Ubuntu 24.04", "magnet": "magnet:?xt=urn:btih:" + "a" * 40}]

        t0 = time.monotonic()
        res = search_mod._race_mirrors(
            [("slow.example", slow_fail), ("fast.example", fast_ok)],
            timeout=1.5,
        )
        dt = time.monotonic() - t0
        self.assertEqual(len(res), 1)
        self.assertLess(dt, 0.2, "Should return immediately from fastest mirror")

        # Trip circuit breaker after 2 consecutive failures
        search_mod._record_host_fail("dead.example")
        self.assertFalse(search_mod._host_is_cooling("dead.example"))
        search_mod._record_host_fail("dead.example")
        self.assertTrue(search_mod._host_is_cooling("dead.example"))

        search_mod._clear_host_health()
        self.assertFalse(search_mod._host_is_cooling("dead.example"))

    def test_workstation_js_includes_lazy_prefetch_and_offline_patches(self):
        html = build_ui_html(6888, "tok")
        self.assertIn("prefetchNextPage", html)
        self.assertIn("sPrefetching", html)
        self.assertIn("sMemPages", html)
        # Ensure workstation_offline patches still matched cleanly
        self.assertIn("__kyOfflineSearchPending", html)


if __name__ == "__main__":
    unittest.main()
