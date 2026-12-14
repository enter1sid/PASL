# Installing PASL

PASL is designed to be local-first and privacy-preserving. Installation is handled via a simple bootstrap script that sets up a virtual environment in your home directory.

## Get the installer
`install.sh` / `install.ps1` install PASL from this checkout, so download the whole repository first (not just the script):
```bash
git clone https://github.com/enter1sid/PASL.git ~/PASL
cd ~/PASL
```
Or download the ZIP from GitHub (**Code → Download ZIP**), extract it, and open a terminal in the extracted folder.

## Linux & macOS
From the repository root, run:
```bash
chmod +x install.sh
./install.sh
```

## Windows
Open PowerShell as Administrator, then from the repository root run:
```powershell
.\install.ps1
```

## Installation Details
- **Home Directory**: All configuration and data are stored in `~/.personal-ai/` (Linux/macOS) or `%USERPROFILE%\.personal-ai\` (Windows).
- **Dependencies**: Requires Python 3.11+.
- **Environment**: A dedicated Python virtual environment is created to avoid conflicts with system packages.

## Post-Installation
After installation, you can start the system using:
```bash
pasl start
```
And access the dashboard at `http://127.0.0.1:1567`.
