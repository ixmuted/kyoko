# kyoko/web_ui_js.py — Composes Hub client runtime from modular parts.

from kyoko.web_ui_js_drawers import DASH_JS_DRAWERS
from kyoko.web_ui_js_queue import DASH_JS_QUEUE

DASH_JS = "(function () {\n" + DASH_JS_QUEUE + "\n" + DASH_JS_DRAWERS + "\n})();\n"
