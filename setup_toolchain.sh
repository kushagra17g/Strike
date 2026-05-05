#!/bin/bash

export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"

echo "🚀 AutoStrike Toolchain Setup"
echo "=============================="

# Check for Homebrew
if ! command -v brew &> /dev/null
then
    echo "❌ Homebrew not found. Please install it first: https://brew.sh/"
    exit 1
fi

echo "📦 Installing Network & Fuzzing tools..."
/opt/homebrew/bin/brew install nmap ffuf

echo "📦 Installing ProjectDiscovery tools..."
/opt/homebrew/bin/brew install nuclei subfinder katana httpx

echo "📦 Installing OWASP ZAP..."
/opt/homebrew/bin/brew install --cask owasp-zap

echo "✅ Toolchain installation complete!"
echo "Please ensure /Applications/OWASP\ ZAP.app/Contents/Java/zap.sh is in your PATH or update backend/scanner/health.py"
