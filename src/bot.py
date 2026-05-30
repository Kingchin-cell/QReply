"""
QQ机器人 - AI 聊天核心 + 画图
负责：连接 NapCat → 接收 QQ 消息 → 调用 AI 回复 / 百炼画图
"""
import asyncio
import atexit
import base64
import json
import os
import re
import signal
import socket
import sys
import time
import urllib.request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(BASE)

# ── 日志 ──
from logger import setup_logger

log = setup_logger()

# ── 端口锁（防止重复启动） ──
LOCK_PORT = 23456
_lock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
_lock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    _lock.bind(("127.0.0.1", LOCK_PORT))
    _lock.listen(1)
except OSError:
    log.error("机器人已经在运行了！先关掉再启动")
    sys.exit(1)

# ── PID 文件 ──
PID_FILE = os.path.join(BASE, "pid.txt")
with open(PID_FILE, "w") as f:
    f.write(str(os.getpid()))


def _cleanup():
    try:
        os.remove(PID_FILE)
    except Exception:
        pass


atexit.register(_cleanup)


def _on_exit(signum, frame):
    _cleanup()
    log.info("机器人已关闭")
    sys.exit(0)


signal.signal(signal.SIGINT, _on_exit)
signal.signal(signal.SIGTERM, _on_exit)

# ── 加载配置 ──

ENV_FILE = os.path.join(BASE, ".env")
env = {}
if os.path.exists(ENV_FILE):
    with open(ENV_FILE, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip('"').strip("'")

API_KEY = env.get("API_KEY", "")
BOT_QQ = env.get("BOT_QQ", "")

if not API_KEY or "请填写" in API_KEY:
    log.error("还没配置 API 密钥！请双击 setup.bat 先配置一下~")
    _cleanup()
    sys.exit(1)

if not BOT_QQ or "请填写" in BOT_QQ:
    log.error("还没配置机器人 QQ 号！请双击 setup.bat 先配置一下~")
    _cleanup()
    sys.exit(1)

CFG_FILE = os.path.join(BASE, "config.json")
with open(CFG_FILE, "r", encoding="utf-8") as f:
    cfg = json.load(f)

API_URL = cfg["api"]["url"]
API_MODEL = cfg["api"]["model"]
SYSTEM_PROMPT = cfg["personality"]["system_prompt"]
TEMPERATURE = cfg["personality"].get("temperature", 0.9)
MAX_TOKENS = cfg["personality"].get("max_tokens", 200)
MAX_HISTORY = cfg.get("chat", {}).get("max_history", 20)
WS_URL = "ws://127.0.0.1:3001"

# ── 画图配置 ──
IMG_CFG = cfg.get("image", {})
IMG_ENABLED = IMG_CFG.get("enabled", True)
IMG_MODEL = IMG_CFG.get("model", "wanx2.1-t2i-turbo")
IMG_SIZE = IMG_CFG.get("size", "1024*1024")
IMG_KEYWORDS = IMG_CFG.get("keywords", ["画", "画图", "画一张", "帮我画", "生成图片", "画个"])
IMG_DIR = os.path.join(BASE, "images")
DASHSCOPE_KEY = env.get("DASHSCOPE_API_KEY", "")

# ── OpenAI 客户端 ──
from openai import OpenAI

ai = OpenAI(api_key=API_KEY, base_url=API_URL)

# 每个用户的对话历史
chat_histories = {}

# ── 画图模块 ──


def _img_keyword_hit(text: str) -> bool:
    if not IMG_ENABLED:
        return False
    if not DASHSCOPE_KEY or "请填写" in DASHSCOPE_KEY:
        return False
    for kw in IMG_KEYWORDS:
        if kw in text:
            return True
    return False


def _extract_prompt(text: str) -> str:
    """从消息中提取画图描述：去掉触发关键词，剩下的就是提示词"""
    prompt = text
    for kw in sorted(IMG_KEYWORDS, key=len, reverse=True):
        prompt = prompt.replace(kw, "", 1)
        break  # 只去掉第一个命中的关键词
    prompt = prompt.strip().strip("，。！？,.!? ")
    # 如果去掉关键词后啥也不剩，说明用户只发了"画图"
    if not prompt or len(prompt) < 2:
        prompt = "一只可爱的猫咪在窗边看夕阳，唯美风格"
    return prompt


def _image_to_base64(filepath: str) -> str:
    with open(filepath, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")


async def _generate_image(prompt: str) -> tuple[str | None, str | None]:
    """调用百炼生成图片，返回 (本地文件路径, 错误消息)"""
    import dashscope
    from dashscope import ImageSynthesis

    dashscope.api_key = DASHSCOPE_KEY

    try:
        rsp = await asyncio.to_thread(
            ImageSynthesis.async_call,
            model=IMG_MODEL,
            prompt=prompt,
            n=1,
            size=IMG_SIZE,
        )
    except Exception as e:
        log.error(f"提交画图任务失败: {e}")
        return None, f"画图服务好像出问题了，等一下再试试吧~"

    if rsp.status_code != 200:
        code = getattr(rsp, "code", "unknown")
        msg = getattr(rsp, "message", str(rsp))
        log.error(f"画图 API 返回错误: code={code} msg={msg}")
        if "InvalidApiKey" in str(code) or "Unauthorized" in str(msg):
            return None, "画图的密钥不对，帮我检查一下百炼的 API Key 吧"
        if "quota" in str(msg).lower():
            return None, "这个月画图额度用完了，等充值了再帮你画~"
        return None, f"画图失败了（{msg}），换个描述试试？"

    task_id = rsp.output.task_id
    log.info(f"画图任务已提交: {task_id}")

    # 轮询等结果（最多等 120 秒）
    for i in range(60):
        await asyncio.sleep(2)
        try:
            result = await asyncio.to_thread(ImageSynthesis.fetch, task_id)
        except Exception as e:
            log.error(f"查询画图状态失败: {e}")
            continue

        status = result.output.task_status
        if status == "SUCCEEDED":
            results = result.output.results
            if results and len(results) > 0:
                url = results[0].get("url", "")
                if url:
                    # 下载到本地
                    os.makedirs(IMG_DIR, exist_ok=True)
                    filename = f"img_{int(time.time())}.png"
                    filepath = os.path.join(IMG_DIR, filename)
                    try:
                        urllib.request.urlretrieve(url, filepath)
                        log.info(f"图片已下载: {filepath}")
                        return filepath, None
                    except Exception as e:
                        log.error(f"下载图片失败: {e}")
                        return None, "图片生成好了但下载失败，再试一次吧~"
                return None, "画好了但没拿到图，再试一次吧~"
            return None, "画好了但结果为空，换个描述试试？"

        elif status == "FAILED":
            err = getattr(result.output, "message", "未知错误")
            log.error(f"画图失败: {err}")
            return None, f"这张画不出来了（{err}），换个描述试试？"

        # PENDING / RUNNING → 继续等
        if i == 0:
            log.info("画图中...")
        if i > 0 and i % 5 == 0:
            log.info(f"还在画... ({i*2}秒)")

    return None, "画图超时了，可能服务器比较忙，等一下再试试~"


async def _handle_image_request(ws, uid: str, nick: str, text: str):
    """处理画图请求：提取提示词 → 生成 → 发送"""
    prompt = _extract_prompt(text)
    log.info(f"[{nick}] 请求画图: {prompt[:60]}")

    # 先发一条"正在画"的消息
    await _send_text(ws, uid, f"我来画~「{prompt[:20]}...」稍等一下哦！")

    filepath, error = await _generate_image(prompt)

    if error:
        await _send_text(ws, uid, error)
        return

    if not filepath:
        return

    # 发图片
    b64 = await asyncio.to_thread(_image_to_base64, filepath)
    cq_image = f"[CQ:image,file=base64://{b64}]"
    await ws.send(
        json.dumps({
            "action": "send_private_msg",
            "params": {"user_id": uid, "message": cq_image},
        })
    )
    await asyncio.sleep(0.5)
    await _send_text(ws, uid, f"画好啦~ 这就是「{prompt[:30]}」的样子！")

    # 清理旧图片（保留最近20张）
    try:
        files = sorted(
            [f for f in os.listdir(IMG_DIR) if f.endswith(".png")],
            key=lambda x: os.path.getmtime(os.path.join(IMG_DIR, x)),
        )
        for old in files[:-20]:
            os.remove(os.path.join(IMG_DIR, old))
    except Exception:
        pass


async def _send_text(ws, uid: str, text: str):
    """发送纯文本消息"""
    await ws.send(
        json.dumps({
            "action": "send_private_msg",
            "params": {"user_id": uid, "message": text},
        })
    )


# ── AI 聊天 ──


def _sync_ai_call(uid: str, text: str) -> str:
    """同步调用 AI（在线程池中执行）"""
    if uid not in chat_histories:
        chat_histories[uid] = [{"role": "system", "content": SYSTEM_PROMPT}]

    chat_histories[uid].append({"role": "user", "content": text})

    max_msgs = MAX_HISTORY * 2 + 1
    if len(chat_histories[uid]) > max_msgs:
        chat_histories[uid] = [chat_histories[uid][0]] + chat_histories[uid][-(max_msgs - 1):]

    try:
        r = ai.chat.completions.create(
            model=API_MODEL,
            messages=chat_histories[uid],
            temperature=TEMPERATURE,
            max_tokens=MAX_TOKENS,
        )
        reply = r.choices[0].message.content
        if reply is None:
            reply = "欸，我刚才走神了，再说一遍嘛~"
        chat_histories[uid].append({"role": "assistant", "content": reply})
        return reply
    except Exception as e:
        msg = str(e).lower()
        if "401" in msg or "unauthorized" in msg:
            log.error("API 密钥无效！")
            return "唔…好像密钥过期了，帮我重新设置一下吧"
        elif "429" in msg or "quota" in msg:
            log.error("API 额度耗尽")
            return "我今天太累了，让我休息一下好不好~（额度用完啦，去充值吧）"
        elif "timeout" in msg or "connect" in msg:
            log.error("API 连接超时")
            return "信号不太好欸，等一下再找我好不好~"
        else:
            log.error(f"AI 调用失败: {e}")
            return "刚刚信号不好，再说一次嘛~"


async def get_reply(uid: str, text: str) -> str:
    try:
        return await asyncio.to_thread(_sync_ai_call, uid, text)
    except Exception as e:
        log.error(f"异步调用异常: {e}")
        return "等一下哦，我反应有点慢~"


def split_reply(reply: str) -> list[str]:
    """把长回复拆成短消息发送"""
    parts = [
        p.strip()
        for p in re.split(r"(?<=[。！？\n])", reply)
        if p.strip() and len(p.strip()) > 2
    ]
    if len(parts) > 3:
        parts = parts[:2] + ["".join(parts[2:])]
    if not parts:
        parts = [reply]
    return parts


# ── 主循环 ──


async def main():
    log.info(f"QQ 机器人启动中... (QQ:{BOT_QQ})")
    log.info(f"   AI 模型: {API_MODEL}")
    log.info(f"   人设: {SYSTEM_PROMPT[:40]}...")
    if IMG_ENABLED and DASHSCOPE_KEY and "请填写" not in DASHSCOPE_KEY:
        log.info(f"   画图: 已启用 ({IMG_MODEL})")
    else:
        log.info("   画图: 未启用（没配置百炼密钥，跳过画图功能也不影响聊天）")

    while True:
        try:
            async with websockets.connect(WS_URL, ping_interval=30) as ws:
                log.info("已连接到 NapCat，等待消息...")
                async for raw in ws:
                    try:
                        msg = json.loads(raw)
                    except json.JSONDecodeError:
                        continue

                    if msg.get("post_type") != "message":
                        continue
                    if msg.get("message_type") != "private":
                        continue

                    uid = str(msg.get("user_id", ""))
                    raw_text = msg.get("raw_message", "").strip()
                    text = re.sub(r"\[CQ:[^\]]*\]", "", raw_text).strip()

                    if not raw_text:
                        continue

                    nick = msg.get("sender", {}).get("nickname", "用户")
                    log.info(f"[{nick}({uid})]: {text[:50]}")

                    # ── 路由：画图 or 聊天 ──
                    if _img_keyword_hit(text):
                        await _handle_image_request(ws, uid, nick, text)
                        continue

                    # 普通聊天
                    reply = await get_reply(uid, text)

                    parts = split_reply(reply)
                    for i, p in enumerate(parts):
                        await _send_text(ws, uid, p)
                        if i < len(parts) - 1:
                            await asyncio.sleep(1.5)

                    log.info(f"  → 已回复 ({len(parts)}条)")

        except websockets.exceptions.ConnectionClosed:
            log.warning("NapCat 连接断开，5秒后重连...")
        except Exception as e:
            log.error(f"连接异常: {e}，5秒后重连...")

        await asyncio.sleep(5)


if __name__ == "__main__":
    import websockets

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        log.info("收到退出信号，正在关闭...")
    finally:
        _cleanup()
