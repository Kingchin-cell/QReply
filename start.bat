@echo off
cd /d "%~dp0"
chcp 65001 >nul 2>&1

:: ── 检查 Python ──
python --version 2>nul | find "3." >nul
if %errorlevel% equ 0 goto python_ok

:: 没找到 Python
cls
echo ╔══════════════════════════════════════════╗
echo ║    ❌ 没找到 Python                     ║
echo ╚══════════════════════════════════════════╝
echo.
echo   机器人需要 Python 3.9+ 才能运行
echo.
echo   👉 请先双击 setup.bat 自动安装 Python
echo   👉 或者手动安装：https://www.python.org/downloads/
echo.
pause
exit /b 1

:python_ok
python src\setup.py --start
pause
