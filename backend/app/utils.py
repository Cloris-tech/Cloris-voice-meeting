from fastapi import UploadFile
from datetime import datetime
import os
import aiofiles


async def save_audio_file(audio: UploadFile, storage_path: str) -> str:
    """
    保存上传的音频文件
    
    Args:
        audio: 上传的音频文件
        storage_path: 存储目录路径
        
    Returns:
        保存的文件路径
    """
    
    # 生成唯一文件名（时间戳 + 原始文件名）
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    original_filename = audio.filename or "audio.webm"
    file_extension = os.path.splitext(original_filename)[1] or ".webm"
    filename = f"{timestamp}{file_extension}"
    
    # 完整文件路径
    file_path = os.path.join(storage_path, filename)
    
    # 确保存储目录存在
    os.makedirs(storage_path, exist_ok=True)
    
    # 异步保存文件
    async with aiofiles.open(file_path, 'wb') as f:
        content = await audio.read()
        await f.write(content)
    
    return file_path


def get_file_size_mb(file_path: str) -> float:
    """获取文件大小（MB）"""
    size_bytes = os.path.getsize(file_path)
    return round(size_bytes / (1024 * 1024), 2)
