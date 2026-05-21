# 🗺️ 智能相遇地点推荐系统

基于语音交互的智能相遇地点推荐应用，前后端分离架构。

## 项目简介

用户通过语音描述自己和朋友的位置，系统通过 AI 能力自动分析并推荐最佳相遇地点，最后以语音形式播报结果。

## 技术架构

### 前端
- **框架**: React 18 + Vite 5
- **端口**: 5177
- **核心功能**: 麦克风录音、音频上传、语音播放

### 后端
- **框架**: FastAPI 0.111
- **端口**: 8013
- **核心功能**: 音频处理、AI 服务调用、业务编排

## 处理流程

```
用户语音输入
    ↓
前端录音 (WebM)
    ↓
上传到后端 /api/process-voice
    ↓
① 阿里云百炼 ASR → 语音转文本
    ↓
② Deepseek → 提取位置槽位
    ↓
③ 高德地图 MCP → 计算相遇地点
    ↓
④ Deepseek → 生成自然语言回答
    ↓
⑤ 阿里云百炼 TTS → 文本转语音
    ↓
前端播放语音结果
```

## 项目结构

```
meeting/
├── frontend/                # 前端项目
│   ├── src/
│   │   ├── components/     # React 组件
│   │   ├── App.jsx         # 主应用
│   │   └── main.jsx        # 入口文件
│   ├── package.json
│   └── vite.config.js
│
├── backend/                 # 后端项目
│   ├── app/
│   │   ├── main.py         # FastAPI 应用
│   │   ├── api.py          # API 路由
│   │   ├── config.py       # 配置管理
│   │   └── utils.py        # 工具函数
│   ├── storage/            # 音频存储目录
│   ├── .env                # 环境配置
│   ├── requirements.txt    # Python 依赖
│   └── run.py              # 启动脚本
│
└── README.md               # 项目文档
```

## 快速开始

### 前端启动

```bash
cd frontend
npm install
npm run dev
```

访问: http://localhost:5177

### 后端启动

```bash
cd backend
pip install -r requirements.txt
python run.py
```

API 文档: http://localhost:8013/docs

## 配置说明

后端配置文件 `backend/.env`:

```env
# 服务配置
SERVER_PORT=8013

# API 密钥配置
BAILIAN_API_KEY=your_key        # 阿里云百炼平台
DEEPSEEK_API_KEY=your_key       # Deepseek API
AMAP_API_KEY=your_key           # 高德地图 API
```

## 开发状态

### ✅ 已完成
- [x] 前端 React 应用框架
- [x] 麦克风录音功能
- [x] 音频文件上传
- [x] FastAPI 后端框架
- [x] 音频接收与存储
- [x] CORS 跨域配置
- [x] **阿里云百炼 ASR 集成（Qwen-ASR Flash）**
- [x] **ASR 识别结果保存**
- [x] **Deepseek 槽位提取（v4-flash）**
- [x] **高德地图 MCP 服务集成**
- [x] **MCP Client 连接（Streamable HTTP）**
- [x] **地理编码和距离计算**
- [x] **中文日志系统**
- [x] **完整的 MCP 交互日志**

### 🚧 进行中
- [ ] Deepseek 回答生成
- [ ] 阿里云百炼 TTS 集成
- [ ] 前端结果展示优化

## API 接口

### POST /api/process-voice

**请求**:
- Content-Type: multipart/form-data
- Body: audio 文件

**响应**:
- Content-Type: audio/mpeg
- Body: TTS 音频流

## 使用示例

1. 打开前端应用 (http://localhost:5177)
2. 点击"开始录音"
3. 说出位置信息，例如：
   > "我在杭州西湖文化广场，我朋友在滨江区网易大厦"
4. 点击"停止录音"
5. 等待 AI 处理
6. 自动播放推荐结果

## 依赖服务

- **阿里云百炼平台**: ASR 和 TTS 服务
- **Deepseek API**: 自然语言理解和生成
- **高德地图 MCP**: 地理位置计算

## 注意事项

1. 需要现代浏览器支持 MediaRecorder API
2. 确保麦克风权限已授权
3. 后端 API 密钥需要正确配置
4. 高德地图 MCP 服务需单独启动

## 开发计划

- [ ] 完善错误处理和重试机制
- [ ] 添加历史记录功能
- [ ] 支持多种音频格式
- [ ] 优化推荐算法
- [ ] 添加地图可视化
- [ ] 支持多人相遇场景

## License

MIT
