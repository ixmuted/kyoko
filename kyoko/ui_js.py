# kyoko/ui_js.py — Aggregator for modular shared client runtime.

from kyoko.ui_js_core import CORE_JS_PART1
from kyoko.ui_js_widgets import CORE_JS_PART2

CORE_JS = "(function () {\n" + CORE_JS_PART1 + "\n" + CORE_JS_PART2 + "\n})();\n"
