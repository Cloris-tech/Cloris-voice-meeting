"""
高德地图 HTTP REST API 服务（回退方案）
"""
import httpx
from typing import Optional, Tuple
from app.config import settings
from app.logger import logger


class AmapHTTPService:
    """高德地图 HTTP REST API 服务"""
    
    def __init__(self):
        self.api_key = settings.AMAP_API_KEY
        self.geo_url = "https://restapi.amap.com/v3/geocode/geo"
        self.distance_url = "https://restapi.amap.com/v3/distance"
        
        logger.info("高德HTTP", "使用 HTTP REST API（回退模式）")
    
    async def geocode(self, address: str, city: str = None) -> Optional[Tuple[float, float]]:
        """地理编码：地址转经纬度"""
        if city is None:
            city = settings.AMAP_DEFAULT_CITY
        
        logger.step("高德HTTP", 1, 2, f"地理编码: {address}")
        
        params = {
            "key": self.api_key,
            "address": address,
            "city": city
        }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(self.geo_url, params=params)
                response.raise_for_status()
                data = response.json()
            
            if data.get("status") == "1" and data.get("geocodes"):
                location = data["geocodes"][0]["location"]
                lng, lat = map(float, location.split(","))
                logger.step("高德HTTP", 2, 2, f"成功: ({lng}, {lat})")
                return (lng, lat)
            else:
                logger.error("高德HTTP", f"地理编码失败: {data.get('info')}")
                return None
                
        except Exception as e:
            logger.error("高德HTTP", f"请求失败: {str(e)}")
            return None
    
    async def calculate_meeting_point(
        self,
        location1: Tuple[float, float],
        location2: Tuple[float, float]
    ) -> dict:
        """计算两点之间的距离和中点"""
        logger.step("高德HTTP", 1, 2, "计算距离")
        
        # 计算中点
        mid_lng = (location1[0] + location2[0]) / 2
        mid_lat = (location1[1] + location2[1]) / 2
        
        # 计算距离
        params = {
            "key": self.api_key,
            "origins": f"{location1[0]},{location1[1]}",
            "destination": f"{location2[0]},{location2[1]}",
            "type": "1"  # 驾车距离
        }
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(self.distance_url, params=params)
                response.raise_for_status()
                data = response.json()
            
            if data.get("status") == "1" and data.get("results"):
                result = data["results"][0]
                distance_km = int(result["distance"]) / 1000
                duration_min = int(result.get("duration", 0)) / 60
                
                logger.step("高德HTTP", 2, 2, f"距离: {distance_km:.2f}km, 时长: {duration_min:.0f}分钟")
                
                return {
                    "middle_point": {"longitude": mid_lng, "latitude": mid_lat},
                    "distance_km": round(distance_km, 2),
                    "duration_minutes": round(duration_min, 0)
                }
            else:
                logger.warning("高德HTTP", "距离计算失败，仅返回中点")
                return {
                    "middle_point": {"longitude": mid_lng, "latitude": mid_lat},
                    "distance_km": 0,
                    "duration_minutes": 0
                }
                
        except Exception as e:
            logger.error("高德HTTP", f"距离计算失败: {str(e)}")
            return {
                "middle_point": {"longitude": mid_lng, "latitude": mid_lat},
                "distance_km": 0,
                "duration_minutes": 0,
                "error": str(e)
            }


def get_amap_http_service() -> AmapHTTPService:
    """获取高德 HTTP 服务实例"""
    return AmapHTTPService()
