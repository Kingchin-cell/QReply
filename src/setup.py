"""
QQ机器人 - 安装向导 + 启动器
  双击 setup.bat  → 配置向导（第一次用这个）
  双击 start.bat  → 直接启动（以后用这个）
"""
import json
import os
import re
import ssl
import sys
import time
import socket
import shutil
import glob as _glob
import urllib.request
import tempfile
import subprocess

def _input(prompt=""):
    """安全的 input，绕过 Python 3.12 CMD 下 prompt 不显示的 bug"""
    if prompt:
        print(prompt, end="", flush=True)
    return input()

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CFG = os.path.join(BASE, "config.json")
ENV = os.path.join(BASE, ".env")
ENV_EXAMPLE = os.path.join(BASE, ".env.example")
REQS = os.path.join(BASE, "requirements.txt")
PID_FILE = os.path.join(BASE, "pid.txt")
# NapCat 下载源（按优先级排列，失败自动切换下一个）
_NAPCAT_VERSION = "v4.18.4"
_NAPCAT_FILE = "NapCat.Shell.Windows.OneKey.zip"
_NAPCAT_BASE = f"NapNeko/NapCatQQ/releases/download/{_NAPCAT_VERSION}/{_NAPCAT_FILE}"
NAPCAT_URLS = [
    f"https://github.com/{_NAPCAT_BASE}",
    f"https://ghfast.top/https://github.com/{_NAPCAT_BASE}",
    f"https://ghproxy.com/https://github.com/{_NAPCAT_BASE}",
]

# ── .env 工具（处理 python-dotenv 未安装的情况） ──

def _env_parse(filepath):
    """读取 .env 文件，返回 {KEY: VALUE}"""
    result = {}
    if not os.path.exists(filepath):
        return result
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                result[k] = v
    return result


def _env_set_key(filepath, key, value):
    """写入或更新 .env 中的某个键"""
    if os.path.exists(filepath):
        lines = []
        found = False
        with open(filepath, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip().startswith(f"{key}=") or line.strip().startswith(f"{key} "):
                    lines.append(f"{key}={value}\n")
                    found = True
                else:
                    lines.append(line)
        if not found:
            lines.append(f"{key}={value}\n")
        with open(filepath, "w", encoding="utf-8") as f:
            f.writelines(lines)
    else:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(f"{key}={value}\n")


# ── 基础工具 ──

def load_config():
    with open(CFG, "r", encoding="utf-8") as f:
        return json.load(f)


def save_config(cfg):
    with open(CFG, "w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)


def port_open(host, port, timeout=1):
    try:
        s = socket.create_connection((host, port), timeout=timeout)
        s.close()
        return True
    except Exception:
        return False


def find_napcat():
    """查找 NapCat 目录，返回 (shell路径, napcat核心路径) 或 (None, None)"""
    roots = [
        os.path.join(BASE, "napcat"),
        os.path.join(BASE, "NapCat"),
        os.path.join(os.environ.get("USERPROFILE", ""), "Desktop", "NapCat"),
        os.path.join(os.environ.get("USERPROFILE", ""), "AppData", "Local", "NapCat"),
        os.path.join("C:\\", "NapCat"),
        os.path.join("C:\\", "Program Files", "NapCat"),
    ]
    for root in roots:
        for shell in _glob.glob(os.path.join(root, "NapCat.*.Shell")):
            version_dirs = _glob.glob(
                os.path.join(shell, "versions", "*", "resources", "app", "napcat")
            )
            for nc_dir in version_dirs:
                boot = os.path.join(nc_dir, "NapCatWinBootMain.exe")
                hook = os.path.join(nc_dir, "NapCatWinBootHook.dll")
                mjs = os.path.join(nc_dir, "napcat.mjs")
                qqnt = os.path.join(nc_dir, "qqnt.json")
                if all(os.path.exists(p) for p in [boot, hook, mjs, qqnt]):
                    return shell, nc_dir
    return None, None


# ── NapCat 安装 ──

def _try_download_url(url, tmp, ssl_context=None):
    """尝试从单个 URL 下载，返回 True/False"""
    last_error = [None]  # 闭包捕获异常

    def _progress(block, size, total):
        if total > 0:
            pct = min(block * size, total) / total * 100
            filled = int(pct / 5)
            bar = "#" * filled + "-" * (20 - filled)
            print(f"\r  [{bar}] {pct:.0f}%", end="", flush=True)
        else:
            mb = block * size / (1024 * 1024)
            print(f"\r  Downloaded: {mb:.1f} MB", end="", flush=True)

    try:
        if ssl_context:
            opener = urllib.request.build_opener(
                urllib.request.HTTPSHandler(context=ssl_context)
            )
            urllib.request.install_opener(opener)
        urllib.request.urlretrieve(url, tmp, _progress)
        print()
        return True
    except Exception as e:
        last_error[0] = e
        print()
        return False


def download_napcat():
    import zipfile

    print()
    print("  📥 正在下载 NapCat（约 100MB，请耐心等待）...")
    print()

    napcat_dir = os.path.join(BASE, "napcat")
    os.makedirs(napcat_dir, exist_ok=True)
    tmp = os.path.join(tempfile.gettempdir(), "NapCat_OneKey.zip")

    # 清除可能残留的损坏文件
    if os.path.exists(tmp):
        try:
            os.remove(tmp)
        except Exception:
            pass

    downloaded = False
    total_sources = len(NAPCAT_URLS)

    for idx, url in enumerate(NAPCAT_URLS):
        if idx > 0:
            print(f"  ⚠️  切换备用源 ({idx + 1}/{total_sources})...")
        else:
            print(f"  源 {idx + 1}/{total_sources}: {url.split('/')[2]}")

        # 尝试普通下载
        if _try_download_url(url, tmp):
            downloaded = True
            break

        # 尝试跳过 SSL 验证
        print(f"  ⚠️  连接失败，尝试跳过证书验证重试...")
        unverified_ctx = ssl._create_unverified_context()
        if _try_download_url(url, tmp, ssl_context=unverified_ctx):
            downloaded = True
            break

        print(f"  ❌ 源 {idx + 1} 不可用")

    if not downloaded:
        print()
        print("  ❌ 所有下载源都失败了！")
        print()
        print("  请手动下载 NapCat：")
        print("  https://github.com/NapNeko/NapCatQQ/releases")
        print(f"  下载 {_NAPCAT_FILE}，解压到：")
        print(f"  {napcat_dir}")
        print()
        print("  然后重新运行 setup.bat 即可")
        return None

    print("  ✅ 下载完成！正在解压...")

    try:
        with zipfile.ZipFile(tmp, "r") as zf:
            zf.extractall(napcat_dir)
        print("  ✅ 解压完成！")
    except Exception as e:
        print(f"  ❌ 解压失败（文件可能损坏）: {e}")
        print("  请手动下载解压")
        try:
            os.remove(tmp)
        except Exception:
            pass
        return None

    # 运行 NapCat 安装器
    installer = os.path.join(napcat_dir, "NapCatInstaller.exe")
    if os.path.exists(installer):
        print()
        print("  🔧 正在打开 NapCat 安装器...")
        print("  👉 安装器窗口弹出后，点「安装」，装完回来按回车")
        subprocess.Popen(installer, shell=True, cwd=napcat_dir)
        _input("  装好了？按回车继续...")

    # 清理临时文件
    try:
        os.remove(tmp)
    except Exception:
        pass

    # 尝试找到安装后的 NapCat
    shell, _ = find_napcat()
    if not shell:
        print("  ⏳ 正在搜索 NapCat 安装位置...")
        time.sleep(5)
        shell, _ = find_napcat()
    return shell


# ── NapCat WebSocket 配置 ──

def ensure_napcat_ws(nc_dir):
    """确保 NapCat 的 3001 端口 WebSocket 已开启"""
    config_dir = os.path.join(nc_dir, "config")
    os.makedirs(config_dir, exist_ok=True)

    existing = _glob.glob(os.path.join(config_dir, "onebot11_*.json"))
    if existing:
        for fp in existing:
            try:
                with open(fp, "r", encoding="utf-8") as f:
                    data = json.load(f)
            except Exception:
                continue

            ws_list = data.get("network", {}).get("websocketServers", [])
            if any(s.get("port") == 3001 and s.get("enable") for s in ws_list):
                return  # 已经配好了

            data.setdefault("network", {})
            data["network"]["websocketServers"] = [{
                "name": "QQBot",
                "enable": True,
                "host": "127.0.0.1",
                "port": 3001,
            }]
            with open(fp, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return

    # 没有配置文件，创建一个
    cfg_path = os.path.join(config_dir, "onebot11_qqbot.json")
    data = {
        "network": {
            "websocketServers": [{
                "name": "QQBot",
                "enable": True,
                "host": "127.0.0.1",
                "port": 3001,
            }]
        }
    }
    with open(cfg_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ── API 密钥测试 ──

def test_api_key(api_key, api_url, model):
    """发送一条测试消息，验证密钥和网络是否正常"""
    print()
    print("  🧪 正在测试 API 连接...")
    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key, base_url=api_url)
        r = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "你好，请回复：测试成功"}],
            max_tokens=20,
            temperature=0,
        )
        reply = r.choices[0].message.content
        print(f"  ✅ API 连接正常！测试回复: {reply}")
        return True
    except ImportError:
        print("  ⚠️  openai 库还没安装，跳过测试（安装后会自动验证）")
        print("  别担心，等依赖装完就好了~")
        return True  # 不阻塞安装
    except Exception as e:
        msg = str(e).lower()
        if "401" in msg or "unauthorized" in msg or "invalid" in msg:
            print("  ❌ API 密钥错误！")
            print("  👉 去 https://platform.deepseek.com 检查密钥")
            print("  👉 重新复制粘贴，注意不要漏字符")
        elif "429" in msg or "quota" in msg or "insufficient" in msg:
            print("  ⚠️  API 额度用完了！")
            print("  👉 去 platform.deepseek.com 充值")
            print("  👉 新用户注册送免费额度")
        elif "timeout" in msg or "timed" in msg or "connect" in msg:
            print("  ⚠️  网络连接超时")
            print("  👉 检查网络是否能访问外网")
            print("  👉 试试把 config.json 里的 api.url 换成国内镜像")
        else:
            preview = str(e)[:150]
            print(f"  ❌ 连接失败: {preview}")
        return False


# ═══════════════════════════════════════════
# 启动机器人
# ═══════════════════════════════════════════

def do_start():
    """启动 NapCat QQ + AI 机器人"""
    env = _env_parse(ENV)
    cfg = load_config()

    bot_qq = env.get("BOT_QQ", "")
    api_key = env.get("API_KEY", "")
    api_url = cfg["api"]["url"]
    model = cfg["api"]["model"]

    # 验证配置
    if not bot_qq or "请填写" in bot_qq:
        print("❌ 还没设置机器人 QQ 号")
        print("   请双击 setup.bat 先配置一下")
        _input("按回车退出...")
        return

    if not api_key or "请填写" in api_key:
        print("❌ 还没设置 API 密钥")
        print("   请双击 setup.bat 先配置一下")
        _input("按回车退出...")
        return

    # 查找 NapCat
    shell_dir, nc_dir = find_napcat()
    if not nc_dir:
        print("❌ 没找到 NapCat！")
        print("   请双击 setup.bat 先安装")
        _input("按回车退出...")
        return

    qq_exe = os.path.join(shell_dir, "QQ.exe")
    if not os.path.exists(qq_exe):
        print(f"❌ 找不到 QQ.exe")
        print(f"   预期位置: {qq_exe}")
        print("   请重新安装 NapCat")
        _input("按回车退出...")
        return

    # 检查是否已经在运行
    if port_open("127.0.0.1", 3001):
        print("✅ NapCat 已经在运行，直接复用~")
    else:
        print("🚀 正在启动 NapCat QQ...")
        print("   （QQ 登录窗口马上弹出，请用手机 QQ 小号扫码）")
        print()

        # 关键：必须先写好 WebSocket 配置再启动 NapCat
        # 否则 NapCat 启动了但没开 3001 端口
        ensure_napcat_ws(nc_dir)
        time.sleep(0.5)  # 确保文件落盘

        boot_exe = os.path.join(nc_dir, "NapCatWinBootMain.exe")
        hook_dll = os.path.join(nc_dir, "NapCatWinBootHook.dll")

        # 生成启动脚本（chcp 65001 确保二维码和中文正常显示）
        tmp_bat = os.path.join(BASE, "napcat_start.bat")
        with open(tmp_bat, "w", encoding="utf-8") as f:
            f.write("@echo off\n")
            f.write("chcp 65001 >nul\n")
            f.write(f'cd /d "{nc_dir}"\n')
            f.write(f'"{boot_exe}" "{qq_exe}" "{hook_dll}" {bot_qq}\n')

        def _launch_napcat():
            subprocess.Popen(f'start "NapCat" "{tmp_bat}"', shell=True)

        _launch_napcat()

        # 等待 NapCat WebSocket 就绪（最多等 2 分钟）
        print("⏳ 等待 QQ 登录 + NapCat 启动...")
        print("   （扫码登录后 NapCat 需要几秒初始化，稍等就好）")
        waited = 0
        warned_firewall = False
        attempt = 1

        while True:
            if port_open("127.0.0.1", 3001):
                break

            dots = "." * ((waited % 3) + 1)
            print(f"\r   等待中{dots:<4} ({waited}秒)", end="", flush=True)
            time.sleep(2)
            waited += 2

            # 30 秒后提醒检查防火墙
            if waited >= 30 and not warned_firewall:
                print()
                print("   💡 提示：如果 QQ 已经登录了但还在等...")
                print("      可能是杀毒软件/防火墙拦了 NapCat")
                print("      可以试试关掉 360/火绒/Windows Defender 再重试")
                warned_firewall = True

            # 120 秒还没就绪 → 杀掉 NapCat 重试一次
            if waited >= 120 and attempt == 1:
                print()
                print("   ⚠️  等了 2 分钟还没连上，可能是 NapCat 没读到配置")
                print("   正在重启 NapCat（保留 QQ 登录状态）...")
                # 只杀 NapCat 引导程序和 QQ，不删登录缓存
                subprocess.run(
                    'taskkill /f /im NapCatWinBootMain.exe 2>nul & '
                    'taskkill /f /im QQ.exe 2>nul',
                    shell=True,
                )
                time.sleep(3)
                # 再次确保配置正确，然后重新启动
                ensure_napcat_ws(nc_dir)
                time.sleep(0.5)
                _launch_napcat()
                print("   NapCat 已重启，继续等待...")
                waited = 0
                warned_firewall = False
                attempt += 1

            # 总共 4 分钟还不行就放弃
            if waited >= 120 and attempt >= 2:
                print()
                print("❌ 还是连不上！请手动排查：")
                print()
                print("   1. QQ 扫码登录了吗？")
                print("      → 看 QQ 窗口是不是显示了联系人列表")
                print()
                print("   2. 杀毒软件拦了 NapCat 吗？")
                print("      → 暂时关掉 360/火绒/Windows Defender 再试")
                print("      → 或者把本文件夹加入白名单")
                print()
                print("   3. 端口 3001 被占了吗？")
                print("      → 打开 CMD 输入: netstat -ano | findstr 3001")
                print("      → 如果有结果，说明别的程序占了端口")
                print()
                print("   4. NapCat 版本兼容吗？")
                print("      → 手动下载最新版: https://github.com/NapNeko/NapCatQQ/releases")
                print()
                _input("按回车退出...")
                return

        print()
        print("✅ NapCat 已就绪！")

    # 启动机器人
    print("🤖 正在启动 AI 机器人...")
    bot_py = os.path.join(BASE, "src", "bot.py")
    subprocess.Popen(f'start "QQ机器人-AI" python -u "{bot_py}"', cwd=BASE, shell=True)

    # 等待 PID 文件出现
    time.sleep(2)
    if os.path.exists(PID_FILE):
        with open(PID_FILE, "r") as f:
            pid = f.read().strip()
        print(f"✅ 机器人已启动！（进程 PID: {pid}）")
    else:
        print("⚠️  机器人可能启动失败了，查看 logs 文件夹里的日志")

    print()
    print("=" * 50)
    print("  🎉 QQ 机器人正在运行！")
    print("=" * 50)
    print()
    print("  💡 现在用手机 QQ 给机器人发消息试试~")
    print("  💡 要关掉机器人就双击 stop.bat")
    print("  💡 NapCat QQ 窗口不要关，最小化就行")
    print()
    _input("按回车关闭本窗口（不会关闭机器人）...")


# ═══════════════════════════════════════════
# 配置向导
# ═══════════════════════════════════════════

def do_setup():
    print()
    print("=" * 54)
    print("    🤖  QQ 机器人 - 安装向导")
    print("=" * 54)
    print()
    print("  本向导帮你：配置 QQ → 设置 AI → 一键启动")
    print("  全程 5-10 分钟，跟着提示走就行~")
    print()

    # ── 第 0 步：检查 Python ──
    print("─" * 50)
    print("  🔍 检查环境...")
    try:
        r = subprocess.run([sys.executable, "--version"], capture_output=True, text=True)
        py_ver = r.stdout.strip()
        print(f"  ✅ {py_ver}")
    except Exception:
        print("  ❌ 没找到 Python！请先安装 Python 3.9+")
        print("     下载: https://www.python.org/downloads/")
        print("     安装时一定要勾选 'Add Python to PATH'！")
        _input("按回车退出...")
        return

    # ── 安装依赖 ──
    print()
    print("  📦 检查 Python 依赖...")
    deps_ok = True
    for mod in ["openai", "websockets", "dotenv", "dashscope"]:
        try:
            __import__(mod if mod != "dotenv" else "dotenv")
        except ImportError:
            deps_ok = False
            break

    if deps_ok:
        print("  ✅ 依赖已就绪")
    else:
        print("  ⏳ 正在安装依赖（openai, websockets, python-dotenv, dashscope）...")
        if os.path.exists(REQS):
            r = subprocess.run(
                [sys.executable, "-m", "pip", "install", "-r", REQS, "-q"],
                capture_output=True, text=True,
            )
        else:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "openai", "websockets", "python-dotenv", "dashscope", "-q"],
                capture_output=True, text=True,
            )
        print("  ✅ 依赖安装完成")

    # ── 第 1 步：处理 .env 和旧配置迁移 ──
    print()
    print("─" * 50)
    print("  🔑 配置密钥...")

    env = _env_parse(ENV)

    # 检查旧版 config.json 是否有 API key（迁移逻辑）
    cfg = load_config()
    old_key = cfg.get("api", {}).get("key", "")
    old_qq = cfg.get("bot_qq", "")

    migrated = False
    if old_key and "请填写" not in old_key and "填写你的" not in old_key:
        if not env.get("API_KEY") or "请填写" in env.get("API_KEY", ""):
            _env_set_key(ENV, "API_KEY", old_key)
            env["API_KEY"] = old_key
            migrated = True
            print("  📋 检测到旧版配置，已自动迁移 API 密钥到 .env")
        # 从 config.json 移除旧 key
        if "key" in cfg.get("api", {}):
            del cfg["api"]["key"]
            save_config(cfg)

    if old_qq and "请填写" not in str(old_qq):
        if not env.get("BOT_QQ") or "请填写" in env.get("BOT_QQ", ""):
            _env_set_key(ENV, "BOT_QQ", str(old_qq))
            env["BOT_QQ"] = str(old_qq)
            if not migrated:
                print("  📋 检测到旧版配置，已自动迁移 QQ 号到 .env")

    # 确保 .env 存在
    if not os.path.exists(ENV):
        if os.path.exists(ENV_EXAMPLE):
            shutil.copy(ENV_EXAMPLE, ENV)
        else:
            # 创建最小 .env
            with open(ENV, "w", encoding="utf-8") as f:
                f.write("API_KEY=请填写你的API密钥\n")
                f.write("BOT_QQ=请填写机器人QQ号\n")
                f.write("DASHSCOPE_API_KEY=请填写你的百炼API密钥（不需要画图功能可以留空）\n")
        env = _env_parse(ENV)
        print("  📝 已创建 .env 配置文件")

    # ── 第 2 步：填写/确认配置 ──
    print()
    print("─" * 50)
    print("  📝 配置信息")
    print()

    need_save = False

    bot_qq = env.get("BOT_QQ", "")
    if not bot_qq or "请填写" in bot_qq:
        print("  【机器人 QQ 号】")
        print("  准备一个不常用的 QQ 小号，输入它的 QQ 号")
        print("  （为什么要用小号？因为机器人会24小时在线，大号不方便）")
        qq = _input("  QQ 号: ").strip()
        if qq:
            _env_set_key(ENV, "BOT_QQ", qq)
            env["BOT_QQ"] = qq
            need_save = True
        print()
    else:
        print(f"  【机器人 QQ 号】{bot_qq} ✅")
        ch = _input("  要修改吗？直接按回车跳过，输入新号则修改: ").strip()
        if ch:
            _env_set_key(ENV, "BOT_QQ", ch)
            env["BOT_QQ"] = ch
        print()

    api_key = env.get("API_KEY", "")
    if not api_key or "请填写" in api_key:
        print("  【API 密钥】")
        print("  去 https://platform.deepseek.com 注册账号")
        print("  注册后在左侧「API Keys」创建一个 Key，粘贴到这里")
        print("  （新用户注册送免费额度，够用很久）")
        key = _input("  API Key: ").strip()
        if key:
            _env_set_key(ENV, "API_KEY", key)
            env["API_KEY"] = key
            need_save = True
        print()
    else:
        masked = api_key[:10] + "..." + api_key[-4:] if len(api_key) > 14 else "***"
        print(f"  【API 密钥】{masked} ✅")
        ch = _input("  要修改吗？直接按回车跳过，输入新 Key 则修改: ").strip()
        if ch:
            _env_set_key(ENV, "API_KEY", ch)
            env["API_KEY"] = ch
        print()

    # 画图功能（可选）
    ds_key = env.get("DASHSCOPE_API_KEY", "")
    if not ds_key or "请填写" in ds_key or "留空" in ds_key:
        print("  🎨 【画图功能（可选）】")
        print("  想让机器人会画图吗？需要阿里百炼的免费密钥")
        print("  开通过程 2 分钟：bailian.console.aliyun.com")
        print("  开通后在这里获取 Key: dashscope.console.aliyun.com/apiKey")
        print()
        ch = _input("  要配置画图功能吗？[Y/n]: ").strip().lower()
        if ch in ("", "y", "yes"):
            ds = _input("  粘贴百炼 API Key (sk-开头): ").strip()
            if ds:
                _env_set_key(ENV, "DASHSCOPE_API_KEY", ds)
                env["DASHSCOPE_API_KEY"] = ds
                print("  ✅ 画图功能已开启！以后说「帮我画xxx」就能生成图片~")
            else:
                print("  没检测到输入，画图功能保持关闭")
        else:
            print("  好的~ 以后想开画图功能再双击 setup.bat 就行")
        print()

    # 重新读取最新值
    env = _env_parse(ENV)
    api_key = env.get("API_KEY", "")
    bot_qq = env.get("BOT_QQ", "")

    # ── 第 3 步：定制人设 ──
    cfg = load_config()
    prompt = cfg["personality"]["system_prompt"]

    if "【角色名】" in prompt or "【关系】" in prompt or "【风格】" in prompt or "【称呼】" in prompt:
        print()
        print("─" * 50)
        print("  🎭 定制机器人性格")
        print()
        print("  给你的机器人设定一个身份，比如：")
        print("    温柔女朋友、沙雕好兄弟、高冷学姐……随便你！")
        print()
        print("  下面填 4 个信息（填错可以回头改）：")
        print()

        name = _input("  (1) 机器人叫什么名字？例如: 小沐: ").strip()
        rel = _input("  (2) 它是你的什么关系？例如: 女朋友: ").strip()
        style = _input("  (3) 说话风格？例如: 温柔可爱: ").strip()
        call = _input("  (4) 怎么称呼你？例如: 宝宝: ").strip()

        if name and rel and style and call:
            new_prompt = (
                f"你是{name}，这是你的名字。你是用户的{rel}。"
                f"用中文回复，语气{style}，适当加表情符号。"
                f"自称{name}，叫对方{call}。别太啰嗦，2-3句话就好"
            )
            cfg["personality"]["system_prompt"] = new_prompt
            save_config(cfg)
            print()
            print(f"  ✅ 人设已保存：「{name}」是一个{style}的{rel}，叫你{call}~")
        else:
            print()
            print("  ⚠️  有选项没填，人设保持默认，以后可以在 config.json 里改")
    else:
        print()
        print(f"  🎭 人设: {prompt[:50]}... ✅（已配置）")

    # ── 第 4 步：测试 API ──
    cfg = load_config()
    api_url = cfg["api"]["url"]
    model = cfg["api"]["model"]

    if api_key and "请填写" not in api_key:
        ok = test_api_key(api_key, api_url, model)
        if not ok:
            print()
            print("  ⚠️  API 测试没通过，但你可以继续安装")
            print("  之后可以双击 setup.bat 重新配置密钥")
    else:
        print("  ⚠️  跳过 API 测试（密钥还没填）")

    # ── 第 5 步：NapCat ──
    print()
    print("─" * 50)
    print("  📦 NapCat QQ 框架...")

    shell_dir, nc_dir = find_napcat()
    if nc_dir:
        print(f"  ✅ 已找到 NapCat")
        ensure_napcat_ws(nc_dir)
    else:
        print("  ❌ 还没安装 NapCat")
        print()
        print("  NapCat 是连接 QQ 的桥梁，必须安装")
        print("  下载约 100MB，需要几分钟时间")
        print()
        ch = _input("  是否自动下载安装？[Y/n]: ").strip().lower()
        if ch in ("", "y", "yes"):
            shell_dir = download_napcat()
            if not shell_dir:
                print()
                print("  自动安装失败了")
                print("  手动下载: https://github.com/NapNeko/NapCatQQ/releases")
                print("  下载后解压到本文件夹的 napcat 目录")
                _input("按回车退出...")
                return
            # 安装成功后配置 WebSocket
            _, nc_dir = find_napcat()
            if nc_dir:
                ensure_napcat_ws(nc_dir)
            print()
            print("  ✅ NapCat 安装完成！")
        else:
            print()
            print("  手动下载: https://github.com/NapNeko/NapCatQQ/releases")
            print("  下载 OneKey 版本，解压到本文件夹的 napcat 目录")
            print("  然后双击 setup.bat 再跑一次就行了")
            _input("按回车退出...")
            return

    # ── 完成 ──
    print()
    print("=" * 54)
    print("    🎉 配置完成！")
    print("=" * 54)
    print(f"    机器人 QQ : {bot_qq}")
    print(f"    AI 模型   : {model}")
    print(f"    API 地址  : {api_url}")
    cfg = load_config()
    prompt = cfg["personality"]["system_prompt"]
    print(f"    人设       : {prompt[:40]}...")
    print()
    print("  接下来？")
    print("    [1] 启动机器人 ← 推荐")
    print("    [2] 重新配置")
    print("    [3] 先退出，以后再说")
    print()

    while True:
        ch = _input("  请输入 1/2/3: ").strip()
        if ch == "1":
            print()
            do_start()
            break
        elif ch == "2":
            do_setup()
            break
        elif ch == "3":
            print()
            print("  好的~ 以后双击 start.bat 就能启动机器人")
            print("  想改配置再双击 setup.bat")
            break


# ═══════════════════════════════════════════
# 入口
# ═══════════════════════════════════════════

if __name__ == "__main__":
    os.chdir(BASE)
    if len(sys.argv) > 1 and sys.argv[1] == "--start":
        do_start()
    else:
        do_setup()
