"""
本地信号服务器 - 接收远程指令并创建信号文件
在本地运行，配合 Telegram Webhook 使用
"""

import os
import json
import threading
import time
from datetime import datetime
from pathlib import Path
from flask import Flask, request, jsonify
from http.server import HTTPServer, BaseHTTPRequestHandler
import subprocess

app = Flask(__name__)

# 信号文件目录
SIGNAL_DIR = Path.home() / '.claude' / 'signals'
SIGNAL_DIR.mkdir(parents=True, exist_ok=True)

# Claude Code 项目目录（自动检测）
PROJECT_DIR = os.getcwd()

def get_active_claude_session():
    """尝试获取活跃的 Claude Code 会话信息"""
    try:
        # 检查是否有 claude 进程在运行
        result = subprocess.run(
            ['pgrep', '-f', 'claude'],
            capture_output=True,
            text=True
        )
        return result.returncode == 0
    except:
        return False

def write_signal(signal_type: str, content: str = ''):
    """写入信号文件"""
    signal_file = SIGNAL_DIR / f"{signal_type}.signal"
    data = {
        'type': signal_type,
        'content': content,
        'timestamp': datetime.now().isoformat(),
        'project_dir': PROJECT_DIR
    }
    with open(signal_file, 'w') as f:
        json.dump(data, f, indent=2)
    print(f"[{datetime.now().strftime('%H:%M:%S')}] 信号已写入: {signal_type}")
    return True

def clear_signal(signal_type: str):
    """清除信号文件"""
    signal_file = SIGNAL_DIR / f"{signal_type}.signal"
    if signal_file.exists():
        signal_file.unlink()

def read_signal(signal_type: str):
    """读取信号文件"""
    signal_file = SIGNAL_DIR / f"{signal_type}.signal"
    if signal_file.exists():
        with open(signal_file, 'r') as f:
            return json.load(f)
    return None

@app.route('/signal', methods=['POST'])
def receive_signal():
    """接收信号"""
    try:
        data = request.get_json()
        signal_type = data.get('type', '')
        content = data.get('content', '')
        
        if signal_type:
            write_signal(signal_type, content)
            return jsonify({'status': 'ok', 'signal': signal_type})
        else:
            return jsonify({'status': 'error', 'message': 'Missing signal type'}), 400
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/status', methods=['GET'])
def get_status():
    """获取状态"""
    claude_running = get_active_claude_session()
    signals = []
    for f in SIGNAL_DIR.glob('*.signal'):
        signals.append(f.stem)
    
    return jsonify({
        'status': 'ok',
        'claude_running': claude_running,
        'project_dir': PROJECT_DIR,
        'pending_signals': signals,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/clear/<signal_type>', methods=['POST'])
def clear(signal_type):
    """清除信号"""
    clear_signal(signal_type)
    return jsonify({'status': 'ok', 'cleared': signal_type})

def signal_watcher():
    """监控信号并提示用户"""
    print(f"""
╔═══════════════════════════════════════════════════════════════╗
║         Claude Code 信号监控服务已启动                          ║
╚═══════════════════════════════════════════════════════════════╝

监控目录: {SIGNAL_DIR}
项目目录: {PROJECT_DIR}

等待 Telegram 指令...
""")
    
    while True:
        try:
            for signal_file in SIGNAL_DIR.glob('*.signal'):
                signal_type = signal_file.stem
                data = read_signal(signal_type)
                
                if data:
                    print(f"\n{'='*50}")
                    print(f"📨 收到信号: {signal_type.upper()}")
                    print(f"   时间: {data.get('timestamp', 'N/A')}")
                    if data.get('content'):
                        print(f"   内容: {data.get('content')}")
                    print(f"{'='*50}")
                    
                    # 处理信号
                    if signal_type == 'continue':
                        print("\n💡 请在 Claude Code 终端中按回车键继续...")
                    elif signal_type == 'abort':
                        print("\n💡 请在 Claude Code 终端中按 Ctrl+C 终止...")
                    elif signal_type == 'fix':
                        print(f"\n💡 请在 Claude Code 中告诉 Claude 修复问题:")
                        print(f"   {data.get('content', '')}")
                    
                    # 清除已处理的信号
                    clear_signal(signal_type)
            
            time.sleep(2)
        except KeyboardInterrupt:
            print("\n服务已停止")
            break
        except Exception as e:
            print(f"监控错误: {e}")
            time.sleep(5)

if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8765, help='服务端口')
    parser.add_argument('--watch-only', action='store_true', help='仅监控模式（不启动服务器）')
    args = parser.parse_args()
    
    if args.watch_only:
        signal_watcher()
    else:
        # 启动信号监控线程
        watcher_thread = threading.Thread(target=signal_watcher, daemon=True)
        watcher_thread.start()
        
        # 启动 HTTP 服务器
        print(f"信号服务器启动在端口 {args.port}")
        app.run(host='127.0.0.1', port=args.port, debug=False, use_reloader=False)
