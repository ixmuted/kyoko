# kyoko/web_ui_js.py — Composes Workstation client runtime from modular parts.

import json

from kyoko.ui_icons import illustration
from kyoko.web_ui_webrtc import DASH_JS_WEBRTC
from kyoko.web_ui_js_queue import DASH_JS_QUEUE
from kyoko.web_ui_js_drawers import DASH_JS_DRAWERS
from kyoko.web_ui_js_phone import DASH_JS_PHONE
from kyoko.web_ui_js_search import DASH_JS_SEARCH

DASH_JS = (
    "(function () {\n" + DASH_JS_WEBRTC + "\n" + DASH_JS_QUEUE + "\n" + DASH_JS_SEARCH + "\n" + DASH_JS_DRAWERS + "\n" + DASH_JS_PHONE + "\n})();\n"
).replace("__ILL_WS__", json.dumps(illustration("workstation")))
