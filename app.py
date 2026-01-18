"""
Telegram Webhook 服务 - Claude Code 远程控制
接收 Telegram 消息，转换为本地信号文件
"""

import os
import json
import hmac
import hashlib
from datetime import datetime
from flask import Flask, request, jsonify
import requests

app = Flask(__name__)

# 配置 - 从环境变量读取
BOT_TOKEN = os.environ.get('TELEGRAM_BOT_TOKEN', '')
AUTHORIZED_CHAT_ID = os.environ.get('TELEGRAM_CHAT_ID', '')
SIGNAL_SERVER_URL = os.environ.get('SIGNAL_SERVER_URL', '')  # 本地信号服务器 URL（可选）

# 支持的命令
COMMANDS = {
    '/continue': '继续执行当前任务',
    '/status': '查看当前状态',
    '/abort': '终止当前任务',
    '/fix': '告诉 Claude 要修复的问题',
    '/help': '显示帮助信息'
}

def send_telegram_message(chat_id: str, text: str):
    """发送 Telegram 消息"""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        'chat_id': chat_id,
        'text': text,
        'parse_mode': 'Markdown'
    }
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print(f"发送消息失败: {e}")

def create_signal_file(signal_type: str, content: str = ''):
    """创建信号文件（通过本地服务器）"""
    if SIGNAL_SERVER_URL:
        try:
            requests.post(
                f"{SIGNAL_SERVER_URL}/signal",
                json={'type': signal_type, 'content': content},
                timeout=10
            )
            return True
        except Exception as e:
            print(f"发送信号失败: {e}")
            return False
    return False

@app.route('/health', methods=['GET'])
def health():
    """健康检查"""
    return jsonify({'status': 'ok', 'timestamp': datetime.now().isoformat()})

@app.route('/webhook', methods=['POST'])
def webhook():
    """处理 Telegram Webhook"""
    try:
        data = request.get_json()
        
        # 解析消息
        message = data.get('message', {})
        chat_id = str(message.get('chat', {}).get('id', ''))
        text = message.get('text', '').strip()
        user_name = message.get('from', {}).get('first_name', 'User')
        
        # 验证用户
        if AUTHORIZED_CHAT_ID and chat_id != AUTHORIZED_CHAT_ID:
            send_telegram_message(chat_id, "❌ 未授权的用户")
            return jsonify({'status': 'unauthorized'})
        
        # 解析命令
        if text.startswith('/'):
            parts = text.split(' ', 1)
            command = parts[0].lower()
            args = parts[1] if len(parts) > 1 else ''
            
            if command == '/help':
                help_text = "*Claude Code 远程控制命令*\n\n"
                for cmd, desc in COMMANDS.items():
                    help_text += f"`{cmd}` - {desc}\n"
                send_telegram_message(chat_id, help_text)
                
            elif command == '/continue':
                if create_signal_file('continue'):
                    send_telegram_message(chat_id, "✅ 已发送继续指令")
                else:
                    send_telegram_message(chat_id, "⚠️ 信号服务未连接，请检查本地服务")
                    
            elif command == '/status':
                if create_signal_file('status'):
                    send_telegram_message(chat_id, "📊 正在获取状态...")
                else:
                    send_telegram_message(chat_id, "⚠️ 信号服务未连接")
                    
            elif command == '/abort':
                if create_signal_file('abort'):
                    send_telegram_message(chat_id, "🛑 已发送终止指令")
                else:
                    send_telegram_message(chat_id, "⚠️ 信号服务未连接")
                    
            elif command == '/fix':
                if args:
                    if create_signal_file('fix', args):
                        send_telegram_message(chat_id, f"🔧 已记录修复请求:\n{args}")
                    else:
                        send_telegram_message(chat_id, "⚠️ 信号服务未连接")
                else:
                    send_telegram_message(chat_id, "❓ 请提供问题描述，例如:\n`/fix 登录按钮点击无响应`")
            else:
                send_telegram_message(chat_id, f"❓ 未知命令: {command}\n发送 /help 查看可用命令")
        else:
            # 非命令消息，作为普通输入
            if create_signal_file('input', text):
                send_telegram_message(chat_id, f"📝 已发送输入: {text[:50]}...")
            else:
                send_telegram_message(chat_id, "💬 收到消息，但信号服务未连接\n请在终端直接操作")
        
        return jsonify({'status': 'ok'})
        
    except Exception as e:
        print(f"Webhook 处理错误: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
