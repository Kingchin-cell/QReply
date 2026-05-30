@echo off
cd /d "%~dp0"
chcp 65001 >nul 2>&1

:: ── 检查 Python ──
:check_python
python --version 2>nul | find "3." >nul
if %errorlevel% equ 0 goto python_ok

:: 检测到 Python 2.x
python --version 2>nul | find "2." >nul
if %errorlevel% equ 0 (
    cls
    echo ╔══════════════════════════════════════════╗
    echo ║    ❌ Python 版本太旧                   ║
    echo ╚══════════════════════════════════════════╝
    echo.
    echo   检测到 Python 2.x，机器人需要 Python 3.9+
    echo   请卸载旧版本后重新安装。
    echo.
    pause
    exit /b 1
)

:: 完全没找到 Python
cls
echo ╔══════════════════════════════════════════╗
echo ║    ❌ 没找到 Python                     ║
echo ╚══════════════════════════════════════════╝
echo.
echo   QQ 机器人需要 Python 3.9+ 才能运行
echo.
echo   你的电脑没装 Python，现在帮你装~
echo.
echo   [1] 自动安装 Python 3.12（推荐）
echo   [2] 手动打开下载页面
echo   [3] 退出安装
echo.

:ask_choice
set /p ch="  请选择 [1/2/3]: "
if "%ch%"=="1" goto install_python
if "%ch%"=="2" goto open_download
if "%ch%"=="3" exit /b
goto ask_choice

:install_python
cls
echo ╔══════════════════════════════════════════╗
echo ║    📥 正在安装 Python 3.12...           ║
echo ╚══════════════════════════════════════════╝
echo.
echo   如果弹出管理员权限窗口，请点「是」
echo.
winget install Python.Python.3.12 --accept-package-agreements 2>nul
if %errorlevel% neq 0 (
    echo.
    echo   ❌ 自动安装失败了
    echo   👉 可能原因：没有管理员权限
    echo   👉 请手动安装：https://www.python.org/downloads/
    echo   👉 安装时一定要勾选 "Add Python to PATH"！
    pause
    exit /b 1
)
echo.
echo   ✅ Python 3.12 安装成功！
echo   正在检测是否生效...
echo.
goto check_python

:open_download
echo.
echo   🌐 正在打开 Python 下载页面...
start https://www.python.org/downloads/
echo.
echo   请下载 Python 3.9+ 版本（推荐 3.12）
echo   ⚠️ 安装时一定要勾选 "Add Python to PATH"！
echo.
echo   安装完成后，按任意键继续...
pause >nul
goto check_python

:: ── Python 已就绪，启动安装向导 ──
:python_ok
echo ✅ 检测到 Python：
python --version
echo.
python src\setup.py
pause
