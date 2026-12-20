#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/128x128/apps"
DESKTOP_FILE="$APPS_DIR/app.desktop"
mkdir -p "$APPS_DIR" "$ICON_DIR"

install_missing_deps() {
  local need_aria2=0 need_gtk=0
  command -v aria2c >/dev/null 2>&1 || need_aria2=1
  python3 -c "import gi; gi.require_version('WebKit2', '4.1')" >/dev/null 2>&1 || need_gtk=1
  if [[ "$need_aria2" -eq 0 && "$need_gtk" -eq 0 ]]; then
    return 0
  fi
  if command -v apt-get >/dev/null 2>&1; then
    sudo apt-get update -qq && sudo apt-get install -y -qq aria2 python3-gi gir1.2-webkit2-4.1 || true
  elif command -v dnf >/dev/null 2>&1; then
    sudo dnf install -y aria2 python3-gobject webkit2gtk4.1 || true
  elif command -v pacman >/dev/null 2>&1; then
    sudo pacman -S --needed --noconfirm aria2 python-gobject webkit2gtk-4.1 || true
  fi
}

install_missing_deps

if [[ -f "$SCRIPT_DIR/app.png" ]]; then
  cp "$SCRIPT_DIR/app.png" "$ICON_DIR/kyoko.png"
elif [[ -f "$SCRIPT_DIR/../extension/icons/icon128.png" ]]; then
  cp "$SCRIPT_DIR/../extension/icons/icon128.png" "$ICON_DIR/kyoko.png"
fi

if [[ -x "$SCRIPT_DIR/kyoko" ]]; then
  EXEC_CMD="$SCRIPT_DIR/kyoko"
elif [[ -x "$SCRIPT_DIR/dist/kyoko/kyoko" ]]; then
  EXEC_CMD="$SCRIPT_DIR/dist/kyoko/kyoko"
else
  EXEC_CMD="python3 $SCRIPT_DIR/launcher.py"
fi

ICON_LINE=""
if [[ -f "$ICON_DIR/kyoko.png" ]]; then
  ICON_LINE="Icon=kyoko"
fi

cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=KYOKO
Comment=BitTorrent Workstation v1.2
Exec=$EXEC_CMD %u
Terminal=false
Categories=Network;FileTransfer;P2P;
MimeType=x-scheme-handler/magnet;application/x-bittorrent;
StartupWMClass=KYOKO
$ICON_LINE
EOF

chmod +x "$DESKTOP_FILE"
command -v update-desktop-database >/dev/null 2>&1 && update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
if command -v xdg-mime >/dev/null 2>&1; then
  xdg-mime default app.desktop x-scheme-handler/magnet >/dev/null 2>&1 || true
  xdg-mime default app.desktop application/x-bittorrent >/dev/null 2>&1 || true
fi
command -v gtk-update-icon-cache >/dev/null 2>&1 && gtk-update-icon-cache -f -t "${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor" >/dev/null 2>&1 || true

echo "[KYOKO v1.2] Installed desktop launcher at $DESKTOP_FILE"
