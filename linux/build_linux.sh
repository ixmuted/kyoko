#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

echo "[KYOKO] Installing Linux desktop dependencies..."
python3 -m pip install --upgrade pip >/dev/null
python3 -m pip install -r linux/requirements.txt

echo "[KYOKO] Building linux/dist/kyoko/kyoko ..."
python3 -m PyInstaller \
  --noconfirm \
  --clean \
  --onedir \
  --name kyoko \
  --add-data "kyoko:kyoko" \
  --distpath "linux/dist" \
  --workpath "linux/build" \
  --specpath "linux/build" \
  linux/kyoko_linux.py

if command -v aria2c >/dev/null 2>&1; then
  cp "$(command -v aria2c)" "linux/dist/kyoko/aria2c" || true
fi

echo "[KYOKO] Done! Launch linux/dist/kyoko/kyoko"
