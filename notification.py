#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = [
#     "python-dotenv",
# ]
# ///

import argparse
import json
import os
import sys
import subprocess
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv is optional


def get_tts_script_path():
    """
    Determine which TTS script to use based on available API keys.
    Priority order: ElevenLabs > 火山引擎 > OpenAI > pyttsx3
    """
    # Get current script directory
    script_dir = Path(__file__).parent
    
    # Check for ElevenLabs API key (highest priority)
    if os.getenv('ELEVENLABS_API_KEY'):
        elevenlabs_script = script_dir / "elevenlabs_tts.py"
        if elevenlabs_script.exists():
            return str(elevenlabs_script)
    
    # Check for 火山引擎 TTS (second priority)
    volc_required_keys = ['VOLC_APP_ID', 'VOLC_ACCESS_TOKEN', 'VOLC_CLUSTER', 'VOLC_VOICE_TYPE']
    if all(os.getenv(key) for key in volc_required_keys):
        byte_tts_script = script_dir / "byte_tts.py"
        if byte_tts_script.exists():
            return str(byte_tts_script)
    
    # Check for OpenAI API key (third priority)
    if os.getenv('OPENAI_API_KEY'):
        openai_script = script_dir / "openai_tts.py"
        if openai_script.exists():
            return str(openai_script)
    
    # Fall back to pyttsx3 (no API key required)
    pyttsx3_script = script_dir / "pyttsx3_tts.py"
    if pyttsx3_script.exists():
        return str(pyttsx3_script)
    
    return None


def announce_notification(message="您的AI助手需要您的输入"):
    """使用TTS播报通知消息"""
    try:
        tts_script = get_tts_script_path()
        if not tts_script:
            print("没有可用的TTS服务")
            return False  # No TTS scripts available
        
        print(f"使用TTS服务: {Path(tts_script).name}")
        print(f"播报内容: {message}")
        
        # Call the TTS script with the notification message
        result = subprocess.run([
            "uv", "run", tts_script, message
        ], 
        timeout=15  # 增加超时时间
        )
        
        if result.returncode == 0:
            print("TTS播报完成")
            return True
        else:
            print(f"TTS播报失败，退出码: {result.returncode}")
            return False
        
    except subprocess.TimeoutExpired:
        print("TTS播报超时")
        return False
    except Exception as e:
        print(f"TTS播报错误: {e}")
        return False


def main():
    """简化的主函数 - 支持命令行测试和标准输入"""
    try:
        # Parse command line arguments
        parser = argparse.ArgumentParser(description='TTS通知工具')
        parser.add_argument('--notify', action='store_true', help='启用TTS通知')
        parser.add_argument('--test', type=str, help='测试TTS功能，播报指定文本')
        parser.add_argument('--list-tts', action='store_true', help='列出可用的TTS服务')
        args = parser.parse_args()
        
        # 列出可用TTS服务
        if args.list_tts:
            print("🎙️  可用的TTS服务:")
            script = get_tts_script_path()
            if script:
                print(f"当前选择: {Path(script).name}")
            else:
                print("没有可用的TTS服务")
                print("请配置相关API密钥")
            return
        
        # 测试TTS功能
        if args.test:
            print(f"🔊 测试TTS播报: {args.test}")
            success = announce_notification(args.test)
            if success:
                print("TTS播报成功")
            else:
                print("TTS播报失败")
            return
        
        # 处理标准输入（原有功能）
        if not sys.stdin.isatty():  # 有数据从stdin输入
            try:
                input_data = json.loads(sys.stdin.read())
                message = input_data.get('message', '您的AI助手需要您的输入')
                
                if args.notify:
                    announce_notification(message)
                    
            except json.JSONDecodeError:
                pass  # 忽略JSON解析错误
        
    except Exception:
        pass  # 静默处理所有错误

if __name__ == '__main__':
    main()