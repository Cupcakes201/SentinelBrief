@echo off
setlocal

echo ==========================================
echo  SentinelBrief - Automated Setup (Windows)
echo ==========================================

:: 1. Check for Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.10+ from python.org
    pause
    exit /b 1
)
echo [OK] Python found.

:: 2. Create Virtual Environment
if not exist ".venv" (
    echo [INFO] Creating virtual environment (.venv)...
    python -m venv .venv
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        pause
        exit /b 1
    )
    echo [OK] Virtual environment created.
) else (
    echo [INFO] Virtual environment already exists.
)

:: 3. Activate and Install Dependencies
echo [INFO] Installing dependencies...
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)
echo [OK] Dependencies installed.

:: 4. Initialize Database (Optional run to create tables)
echo [INFO] Initializing database...
python -c "from database import DatabaseManager; db=DatabaseManager(); print('Database verified.')"

echo.
echo ==========================================
echo  Setup Complete! 
echo ==========================================
echo To start the background service:
echo    python main.py start
echo.
echo To start the dashboard:
echo    python main.py serve
echo.
echo Note: Ensure you have activated the environment with:
echo    .venv\Scripts\activate
echo ==========================================
pause
