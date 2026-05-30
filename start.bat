@echo off
cd /d "%~dp0"

:: ============================================
:: QQ Robot - Quick Start
:: ============================================

python3 --version 2>nul | find "3." >nul
if not %errorlevel% equ 0 goto try_python

python3 src\setup.py --start
pause
exit /b


:try_python
python --version 2>nul | find "3." >nul
if not %errorlevel% equ 0 goto try_py3

python src\setup.py --start
pause
exit /b


:try_py3
py -3 --version 2>nul | find "3." >nul
if not %errorlevel% equ 0 goto no_python

py -3 src\setup.py --start
pause
exit /b


:no_python
cls
echo ============================================
echo   [X] Python 3 not found
echo ============================================
echo.
echo   QQ Robot needs Python 3.9+ to run.
echo.
echo   Run setup.bat first to auto-install Python.
echo   Or install manually:
echo   https://www.python.org/downloads/
echo.
echo   [!] CHECK "Add Python to PATH" during install!
echo.
pause
exit /b 1
