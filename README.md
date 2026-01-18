# Telegram 双向通信 Webhook 服务

## 功能
通过 Telegram 手机端发送指令控制本地的 Claude Code。

## 支持的命令

| 命令 | 效果 |
|------|------|
| `/continue` | 让 Claude 继续执行 |
| `/status` | 查看当前状态 |
| `/abort` | 终止当前任务 |
| `/fix 问题描述` | 告诉 Claude 要修复什么 |
| `/help` | 显示帮助信息 |

---

## 部署步骤

### 步骤 1：在本地测试（可选）

```bash
cd telegram-webhook
pip3 install -r requirements.txt
python3 app.py
```

### 步骤 2：部署到 Render

1. 访问 [render.com](https://render.com) 并注册/登录
2. 点击 "New" → "Web Service"
3. 选择 "Build and deploy from a Git repository" 或 "Deploy an existing image"
4. 如果没有 Git 仓库，可以：
   - 在 GitHub 创建新仓库
   - 将 `telegram-webhook` 文件夹推送上去
   - 或者使用 Render 的手动部署

5. 配置环境变量：
   - `TELEGRAM_BOT_TOKEN`: 你的 Bot Token
   - `TELEGRAM_CHAT_ID`: 你的 Chat ID
   - `SIGNAL_SERVER_URL`: `http://你的公网IP:8765`（如果需要远程控制）

### 步骤 3：配置 Telegram Webhook

部署成功后，获取 Render 给的 URL（如 `https://your-app.onrender.com`），然后运行：

```bash
curl "https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook?url=https://your-app.onrender.com/webhook"
```

### 步骤 4：启动本地信号服务器

在本地运行信号服务器（用于接收远程指令）：

```bash
python3 signal_server.py --port 8765
```

---

## 架构说明

```
┌─────────────┐     ┌──────────────┐     ┌───────────────┐
│  Telegram   │────▶│  Render      │────▶│  本地信号服务  │
│  手机 App   │     │  Webhook     │     │  :8765        │
└─────────────┘     └──────────────┘     └───────────────┘
                                                │
                                                ▼
                                         显示在终端
                                         用户手动操作
```

---

## 简化方案（不需要公网 IP）

如果你没有公网 IP，可以使用 **仅通知模式**：

1. Webhook 部署到 Render
2. 收到命令后，Webhook 直接通过 Telegram 回复提示
3. 你在终端手动操作

这种方式不需要本地运行信号服务器，但需要你手动在终端操作。
