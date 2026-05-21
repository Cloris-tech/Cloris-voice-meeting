# ASR 集成说明

## 概述

后端已成功集成阿里云百炼平台的 Qwen-ASR Flash 模型，实现语音识别功能。

## 实现方式

### 1. 技术选型
- **模型**: Qwen3-ASR-Flash
- **调用方式**: HTTP RESTful API（OpenAI 兼容模式）
- **音频格式**: BASE64 编码

### 2. 核心功能

#### ASRService 类
位置：`backend/app/services/asr_service.py`

**主要方法**:
- `transcribe()`: 语音识别，返回文本
- `transcribe_and_save()`: 识别并保存结果到文件

**特性**:
- 自动清除代理环境变量
- 支持多种音频格式（WebM, MP3, WAV 等）
- Base64 编码上传
- 文件大小检查（建议不超过 7MB）
- 识别结果自动保存

### 3. 处理流程

```
前端音频文件
    ↓
后端接收并保存 (storage/*.webm)
    ↓
读取并 Base64 编码
    ↓
调用百炼 ASR API
    ↓
保存识别文本 (storage/*_asr.txt)
    ↓
返回识别结果
```

### 4. API 调用示例

**请求格式**:
```json
{
    "model": "qwen3-asr-flash",
    "messages": [
        {
            "role": "user",
            "content": [
                {
                    "type": "input_audio",
                    "input_audio": {
                        "data": "data:audio/webm;base64,..."
                    }
                }
            ]
        }
    ],
    "stream": false,
    "asr_options": {
        "language": "zh",
        "enable_itn": true
    }
}
```

**响应格式**:
```json
{
    "choices": [
        {
            "message": {
                "content": "我在西湖文化广场，我朋友在滨江区网易大厦"
            }
        }
    ],
    "usage": {
        "total_tokens": 15
    }
}
```

## 配置说明

### 必需配置
在 `.env` 文件中设置：

```env
# 百炼平台 API Key（必填）
DASHSCOPE_API_KEY=sk-xxxxxxxxxx

# API 端点（默认国内）
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1

# ASR 模型名称
ASR_MODEL=qwen3-asr-flash
```

### 获取 API Key
1. 访问 [百炼平台控制台](https://bailian.console.aliyun.com/)
2. 进入 "API-KEY 管理"
3. 创建新的 API Key
4. 复制并填入 `.env` 文件

## 存储结构

```
storage/
├── 20260517_134851_789215.webm        # 原始音频文件
├── 20260517_134852_123456_asr.txt     # ASR 识别文本
├── 20260517_134900_234567.webm
└── 20260517_134901_345678_asr.txt
```

## 注意事项

### 1. 代理配置
ASR 服务会自动清除以下环境变量：
- `HTTP_PROXY`
- `HTTPS_PROXY`
- `http_proxy`
- `https_proxy`
- `ALL_PROXY`
- `NO_PROXY`

如果您的网络需要代理，请在调用前确保代理已正确配置。

### 2. 文件大小限制
- Base64 编码会增加约 33% 的体积
- 建议原始音频文件不超过 7MB
- 编码后总大小不超过 10MB

### 3. 支持的音频格式
- WebM (audio/webm)
- MP3 (audio/mpeg)
- WAV (audio/wav)
- M4A (audio/mp4)
- OGG (audio/ogg)

### 4. 超时设置
- HTTP 请求超时：60 秒
- 建议音频时长不超过 5 分钟

### 5. 错误处理
常见错误码：
- `400`: 文件格式错误或参数错误
- `401`: API Key 无效
- `413`: 文件过大
- `429`: 请求频率超限
- `500`: 服务器错误

## 测试方法

### 1. 通过前端测试
1. 启动后端服务：`python run.py`
2. 启动前端服务：`npm run dev`
3. 访问 http://localhost:5177
4. 点击录音，说话后停止
5. 查看控制台日志和 `storage/` 目录

### 2. 通过 API 文档测试
1. 访问 http://localhost:8013/docs
2. 找到 `/api/process-voice` 接口
3. 上传音频文件
4. 查看响应中的 `text` 字段

### 3. 查看识别结果
```bash
# 查看最新的 ASR 识别文本
cat storage/*_asr.txt | tail -1
```

## 集成状态

✅ **已完成**:
- ASR 服务模块封装
- Base64 编码支持
- 自动保存识别结果
- 错误处理和日志
- API 集成

⏳ **待集成**:
- Deepseek 槽位提取
- 高德地图 MCP
- Deepseek 回答生成
- TTS 语音合成

## 相关文档

- [百炼接口文档](./百炼_接口文档.md)
- [后端 README](../backend/README.md)
- [项目 README](../README.md)

---

**更新时间**: 2026-05-17
