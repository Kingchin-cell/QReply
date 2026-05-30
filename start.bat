@echo off
cd /d "%~dp0"

:: ============================================
:: QQ Robot - Quick Start
:: ============================================

python3 src\setup.py --start  2>nul
if not errorlevel 9009 goto done

py -3  src\setup.py --start  2>nul
if not errorlevel 9009 goto done

:: ---------- Python 3 not found ----------
cls
echo ============================================
echo   Python 3 not found!
echo ============================================
echo.
echo   [1] Run setup.bat to install Python
echo   [2] Exit
echo.
set /p ch="  Choose [1/2]: "
if "%ch%"=="1" start setup.bat
exit /b

:done
pause
