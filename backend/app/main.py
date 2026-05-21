from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api import router
import os


def create_app() -> FastAPI:
    """创建 FastAPI 应用"""
    
    app = FastAPI(
        title="智能相遇地点推荐 API",
        description="基于语音交互的智能相遇地点推荐服务",
        version="1.0.0"
    )
    
    # 配置 CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # 注册路由
    app.include_router(router, prefix="/api")
    
    # 确保存储目录存在
    os.makedirs(settings.STORAGE_PATH, exist_ok=True)
    
    @app.get("/")
    async def root():
        return {
            "message": "智能相遇地点推荐 API",
            "status": "running",
            "docs": "/docs"
        }
    
    @app.get("/health")
    async def health():
        return {"status": "healthy"}
    
    return app


app = create_app()
