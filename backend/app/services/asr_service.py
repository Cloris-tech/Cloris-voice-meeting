"""
ASR 服务模块 - 百炼平台 Qwen-ASR Flash
"""
import os
import base64
import httpx
from typing import Optional
from pathlib import Path
from datetime import datetime
from app.config import settings


class ASRService:
    """语音识别服务"""
    
    def __init__(self):
        self.api_key = settings.DASHSCOPE_API_KEY
        self.base_url = settings.DASHSCOPE_BASE_URL
        self.model = settings.ASR_MODEL
        self.endpoint = f"{self.base_url}/chat/completions"
        
        # 延迟验证 API Key，只在实际调用时检查
        # if not self.api_key or self.api_key == "your_dashscope_api_key_here":
        #     raise ValueError("DASHSCOPE_API_KEY 未配置，请在 .env 文件中设置")
    
    def _clear_proxy_env(self):
        """清除代理环境变量"""
        proxy_vars = [
            'HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy',
            'ALL_PROXY', 'all_proxy', 'NO_PROXY', 'no_proxy'
        ]
        for var in proxy_vars:
            if var in os.environ:
                del os.environ[var]
    
    def _encode_audio_to_base64(self, audio_path: str) -> str:
        """
        将音频文件编码为 Base64 Data URL
        
        Args:
            audio_path: 音频文件路径
            
        Returns:
            Base64 编码的 Data URL
        """
        file_path = Path(audio_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"音频文件不存在: {audio_path}")
        
        # 获取文件大小（MB）
        file_size_mb = file_path.stat().st_size / (1024 * 1024)
        if file_size_mb > 7:  # Base64 会增加约 33%，原文件最好不超过 7MB
            raise ValueError(f"音频文件过大: {file_size_mb:.2f}MB，建议不超过 7MB")
        
        # 根据文件扩展名确定 MIME 类型
        mime_types = {
            '.webm': 'audio/webm',
            '.mp3': 'audio/mpeg',
            '.wav': 'audio/wav',
            '.m4a': 'audio/mp4',
            '.ogg': 'audio/ogg'
        }
        mime_type = mime_types.get(file_path.suffix.lower(), 'audio/webm')
        
        # 读取文件并编码
        audio_bytes = file_path.read_bytes()
        base64_str = base64.b64encode(audio_bytes).decode('utf-8')
        
        # 构造 Data URL
        data_url = f"data:{mime_type};base64,{base64_str}"
        
        return data_url
    
    async def transcribe(
        self,
        audio_path: str,
        language: str = "zh",
        enable_itn: bool = True
    ) -> dict:
        """
        语音识别
        
        Args:
            audio_path: 音频文件路径
            language: 语言代码（zh, en 等）
            enable_itn: 是否启用逆文本标准化
            
        Returns:
            识别结果字典，包含：
            - text: 识别的文本
            - usage: Token 使用情况
            - raw_response: 原始响应
        """
        # 验证 API Key
        if not self.api_key or self.api_key == "your_dashscope_api_key_here":
            raise ValueError("DASHSCOPE_API_KEY 未配置或无效，请在 .env 文件中设置有效的 API Key")
        
        print(f"[ASR DEBUG] 开始语音识别: {audio_path}")
        
        # 清除代理环境变量
        self._clear_proxy_env()
        print(f"[ASR DEBUG] 代理环境变量已清除")
        
        # 编码音频文件
        print(f"[ASR DEBUG] 开始编码音频文件")
        audio_data_url = self._encode_audio_to_base64(audio_path)
        print(f"[ASR DEBUG] 音频编码完成，Data URL 长度: {len(audio_data_url)}")
        
        # 构造请求
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "input_audio",
                            "input_audio": {
                                "data": audio_data_url
                            }
                        }
                    ]
                }
            ],
            "stream": False,
            "asr_options": {
                "language": language,
                "enable_itn": enable_itn
            }
        }
        
        # 发送请求（带重试）
        print(f"[ASR DEBUG] 准备发送请求到: {self.endpoint}")
        print(f"[ASR DEBUG] 请求模型: {self.model}")
        
        max_retries = 3
        retry_delay = 2
        
        for attempt in range(max_retries):
            try:
                async with httpx.AsyncClient(timeout=60.0, verify=False) as client:
                    response = await client.post(
                        self.endpoint,
                        headers=headers,
                        json=payload
                    )
                    print(f"[ASR DEBUG] 收到响应，状态码: {response.status_code}")
                    response.raise_for_status()
                    result = response.json()
                    print(f"[ASR DEBUG] 响应解析成功")
                    break  # 成功则退出重试循环
                    
            except httpx.ConnectError as e:
                print(f"[ASR ERROR] 连接失败 (尝试 {attempt + 1}/{max_retries}): {str(e)}")
                if attempt < max_retries - 1:
                    print(f"[ASR DEBUG] {retry_delay} 秒后重试...")
                    import asyncio
                    await asyncio.sleep(retry_delay)
                else:
                    raise ValueError(
                        f"无法连接到百炼 API 服务器。请检查：\n"
                        f"1. 网络连接是否正常\n"
                        f"2. 是否有防火墙或代理阻止\n"
                        f"3. API 端点是否正确: {self.endpoint}"
                    )
                    
            except httpx.HTTPStatusError as e:
                print(f"[ASR ERROR] HTTP 错误: {e.response.status_code}")
                print(f"[ASR ERROR] 响应内容: {e.response.text}")
                raise
                
            except Exception as e:
                print(f"[ASR ERROR] 请求失败: {str(e)}")
                raise
        
        # 提取识别文本
        text = result.get("choices", [{}])[0].get("message", {}).get("content", "")
        usage = result.get("usage", {})
        
        return {
            "text": text,
            "usage": usage,
            "raw_response": result
        }
    
    async def transcribe_and_save(
        self,
        audio_path: str,
        storage_path: str,
        language: str = "zh",
        enable_itn: bool = True
    ) -> dict:
        """
        语音识别并保存结果到文件
        
        Args:
            audio_path: 音频文件路径
            storage_path: 存储目录路径
            language: 语言代码
            enable_itn: 是否启用逆文本标准化
            
        Returns:
            识别结果字典，包含：
            - text: 识别的文本
            - text_file: 保存的文本文件路径
            - usage: Token 使用情况
        """
        # 执行识别
        result = await self.transcribe(audio_path, language, enable_itn)
        
        # 保存文本结果
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        text_filename = f"{timestamp}_asr.txt"
        text_file_path = Path(storage_path) / text_filename
        
        # 确保目录存在
        text_file_path.parent.mkdir(parents=True, exist_ok=True)
        
        # 写入文件
        text_file_path.write_text(result["text"], encoding="utf-8")
        
        return {
            "text": result["text"],
            "text_file": str(text_file_path),
            "usage": result["usage"]
        }


# 创建全局实例
def get_asr_service() -> ASRService:
    """获取 ASR 服务实例"""
    return ASRService()
