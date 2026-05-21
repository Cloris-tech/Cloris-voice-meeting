# Deepseek API 接口文档

本文档整理了项目中使用的 Deepseek API 接口规范。

## 1. 基本信息

### 1.1 API 端点

**Base URL**: `https://api.deepseek.com`

**聊天接口**: `https://api.deepseek.com/chat/completions`

### 1.2 认证方式

**请求头**:
```http
Authorization: Bearer {DEEPSEEK_API_KEY}
Content-Type: application/json
```

### 1.3 可用模型（2026年）

推荐使用以下新模型：
- `deepseek-v4-pro`: 高性能模型
- `deepseek-v4-flash`: 快速响应模型
- `deepseek-reasoner`: 推理模型

**注意**: 以下模型将于 2026/07/24 弃用：
- `deepseek-chat` (对应 deepseek-v4-flash 非思考模式)
- `deepseek-reasoner` (对应 deepseek-v4-flash 思考模式)

## 2. 聊天接口

### 2.1 基本请求格式

```bash
curl https://api.deepseek.com/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer ${DEEPSEEK_API_KEY}" \
  -d '{
    "model": "deepseek-v4-flash",
    "messages": [
      {"role": "system", "content": "You are a helpful assistant."},
      {"role": "user", "content": "Hello!"}
    ],
    "stream": false
  }'
```

### 2.2 请求参数

| 参数 | 类型 | 必选 | 说明 |
|------|------|------|------|
| model | string | 是 | 模型名称 |
| messages | array | 是 | 消息列表 |
| stream | boolean | 否 | 是否流式输出，默认 false |
| temperature | float | 否 | 温度参数，0-2，默认 1 |
| max_tokens | integer | 否 | 最大输出 token 数 |
| top_p | float | 否 | 核采样参数，0-1 |
| response_format | object | 否 | 响应格式配置 |

### 2.3 Messages 格式

```json
[
  {
    "role": "system",
    "content": "系统提示词"
  },
  {
    "role": "user", 
    "content": "用户输入"
  },
  {
    "role": "assistant",
    "content": "助手回复"
  }
]
```

**角色类型**:
- `system`: 系统提示，定义助手行为
- `user`: 用户消息
- `assistant`: 助手回复（多轮对话时需要）

### 2.4 JSON 输出模式

要获得结构化的 JSON 响应：

1. 在 system prompt 中包含 "json" 关键词
2. 设置 `response_format` 参数：

```json
{
  "model": "deepseek-v4-flash",
  "messages": [
    {
      "role": "system",
      "content": "You are a helpful assistant that outputs in JSON format."
    },
    {
      "role": "user",
      "content": "Extract locations from: 我在西湖，朋友在滨江"
    }
  ],
  "response_format": {"type": "json_object"},
  "stream": false
}
```

## 3. 响应格式

### 3.1 非流式响应

```json
{
  "id": "chatcmpl-xxx",
  "object": "chat.completion",
  "created": 1234567890,
  "model": "deepseek-v4-flash",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "Hello! How can I assist you today?"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 10,
    "completion_tokens": 20,
    "total_tokens": 30
  }
}
```

### 3.2 流式响应

每个数据块格式：
```
data: {"id":"chatcmpl-xxx","object":"chat.completion.chunk","created":1234567890,"model":"deepseek-v4-flash","choices":[{"index":0,"delta":{"content":"Hello"},"finish_reason":null}]}

data: [DONE]
```

### 3.3 响应字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| choices[].message.content | string | 模型生成的回复内容 |
| choices[].finish_reason | string | 完成原因：stop(正常), length(超长) |
| usage.total_tokens | integer | 总 token 消耗 |

## 4. 错误码

| HTTP 状态码 | 错误信息 | 说明 | 解决方法 |
|------------|---------|------|---------|
| 401 | Unauthorized | 认证失败 | 检查 API Key |
| 402 | Payment Required | 余额不足 | 账户充值 |
| 429 | Too Many Requests | 请求速率限制 | 降低请求频率 |
| 500 | Internal Server Error | 服务器错误 | 稍后重试 |

## 5. 最佳实践

### 5.1 槽位提取示例

```json
{
  "model": "deepseek-v4-flash",
  "messages": [
    {
      "role": "system",
      "content": "你是一个地址提取助手。从用户输入中提取两个地址，以 JSON 格式输出。格式：{\"location1\": \"地址1\", \"location2\": \"地址2\"}"
    },
    {
      "role": "user",
      "content": "我在西湖文化广场，我朋友在滨江区网易大厦"
    }
  ],
  "response_format": {"type": "json_object"},
  "temperature": 0.1,
  "stream": false
}
```

期望输出：
```json
{
  "location1": "西湖文化广场",
  "location2": "滨江区网易大厦"
}
```

### 5.2 多轮对话

累积所有历史消息：
```json
{
  "messages": [
    {"role": "user", "content": "世界最高的山是什么？"},
    {"role": "assistant", "content": "世界最高的山是珠穆朗玛峰。"},
    {"role": "user", "content": "第二高的呢？"}
  ]
}
```

### 5.3 超时处理

- 非流式请求：持续返回空行，30 分钟后超时
- 流式请求：返回 SSE keep-alive 注释 (`: keep-alive`)
- 建议设置合理的超时时间（如 60 秒）

## 6. 注意事项

1. **API Key 安全**: 不要在前端代码中暴露 API Key
2. **速率限制**: 注意 API 调用频率，避免触发 429 错误
3. **Token 限制**: 注意上下文长度限制
4. **JSON 模式**: 使用 `response_format` 确保输出格式
5. **温度参数**: 槽位提取建议使用较低的 temperature (0-0.3)

## 7. 参考链接

- [DeepSeek API 文档](https://platform.deepseek.com/api-docs/zh-cn/)
- [快速开始](https://platform.deepseek.com/api-docs/zh-cn/guides/json_mode/)
- [控制台](https://platform.deepseek.com/)

---

**文档更新时间**: 2026-05-17
