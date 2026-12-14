# PASL Global Installation Bootstrap Script
# Supports Windows

Write-Host "🚀 Starting Global PASL Installation..." -ForegroundColor Cyan

# 1. Check Python Version
if (!(Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Host "❌ Error: python is not installed. Please install Python 3.11+." -ForegroundColor Red
    exit 1
}

$pyVersion = python -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
if ([version]$pyVersion -lt [version]"3.11") {
    Write-Host "❌ Error: Python 3.11+ is required. Found version $pyVersion." -ForegroundColor Red
    exit 1
}
Write-Host "✅ Python $pyVersion detected." -ForegroundColor Green

# 2. Setup PASL Home Directory
$PASL_HOME = "$HOME\.personal-ai"
Write-Host "Setting up PASL home directory at $PASL_HOME..."
New-Item -ItemType Directory -Force -Path "$PASL_HOME\config"
New-Item -ItemType Directory -Force -Path "$PASL_HOME\memory"
New-Item -ItemType Directory -Force -Path "$PASL_HOME\embeddings"
New-Item -ItemType Directory -Force -Path "$PASL_HOME\cache"
New-Item -ItemType Directory -Force -Path "$PASL_HOME\logs"

# 3. Install PASL Core
Write-Host "Installing PASL core dependencies..."
python -m venv "$PASL_HOME\venv"
& "$PASL_HOME\venv\Scripts\pip" install --upgrade pip
& "$PASL_HOME\venv\Scripts\pip" install .

# 4. GLOBAL SYSTEM CONFIGURATION
Write-Host "⚙️  Configuring global system access..." -ForegroundColor Cyan

# Add PYTHONPATH globally for the current user
$currentPythonPath = [Environment]::GetEnvironmentVariable("PYTHONPATH", "User")
$paslSrcPath = "$pwd\src"
if ($currentPythonPath -notlike "*$paslSrcPath*") {
    $newPath = if ($currentPythonPath) { "$paslSrcPath;$currentPythonPath" } else { $paslSrcPath }
    [Environment]::SetEnvironmentVariable("PYTHONPATH", $newPath, "User")
    Write-Host "✅ PYTHONPATH updated globally." -ForegroundColor Green
}

# Create a global wrapper script (pasl.bat) in a Path directory
$binDir = "$HOME\bin"
if (!(Test-Path $binDir)) { New-Item -ItemType Directory -Path $binDir }
$batContent = "@echo off`n`"$PASL_HOME\venv\Scripts\python.exe`" -m pasl.cli.main %*"
Set-Content -Path "$binDir\pasl.bat" -Value $batContent

# Add ~/.bin to User PATH if not present
$userPath = [Environment]::GetEnvironmentVariable("Path", "User")
if ($userPath -notlike "*$binDir*") {
    [Environment]::SetEnvironmentVariable("Path", "$binDir;$userPath", "User")
    Write-Host "✅ Global bin directory added to PATH." -ForegroundColor Green
}

# 5. LLM Ecosystem Setup
Write-Host "--------------------------------------------------" -ForegroundColor Cyan
Write-Host "🛠️  LLM Ecosystem Setup" -ForegroundColor Cyan
Write-Host "--------------------------------------------------" -ForegroundColor Cyan

if (!(Get-Command ollama -ErrorAction SilentlyContinue)) {
    Write-Host "Installing Ollama..."
    winget install ollama.ollama
    Write-Host "✅ Ollama installed." -ForegroundColor Green
}

if (!(Get-Command claude -ErrorAction SilentlyContinue)) {
    Write-Host "Installing Claude Desktop..."
    try { winget install "Claude" } catch { Write-Host "⚠️ Manual install needed for Claude." -ForegroundColor Yellow }
}

& "$PASL_HOME\venv\Scripts\pip" install anthropic openai

Write-Host "--------------------------------------------------" -ForegroundColor Cyan
Write-Host "🎉 GLOBAL INSTALLATION COMPLETE!" -ForegroundColor Cyan
Write-Host "Restart your terminal. You can now simply run: 'pasl start'" -ForegroundColor Cyan
Write-Host "--------------------------------------------------" -ForegroundColor Cyan
