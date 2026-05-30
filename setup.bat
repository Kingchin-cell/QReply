@echo off
cd /d "%~dp0"

:: ============================================
:: QQ Robot - Setup & Start
:: ============================================

:detect_python

:: Try every possible Python 3 command
python3 --version 2>nul | find "3." >nul
if %errorlevel% equ 0 (
    echo [OK] Python found:
    python3 --version
    echo.
    python3 src\setup.py
    pause
    exit /b
)

python --version 2>nul | find "3." >nul
if %errorlevel% equ 0 (
    echo [OK] Python found:
    python --version
    echo.
    python src\setup.py
    pause
    exit /b
)

py -3 --version 2>nul | find "3." >nul
if %errorlevel% equ 0 (
    echo [OK] Python found:
    py -3 --version
    echo.
    py -3 src\setup.py
    pause
    exit /b
)

:: No Python 3. Check if Python 2 is the culprit.
python --version 2>nul | find "2." >nul
if %errorlevel% equ 0 (
    cls
    echo ============================================
    echo   [X] Python 2.x found, need Python 3.9+
    echo ============================================
    echo.
    echo   QQ Robot needs Python 3.9+ to run.
    echo   Python 2.x does NOT work.
    echo.
    echo   [1] Install Python 3.12 alongside (Recommended)
    echo       (Keeps Python 2, adds Python 3 side-by-side)
    echo   [2] Open download page in browser
    echo   [3] Exit
    echo.
    goto ask_choice
)

:: No Python at all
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
winget install Python.Python.3.12 --accept-package-agreements >nul 2>&1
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
echo   Re-checking...
echo.
goto detect_python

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
goto detect_python
