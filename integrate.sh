#!/bin/bash

# PASL Integration Script
# Integrates PASL with Claude Desktop, Claude CLI, and Ollama

set -e

echo "🔌 Starting PASL Integrations..."

# Check if pasl is installed
if ! command -v pasl > /dev/null 2>&1; then
    echo "❌ Error: 'pasl' command not found. Please run ./install.sh first."
    exit 1
fi

# Get absolute path to pasl binary
PASL_BIN=$(which pasl)
if [ -z "$PASL_BIN" ]; then
    PASL_BIN="$HOME/.local/bin/pasl"
fi
echo "✅ Using PASL binary at: $PASL_BIN"

# 1. Ollama Integration
if [ "$1" = "ollama" ]; then
    echo "⚙️  Integrating with Ollama..."
    
    mkdir -p "$HOME/.local/bin"
    cat << WRAPPER > "$HOME/.local/bin/ollama-smart"
#!/bin/bash
if [[ "\$1" == "run" ]]; then
    MODEL=\$2
    shift 2
    $PASL_BIN llm chat "\$*" --provider ollama --model "\$MODEL"
else
    /usr/bin/ollama "\$@"
fi
WRAPPER
    chmod +x "$HOME/.local/bin/ollama-smart"
    
    SHELL_RC=""
    case "$SHELL" in
        *"zsh"*)  SHELL_RC="$HOME/.zshrc" ;;
        *"bash"*) SHELL_RC="$HOME/.bashrc" ;;
    esac
    
    if [ -n "$SHELL_RC" ]; then
        if ! grep -q "alias ollama=" "$SHELL_RC"; then
            echo "alias ollama='ollama-smart'" >> "$SHELL_RC"
            echo "✅ Ollama alias added to $SHELL_RC."
        fi
    fi
    echo "🎉 Ollama integration complete."

# 2. Claude Desktop Integration
elif [ "$1" = "claude-desktop" ]; then
    echo "⚙️  Integrating with Claude Desktop (MCP)..."
    
    OS="$(uname -s)"
    if [ "$OS" = "Darwin" ]; then
        CONFIG_PATH="$HOME/Library/Application Support/Claude/claude_desktop_config.json"
    elif [ "$OS" = "Linux" ]; then
        CONFIG_PATH="$HOME/.config/Claude/claude_desktop_config.json"
    else
        CONFIG_PATH="$APPDATA/Claude/claude_desktop_config.json"
    fi

    mkdir -p "$(dirname "$CONFIG_PATH")"
    
    if [ ! -f "$CONFIG_PATH" ]; then
        echo '{"mcpServers": {}}' > "$CONFIG_PATH"
    fi

    if command -v jq > /dev/null 2>&1; then
        tmp=$(mktemp)
        jq ".mcpServers.pasl = {\"command\": \"$PASL_BIN\", \"args\": [\"mcp\", \"start\"]}" "$CONFIG_PATH" > "$tmp" && mv "$tmp" "$CONFIG_PATH"
    else
        echo "⚠️  jq not found. Attempting simple append (might fail if config is complex)."
        sed -i "s/\"mcpServers\": {/\"mcpServers\": {\"pasl\": {\"command\": \"$PASL_BIN\", \"args\": [\"mcp\", \"start\"]}, /" "$CONFIG_PATH"
    fi
    
    echo "✅ Claude Desktop MCP configured at $CONFIG_PATH."
    echo "🎉 Claude Desktop integration complete. Restart Claude Desktop to see the 🔌 icon."

# 3. Claude CLI Integration
elif [ "$1" = "claude-cli" ]; then
    echo "⚙️  Integrating with Claude CLI..."
    
    mkdir -p "$HOME/.local/bin"
    cat << WRAPPER > "$HOME/.local/bin/claude-smart"
#!/bin/bash
$PASL_BIN llm chat "\$*" --provider anthropic
WRAPPER
    chmod +x "$HOME/.local/bin/claude-smart"
    
    SHELL_RC=""
    case "$SHELL" in
        *"zsh"*)  SHELL_RC="$HOME/.zshrc" ;;
        *"bash"*) SHELL_RC="$HOME/.bashrc" ;;
    esac
    
    if [ -n "$SHELL_RC" ]; then
        if ! grep -q "alias claude=" "$SHELL_RC"; then
            echo "alias claude='claude-smart'" >> "$SHELL_RC"
            echo "✅ Claude CLI alias added to $SHELL_RC."
        fi
    fi
    echo "🎉 Claude CLI integration complete."

else
    echo "❌ Invalid integration target."
    echo "Usage: ./integrate.sh [ollama | claude-desktop | claude-cli]"
    exit 1
fi

echo "--------------------------------------------------"
echo "🚀 Integration finished! Please run 'source ~/.bashrc' or restart your terminal."
echo "--------------------------------------------------"
