import os
import unittest


class TestModularArchitecture(unittest.TestCase):
    def test_all_modules_import_cleanly(self):
        from kyoko import config, engine, security, server, tui, ui_pages, web_ui
        self.assertTrue(hasattr(config, "DEFAULT_SETTINGS"))
        self.assertTrue(hasattr(config, "COLAB_UNSUPPORTED_SETTINGS"))
        self.assertTrue(hasattr(engine, "Aria2Engine"))
        self.assertTrue(hasattr(engine, "ParallelTorrentManager"))
        self.assertTrue(hasattr(engine, "dispatch_api"))
        self.assertTrue(hasattr(security, "KyokoCrypto"))
        self.assertTrue(hasattr(server, "KyokoHttpServer"))
        self.assertTrue(hasattr(ui_pages, "render_home_page"))
        self.assertTrue(hasattr(web_ui, "build_ui_html"))
        self.assertTrue(hasattr(tui, "run_terminal_tui"))

    def test_manager_mixin_methods_present(self):
        from kyoko.engine import ParallelTorrentManager
        expected = [
            "update_settings", "add_batch", "get_job_details", "select_files",
            "search_torrents_paged", "search_custom_url", "get_history",
            "create_torrent", "browse_dir", "scan_item", "zip_items",
            "snapshot", "open_in_folder", "panic_wipe",
        ]
        for name in expected:
            self.assertTrue(hasattr(ParallelTorrentManager, name), f"Missing {name}")

    def test_no_code_file_exceeds_500_lines(self):
        root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        over = []
        for root, dirs, files in os.walk(root_dir):
            dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", ".pytest_cache")]
            for fn in files:
                if fn.endswith((".py", ".js", ".css", ".html")):
                    p = os.path.join(root, fn)
                    with open(p, "r", encoding="utf-8", errors="ignore") as fh:
                        n = sum(1 for _ in fh)
                    if n > 500:
                        over.append((n, os.path.relpath(p, root_dir)))
        self.assertEqual(over, [], f"Code files exceeding 500 lines: {over}")


if __name__ == "__main__":
    unittest.main()
