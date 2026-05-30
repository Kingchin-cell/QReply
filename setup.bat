@echo off
cd /d "%~dp0"

:: ============================================
:: QQ Robot - Setup & Start
:: ============================================

python3 src\setup.py  2>nul
if not errorlevel 9009 goto done

py -3  src\setup.py  2>nul
if not errorlevel 9009 goto done

:: python3 / py -3 both failed. Does python exist at all?
python --version >nul 2>&1
if errorlevel 9009 goto menu

:: python exists but might be 2.x (since python3/py-3 already failed)
cls
echo ============================================
echo   Python found but may be version 2.x
echo ============================================
echo.
echo   QQ Robot needs Python 3.9+ to run.
echo   Python 2.x does NOT work.
echo.
echo   [1] Install Python 3.12 alongside
echo       (Keeps Python 2, adds Python 3)
echo   [2] Open download page
echo   [3] Exit
echo.
set /p ch="  Choose [1/2/3]: "
if "%ch%"=="1" goto install
if "%ch%"=="2" goto download
exit /b

:: ---------- No Python at all ----------
:menu
cls
echo ============================================
echo   Python not found!
echo ============================================
echo.
echo   QQ Robot needs Python 3.9+ to run.
echo.
echo   [1] Auto-install Python 3.12 (Recommended)
echo   [2] Open download page in browser
echo   [3] Exit
echo.
set /p ch="  Choose [1/2/3]: "
if "%ch%"=="1" goto install
if "%ch%"=="2" goto download
exit /b

:: ---------- Auto-install via winget ----------
:install
cls
echo ============================================
echo   Installing Python 3.12...
echo ============================================
echo.
winget install Python.Python.3.12 --accept-package-agreements
if errorlevel 1 goto install_failed

echo.
echo   [OK] Python 3.12 installed!
echo   Launching setup wizard...
echo.
"%LOCALAPPDATA%\Programs\Python\Python312\python.exe" src\setup.py
pause
exit /b

:install_failed
echo.
echo   [X] Auto-install failed.
echo   Try manual install:
echo   https://www.python.org/downloads/
echo.
pause
exit /b

:: ---------- Open download page ----------
:download
start https://www.python.org/downloads/
echo.
echo   After install, re-run setup.bat.
echo   [!] CHECK "Add Python to PATH" during install!
echo.
pause
exit /b

:: ---------- Done ----------
:done
pause
