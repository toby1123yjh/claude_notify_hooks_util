#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.8"
# dependencies = [
#     "websockets",
#     "python-dotenv",
# ]
# ///

import os
import sys
import json
import gzip
import copy
import asyncio
import tempfile
from pathlib import Path
from dotenv import load_dotenv


async def speak(text: str):
    """
    火山引擎 TTS - 将文本转换为语音并播放
    
    使用火山引擎WebSocket接口进行语音合成，流式接收音频数据并播放
    
    Args:
        text: 要合成语音的文本
    """
    
    # 加载环境变量
    load_dotenv()
    
    # 获取配置参数
    app_id = os.getenv("VOLC_APP_ID")
    access_token = os.getenv("VOLC_ACCESS_TOKEN") 
    cluster = os.getenv("VOLC_CLUSTER")
    voice_type = os.getenv("VOLC_VOICE_TYPE")
    host = os.getenv("VOLC_TTS_HOST", "openspeech.bytedance.com")
    
    # 检查必要的配置
    if not all([app_id, access_token, cluster, voice_type]):
        print("错误：缺少必要的环境变量配置")
        print("请在 .env 文件中配置以下变量：")
        print("VOLC_APP_ID=your_app_id")
        print("VOLC_ACCESS_TOKEN=your_access_token") 
        print("VOLC_CLUSTER=your_cluster")
        print("VOLC_VOICE_TYPE=your_voice_type")
        return False
    
    # WebSocket API URL
    api_url = f"wss://{host}/api/v1/tts/ws_binary"
    
    # 默认消息头（参考demo实现）
    # version: b0001 (4 bits) + header size: b0001 (4 bits)  
    # message type: b0001 (Full client request) (4bits) + flags: b0000 (none) (4bits)
    # serialization: b0001 (JSON) (4 bits) + compression: b0001 (gzip) (4bits)
    # reserved: 0x00 (1 byte)
    default_header = bytearray(b'\x11\x10\x11\x00')
    
    # 构建请求JSON
    request_json = {
        "app": {
            "appid": app_id,
            "token": access_token,
            "cluster": cluster
        },
        "user": {
            "uid": "388808087185088"  # 固定用户ID
        },
        "audio": {
            "voice_type": voice_type,
            "encoding": "mp3",
            "speed_ratio": 1.0,
            "volume_ratio": 1.0,
            "pitch_ratio": 1.0,
        },
        "request": {
            "reqid": f"tts_{hash(text)}_{asyncio.get_event_loop().time()}",  # 生成唯一请求ID
            "text": text,
            "text_type": "plain",
            "operation": "submit"
        }
    }
    
    print(f"文本: {text}")
    print("正在合成并播放...")
    
    try:
        import websockets
        
        # 准备请求数据
        payload_bytes = str.encode(json.dumps(request_json))
        payload_bytes = gzip.compress(payload_bytes)
        
        full_client_request = bytearray(default_header)
        full_client_request.extend((len(payload_bytes)).to_bytes(4, 'big'))
        full_client_request.extend(payload_bytes)
        
        # 认证头
        headers = {"Authorization": f"Bearer; {access_token}"}
        
        # 创建临时文件保存音频
        with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as temp_file:
            temp_path = temp_file.name
            
            # 连接WebSocket并获取音频数据
            async with websockets.connect(api_url, additional_headers=headers, ping_interval=None) as ws:
                await ws.send(full_client_request)
                
                audio_complete = False
                while not audio_complete:
                    response = await ws.recv()
                    audio_complete = await _parse_and_save_response(response, temp_file)
            
            # 播放音频文件
            await _play_audio_file(temp_path)
            
            # 清理临时文件
            try:
                os.unlink(temp_path)
            except:
                pass
        
        print("播放完成！")
        return True
        
    except ImportError:
        print("错误：缺少依赖包")
        print("此脚本使用 UV 自动安装依赖")
        print("请确保已安装 UV: https://docs.astral.sh/uv/")
        return False
    except Exception as e:
        print(f"错误：{e}")
        return False


async def _parse_and_save_response(response_bytes, file_handle):
    """
    解析WebSocket响应并保存音频数据
    
    Args:
        response_bytes: WebSocket响应的二进制数据
        file_handle: 用于保存音频的文件句柄
        
    Returns:
        bool: 如果音频传输完成返回True，否则返回False
    """
    
    # 解析响应头（参考demo实现）
    message_type = response_bytes[1] >> 4
    message_type_specific_flags = response_bytes[1] & 0x0f
    message_compression = response_bytes[2] & 0x0f
    header_size = response_bytes[0] & 0x0f
    
    payload = response_bytes[header_size * 4:]
    
    if message_type == 0xb:  # audio-only server response
        if message_type_specific_flags == 0:  # ACK response
            return False
        else:
            # 提取音频数据
            sequence_number = int.from_bytes(payload[:4], "big", signed=True)
            payload_size = int.from_bytes(payload[4:8], "big", signed=False)
            audio_data = payload[8:]
            
            # 保存音频数据
            file_handle.write(audio_data)
            
            # 如果序列号为负，表示传输完成
            return sequence_number < 0
            
    elif message_type == 0xf:  # error message
        # 解析错误信息
        error_msg = payload[8:]
        if message_compression == 1:
            error_msg = gzip.decompress(error_msg)
        error_msg = str(error_msg, "utf-8")
        print(f"服务器错误: {error_msg}")
        return True
        
    return False


async def _play_audio_file(file_path):
    """
    播放音频文件 - 使用系统播放器
    
    Args:
        file_path: 音频文件路径
    """
    import subprocess
    import platform
    import os
    
    # 检查文件是否存在且有内容
    if not os.path.exists(file_path):
        print(f"音频文件不存在: {file_path}")
        return
        
    file_size = os.path.getsize(file_path)
    print(f"音频文件: {file_path} (大小: {file_size} 字节)")
    
    if file_size == 0:
        print(f"音频文件为空")
        return
    
    system = platform.system()
    try:
        if system == "Windows":
            # Windows: 尝试多种播放方式
            print("正在播放音频...")
            
            # 方式1: 使用PowerShell + Windows Media Format SDK播放MP3
            try:
                ps_script = f'''
Add-Type -AssemblyName presentationCore
$mediaPlayer = New-Object system.windows.media.mediaplayer
$mediaPlayer.open([uri]"{file_path}")
$mediaPlayer.Play()
Start-Sleep -s 5
$mediaPlayer.Stop()
$mediaPlayer.Close()
'''
                result = subprocess.run(['powershell', '-Command', ps_script], 
                                      capture_output=True, text=True, timeout=15)
                if result.returncode == 0:
                    print("PowerShell MediaPlayer播放成功")
                    return
                else:
                    print(f"PowerShell MediaPlayer播放失败: {result.stderr}")
            except subprocess.TimeoutExpired:
                print("PowerShell播放超时")
            except Exception as e:
                print(f"PowerShell播放错误: {e}")
            
            # 方式2: 使用Windows Media Player命令行
            try:
                # 尝试多个可能的wmplayer.exe位置
                wmp_paths = [
                    "C:\\Program Files\\Windows Media Player\\wmplayer.exe",
                    "C:\\Program Files (x86)\\Windows Media Player\\wmplayer.exe"
                ]
                
                for wmp_path in wmp_paths:
                    if os.path.exists(wmp_path):
                        cmd = [wmp_path, file_path, "/close"]
                        subprocess.run(cmd, timeout=10)
                        print("Windows Media Player播放完成")
                        return
                        
                print("未找到Windows Media Player")
            except Exception as e:
                print(f"Windows Media Player播放失败: {e}")
            
            # 方式3: 使用默认关联程序（非阻塞）
            try:
                os.startfile(file_path)
                await asyncio.sleep(5)  # 等待播放
                print("默认程序播放完成")
                return
            except Exception as e:
                print(f"默认程序播放失败: {e}")
                
        elif system == "Darwin":  # macOS
            subprocess.run(["afplay", file_path])
            print("macOS播放完成")
        else:  # Linux
            # 尝试常见的Linux音频播放器
            for player in ["mpg123", "mpv", "vlc", "mplayer"]:
                try:
                    subprocess.run([player, file_path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
                    print(f"{player}播放完成")
                    break
                except (subprocess.CalledProcessError, FileNotFoundError):
                    continue
            else:
                print(f"未找到可用的音频播放器")
                
    except Exception as e:
        print(f"播放音频时出错: {e}")
    
    print(f"音频文件已保存至: {file_path}")
    print(f"您可以手动双击播放该文件")


async def main():
    """
    火山引擎 TTS 脚本主函数
    
    支持命令行调用：
    - ./byte_tts.py                    # 使用默认文本
    - ./byte_tts.py "你的自定义文本"    # 使用指定文本
    """
    
    print("火山引擎 TTS")
    print("=" * 20)
    
    # 获取命令行参数或使用默认文本
    if len(sys.argv) > 1:
        text = " ".join(sys.argv[1:])
    else:
        text = "你好，这是火山引擎语音合成服务测试"
    
    # 执行语音合成
    success = await speak(text)
    
    # 设置退出码
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    asyncio.run(main())
