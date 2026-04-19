#!/usr/bin/env bash
# Install a .desktop shortcut for Blender Manager.
# Run once after cloning/setting up the project.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DESKTOP_FILE="$HOME/.local/share/applications/blender-manager.desktop"
ICON="$SCRIPT_DIR/blender_manager/icon.svg"

# Use Blender's own icon as fallback if we don't have our own
BLENDER_ICON=$(find "$SCRIPT_DIR/../releases" -name "blender.svg" 2>/dev/null | head -1)
if [ -n "$BLENDER_ICON" ]; then
    ICON="$BLENDER_ICON"
else
    ICON="blender"  # system fallback name
fi

mkdir -p "$HOME/.local/share/applications"

cat > "$DESKTOP_FILE" <<EOF
[Desktop Entry]
Name=Blender Manager
Comment=Browse, download, and launch Blender versions
Exec=$SCRIPT_DIR/blender-manager
Icon=$ICON
Terminal=false
Type=Application
Categories=Graphics;3DGraphics;
StartupNotify=true
EOF

chmod +x "$DESKTOP_FILE"
echo "Installed: $DESKTOP_FILE"

# Also place on ~/Desktop if it exists
if [ -d "$HOME/Desktop" ]; then
    cp "$DESKTOP_FILE" "$HOME/Desktop/blender-manager.desktop"
    chmod +x "$HOME/Desktop/blender-manager.desktop"
    echo "Also placed on Desktop."
fi

echo "Done. You can now launch Blender Manager from your application menu."
