#!/bin/bash

# PASL Global Installation & Configuration Bootstrap Script
set -e

echo "🚀 Starting Global PASL Installation..."

# 1. Detect OS
OS="$(uname -s)"
case "${OS}" in
    Linux*)     echo "Detected Linux" ;;
    Darwin*)    echo "Detected macOS" ;;
    *)         echo "Unsupported OS: ${OS}"; exit 1 ;;
esac

# 2. Simple Python Check
if command -v python3 > /dev/null 2>&1; then
    PYTHON_EXE="python3"
    echo "✅ Found python3 in PATH."
else
    echo "❌ Error: 'python3' was not found in your system PATH."
    exit 1
fi

# Check Version (Required 3.11+)
PY_VERSION=$($PYTHON_EXE -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
VERSION_CHECK=$(printf "%s\n3.11" "$PY_VERSION" | sort -V | head -n1)

if [ "$VERSION_CHECK" != "3.11" ]; then
    echo "❌ Error: Python 3.11+ is required. Found version $PY_VERSION."
    exit 1
fi
echo "✅ Version $PY_VERSION validated."

# 3. Setup PASL Home
PASL_HOME="$HOME/.personal-ai"
echo "Setting up PASL home directory at $PASL_HOME..."
mkdir -p "$PASL_HOME/config" "$PASL_HOME/memory" "$PASL_HOME/embeddings" "$PASL_HOME/cache" "$PASL_HOME/logs"

# 4. Install Core into Venv
echo "Installing PASL core and dependencies..."
$PYTHON_EXE -m venv "$PASL_HOME/venv"
. "$PASL_HOME/venv/bin/activate"
pip install --upgrade pip
pip install .

# 5. INTERACTIVE LLM CONFIGURATION
echo ""
echo "🛠️  LLM Configuration"
echo "--------------------------------------------------"
read -p "Would you like to configure your LLM API keys now? (y/n): " CONF_LLM

if [ "$CONF_LLM" = "y" ]; then
    ENV_FILE="$PASL_HOME/.env"
    touch "$ENV_FILE"
    
    # Function to prompt and save key
    save_key() {
        local key_name=$1
        local prompt_text=$2
        read -p "$prompt_text: " key_val
        if [ -n "$key_val" ]; then
            # Remove existing key if it exists, then add new one
            sed -i "/^$key_name=/d" "$ENV_FILE"
            echo "$key_name=\"$key_val\"" >> "$ENV_FILE"
            echo "✅ $key_name saved."
        fi
    }

    save_key "OPENAI_API_KEY" "Enter OpenAI API Key (Optional, press Enter to skip)"
    save_key "ANTHROPIC_API_KEY" "Enter Anthropic API Key (Optional, press Enter to skip)"
    save_key "GEMINI_API_KEY" "Enter Gemini API Key (Optional, press Enter to skip)"
    echo "--------------------------------------------------"
fi

# 6. GLOBAL SYSTEM CONFIGURATION
echo "⚙️  Configuring global system access..."
mkdir -p "$HOME/.local/bin"

# Create the 'pasl' global wrapper script
# This wrapper now automatically loads the .env file before executing
cat << 'WRAPPER' > "$HOME/.local/bin/pasl"
#!/bin/bash
PASL_ROOT="$HOME/PASL"
export PYTHONPATH="$PASL_ROOT/src"

# Load API keys from .env if it exists
if [ -f "$HOME/.personal-ai/.env" ]; then
    export $(grep -v '^#' "$HOME/.personal-ai/.env" | xargs)
fi

exec "$HOME/.personal-ai/venv/bin/python3" -m pasl.cli.main "$@"
WRAPPER

sed -i "s|\$PASL_ROOT|$(pwd)|g" "$HOME/.local/bin/pasl"
chmod +x "$HOME/.local/bin/pasl"

# 7. Update Shell RC
SHELL_RC=""
case "$SHELL" in
    *"zsh"*)  SHELL_RC="$HOME/.zshrc" ;;
    *"bash"*) SHELL_RC="$HOME/.bashrc" ;;
esac

if [ -n "$SHELL_RC" ]; then
    if ! grep -q ".local/bin" "$SHELL_RC"; then
        echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$SHELL_RC"
    fi
    if ! grep -q "PYTHONPATH" "$SHELL_RC"; then
        echo "export PYTHONPATH=\"$(pwd)/src:\$PYTHONPATH\"" >> "$SHELL_RC"
    fi
    echo "✅ Global paths updated in $SHELL_RC."
fi

# 8. LLM Ecosystem (Ollama)
echo "🛠️  Setting up Local LLM Ecosystem..."
if ! command -v ollama > /dev/null 2>&1; then
    curl -fsSL https://ollama.com/install.sh | sh || echo "Ollama install failed, please install manually."
fi

echo "--------------------------------------------------"
echo "🎉 GLOBAL INSTALLATION & CONFIG COMPLETE!"
echo "Restart your terminal and run: 'pasl start'"
echo "--------------------------------------------------"
