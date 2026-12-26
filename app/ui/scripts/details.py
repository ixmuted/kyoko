from pathlib import Path

_ASSETS = Path(__file__).with_name("assets")
DETAILS_MODAL_JS = (_ASSETS / "details.js").read_text(encoding="utf-8")
