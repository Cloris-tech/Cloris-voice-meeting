"""
高德地图 MCP 服务模块
"""
import json
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from datetime import datetime
from app.config import settings
from app.logger import logger

try:
    from mcp import ClientSession
    from mcp.client.streamable_http import streamable_http_client
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    logger.warning("MCP", "mcp 包未安装，MCP 功能不可用")


class AmapMCPService:
    """高德地图 MCP 服务 - 每次调用建立新连接"""
    
    def __init__(self):
        self.api_key = settings.AMAP_API_KEY
        self.mcp_url = f"https://mcp.amap.com/mcp?key={self.api_key}"
        
        if not MCP_AVAILABLE:
            raise ImportError("mcp 包未安装，请运行: pip install mcp")
        
        logger.info("高德MCP", f"服务初始化，URL: {self.mcp_url[:50]}...")
    
    async def geocode(self, address: str, city: str = None, storage_path: str = "./storage") -> Optional[Tuple[float, float]]:
        """
        地理编码：地址转经纬度（每次调用建立新的 MCP 连接）
        
        Args:
            address: 地址
            city: 城市（可选，建议提供）
            storage_path: 存储路径
        
        Returns:
            (longitude, latitude) 或 None
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        
        logger.step("高德MCP", 1, 3, f"地理编码: {address}")
        
        try:
            # 使用 async with 确保连接正确管理
            async with streamable_http_client(self.mcp_url) as streams:
                read_stream, write_stream, *_ = streams
                
                async with ClientSession(read_stream, write_stream) as session:
                    # 初始化会话
                    await session.initialize()
                    logger.step("高德MCP", 2, 3, "MCP 连接已建立")
                    
                    # 调用 maps_geo 工具
                    arguments = {"address": address}
                    if city:
                        arguments["city"] = city
                    
                    # 保存请求日志
                    request_log = {
                        "timestamp": timestamp,
                        "tool": "maps_geo",
                        "arguments": arguments
                    }
                    log_dir = Path(storage_path)
                    log_dir.mkdir(parents=True, exist_ok=True)
                    request_file = log_dir / f"{timestamp}_mcp_geo_request.json"
                    with open(request_file, "w", encoding="utf-8") as f:
                        json.dump(request_log, f, ensure_ascii=False, indent=2)
                    
                    result = await session.call_tool("maps_geo", arguments=arguments)
                    
                    # 保存响应日志
                    response_file = log_dir / f"{timestamp}_mcp_geo_response.json"
                    with open(response_file, "w", encoding="utf-8") as f:
                        json.dump({
                            "timestamp": timestamp,
                            "tool": "maps_geo",
                            "result": result.model_dump() if hasattr(result, 'model_dump') else str(result)
                        }, f, ensure_ascii=False, indent=2)
                    
                    logger.info("高德MCP", f"请求日志: {request_file}")
                    logger.info("高德MCP", f"响应日志: {response_file}")
                    
                    # 解析结果（兼容 MCP 和 REST 两种格式）
                    if hasattr(result, 'content'):
                        for content_item in result.content:
                            if hasattr(content_item, 'text'):
                                data = json.loads(content_item.text)
                                
                                # 尝试 MCP 格式：results[]
                                if "results" in data and len(data["results"]) > 0:
                                    location = data["results"][0].get("location", "")
                                    if location:
                                        lng, lat = map(float, location.split(","))
                                        logger.step("高德MCP", 3, 3, f"成功: ({lng}, {lat})")
                                        return (lng, lat)
                                
                                # 尝试 REST 格式：geocodes[]
                                if "geocodes" in data and len(data["geocodes"]) > 0:
                                    location = data["geocodes"][0].get("location", "")
                                    if location:
                                        lng, lat = map(float, location.split(","))
                                        logger.step("高德MCP", 3, 3, f"成功: ({lng}, {lat})")
                                        return (lng, lat)
                    
                    logger.error("高德MCP", f"无法解析响应: {result}")
                    return None
                    
        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            
            # 保存错误日志
            error_file = Path(storage_path) / f"{timestamp}_mcp_geo_error.json"
            with open(error_file, "w", encoding="utf-8") as f:
                json.dump({
                    "timestamp": timestamp,
                    "tool": "maps_geo",
                    "address": address,
                    "city": city,
                    "error": str(e),
                    "traceback": error_detail
                }, f, ensure_ascii=False, indent=2)
            
            logger.error("高德MCP", f"地理编码失败: {str(e)}")
            logger.info("高德MCP", f"错误日志: {error_file}")
            raise
    
    async def calculate_meeting_point(self, coord1: Tuple[float, float], coord2: Tuple[float, float],
                                     storage_path: str = "./storage") -> Dict:
        """
        计算两点之间的距离和中点
        
        Args:
            coord1: 坐标1 (longitude, latitude)
            coord2: 坐标2 (longitude, latitude)
            storage_path: 存储路径
        
        Returns:
            包含 middle_point, distance_km, duration_minutes 的字典
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        
        logger.step("高德MCP", 1, 3, "计算距离和中点")
        
        try:
            # 使用 async with 确保连接正确管理
            async with streamable_http_client(self.mcp_url) as streams:
                read_stream, write_stream, *_ = streams
                
                async with ClientSession(read_stream, write_stream) as session:
                    # 初始化会话
                    await session.initialize()
                    logger.step("高德MCP", 2, 3, "MCP 连接已建立")
                    
                    # 调用 maps_distance 工具
                    arguments = {
                        "origins": f"{coord1[0]},{coord1[1]}",
                        "destination": f"{coord2[0]},{coord2[1]}",
                        "type": 0  # 0=直线距离
                    }
                    
                    # 保存请求日志
                    request_log = {
                        "timestamp": timestamp,
                        "tool": "maps_distance",
                        "arguments": arguments
                    }
                    log_dir = Path(storage_path)
                    request_file = log_dir / f"{timestamp}_mcp_distance_request.json"
                    with open(request_file, "w", encoding="utf-8") as f:
                        json.dump(request_log, f, ensure_ascii=False, indent=2)
                    
                    result = await session.call_tool("maps_distance", arguments=arguments)
                    
                    # 保存响应日志
                    response_file = log_dir / f"{timestamp}_mcp_distance_response.json"
                    with open(response_file, "w", encoding="utf-8") as f:
                        json.dump({
                            "timestamp": timestamp,
                            "tool": "maps_distance",
                            "result": result.model_dump() if hasattr(result, 'model_dump') else str(result)
                        }, f, ensure_ascii=False, indent=2)
                    
                    logger.info("高德MCP", f"请求日志: {request_file}")
                    logger.info("高德MCP", f"响应日志: {response_file}")
                    
                    # 解析距离结果
                    distance_km = 0
                    duration_minutes = 0
                    
                    if hasattr(result, 'content'):
                        for content_item in result.content:
                            if hasattr(content_item, 'text'):
                                data = json.loads(content_item.text)
                                
                                if "results" in data and len(data["results"]) > 0:
                                    distance_m = float(data["results"][0].get("distance", 0))
                                    distance_km = round(distance_m / 1000, 2)
                                    duration_minutes = int(distance_m / 1000 * 15)  # 估算：假设15分钟/公里
                    
                    # 计算中点
                    middle_lng = (coord1[0] + coord2[0]) / 2
                    middle_lat = (coord1[1] + coord2[1]) / 2
                    
                    result_dict = {
                        "middle_point": {
                            "longitude": middle_lng,
                            "latitude": middle_lat
                        },
                        "distance_km": distance_km,
                        "duration_minutes": duration_minutes
                    }
                    
                    logger.step("高德MCP", 3, 3, f"计算完成: 距离 {distance_km}km, 时长 {duration_minutes}分钟")
                    
                    return result_dict
                    
        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            
            # 保存错误日志
            error_file = Path(storage_path) / f"{timestamp}_mcp_distance_error.json"
            with open(error_file, "w", encoding="utf-8") as f:
                json.dump({
                    "timestamp": timestamp,
                    "tool": "maps_distance",
                    "coord1": coord1,
                    "coord2": coord2,
                    "error": str(e),
                    "traceback": error_detail
                }, f, ensure_ascii=False, indent=2)
            
            logger.error("高德MCP", f"距离计算失败: {str(e)}")
            logger.info("高德MCP", f"错误日志: {error_file}")
            raise


# 全局服务工厂
def get_amap_mcp_service() -> AmapMCPService:
    """获取高德 MCP 服务实例（每次调用返回新实例）"""
    return AmapMCPService()
