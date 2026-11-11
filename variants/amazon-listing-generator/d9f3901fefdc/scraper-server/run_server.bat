@echo off
cd /d "%~dp0"

echo ============================================
echo   scraper-server for listing-generator
echo ============================================
echo.

:: Check webclaw binary
python -c "from config import validate; validate()" 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] webclaw binary not found or config failed.
    echo Run: pip install -r requirements.txt
    echo Set WEBCLAW_DIR if webclaw is not at the default location.
    pause
    exit /b 1
)

echo [OK] webclaw binary found.
echo [OK] Starting server on http://localhost:9401 ...
echo.
echo Press Ctrl+C to stop.
echo ============================================
echo.

python server.py
pause
