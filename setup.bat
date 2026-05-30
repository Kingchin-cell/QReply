@echo off
cd /d "%~dp0"

:: ============================================
:: QQ Robot - Setup & Start
:: ============================================

:check_python
python --version 2>nul | find "3." >nul
if %errorlevel% equ 0 goto python_ok

:: Python 2.x detected
python --version 2>nul | find "2." >nul
if %errorlevel% equ 0 (
    cls
    echo ============================================
    echo   [X] Python too old (2.x detected)
    echo ============================================
    echo.
    echo   Python 3.9+ is required.
    echo   Please uninstall Python 2.x first.
    echo.
    pause
    exit /b 1
)

:: No Python found at all
cls
echo ============================================
echo   [X] Python not found
echo ============================================
echo.
echo   QQ Robot needs Python 3.9+ to run.
echo.
echo   [1] Auto-install Python 3.12 (Recommended)
echo   [2] Open download page in browser
echo   [3] Exit
echo.

:ask_choice
set /p ch="  Choose [1/2/3]: "
if "%ch%"=="1" goto install_python
if "%ch%"=="2" goto open_download
if "%ch%"=="3" exit /b
goto ask_choice

:install_python
cls
echo ============================================
echo     Installing Python 3.12...
echo ============================================
echo.
echo   If a permission dialog appears, click Yes.
echo.
winget install Python.Python.3.12 --accept-package-agreements 2>nul
if %errorlevel% neq 0 (
    echo.
    echo   [X] Auto-install failed
    echo   [>] Install manually:
    echo       https://www.python.org/downloads/
    echo   [!] CHECK "Add Python to PATH" during install!
    echo.
    pause
    exit /b 1
)
echo.
echo   [OK] Python 3.12 installed!
echo   Checking...
echo.
goto check_python

:open_download
echo.
echo   Opening Python download page in browser...
start https://www.python.org/downloads/
echo.
echo   Download Python 3.9+ (3.12 recommended).
echo   [!] CHECK "Add Python to PATH" during install!
echo.
echo   After install, press any key to continue...
pause >nul
goto check_python

:: Python is ready - run the setup wizard
:python_ok
echo [OK] Python found:
python --version
echo.
python src\setup.py
pause
