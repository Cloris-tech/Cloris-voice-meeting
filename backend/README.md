# 智能相遇地点推荐 - 后端服务

基于 FastAPI 构建的后端 API 服务，整合 ASR、NLP、地图服务和 TTS 能力。

## 功能特性

- 🎤 接收前端音频文件
- 💾 音频文件存储管理
- 🗣️ 语音识别（ASR - 阿里云百炼平台）
- 🧠 智能槽位提取（Deepseek）
- 🗺️ 地点推荐计算（高德地图 MCP）
- 📝 自然语言生成（Deepseek）
- 🔊 语音合成（TTS - 阿里云百炼平台）

## 技术栈

- **框架**: FastAPI 0.111
- **ASGI 服务器**: Uvicorn 0.30
- **配置管理**: Pydantic Settings
- **HTTP 客户端**: HTTPX
- **异步文件操作**: aiofiles

## 项目结构

```
backend/
├── app/
│   ├── __init__.py          # 包初始化
│   ├── main.py              # FastAPI 应用入口
│   ├── config.py            # 配置管理
│   ├── api.py               # API 路由
│   └── utils.py             # 工具函数
├── storage/                 # 音频文件存储目录（自动创建）
├── .env                     # 环境配置
├── requirements.txt         # Python 依赖
├── run.py                   # 启动脚本
└── README.md               # 项目文档
```

## 环境配置

在 `.env` 文件中配置以下参数：

```env
# 服务配置
SERVER_HOST=0.0.0.0
SERVER_PORT=8013

# 存储配置
STORAGE_PATH=./storage

# 阿里云百炼平台配置
DASHSCOPE_API_KEY=your_dashscope_api_key_here
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
ASR_MODEL=qwen3-asr-flash

# Deepseek API 配置
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_API_ENDPOINT=https://api.deepseek.com/v1

# 高德地图 API 配置
AMAP_API_KEY=your_amap_api_key_here

# CORS 配置
ALLOWED_ORIGINS=http://localhost:5177,http://127.0.0.1:5177
```

## 安装依赖

```bash
cd backend
pip install -r requirements.txt
```

## 启动服务

```bash
python run.py
```

或使用 uvicorn 命令：

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8013 --reload
```

服务启动后访问：
- API 文档: http://localhost:8013/docs
- 健康检查: http://localhost:8013/health

## API 接口

### POST /api/process-voice

处理语音请求的主接口

**请求**:
- Content-Type: multipart/form-data
- Body: 
  - `audio`: 音频文件 (File)

**处理流程**:
1. 接收并保存音频文件
2. 调用百炼 ASR 转换为文本
3. Deepseek 提取位置槽位
4. 高德地图计算相遇地点
5. Deepseek 生成自然语言回答
6. 百炼 TTS 合成语音

**响应**:
- Content-Type: audio/mpeg
- Body: TTS 生成的音频文件

### GET /api/test

测试接口，验证服务是否正常运行

**响应**:
```json
{
  "status": "ok",
  "message": "API 正常运行",
  "storage_path": "./storage"
}
```

### GET /health

健康检查接口

**响应**:
```json
{
  "status": "healthy"
}
```

## 开发状态

### ✅ 已实现
- [x] FastAPI 应用基础框架
- [x] CORS 跨域配置
- [x] 音频文件接收与保存
- [x] 配置管理（.env）
- [x] 存储目录管理
- [x] **阿里云百炼 ASR 集成（Qwen-ASR Flash）**
- [x] **ASR 识别结果保存**
- [x] **Deepseek 槽位提取服务**
- [x] **高德地图 MCP 服务集成**
- [x] **MCP Client 连接 (Streamable HTTP)**
- [x] **中文日志系统**
- [x] **完整 MCP 交互日志记录**
- [x] **地理编码和距离计算**

### 🚧 待实现
- [ ] Deepseek 回答生成
- [ ] 阿里云百炼 TTS 集成
- [ ] POI 推荐（周边搜索）
- [ ] 前端结果展示优化

## 存储管理

音频文件保存在 `storage/` 目录下，文件命名格式：

```
{YYYYMMDD}_{HHMMSS}_{microseconds}.{extension}
```

例如：`20260517_122345_123456.webm`

## 错误处理

API 使用标准 HTTP 状态码：

- `200`: 成功
- `400`: 客户端错误（如文件类型错误）
- `500`: 服务器错误

错误响应格式：
```json
{
  "detail": "错误描述信息"
}
```

## 日志

服务使用 uvicorn 的日志系统，日志级别为 INFO。

## 注意事项

1. 确保 `.env` 文件中的 API 密钥已正确配置
2. 高德地图 MCP 服务需要单独启动
3. 音频文件会持久化保存，注意定期清理
4. 生产环境建议使用 Gunicorn + Uvicorn 部署
