@echo off
cd /d "%~dp0"

:: ============================================
:: QQ Robot - Setup & Start
:: ============================================

python  src\setup.py  2>nul
if not errorlevel 9009 goto done

python3 src\setup.py  2>nul
if not errorlevel 9009 goto done

py -3  src\setup.py  2>nul
if not errorlevel 9009 goto done

:: ---------- Python not found ----------
cls
echo ============================================
echo   Python not found!
echo ============================================
echo.
echo   QQ Robot needs Python 3.9+ to run.
echo.
echo   Quick fix (Windows 10 / 11):
echo     winget install Python.Python.3.12
echo.
echo   Or download:
echo     https://www.python.org/downloads/
echo.
echo   [!] CHECK "Add Python to PATH" during install!
echo.
echo   After install, run this setup.bat again.
echo ============================================
pause
exit /b

:done
pause
