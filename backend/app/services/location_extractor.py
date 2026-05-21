"""
简单的位置提取器（回退方案）
"""
import re
from typing import Dict
from app.logger import logger


class SimpleLocationExtractor:
    """简单的位置提取器，不依赖 API"""
    
    def extract_locations(self, text: str) -> Dict[str, str]:
        """
        从文本中提取位置
        使用关键词匹配
        """
        logger.warning("位置提取", "使用简单提取器（回退模式）")
        
        # 常见的位置关键词
        location_patterns = [
            r"我(?:在|的位置在|的地址是|这里是)([^，。！？]+)",
            r"(?:朋友|他|她)(?:在|的位置在|的地址是)([^，。！？]+)",
        ]
        
        locations = {"location1": "", "location2": ""}
        found_locations = []
        
        # 尝试提取
        for pattern in location_patterns:
            matches = re.findall(pattern, text)
            found_locations.extend(matches)
        
        # 分配到 location1 和 location2
        if len(found_locations) >= 2:
            locations["location1"] = found_locations[0].strip()
            locations["location2"] = found_locations[1].strip()
        elif len(found_locations) == 1:
            locations["location1"] = found_locations[0].strip()
        
        logger.info("位置提取", f"提取结果: {locations}")
        
        return locations
