from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
import os
from pathlib import Path
from dotenv import load_dotenv

# 强制加载 .env 文件
env_path = Path(__file__).parent.parent / ".env"
print(f"[CONFIG] Loading .env from: {env_path}")
load_dotenv(env_path, override=True)
print(f"[CONFIG] .env loaded, DASHSCOPE_API_KEY from env: {os.getenv('DASHSCOPE_API_KEY', 'NOT_FOUND')[:20]}...")


class Settings(BaseSettings):
    """应用配置"""
    
    # 服务配置
    SERVER_HOST: str = "0.0.0.0"
    SERVER_PORT: int = 8013
    
    # 存储配置
    STORAGE_PATH: str = "./storage"
    
    # 阿里云百炼平台配置
    DASHSCOPE_API_KEY: str = ""
    DASHSCOPE_BASE_URL: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    # 原生 HTTP API 根路径（TTS 等不在 compatible-mode OpenAI 兼容路径下）
    DASHSCOPE_NATIVE_API_ROOT: str = "https://dashscope.aliyuncs.com/api/v1"
    ASR_MODEL: str = "qwen3-asr-flash"
    TTS_MODEL: str = "qwen3-tts-flash"
    TTS_VOICE: str = "Cherry"
    # Qwen-TTS 偶发网关 502 时改用 CosyVoice（北京地域 SpeechSynthesizer）
    TTS_FALLBACK_MODEL: str = "cosyvoice-v3-flash"
    TTS_FALLBACK_VOICE: str = "longanyang"
    
    # Deepseek API 配置
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_API_ENDPOINT: str = "https://api.deepseek.com/v1"
    
    # 高德地图 API 配置
    AMAP_API_KEY: str = ""
    AMAP_DEFAULT_CITY: str = "杭州"
    
    # CORS 配置
    ALLOWED_ORIGINS: str = "http://localhost:5177,http://127.0.0.1:5177"
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )
    
    @property
    def cors_origins(self) -> List[str]:
        """获取 CORS 允许的源列表"""
        return [origin.strip() for origin in self.ALLOWED_ORIGINS.split(",")]


def get_settings() -> Settings:
    """获取配置单例"""
    s = Settings()
    # 调试：打印配置加载情况
    print(f"[CONFIG DEBUG] DASHSCOPE_API_KEY: {s.DASHSCOPE_API_KEY[:20] if s.DASHSCOPE_API_KEY else 'EMPTY'}...")
    print(f"[CONFIG DEBUG] SERVER_PORT: {s.SERVER_PORT}")
    print(f"[CONFIG DEBUG] ASR_MODEL: {s.ASR_MODEL}")
    
    # 检查 .env 文件是否存在
    import os
    env_path = os.path.join(os.getcwd(), ".env")
    print(f"[CONFIG DEBUG] .env file path: {env_path}")
    print(f"[CONFIG DEBUG] .env file exists: {os.path.exists(env_path)}")
    
    return s


settings = get_settings()
