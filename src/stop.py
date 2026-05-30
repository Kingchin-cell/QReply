"""
QQ机器人 - 安全关闭工具
由 stop.bat 调用，精准关闭机器人进程
"""
import os
import sys
import signal

def _input(prompt=""):
    if prompt:
        print(prompt, end="", flush=True)
    return input()

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PID_FILE = os.path.join(BASE, "pid.txt")


def main():
    os.chdir(BASE)

    if not os.path.exists(PID_FILE):
        print("[提示] 没有找到运行记录，机器人可能没在跑")
        print()
        print("实在关不掉的话：")
        print("  1. 关掉标题带「QQ机器人-AI」的黑窗口")
        print("  2. 关掉 QQ 登录窗口")
        _input("按回车退出...")
        return

    try:
        with open(PID_FILE, "r") as f:
            pid = int(f.read().strip())
    except Exception:
        print("[错误] 无法读取 PID 文件")
        print("请手动关掉黑窗口")
        _input("按回车退出...")
        return

    print(f"机器人 PID: {pid}")

    try:
        os.kill(pid, signal.SIGTERM)
        print("[OK] 机器人已关闭！")
        os.remove(PID_FILE)
    except OSError:
        print("[提示] 机器人进程已经自己退出了")
        try:
            os.remove(PID_FILE)
        except Exception:
            pass
    except Exception as e:
        print(f"[警告] 无法关闭: {e}")
        print("请手动关掉标题带「QQ机器人-AI」的窗口")

    print()
    print("提示：NapCat QQ 窗口请自己点右上角 X 关掉")
    _input("按回车退出...")


if __name__ == "__main__":
    main()
