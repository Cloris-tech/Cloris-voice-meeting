# 智能相遇地点推荐 - 前端

基于 React + Vite 构建的前端应用，提供语音交互的相遇地点推荐服务。

## 功能特性

- 🎤 麦克风录音功能
- 📤 音频文件上传到后端
- 🔊 自动播放 AI 语音回答
- 💫 现代化 UI 设计
- 📱 响应式布局

## 技术栈

- **框架**: React 18.3
- **构建工具**: Vite 5.3
- **HTTP 客户端**: Axios 1.7
- **样式**: 原生 CSS

## 端口配置

- **前端端口**: 5177
- **后端 API**: http://localhost:8013

## 安装依赖

```bash
cd frontend
npm install
```

## 启动开发服务器

```bash
npm run dev
```

访问: http://localhost:5177

## 构建生产版本

```bash
npm run build
```

## 项目结构

```
frontend/
├── src/
│   ├── components/
│   │   ├── VoiceRecorder.jsx    # 录音组件
│   │   └── VoiceRecorder.css    # 录音组件样式
│   ├── App.jsx                  # 主应用组件
│   ├── App.css                  # 应用样式
│   ├── main.jsx                 # React 入口
│   └── index.css                # 全局样式
├── index.html                   # HTML 入口
├── vite.config.js               # Vite 配置
└── package.json                 # 依赖配置
```

## API 接口

### POST /api/process-voice

上传音频文件并获取 AI 语音回答

**请求**:
- Content-Type: multipart/form-data
- Body: audio 文件 (webm 格式)

**响应**:
- Content-Type: audio/mpeg
- Body: TTS 生成的音频文件

## 使用说明

1. 点击"开始录音"按钮
2. 清晰描述你和朋友的位置，例如：
   - "我在西湖文化广场，我朋友在滨江区网易大厦"
   - "我在杭州东站，朋友在西湖边"
3. 点击"停止录音"
4. 等待 AI 处理并播放推荐结果

## 浏览器兼容性

需要支持以下 API 的现代浏览器:
- MediaRecorder API
- getUserMedia API
- Web Audio API

推荐使用最新版本的 Chrome、Firefox、Edge 或 Safari。
