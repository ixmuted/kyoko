#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update -qq || true
  sudo apt-get install -y -qq aria2 python3-gi gir1.2-webkit2-4.1 || true
elif command -v dnf >/dev/null 2>&1; then
  sudo dnf install -y aria2 python3-gobject webkit2gtk4.1 || true
elif command -v pacman >/dev/null 2>&1; then
  sudo pacman -S --needed --noconfirm aria2 python-gobject webkit2gtk-4.1 || true
fi

python3 -m pip install --upgrade pip >/dev/null
python3 -m pip install -r linux/requirements.txt

ARIA2_ARGS=()
if command -v aria2c >/dev/null 2>&1; then
  ARIA2_ARGS+=(--add-binary "$(command -v aria2c):.")
fi

if command -v git >/dev/null 2>&1 && [ -d "$REPO_ROOT/.git" ]; then
  git -C "$REPO_ROOT" rev-parse HEAD > "$REPO_ROOT/app/.kyoko_commit" 2>/dev/null || true
fi

python3 -m PyInstaller \
  --noconfirm \
  --clean \
  --onefile \
  --name kyoko-linux-x64 \
  --add-data "$REPO_ROOT/app:app" \
  "${ARIA2_ARGS[@]}" \
  --distpath "linux/dist" \
  --workpath "linux/build" \
  --specpath "linux/build" \
  linux/launcher.py

chmod +x "linux/dist/kyoko-linux-x64"
echo "[KYOKO v1.2] Done! Launch ./linux/dist/kyoko-linux-x64"
