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

python3 -m PyInstaller \
  --noconfirm \
  --clean \
  --onedir \
  --name kyoko \
  --add-data "$REPO_ROOT/app:app" \
  --distpath "linux/dist" \
  --workpath "linux/build" \
  --specpath "linux/build" \
  linux/launcher.py

if command -v aria2c >/dev/null 2>&1; then
  cp "$(command -v aria2c)" "linux/dist/kyoko/aria2c" || true
  chmod +x "linux/dist/kyoko/aria2c" || true
fi
if [[ -f "extension/icons/icon128.png" ]]; then
  cp "extension/icons/icon128.png" "linux/dist/kyoko/app.png"
fi
cp "linux/install.sh" "linux/dist/kyoko/install.sh"
chmod +x "linux/dist/kyoko/install.sh"

echo "[KYOKO v1.2] Done! Launch linux/dist/kyoko/kyoko or run ./linux/dist/kyoko/install.sh"
