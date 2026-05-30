@echo off
cd /d "%~dp0"

:: ============================================
:: QQ Robot - Quick Start
:: ============================================

:: Try every possible Python 3 command
python3 --version 2>nul | find "3." >nul
if %errorlevel% equ 0 (
    python3 src\setup.py --start
    pause
    exit /b
)

python --version 2>nul | find "3." >nul
if %errorlevel% equ 0 (
    python src\setup.py --start
    pause
    exit /b
)

py -3 --version 2>nul | find "3." >nul
if %errorlevel% equ 0 (
    py -3 src\setup.py --start
    pause
    exit /b
)

:: No Python 3 found
cls
echo ============================================
echo   [X] Python 3 not found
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
