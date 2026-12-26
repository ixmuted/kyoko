from pathlib import Path

_ASSETS = Path(__file__).with_name("assets")
CORE_JS_PART1 = (_ASSETS / "core_part1.js").read_text(encoding="utf-8")
CORE_JS_PART2 = (_ASSETS / "core_part2.js").read_text(encoding="utf-8")
CORE_JS_PART3 = (_ASSETS / "core_part3.js").read_text(encoding="utf-8")
CORE_JS = CORE_JS_PART1 + CORE_JS_PART2 + CORE_JS_PART3
