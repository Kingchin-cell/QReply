@echo off
cd /d "%~dp0"

:: ============================================
:: QQ Robot - Quick Start
:: ============================================

python --version 2>nul | find "3." >nul
if %errorlevel% equ 0 goto python_ok

:: No Python found
cls
echo ============================================
echo   [X] Python not found
echo ============================================
echo.
echo   QQ Robot needs Python 3.9+ to run.
echo.
echo   [>] Run setup.bat first to auto-install Python.
echo   [>] Or install manually:
echo       https://www.python.org/downloads/
echo.
echo   [!] CHECK "Add Python to PATH" during install!
echo.
pause
exit /b 1

:python_ok
python src\setup.py --start
pause
