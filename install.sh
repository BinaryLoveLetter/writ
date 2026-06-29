#!/bin/bash
set -eu

# Writ AI Novelist - Linux/macOS installation
if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ] || [ "${1:-}" = "/?" ]; then
  cat <<'EOF'
Usage:
  ./install.sh
  ./install.sh --help
  ./install.sh -h
  ./install.sh /?

Install and prepare the Writ local environment.
EOF
  exit 0
fi

echo "========================================"
echo "Writ AI Novelist - Linux/macOS installation"
echo "========================================"
echo ""

# Check Python installation
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python3 not found. Please install Python 3.10+ first."
    exit 1
fi

echo "[1/4] Check Python version..."
python3 --version

echo ""
echo "[2/4] Create virtual environment..."
python3 -m venv venv

echo ""
echo "[3/4] Activate virtual environment and install dependencies..."
source venv/bin/activate
pip install -r requirements.txt

echo ""
echo "[4/4] Create config file..."
if [ ! -f .env.local ]; then
    cp .env.example .env.local
    echo "Created .env.local, please edit it and fill API keys."
else
    echo ".env.local already exists, skipped."
fi

echo ""
echo "========================================"
echo "Installation complete."
echo "========================================"
echo ""
echo "下一步："
echo "1. Edit .env.local and fill API keys."
echo "2. Run python main.py --help for usage."
echo ""
