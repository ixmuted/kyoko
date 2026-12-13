# kyoko/ui_js.py — Aggregator for modular shared client runtime.

from kyoko.ui_js_core import CORE_JS_PART1
from kyoko.ui_js_widgets import CORE_JS_PART2
from kyoko.ui_js_extras import CORE_JS_PART3

CORE_JS = "(function () {\n" + CORE_JS_PART1 + "\n" + CORE_JS_PART2 + "\n" + CORE_JS_PART3 + "\n})();\n"
