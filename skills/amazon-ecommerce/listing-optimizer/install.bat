@echo off
chcp 65001 >nul
echo ============================================
echo   Listing 文案优化 Skill — 安装程序
echo ============================================
echo.

set "SKILL_DIR=%USERPROFILE%\.claude\skills\listing-optimizer"

if not exist "%SKILL_DIR%" (
    mkdir "%SKILL_DIR%"
    echo [√] 已创建目录: %SKILL_DIR%
) else (
    echo [i] 目录已存在: %SKILL_DIR%
)

copy /Y "%~dp0SKILL.md" "%SKILL_DIR%\SKILL.md" >nul
if %errorlevel% equ 0 (
    echo [√] SKILL.md 已安装
) else (
    echo [X] SKILL.md 安装失败
    pause
    exit /b 1
)

copy /Y "%~dp0bookmarklet.html" "%SKILL_DIR%\bookmarklet.html" >nul 2>nul
copy /Y "%~dp0bookmarklet.js" "%SKILL_DIR%\bookmarklet.js" >nul 2>nul

echo.
echo [i] 安装 Python 依赖...
pip install -r "%~dp0requirements.txt" -q 2>nul
if %errorlevel% equ 0 (
    echo [√] Python 依赖已安装
) else (
    echo [!] Python 依赖安装跳过（可能已安装或 pip 未配置）
)

echo.
echo ============================================
echo   安装完成！重启 Claude Code 后使用。
echo   启动命令: /listing-optimizer
echo ============================================
pause
