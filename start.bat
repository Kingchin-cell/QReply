@echo off
cd /d "%~dp0"

:: ============================================
:: QQ Robot - Quick Start
:: ============================================

python  src\setup.py --start  2>nul
if not errorlevel 9009 goto done

python3 src\setup.py --start  2>nul
if not errorlevel 9009 goto done

py -3  src\setup.py --start  2>nul
if not errorlevel 9009 goto done

:: ---------- Python not found ----------
cls
echo ============================================
echo   Python not found!
echo ============================================
echo.
echo   Run setup.bat first for instructions.
echo   Or: winget install Python.Python.3.12
echo ============================================
pause
exit /b

:done
pause
