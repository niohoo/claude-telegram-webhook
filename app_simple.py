"""
简化版 Telegram Webhook 服务
不需要公网 IP，通过写入文件到 iCloud/Dropbox 同步
"""

import os
import json
from datetime import datetime
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

# 配置
BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '')
AUTHORIZED_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID', '')

# 命令说明
COMMANDS = {
    '/continue': '继续执行当前任务',
    '/status': '查看当前状态',
    '/abort': '终止当前任务',
    '/fix': '告诉 Claude 要修复的问题',
    '/help': '显示帮助信息'
}

def send_message(chat_id: str, text: str):
    """发送 Telegram 消息"""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    try:
        requests.post(url, json={
            'chat_id': chat_id,
            'text': text,
            'parse_mode': 'Markdown'
        }, timeout=10)
    except Exception as e:
        print(f"发送失败: {e}")

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'ok'})

@app.route('/webhook', methods=['POST'])
def webhook():
    try:
        data = request.get_json()
        message = data.get('message', {})
        chat_id = str(message.get('chat', {}).get('id', ''))
        text = message.get('text', '').strip()
        
        # 验证用户
        if AUTHORIZED_CHAT_ID and chat_id != AUTHORIZED_CHAT_ID:
            send_message(chat_id, "❌ 未授权")
            return jsonify({'status': 'unauthorized'})
        
        # 处理命令
        if text.startswith('/'):
            parts = text.split(' ', 1)
            cmd = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ''
            
            if cmd == '/help':
                help_text = "*Claude Code 远程控制*\n\n"
                for c, d in COMMANDS.items():
                    help_text += f"`{c}` - {d}\n"
                help_text += "\n_提示: 收到指令后请在终端操作_"
                send_message(chat_id, help_text)
                
            elif cmd == '/continue':
                send_message(chat_id, """✅ *继续指令已收到*

请在 Claude Code 终端中：
1. 按 `Enter` 键继续
2. 或输入新指令

_如果 Claude 在等待确认，直接按 Enter_""")
                
            elif cmd == '/status':
                send_message(chat_id, """📊 *状态查询*

请在终端运行以下命令查看状态：
```
ps aux | grep claude
```

或查看 Claude Code 终端窗口""")
                
            elif cmd == '/abort':
                send_message(chat_id, """🛑 *终止指令已收到*

请在 Claude Code 终端中：
1. 按 `Ctrl + C` 终止当前任务
2. 或输入 `/quit` 退出 Claude Code""")
                
            elif cmd == '/fix':
                if args:
                    send_message(chat_id, f"""🔧 *修复请求已记录*

问题: `{args}`

请在 Claude Code 终端中输入:
```
请修复以下问题: {args}
```""")
                else:
                    send_message(chat_id, "❓ 请提供问题描述\n例如: `/fix 登录按钮无响应`")
            else:
                send_message(chat_id, f"❓ 未知命令: {cmd}\n发送 /help 查看帮助")
        else:
            # 普通消息
            send_message(chat_id, f"""📝 *收到消息*

```
{text[:200]}
```

请在 Claude Code 终端中输入此内容""")
        
        return jsonify({'status': 'ok'})
    except Exception as e:
        print(f"错误: {e}")
        return jsonify({'status': 'error'}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
