# kyoko/ui_js.py — Aggregator for modular shared client runtime.

from kyoko.ui_js_core import CORE_JS_PART1
from kyoko.ui_js_widgets import CORE_JS_PART2
from kyoko.ui_js_extras import CORE_JS_PART3
from kyoko.ui_mobile_js import MOBILE_UI_JS
from kyoko.ui_js_android import ANDROID_UI_JS
from kyoko.ui_qr import QR_JS

CORE_JS = (
    "(function () {\n"
    + CORE_JS_PART1
    + "\n" + CORE_JS_PART2
    + "\n" + QR_JS
    + "\n" + CORE_JS_PART3
    + "\n" + MOBILE_UI_JS
    + "\n" + ANDROID_UI_JS
    + "\n})();\n"
)
