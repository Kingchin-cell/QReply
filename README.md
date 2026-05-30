# QReply - QQ 智能回复机器人

用 QQ 小号 + DeepSeek AI 驱动的自动回复机器人，支持 AI 聊天和 AI 画图。

## 特性

- 💬 **AI 自动回复**：好友发消息，机器人用 DeepSeek 自动回复
- 🎭 **自定义人设**：女友、兄弟、猫娘……随便你设定
- 🎨 **AI 画图**：说「帮我画xxx」就能出图（阿里百炼）
- 🆓 **完全免费**：DeepSeek 新用户送额度，百炼 90 天免费
- 🪶 **轻量便携**：解压即用，不写注册表

## 快速开始

### 1. 准备工作

| 需要 | 怎么获取 |
|------|----------|
| Windows 电脑 | 需要一直开着 |
| QQ 小号 | 建议注册新号 |
| DeepSeek API Key | [platform.deepseek.com](https://platform.deepseek.com) 注册即送 |
| 阿里百炼 Key（可选） | [bailian.console.aliyun.com](https://bailian.console.aliyun.com) 画图用 |

### 2. 安装

```
双击「首次启动点我~.bat」→ 跟着提示填信息 → 扫码登录 → 完成！
```

### 3. 日常使用

| 操作 | 双击 |
|------|------|
| 启动 | `二次启动点我.bat` |
| 关闭 | `关闭程序点我.bat` |
| 改人设 | `改人设.bat` |

## 配置

打开 `config.json` 修改：

```json
{
  "personality": {
    "system_prompt": "你是小沐，你是用户的女朋友。用中文回复，语气温柔可爱...",
    "temperature": 0.9,
    "max_tokens": 200
  },
  "api": {
    "model": "deepseek-chat"
  },
  "image": {
    "enabled": true,
    "keywords": ["画", "帮我画", "画一张"]
  }
}
```

## 常见问题

- **没装 Python？** 双击 bat 会自动通过 winget 安装
- **下载慢？** NapCat 自动切换 GitHub/ghfast/ghproxy 三个源
- **不出图？** 检查 `.env` 里是否填了百炼 Key
- **连不上？** 检查杀毒软件是否拦截了 NapCat

## 技术栈

- [NapCat](https://github.com/NapNeko/NapCatQQ) — QQ 连接框架
- [DeepSeek](https://platform.deepseek.com) — AI 对话
- [阿里百炼](https://bailian.console.aliyun.com) — AI 画图
- Python 3.9+ · asyncio · websockets

## 许可

MIT License

---

> 💡 更多帮助请看 `使用说明.md`
