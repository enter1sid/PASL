#!/bin/bash

# PASL Global Uninstallation Script
# Written to be compatible with both bash and sh (dash)
set -e

echo "🗑️  Starting PASL Uninstallation..."

# 1. Remove the Global Wrapper
if [ -f "$HOME/.local/bin/pasl" ]; then
    echo "Removing global wrapper: ~/.local/bin/pasl"
    rm "$HOME/.local/bin/pasl"
fi

# 2. Remove PASL Home Directory (Data, Venv, Config)
PASL_HOME="$HOME/.personal-ai"
if [ -d "$PASL_HOME" ]; then
    echo "Removing PASL home directory and all user data: $PASL_HOME"
    rm -rf "$PASL_HOME"
fi

# 3. Clean up Shell Configuration (.bashrc or .zshrc)
SHELL_RC=""
case "$SHELL" in
    *"zsh"*)  SHELL_RC="$HOME/.zshrc" ;;
    *"bash"*) SHELL_RC="$HOME/.bashrc" ;;
esac

if [ -n "$SHELL_RC" ] && [ -f "$SHELL_RC" ]; then
    echo "Cleaning up $SHELL_RC..."
    
    # Remove the PATH export for .local/bin (Careful not to remove other things)
    # We search for the specific line we added.
    sed -i '/export PATH="\$HOME\/.local\/bin:\$PATH"/d' "$SHELL_RC"
    
    # Remove the PYTHONPATH export for PASL
    # We search for lines containing "PASL/src"
    sed -i '/PASL\/src/d' "$SHELL_RC"
    
    echo "✅ Shell configuration cleaned."
fi

echo "--------------------------------------------------"
echo "🎉 UNINSTALLATION COMPLETE!"
echo "PASL binaries, data, and configuration have been removed."
echo "Please run 'source ~/.bashrc' (or restart your terminal) to update your current session."
echo "--------------------------------------------------"
