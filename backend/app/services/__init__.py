"""
服务模块
"""
from app.services.asr_service import ASRService, get_asr_service
from app.services.deepseek_service import DeepseekService, get_deepseek_service
from app.services.amap_mcp_service import AmapMCPService, get_amap_mcp_service

__all__ = [
    "ASRService", "get_asr_service",
    "DeepseekService", "get_deepseek_service",
    "AmapMCPService", "get_amap_mcp_service"
]
