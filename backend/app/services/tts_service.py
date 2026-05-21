"""
百炼 TTS：DashScope 原生 HTTP。
- Qwen-TTS：…/services/aigc/multimodal-generation/generation（502/503/504 重试；仍失败则 CosyVoice）
- CosyVoice：…/services/audio/tts/SpeechSynthesizer
"""

from __future__ import annotations

import asyncio
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Tuple
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.logger import ChineseLogger

logger = ChineseLogger()

_RETRY_STATUS = frozenset({502, 503, 504})
_RETRY_DELAYS_SEC = [0.0, 2.0, 4.0, 8.0]


def _audio_url_from_payload(data: Dict[str, Any]) -> Optional[str]:
    if not isinstance(data, dict):
        return None
    out = data.get("output")
    if not isinstance(out, dict):
        return None
    audio = out.get("audio")
    if not isinstance(audio, dict):
        return None
    url = audio.get("url")
    return url if isinstance(url, str) and url.startswith("http") else None


def _extension_from_url(url: str, default: str = "wav") -> str:
    path = urlparse(url).path
    m = re.search(r"\.([a-zA-Z0-9]+)$", path)
    return m.group(1).lower() if m else default


class TTSService:
    """百炼 TTS（HTTP，无 SDK）"""

    def __init__(self):
        self.api_key = settings.DASHSCOPE_API_KEY
        self.native_root = settings.DASHSCOPE_NATIVE_API_ROOT.rstrip("/")
        self.model = settings.TTS_MODEL
        self.default_voice = settings.TTS_VOICE
        self.fallback_model = settings.TTS_FALLBACK_MODEL
        self.fallback_voice = settings.TTS_FALLBACK_VOICE
        self._last_model_used: str = ""
        self._last_ext: str = "wav"

        if not self.api_key or self.api_key.startswith("your_"):
            raise ValueError("未配置有效的 DASHSCOPE_API_KEY")

    def _clear_proxy_env(self):
        import os

        for var in (
            "HTTP_PROXY",
            "HTTPS_PROXY",
            "http_proxy",
            "https_proxy",
            "ALL_PROXY",
            "all_proxy",
        ):
            if var in os.environ:
                del os.environ[var]
                logger.info("TTS", f"已清除代理变量: {var}")

    def _normalize_voice(self, voice: str, cosyvoice: bool) -> str:
        v = (voice or "").strip()
        if not v or v in ("zhixiaobai", "alloy"):
            return (
                (self.fallback_voice or "longanyang")
                if cosyvoice
                else (self.default_voice or "Cherry")
            )
        return v

    async def _post_native(
        self, url: str, payload: Dict[str, Any], *, op_name: str = "DashScope"
    ) -> Dict[str, Any]:
        """POST；对网关类 HTTP 状态与传输错误分段重试。"""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        last_http: Optional[httpx.HTTPStatusError] = None

        for i, delay in enumerate(_RETRY_DELAYS_SEC):
            if delay > 0:
                logger.info(
                    "TTS",
                    f"{op_name} {delay}s 后重试 ({i + 1}/{len(_RETRY_DELAYS_SEC)})",
                )
                await asyncio.sleep(delay)

            try:
                async with httpx.AsyncClient(timeout=120.0, verify=True) as client:
                    resp = await client.post(url, headers=headers, json=payload)
                    text = resp.text
                    code = resp.status_code

                    if code in _RETRY_STATUS and i < len(_RETRY_DELAYS_SEC) - 1:
                        logger.warning(
                            "TTS",
                            f"{op_name} 暂不可用 HTTP {code}, body 前缀: {text[:256]!r}",
                        )
                        continue

                    if code != 200:
                        logger.error("TTS", f"{op_name} HTTP {code}: {text[:2000]}")
                        resp.raise_for_status()

                    try:
                        return json.loads(text)
                    except json.JSONDecodeError as je:
                        raise RuntimeError(
                            f"{op_name} 响应非 JSON: {text[:500]!r}"
                        ) from je

            except httpx.HTTPStatusError as e:
                last_http = e
                status = getattr(e.response, "status_code", None)
                if status in _RETRY_STATUS and i < len(_RETRY_DELAYS_SEC) - 1:
                    logger.warning(
                        "TTS",
                        f"{op_name} HTTP {status} ({e!s}), 将重试",
                    )
                    continue
                raise

            except httpx.TransportError as e:
                logger.warning(
                    "TTS",
                    f"{op_name} 传输错误: {e!s}",
                )
                if i >= len(_RETRY_DELAYS_SEC) - 1:
                    raise

        if last_http is not None:
            raise last_http
        raise RuntimeError(f"{op_name}: 已达最大重试次数")

    async def _download_url(self, url: str) -> bytes:
        async with httpx.AsyncClient(timeout=120.0, verify=True) as client:
            r = await client.get(url)
            r.raise_for_status()
            return r.content

    def _dashscope_business_error(self, data: Dict[str, Any]) -> Optional[str]:
        c = data.get("code")
        if c in (None, "", "null"):
            return None
        return str(data.get("message") or data.get("msg") or c)

    async def _synthesize_qwen_tts(self, text: str, voice: str) -> Tuple[bytes, str]:
        url = f"{self.native_root}/services/aigc/multimodal-generation/generation"
        payload = {
            "model": self.model,
            "input": {
                "text": text,
                "voice": voice,
                "language_type": "Chinese",
            },
        }
        logger.info("TTS", f"Qwen-TTS POST {url} model={self.model}")
        data = await self._post_native(url, payload, op_name="Qwen-TTS")

        biz = self._dashscope_business_error(data)
        if biz:
            raise RuntimeError(f"DashScope TTS 业务错误: {biz}")

        audio_url = _audio_url_from_payload(data)
        if not audio_url:
            logger.error(
                "TTS",
                f"无 output.audio.url，顶层键 {list(data.keys())}",
            )
            raise RuntimeError("TTS 响应中无 output.audio.url")

        ext = _extension_from_url(audio_url, "wav")
        blob = await self._download_url(audio_url)
        return blob, ext

    async def _synthesize_cosyvoice(
        self,
        text: str,
        voice: str,
        sample_format: str,
        *,
        model_name: Optional[str] = None,
    ) -> Tuple[bytes, str]:
        synth_url = f"{self.native_root}/services/audio/tts/SpeechSynthesizer"
        model_id = model_name or self.model
        sf = (sample_format or "wav").lower()
        if sf not in ("wav", "mp3", "pcm"):
            sf = "wav"
        payload = {
            "model": model_id,
            "input": {
                "text": text,
                "voice": voice,
                "format": sf,
                "sample_rate": 24000,
            },
        }
        logger.info("TTS", f"CosyVoice POST {synth_url} model={model_id}")
        data = await self._post_native(synth_url, payload, op_name="CosyVoice")

        biz = self._dashscope_business_error(data)
        if biz:
            raise RuntimeError(f"SpeechSynthesizer 业务错误: {biz}")

        audio_url = _audio_url_from_payload(data)
        if not audio_url:
            raise RuntimeError("CosyVoice 响应中无 output.audio.url")

        ext = _extension_from_url(audio_url, sf)
        blob = await self._download_url(audio_url)
        return blob, ext

    async def synthesize(self, text: str, voice: str = "", sample_format: str = "wav") -> bytes:
        self._clear_proxy_env()
        if not text or not text.strip():
            raise ValueError("TTS 文本为空")

        primary_is_cosyvoice = "cosyvoice" in self.model.lower()
        self._last_model_used = self.model

        logger.step(
            "TTS",
            1,
            2,
            f"开始合成 (字数 {len(text)}, primary={self.model})",
        )

        if primary_is_cosyvoice:
            vv = self._normalize_voice(voice, cosyvoice=True)
            logger.info("TTS", f"音色: {vv}")
            blob, ext = await self._synthesize_cosyvoice(text, vv, sample_format)
        else:
            vv = self._normalize_voice(voice, cosyvoice=False)
            logger.info("TTS", f"音色: {vv}")
            try:
                blob, ext = await self._synthesize_qwen_tts(text, vv)
            except Exception as exc:
                logger.warning(
                    "TTS",
                    (
                        "主线路 Qwen-TTS 失败 "
                        f"({type(exc).__name__}: {exc}), "
                        f"回退 CosyVoice {self.fallback_model}"
                    ),
                )
                fb_v = self.fallback_voice or "longanyang"
                self._last_model_used = self.fallback_model
                blob, ext = await self._synthesize_cosyvoice(
                    text,
                    fb_v,
                    sample_format,
                    model_name=self.fallback_model,
                )

        logger.step(
            "TTS",
            2,
            2,
            f"成功 {len(blob)} bytes .{ext} ({self._last_model_used})",
        )
        self._last_ext = ext
        return blob

    async def synthesize_and_save(
        self,
        text: str,
        storage_path: str,
        voice: str = "",
        format: str = "wav",
    ) -> Tuple[str, str]:
        audio_data = await self.synthesize(text, voice=voice, sample_format=format)
        ext = getattr(self, "_last_ext", None) or format or "wav"
        model_used = getattr(self, "_last_model_used", None) or self.model

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        audio_dir = Path(storage_path) / "audio"
        audio_dir.mkdir(parents=True, exist_ok=True)
        audio_file = audio_dir / f"{timestamp}_tts.{ext}"

        with open(audio_file, "wb") as f:
            f.write(audio_data)
        logger.success("TTS", f"已保存 {audio_file}")

        log_file = audio_dir / f"{timestamp}_tts.json"
        with open(log_file, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "timestamp": timestamp,
                    "model": model_used,
                    "chars": len(text),
                    "file": str(audio_file),
                    "bytes": len(audio_data),
                },
                f,
                ensure_ascii=False,
                indent=2,
            )

        mime = (
            "audio/mpeg"
            if ext == "mp3"
            else ("audio/wav" if ext == "wav" else "application/octet-stream")
        )
        return str(audio_file), mime


_tts_service: Optional[TTSService] = None


def get_tts_service() -> TTSService:
    global _tts_service
    if _tts_service is None:
        _tts_service = TTSService()
    return _tts_service
