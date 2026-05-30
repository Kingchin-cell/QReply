@echo off
cd /d "%~dp0"

:: ============================================
:: QQ Robot - Setup & Start
:: ============================================

:: --- Step 1: find Python 3 ---

:retry
python3 --version 2>nul | find "3." >nul
if not %errorlevel% equ 0 goto try_python

echo [OK] Python found:
python3 --version
echo.
python3 src\setup.py
pause
exit /b


:try_python
python --version 2>nul | find "3." >nul
if not %errorlevel% equ 0 goto try_py3

echo [OK] Python found:
python --version
echo.
python src\setup.py
pause
exit /b


:try_py3
py -3 --version 2>nul | find "3." >nul
if not %errorlevel% equ 0 goto check_python2

echo [OK] Python found:
py -3 --version
echo.
py -3 src\setup.py
pause
exit /b


:: --- Step 2: no Python 3. Python 2 maybe? ---

:check_python2
python --version 2>nul | find "2." >nul
if not %errorlevel% equ 0 goto menu_no_python

:: Python 2 found
cls
echo ============================================
echo   [X] Python 2.x found, need Python 3.9+
echo ============================================
echo.
echo   QQ Robot needs Python 3.9+ to run.
echo   Python 2.x does NOT work.
echo.
echo   [1] Install Python 3.12 alongside
echo       Keeps Python 2, adds Python 3
echo   [2] Open download page in browser
echo   [3] Exit
echo.
goto ask_choice


:: --- Step 3: no Python at all ---

:menu_no_python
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


:: --- Step 4: user menu ---

:ask_choice
set /p ch="  Choose [1/2/3]: "
if "%ch%"=="1" goto install_python
if "%ch%"=="2" goto open_download
if "%ch%"=="3" exit /b
goto ask_choice


:: --- Step 5: install Python via winget ---

:install_python
cls
echo ============================================
echo     Installing Python 3.12...
echo ============================================
echo.
echo   If a permission dialog appears, click Yes.
echo.
winget install Python.Python.3.12 --accept-package-agreements
if %errorlevel% neq 0 goto install_failed

echo.
echo   [OK] Python 3.12 installed!

:: Try known install path (PATH may not be updated in this session)
set PYDIR=%LOCALAPPDATA%\Programs\Python\Python312
if exist "%PYDIR%\python.exe" (
    echo   Launching setup...
    echo.
    "%PYDIR%\python.exe" src\setup.py
    pause
    exit /b
)

echo.
echo   PATH not updated yet. Please close and re-open
echo   this window, then double-click setup.bat again.
echo.
pause
exit /b


:install_failed
echo.
echo   [X] Auto-install failed
echo.
echo   Please install Python manually:
echo   https://www.python.org/downloads/
echo.
echo   [!] CHECK "Add Python to PATH" during install!
echo.
pause
exit /b 1


:: --- Step 6: open download page ---

:open_download
echo.
echo   Opening Python download page...
start https://www.python.org/downloads/
echo.
echo   Download Python 3.9+ (3.12 recommended).
echo   [!] CHECK "Add Python to PATH" during install!
echo.
echo   After install, press any key to continue...
pause >nul
goto retry
