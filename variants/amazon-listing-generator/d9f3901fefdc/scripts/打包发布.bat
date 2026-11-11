@echo off
cd /d "%~dp0.."

set RELEASE_DIR=release\listing-generator-v1.0
set WEBCLAW_DIR=..\webclaw-v0.6.13-x86_64-pc-windows-msvc

if exist "%RELEASE_DIR%" rmdir /s /q "%RELEASE_DIR%"
mkdir "%RELEASE_DIR%"
mkdir "%RELEASE_DIR%\scraper-server"
mkdir "%RELEASE_DIR%\scraper-server\data"
mkdir "%RELEASE_DIR%\chrome-extension"
mkdir "%RELEASE_DIR%\chrome-extension\utils"
mkdir "%RELEASE_DIR%\chrome-extension\vendor"
mkdir "%RELEASE_DIR%\chrome-extension\icons"
mkdir "%RELEASE_DIR%\chrome-extension\schema"

echo ============================================
echo   listing-generator - Package for Release
echo ============================================
echo.

echo [1/5] Checking scraper-server.exe...
if not exist "scraper-server\dist\scraper-server.exe" (
    echo   Not found. Run scraper-server\build_exe.bat first.
    pause
    exit /b 1
)

echo [2/5] Copying scraper-server files...
copy /Y "scraper-server\dist\scraper-server.exe" "%RELEASE_DIR%\scraper-server\" >nul
copy /Y "scraper-server\.env.example" "%RELEASE_DIR%\scraper-server\" >nul
copy /Y "scraper-server\run_server.bat" "%RELEASE_DIR%\scraper-server\" >nul

echo [3/5] Copying webclaw.exe + license...
if exist "%WEBCLAW_DIR%\webclaw.exe" (
    copy /Y "%WEBCLAW_DIR%\webclaw.exe" "%RELEASE_DIR%\scraper-server\" >nul
    copy /Y "%WEBCLAW_DIR%\LICENSE" "%RELEASE_DIR%\scraper-server\LICENSE_webclaw.txt" >nul
    echo   webclaw.exe bundled
) else (
    echo   WARNING: webclaw.exe not found, users must install separately
)

echo [4/5] Copying Chrome Extension files...
copy /Y "amazon-scraper-extension\manifest.json" "%RELEASE_DIR%\chrome-extension\" >nul
copy /Y "amazon-scraper-extension\background.js" "%RELEASE_DIR%\chrome-extension\" >nul
copy /Y "amazon-scraper-extension\content.js" "%RELEASE_DIR%\chrome-extension\" >nul
copy /Y "amazon-scraper-extension\popup.html" "%RELEASE_DIR%\chrome-extension\" >nul
copy /Y "amazon-scraper-extension\popup.js" "%RELEASE_DIR%\chrome-extension\" >nul
copy /Y "amazon-scraper-extension\README.md" "%RELEASE_DIR%\chrome-extension\" >nul
copy /Y "amazon-scraper-extension\utils\dom-parser.js" "%RELEASE_DIR%\chrome-extension\utils\" >nul
copy /Y "amazon-scraper-extension\utils\data-formatter.js" "%RELEASE_DIR%\chrome-extension\utils\" >nul
copy /Y "amazon-scraper-extension\vendor\jszip.min.js" "%RELEASE_DIR%\chrome-extension\vendor\" >nul
copy /Y "amazon-scraper-extension\icons\icon16.png" "%RELEASE_DIR%\chrome-extension\icons\" >nul
copy /Y "amazon-scraper-extension\icons\icon48.png" "%RELEASE_DIR%\chrome-extension\icons\" >nul
copy /Y "amazon-scraper-extension\icons\icon128.png" "%RELEASE_DIR%\chrome-extension\icons\" >nul
copy /Y "amazon-scraper-extension\schema\search_results.schema.json" "%RELEASE_DIR%\chrome-extension\schema\" >nul
copy /Y "amazon-scraper-extension\schema\product_detail.schema.json" "%RELEASE_DIR%\chrome-extension\schema\" >nul

echo [5/5] Copying install guide...
copy /Y "scraper-server\scripts\安装说明.md" "%RELEASE_DIR%\安装说明.md" >nul

echo.
echo ============================================
echo   Release package assembled!
echo   %RELEASE_DIR%\
echo ============================================
echo.
echo To share: right-click release\listing-generator-v1.0
echo            Send to - Compressed (zipped) folder
echo.
pause
