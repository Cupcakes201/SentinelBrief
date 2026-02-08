#!/bin/bash

echo "=========================================="
echo " SentinelBrief - Automated Setup (Linux/Mac)"
echo "=========================================="

# 1. Check for Python
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] python3 could not be found."
    echo "Please install Python 3.10+."
    exit 1
fi
echo "[OK] Python3 found."

# 2. Create Virtual Environment
if [ ! -d ".venv" ]; then
    echo "[INFO] Creating virtual environment (.venv)..."
    python3 -m venv .venv
    if [ $? -ne 0 ]; then
        echo "[ERROR] Failed to create virtual environment."
        exit 1
    fi
    echo "[OK] Virtual environment created."
else
    echo "[INFO] Virtual environment already exists."
fi

# 3. Activate and Install Dependencies
echo "[INFO] Installing dependencies..."
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
if [ $? -ne 0 ]; then
    echo "[ERROR] Failed to install dependencies."
    deactivate
    exit 1
fi
echo "[OK] Dependencies installed."

# 4. Initialize Database
echo "[INFO] Initializing database..."
python3 -c "from database import DatabaseManager; db=DatabaseManager(); print('Database verified.')"

echo ""
echo "=========================================="
echo " Setup Complete! "
echo "=========================================="
echo "To start the background service:"
echo "   source .venv/bin/activate"
echo "   python main.py start"
echo ""
echo "To start the dashboard:"
echo "   source .venv/bin/activate"
echo "   python main.py serve"
echo "=========================================="
