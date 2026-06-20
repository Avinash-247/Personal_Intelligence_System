#!/bin/bash

echo "============================================"
echo "  AVI AI OS - Starting Up"
echo "  Nee Personal Intelligence System"
echo "============================================"

# Check Python
if ! command -v python3 &>/dev/null; then
    echo "ERROR: Python 3 not found! Install from python.org"
    exit 1
fi

# Create virtual environment if not exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate
source venv/bin/activate

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt --quiet

# Create .env if not exists
if [ ! -f ".env" ]; then
    cp .env.example .env
    echo ""
    echo "IMPORTANT: Edit .env file and add your API keys!"
    echo "  - NVIDIA_API_KEY  (get free at build.nvidia.com)"
    echo "  - TAVILY_API_KEY  (optional, get free at tavily.com)"
    echo ""
    echo "Press Enter after editing .env to continue..."
    read
fi

# Create data directories
mkdir -p data/uploads data/vectordb data/voice_cache

echo ""
echo "============================================"
echo "  Starting Avi AI OS at http://localhost:8000"
echo "  Press Ctrl+C to stop"
echo "============================================"
echo ""

python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
