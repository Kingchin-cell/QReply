@echo off
cd /d "%~dp0"

:: ============================================
:: QQ Robot - Quick Start
:: ============================================

:detect_python
set PYTHON_CMD=

python3 --version 2>nul | find "3." >nul
if %errorlevel% equ 0 (
    set PYTHON_CMD=python3
    goto python_ok
)

python --version 2>nul | find "3." >nul
if %errorlevel% equ 0 (
    set PYTHON_CMD=python
    goto python_ok
)

py -3 --version 2>nul | find "3." >nul
if %errorlevel% equ 0 (
    set PYTHON_CMD=py -3
    goto python_ok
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

:python_ok
%PYTHON_CMD% src\setup.py --start
pause
