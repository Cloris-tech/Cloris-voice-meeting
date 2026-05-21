from fastapi import APIRouter, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from pathlib import Path
from app.config import settings
from app.utils import save_audio_file
from app.services import get_asr_service, get_deepseek_service
from app.logger import logger
from datetime import datetime
import os
import httpx


router = APIRouter()


@router.post("/process-voice")
async def process_voice(audio: UploadFile = File(...)):
    """
    处理语音请求
    
    完整流程：音频保存 -> ASR 识别 -> Deepseek槽位提取 -> 高德MCP计算 -> TTS合成 -> 返回音频
    """
    
    try:
        logger.info("主流程", "========== 开始处理语音请求 ==========")
        
        # 验证文件类型
        if not audio.content_type or not audio.content_type.startswith('audio/'):
            error_msg = f"只支持音频文件，当前类型: {audio.content_type}"
            logger.error("主流程", error_msg)
            raise HTTPException(status_code=400, detail=error_msg)
        
        # ===== 步骤 1: 保存音频文件 =====
        logger.step("主流程", 1, 5, "保存音频文件")
        saved_audio_path = await save_audio_file(audio, settings.STORAGE_PATH)
        logger.success("主流程", f"音频已保存: {saved_audio_path}")
        
        # ===== 步骤 2: ASR 语音识别 =====
        logger.step("主流程", 2, 5, "语音识别 (ASR)")
        asr_service = get_asr_service()
        asr_result = await asr_service.transcribe_and_save(
            audio_path=saved_audio_path,
            storage_path=settings.STORAGE_PATH,
            language="zh",
            enable_itn=True
        )
        recognized_text = asr_result["text"]
        logger.success("主流程", f"识别结果: {recognized_text}")
        
        # ===== 步骤 3: Deepseek 提取位置 =====
        logger.step("主流程", 3, 5, "提取位置信息 (Deepseek)")
        
        try:
            deepseek_service = get_deepseek_service()
            locations = await deepseek_service.extract_locations(
                text=recognized_text,
                storage_path=settings.STORAGE_PATH
            )
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 402:
                logger.warning("主流程", "Deepseek 账户余额不足，使用简单提取器")
                from app.services.location_extractor import SimpleLocationExtractor
                extractor = SimpleLocationExtractor()
                locations = extractor.extract_locations(recognized_text)
            else:
                raise
        
        location1 = locations.get("location1", "")
        location2 = locations.get("location2", "")
        logger.success("主流程", f"位置1: {location1}, 位置2: {location2}")
        
        if not location1 or not location2:
            logger.warning("主流程", "未能提取到两个有效位置")
            return {
                "status": "partial_success",
                "message": "位置提取不完整",
                "recognized_text": recognized_text,
                "locations": locations
            }
        
        # ===== 步骤 4: 高德地图 地理编码和计算 (MCP stdio) =====
        logger.step("主流程", 4, 7, "地理编码和距离计算 (高德MCP-Stdio)")
        
        from app.services.amap_mcp_stdio import get_amap_mcp_stdio_service
        mcp_service = get_amap_mcp_stdio_service()
        
        # 地理编码
        coord1 = await mcp_service.geocode(location1, city=settings.AMAP_DEFAULT_CITY, storage_path=settings.STORAGE_PATH)
        coord2 = await mcp_service.geocode(location2, city=settings.AMAP_DEFAULT_CITY, storage_path=settings.STORAGE_PATH)
        
        if not coord1 or not coord2:
            logger.error("主流程", "地理编码失败")
            raise HTTPException(
                status_code=400,
                detail=f"地址解析失败: {location1 if not coord1 else location2}"
            )
        
        # 计算相遇点
        meeting_info = await mcp_service.calculate_meeting_point(
            coord1, coord2,
            storage_path=settings.STORAGE_PATH
        )
        
        logger.info("主流程", f"坐标1: {coord1}, 坐标2: {coord2}")
        logger.success("主流程", f"计算完成: 中点 {meeting_info['middle_point']}, 距离 {meeting_info['distance_km']}km")
        
        # ===== 步骤 5: 生成自然语言响应 (Deepseek) =====
        logger.step("主流程", 5, 7, "生成自然语言响应 (Deepseek)")
        
        try:
            response_text = await deepseek_service.generate_response(
                meeting_info=meeting_info,
                location1=location1,
                location2=location2,
                storage_path=settings.STORAGE_PATH
            )
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 402:
                # Deepseek 余额不足，使用简单模板
                logger.warning("主流程", "Deepseek 余额不足，使用默认响应模板")
                response_text = (
                    f"您好，根据您提供的位置 {location1} 和 {location2}，"
                    f"两地距离约 {meeting_info['distance_km']} 公里，"
                    f"建议相遇点的经纬度为 {meeting_info['middle_point']['longitude']:.6f}，"
                    f"{meeting_info['middle_point']['latitude']:.6f}，"
                    f"预计行程时间约 {meeting_info['duration_minutes']} 分钟。"
                )
            else:
                raise
        
        logger.success("主流程", f"响应文本: {response_text}")
        
        # ===== 步骤 6: 语音合成 (TTS) =====
        logger.step("主流程", 6, 7, "语音合成 (TTS)")
        
        from app.services.tts_service import get_tts_service
        tts_service = get_tts_service()
        
        audio_file_path, media_type = await tts_service.synthesize_and_save(
            text=response_text,
            storage_path=settings.STORAGE_PATH,
            voice=settings.TTS_VOICE,
            format="wav",
        )
        
        logger.success("主流程", f"语音已合成: {audio_file_path}")
        
        # ===== 步骤 7: 返回音频文件 =====
        logger.step("主流程", 7, 7, "返回音频文件")
        logger.info("主流程", "========== 请求处理成功 ==========")

        suf = Path(audio_file_path).suffix.lstrip(".") or "wav"
        return FileResponse(
            path=audio_file_path,
            media_type=media_type,
            filename=f"response.{suf}",
        )
    except ValueError as e:
        logger.error("主流程", f"参数错误: {str(e)}")
        raise HTTPException(status_code=400, detail=f"参数错误: {str(e)}")
        
    except HTTPException:
        raise
        
    except httpx.HTTPStatusError as e:
        logger.error("主流程", f"HTTP 错误: {e.response.status_code}")
        raise HTTPException(
            status_code=e.response.status_code,
            detail=f"API 服务错误: {e.response.text}"
        )
        
    except Exception as e:
        import traceback
        error_detail = traceback.format_exc()
        logger.error("主流程", f"处理失败: {str(e)}", {"traceback": error_detail})
        raise HTTPException(status_code=500, detail=f"服务器内部错误: {str(e)}")


@router.get("/test")
async def test():
    """测试接口"""
    return {
        "status": "ok",
        "message": "API 正常运行",
        "storage_path": settings.STORAGE_PATH
    }
