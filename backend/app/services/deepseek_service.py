"""
Deepseek 服务模块 - 槽位提取
"""
import httpx
import json
from typing import Dict, Optional
from pathlib import Path
from datetime import datetime
from app.config import settings
from app.logger import logger


class DeepseekService:
    """Deepseek API 服务"""
    
    def __init__(self):
        self.api_key = settings.DEEPSEEK_API_KEY
        self.base_url = settings.DEEPSEEK_API_ENDPOINT
        self.endpoint = f"{self.base_url}/chat/completions"
        self.model = "deepseek-v4-flash"
        
        logger.info("Deepseek", f"服务初始化，模型: {self.model}")
    
    async def extract_locations(self, text: str, storage_path: str) -> Dict[str, str]:
        """
        从文本中提取两个位置
        
        Args:
            text: 用户输入的文本
            storage_path: 存储目录
            
        Returns:
            包含 location1 和 location2 的字典
        """
        logger.step("Deepseek", 1, 3, "开始提取位置信息")
        
        # 验证 API Key
        if not self.api_key or self.api_key.startswith("your_"):
            raise ValueError("DEEPSEEK_API_KEY 未配置")
        
        # 构造 prompt
        system_prompt = """你是一个地址提取助手。从用户输入中提取两个地址。
规则：
1. 第一个地址是"我"所在的位置
2. 第二个地址是"朋友/他/她"所在的位置
3. 输出必须是 JSON 格式：{"location1": "地址1", "location2": "地址2"}
4. 如果只有一个地址，location2 设为空字符串
5. 提取完整的地址信息，包括城市、区域、地标"""
        
        # 构造请求
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": text}
            ],
            "response_format": {"type": "json_object"},
            "temperature": 0.1,
            "stream": False
        }
        
        logger.step("Deepseek", 2, 3, "调用 Deepseek API")
        
        # 保存请求日志
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        request_log_path = Path(storage_path) / f"{timestamp}_deepseek_request.json"
        with open(request_log_path, "w", encoding="utf-8") as f:
            json.dump({"text": text, "payload": payload}, f, ensure_ascii=False, indent=2)
        
        logger.info("Deepseek", f"请求日志已保存: {request_log_path}")
        
        # 发送请求（禁用 SSL 验证以避免 TLS 握手问题）
        async with httpx.AsyncClient(timeout=30.0, verify=False) as client:
            response = await client.post(
                self.endpoint,
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            result = response.json()
        
        # 保存响应日志
        response_log_path = Path(storage_path) / f"{timestamp}_deepseek_response.json"
        with open(response_log_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        logger.info("Deepseek", f"响应日志已保存: {response_log_path}")
        
        # 解析结果
        content = result["choices"][0]["message"]["content"]
        locations = json.loads(content)
        
        logger.step("Deepseek", 3, 3, "位置提取完成")
        logger.success("Deepseek", f"提取结果: {locations}")
        
        # 保存摘要
        summary_path = Path(storage_path) / f"{timestamp}_deepseek_summary.txt"
        with open(summary_path, "w", encoding="utf-8") as f:
            f.write(f"原始文本: {text}\n")
            f.write(f"提取位置1: {locations.get('location1', '')}\n")
            f.write(f"提取位置2: {locations.get('location2', '')}\n")
            f.write(f"Token 消耗: {result.get('usage', {}).get('total_tokens', 0)}\n")
        
        return locations
    
    async def generate_response(self, meeting_info: dict, location1: str, location2: str,
                               storage_path: str) -> str:
        """
        根据计算结果生成自然语言响应
        
        Args:
            meeting_info: 相遇点信息
            location1: 位置1
            location2: 位置2
            storage_path: 存储路径
        
        Returns:
            str: 生成的自然语言响应
        """
        logger.step("Deepseek", 1, 3, "生成自然语言响应")
        
        # 构建提示词
        middle_point = meeting_info.get("middle_point", {})
        distance = meeting_info.get("distance_km", 0)
        duration = meeting_info.get("duration_minutes", 0)
        
        prompt = f"""
根据以下信息，生成一段自然、友好的语音播报文本（50字以内）：

位置1: {location1}
位置2: {location2}
两地距离: {distance}公里
建议相遇点: 经度{middle_point.get('longitude', 0):.6f}, 纬度{middle_point.get('latitude', 0):.6f}
预计路程时间: {duration}分钟

要求：
1. 语气自然亲切
2. 突出两地距离和建议相遇点的经纬度
3. 直接输出文本，不要有任何多余的标点或格式
"""
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": self.model,
            "messages": [
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.7,
            "max_tokens": 200
        }
        
        logger.step("Deepseek", 2, 3, "调用 Deepseek API")
        
        # 保存请求日志
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        request_log_path = Path(storage_path) / f"{timestamp}_deepseek_generate_request.json"
        with open(request_log_path, "w", encoding="utf-8") as f:
            json.dump({"meeting_info": meeting_info, "payload": payload}, f, ensure_ascii=False, indent=2)
        
        logger.info("Deepseek", f"请求日志已保存: {request_log_path}")
        
        # 发送请求（禁用 SSL 验证以避免 TLS 握手问题）
        async with httpx.AsyncClient(timeout=30.0, verify=False) as client:
            response = await client.post(
                self.endpoint,
                headers=headers,
                json=payload
            )
            response.raise_for_status()
            result = response.json()
        
        # 保存响应日志
        response_log_path = Path(storage_path) / f"{timestamp}_deepseek_generate_response.json"
        with open(response_log_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
        
        logger.info("Deepseek", f"响应日志已保存: {response_log_path}")
        
        # 提取生成的文本
        generated_text = result["choices"][0]["message"]["content"].strip()
        
        logger.step("Deepseek", 3, 3, "响应生成完成")
        logger.success("Deepseek", f"生成文本: {generated_text}")
        
        return generated_text


def get_deepseek_service() -> DeepseekService:
    """获取 Deepseek 服务实例"""
    return DeepseekService()
