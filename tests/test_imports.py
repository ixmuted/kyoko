import glob
import importlib
import os
import unittest

class TestPackageImports(unittest.TestCase):
    def test_all_app_modules_import_cleanly(self):
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        files = sorted(glob.glob(os.path.join(root, 'app', '**', '*.py'), recursive=True))
        self.assertGreater(len(files), 20)
        for path in files:
            rel = os.path.relpath(path, root)
            if rel.endswith('__init__.py') or rel.endswith('__main__.py'):
                continue
            mod = rel[:-3].replace(os.sep, '.')
            self.assertIsNotNone(importlib.import_module(mod))

    def test_no_android_or_kyoko_named_files(self):
        root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
        self.assertFalse(os.path.exists(os.path.join(root, 'android')))
        self.assertFalse(os.path.exists(os.path.join(root, 'kyoko')))
        for dirpath, _dirnames, filenames in os.walk(root):
            if '/.git' in dirpath or '__pycache__' in dirpath:
                continue
            for name in filenames:
                self.assertNotIn('kyoko', name.lower(), f'Unexpected filename: {dirpath}/{name}')

if __name__ == '__main__':
    unittest.main()
