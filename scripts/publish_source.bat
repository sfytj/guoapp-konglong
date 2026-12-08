@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0.."
set /p VERSION=输入新版本号（直接回车自动 +1）:
if "%VERSION%"=="" (
  python scripts\publish_source.py
) else (
  python scripts\publish_source.py --version %VERSION%
)
echo.
pause
