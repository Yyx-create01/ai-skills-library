@echo off
cd /d "%~dp0"

echo ============================================
echo   scraper-server - Build EXE
echo ============================================
echo.

python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python not found. Install Python 3.10+ first.
    pause
    exit /b 1
)

if not exist ".venv" (
    echo [1/3] Creating virtual environment...
    python -m venv .venv
)

echo [2/3] Installing dependencies...
.venv\Scripts\python.exe -m pip install -q pyinstaller flask beautifulsoup4 lxml

echo [3/3] Building scraper-server.exe...
.venv\Scripts\python.exe -m PyInstaller --onefile --console --name scraper-server --hidden-import flask --hidden-import bs4 --hidden-import lxml --hidden-import parser --hidden-import parser.detail_parser --hidden-import parser.review_parser --hidden-import parser.aplus_parser --hidden-import parser.search_parser --hidden-import parser.helpers --clean server.py

if %ERRORLEVEL% NEQ 0 (
    echo [FAIL] Build failed.
    pause
    exit /b 1
)

copy /Y .env.example dist\.env.example >nul
copy /Y run_server.bat dist\run_server.bat >nul

echo.
echo ============================================
echo   Build successful: dist\scraper-server.exe
echo ============================================
pause
