"""
高德地图 MCP 服务 - stdio 模式（本地进程）
"""
import json
from typing import Dict, List, Optional, Tuple
from pathlib import Path
from datetime import datetime
from app.config import settings
from app.logger import logger

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    logger.warning("MCP", "mcp 包未安装，MCP 功能不可用")


def _parse_geo_candidate_list(payload: Dict) -> List[Dict]:
    """从高德 MCP / Web 的不同返回形态中取出候选列表。"""
    if not isinstance(payload, dict):
        return []
    for key in ("return", "results", "geocodes"):
        arr = payload.get(key)
        if isinstance(arr, list) and len(arr) > 0:
            return [x for x in arr if isinstance(x, dict)]
    return []


def _candidate_location_xy(item: Dict) -> Optional[Tuple[float, float]]:
    loc = item.get("location")
    if not loc or not isinstance(loc, str):
        return None
    parts = [p.strip() for p in loc.split(",") if p.strip()]
    if len(parts) != 2:
        return None
    try:
        return float(parts[0]), float(parts[1])
    except ValueError:
        return None


def _score_geo_candidate(item: Dict, address: str, city: Optional[str]) -> int:
    """多候选时在默认城市前提下做简单排序（站点多优先公交地铁站点）。"""
    score = 0
    c = (city or "").strip()
    if c and (item.get("city") == c or str(item.get("city") or "").startswith(c)):
        score += 8
    if c and isinstance(item.get("province"), str) and c[:2] in item.get("province", ""):
        score += 1
    address = address or ""
    level = str(item.get("level") or "")
    if "站" in address:
        if any(k in level for k in ("公交", "地铁", "站点", "交通枢纽", "港口设施")):
            score += 6
        elif "兴趣点" in level:
            score += 1
        elif "门牌号" in level:
            score += 2
    else:
        if "公交" in level or "地铁" in level:
            score += 2
        if "兴趣点" in level or "门牌号" in level:
            score += 2
    return score


def _pick_geocode_lonlat(payload: Dict, address: str, city: Optional[str]) -> Optional[Tuple[float, float]]:
    candidates = _parse_geo_candidate_list(payload)
    if not candidates:
        return None
    ranked = []
    for i, item in enumerate(candidates):
        xy = _candidate_location_xy(item)
        if not xy:
            continue
        ranked.append((_score_geo_candidate(item, address, city), -i, xy, item))
    if not ranked:
        return None
    ranked.sort(reverse=True)
    chosen = ranked[0][2]
    if len(ranked) > 1:
        logger.warning(
            "高德MCP-Stdio",
            f"地理编码有多条候选 ({len(ranked)})，已按城市/层级规则取一条"
        )
    return chosen


def _distance_m_from_payload(data: Dict) -> Optional[float]:
    """从高德 MCP / REST 的距离返回体中提取米数。"""
    if not isinstance(data, dict):
        return None
    for key in ("return", "results"):
        arr = data.get(key)
        if isinstance(arr, list) and arr and isinstance(arr[0], dict):
            dist = arr[0].get("distance")
            if dist is None:
                continue
            try:
                return float(dist)
            except (TypeError, ValueError):
                continue
    return None


class AmapMCPStdioService:
    """高德地图 MCP 服务 - 使用本地 stdio 进程"""
    
    def __init__(self):
        self.api_key = settings.AMAP_API_KEY
        
        if not MCP_AVAILABLE:
            raise ImportError("mcp 包未安装，请运行: pip install mcp")
        
        logger.info("高德MCP-Stdio", "服务初始化（本地 stdio 模式）")
    
    async def geocode(self, address: str, city: str = None, storage_path: str = "./storage") -> Optional[Tuple[float, float]]:
        """
        地理编码：地址转经纬度（使用本地 stdio 进程）
        
        Args:
            address: 地址
            city: 城市
            storage_path: 存储路径
        
        Returns:
            (longitude, latitude) 或 None
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        
        logger.step("高德MCP-Stdio", 1, 3, f"地理编码: {address}")
        
        try:
            # 使用 stdio 客户端连接本地 npx 进程
            server_params = StdioServerParameters(
                command="npx",
                args=["-y", "@amap/amap-maps-mcp-server"],
                env={
                    "AMAP_MAPS_API_KEY": self.api_key
                }
            )
            
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    # 初始化会话
                    await session.initialize()
                    logger.step("高德MCP-Stdio", 2, 3, "MCP stdio 连接已建立")
                    
                    # 调用 maps_geo 工具
                    arguments = {"address": address}
                    if city:
                        arguments["city"] = city
                    
                    # 保存请求日志
                    request_log = {
                        "timestamp": timestamp,
                        "tool": "maps_geo",
                        "mode": "stdio",
                        "arguments": arguments
                    }
                    log_dir = Path(storage_path)
                    log_dir.mkdir(parents=True, exist_ok=True)
                    request_file = log_dir / f"{timestamp}_mcp_stdio_geo_request.json"
                    with open(request_file, "w", encoding="utf-8") as f:
                        json.dump(request_log, f, ensure_ascii=False, indent=2)
                    
                    result = await session.call_tool("maps_geo", arguments=arguments)
                    
                    # 保存响应日志
                    response_file = log_dir / f"{timestamp}_mcp_stdio_geo_response.json"
                    with open(response_file, "w", encoding="utf-8") as f:
                        json.dump({
                            "timestamp": timestamp,
                            "tool": "maps_geo",
                            "mode": "stdio",
                            "result": result.model_dump() if hasattr(result, 'model_dump') else str(result)
                        }, f, ensure_ascii=False, indent=2)
                    
                    logger.info("高德MCP-Stdio", f"请求日志: {request_file}")
                    logger.info("高德MCP-Stdio", f"响应日志: {response_file}")
                    
                    # 检查是否有错误
                    if hasattr(result, 'isError') and result.isError:
                        error_msg = ""
                        if hasattr(result, 'content'):
                            for content_item in result.content:
                                if hasattr(content_item, 'text'):
                                    error_msg = content_item.text
                                    break
                        logger.error("高德MCP-Stdio", f"MCP 工具返回错误: {error_msg}")
                        raise Exception(f"高德 MCP 错误: {error_msg}")
                    
                    # 解析结果（兼容 MCP return / results / REST geocodes）
                    if hasattr(result, 'content'):
                        for content_item in result.content:
                            if hasattr(content_item, 'text') and content_item.text:
                                text = content_item.text.strip()
                                if text.startswith("Error:"):
                                    logger.error("高德MCP-Stdio", f"MCP 返回错误文本: {text}")
                                    raise Exception(text)
                                try:
                                    data = json.loads(text)
                                except json.JSONDecodeError as e:
                                    logger.error(
                                        "高德MCP-Stdio",
                                        f"地理编码响应非 JSON / 解码失败: {e}; 原文前200字={text[:200]!r}"
                                    )
                                    continue
                                picked = _pick_geocode_lonlat(data, address, city)
                                if picked:
                                    lng, lat = picked
                                    logger.step("高德MCP-Stdio", 3, 3, f"成功: ({lng}, {lat})")
                                    return (lng, lat)

                    logger.error("高德MCP-Stdio", f"无法解析响应: {result}")
                    return None

        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            
            # 保存错误日志
            error_file = Path(storage_path) / f"{timestamp}_mcp_stdio_geo_error.json"
            with open(error_file, "w", encoding="utf-8") as f:
                json.dump({
                    "timestamp": timestamp,
                    "tool": "maps_geo",
                    "mode": "stdio",
                    "address": address,
                    "city": city,
                    "error": str(e),
                    "traceback": error_detail
                }, f, ensure_ascii=False, indent=2)
            
            logger.error("高德MCP-Stdio", f"地理编码失败: {str(e)}")
            logger.info("高德MCP-Stdio", f"错误日志: {error_file}")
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
        
        logger.step("高德MCP-Stdio", 1, 3, "计算距离和中点")
        
        try:
            # 使用 stdio 客户端连接本地 npx 进程
            server_params = StdioServerParameters(
                command="npx",
                args=["-y", "@amap/amap-maps-mcp-server"],
                env={
                    "AMAP_MAPS_API_KEY": self.api_key
                }
            )
            
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    # 初始化会话
                    await session.initialize()
                    logger.step("高德MCP-Stdio", 2, 3, "MCP stdio 连接已建立")
                    
                    # 调用 maps_distance 工具
                    arguments = {
                        "origins": f"{coord1[0]},{coord1[1]}",
                        "destination": f"{coord2[0]},{coord2[1]}",
                        "type": 0
                    }
                    
                    # 保存请求日志
                    request_log = {
                        "timestamp": timestamp,
                        "tool": "maps_distance",
                        "mode": "stdio",
                        "arguments": arguments
                    }
                    log_dir = Path(storage_path)
                    request_file = log_dir / f"{timestamp}_mcp_stdio_distance_request.json"
                    with open(request_file, "w", encoding="utf-8") as f:
                        json.dump(request_log, f, ensure_ascii=False, indent=2)
                    
                    result = await session.call_tool("maps_distance", arguments=arguments)
                    
                    # 保存响应日志
                    response_file = log_dir / f"{timestamp}_mcp_stdio_distance_response.json"
                    with open(response_file, "w", encoding="utf-8") as f:
                        json.dump({
                            "timestamp": timestamp,
                            "tool": "maps_distance",
                            "mode": "stdio",
                            "result": result.model_dump() if hasattr(result, 'model_dump') else str(result)
                        }, f, ensure_ascii=False, indent=2)
                    
                    logger.info("高德MCP-Stdio", f"请求日志: {request_file}")
                    logger.info("高德MCP-Stdio", f"响应日志: {response_file}")
                    
                    # 检查是否有错误
                    if hasattr(result, 'isError') and result.isError:
                        error_msg = ""
                        if hasattr(result, 'content'):
                            for content_item in result.content:
                                if hasattr(content_item, 'text'):
                                    error_msg = content_item.text
                                    break
                        logger.error("高德MCP-Stdio", f"MCP 工具返回错误: {error_msg}")
                        raise Exception(f"高德 MCP 错误: {error_msg}")
                    
                    # 解析距离结果
                    distance_km = 0.0
                    duration_minutes = 0
                    
                    if hasattr(result, 'content'):
                        for content_item in result.content:
                            if hasattr(content_item, 'text') and content_item.text:
                                text = content_item.text.strip()
                                if text.startswith("Error:"):
                                    logger.error("高德MCP-Stdio", f"MCP 返回错误文本: {text}")
                                    raise Exception(text)
                                try:
                                    data = json.loads(text)
                                except json.JSONDecodeError as e:
                                    logger.error(
                                        "高德MCP-Stdio",
                                        f"距离接口响应非 JSON / 解码失败: {e}; 原文前200字={text[:200]!r}"
                                    )
                                    continue
                                distance_m = _distance_m_from_payload(data)
                                if distance_m is not None:
                                    distance_km = round(distance_m / 1000.0, 2)
                                    duration_minutes = max(1, int(distance_km * 15))
                                    break
                    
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
                    
                    logger.step("高德MCP-Stdio", 3, 3, f"计算完成: 距离 {distance_km}km")
                    
                    return result_dict
                    
        except Exception as e:
            import traceback
            error_detail = traceback.format_exc()
            
            # 保存错误日志
            error_file = Path(storage_path) / f"{timestamp}_mcp_stdio_distance_error.json"
            with open(error_file, "w", encoding="utf-8") as f:
                json.dump({
                    "timestamp": timestamp,
                    "tool": "maps_distance",
                    "mode": "stdio",
                    "coord1": coord1,
                    "coord2": coord2,
                    "error": str(e),
                    "traceback": error_detail
                }, f, ensure_ascii=False, indent=2)
            
            logger.error("高德MCP-Stdio", f"距离计算失败: {str(e)}")
            logger.info("高德MCP-Stdio", f"错误日志: {error_file}")
            raise


def get_amap_mcp_stdio_service() -> AmapMCPStdioService:
    """获取高德 MCP stdio 服务实例"""
    return AmapMCPStdioService()
