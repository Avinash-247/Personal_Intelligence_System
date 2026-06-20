@echo off
echo ============================================
echo   AVI AI OS - Starting Up
echo   Nee Personal Intelligence System
echo ============================================

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found! Install from python.org
    pause
    exit /b 1
)

:: Create virtual environment if not exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

:: Activate venv
call venv\Scripts\activate.bat

:: Install dependencies
echo Installing dependencies...
pip install -r requirements.txt --quiet

:: Create .env if not exists
if not exist ".env" (
    copy .env.example .env
    echo.
    echo IMPORTANT: Open .env file and add your API keys!
    echo   - NVIDIA_API_KEY  (get free at build.nvidia.com)
    echo   - TAVILY_API_KEY  (optional, get free at tavily.com)
    echo.
    notepad .env
)

:: Create data directories
if not exist "data\uploads" mkdir data\uploads
if not exist "data\vectordb" mkdir data\vectordb
if not exist "data\voice_cache" mkdir data\voice_cache

echo.
echo ============================================
echo   Starting Avi AI OS on http://localhost:8000
echo   Press Ctrl+C to stop
echo ============================================
echo.

python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

pause
