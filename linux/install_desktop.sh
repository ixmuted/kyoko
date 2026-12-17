#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPS_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/applications"
DESKTOP_FILE="$APPS_DIR/kyoko.desktop"
mkdir -p "$APPS_DIR"

if [[ -x "$SCRIPT_DIR/dist/kyoko/kyoko" ]]; then
  EXEC_CMD="$SCRIPT_DIR/dist/kyoko/kyoko"
else
  EXEC_CMD="python3 $SCRIPT_DIR/kyoko_linux.py"
fi

cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Type=Application
Name=KYOKO
Comment=BitTorrent & Aria2c Workstation
Exec=$EXEC_CMD
Terminal=false
Categories=Network;FileTransfer;P2P;
StartupWMClass=KYOKO
EOF

chmod +x "$DESKTOP_FILE"
if command -v update-desktop-database >/dev/null 2>&1; then
  update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi

echo "[KYOKO] Installed desktop launcher at $DESKTOP_FILE"
