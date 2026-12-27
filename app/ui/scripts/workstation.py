import json
from pathlib import Path

from app.ui.assets import illustration

_ASSETS = Path(__file__).with_name("assets")
DASH_JS_WEBRTC = (_ASSETS / "workstation_webrtc.js").read_text(encoding="utf-8")
DASH_JS_QUEUE = (_ASSETS / "workstation_queue.js").read_text(encoding="utf-8").replace(
    "__ILL_WS__", json.dumps(illustration("workstation"))
)
DASH_JS_SEARCH = (_ASSETS / "workstation_search.js").read_text(encoding="utf-8")
DASH_JS_DRAWERS = (_ASSETS / "workstation_drawers.js").read_text(encoding="utf-8")
DASH_JS = DASH_JS_WEBRTC + DASH_JS_QUEUE + DASH_JS_SEARCH + DASH_JS_DRAWERS
