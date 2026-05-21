# 高德 MCP 连接问题修复说明

## 问题分析

### 错误信息

```
RuntimeError: Cannot send a request, as the client has been closed.
RuntimeError: Attempted to exit cancel scope in a different task than it was entered in
```

### 根本原因

**异步上下文管理错误** - 之前的实现手动调用 `__aenter__()` 和 `__aexit__()`，导致：

1. **生命周期混乱**: 手动管理异步上下文，导致在不同的 asyncio task 中进入和退出 cancel scope
2. **连接复用问题**: 使用单例模式复用连接，但 MCP 连接不应跨请求复用
3. **过早关闭**: 连接在使用前就被关闭，导致 "client has been closed" 错误

## 修复方案

### 核心改动

**文件**: `backend/app/services/amap_mcp_service.py`

#### 修复前（错误❌）

```python
class AmapMCPService:
    async def initialize(self):
        # 错误：手动调用 __aenter__()
        self.streams = await streamable_http_client(self.mcp_url).__aenter__()
        read_stream, write_stream = self.streams[0], self.streams[1]
        
        session_context = ClientSession(read_stream, write_stream)
        self.session = await session_context.__aenter__()
        # ... 连接复用
    
    async def close(self):
        # 需要手动关闭
        if self.session:
            await self.session.__aexit__(None, None, None)
```

#### 修复后（正确✅）

```python
class AmapMCPService:
    async def geocode(self, address: str, ...):
        # 正确：使用 async with 自动管理生命周期
        async with streamable_http_client(self.mcp_url) as streams:
            read_stream, write_stream, *_ = streams
            
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool("maps_geo", arguments=...)
                # 离开 with 块时自动清理
                return result
```

### 关键改进

1. ✅ **使用 `async with`**: 正确管理异步上下文生命周期
2. ✅ **每次创建新连接**: 避免跨请求复用导致的状态混乱
3. ✅ **自动清理**: 离开 with 块时自动关闭连接，无需手动 close()
4. ✅ **解包安全**: 使用 `*_` 避免 SDK 升级时的 unpack 错误

### API 层改动

**文件**: `backend/app/api.py`

- 移除 `mcp_service = None` 变量
- 移除 `finally` 块中的手动 close() 调用
- 每次调用时创建新的服务实例

## 测试步骤

### 1. 重启后端服务

```bash
# 停止当前服务 (Ctrl+C)
# 重新启动
cd C:\Users\77908\Desktop\Vibecoding\meeting\backend
python run.py
```

### 2. 测试请求

使用前端录音测试，或使用 curl：

```bash
curl -X POST http://localhost:8013/api/process-voice \
  -F "audio=@test.webm"
```

### 3. 预期结果

日志中应该看到：

```
[步骤] 高德MCP: [1/3] 地理编码: 上海游泳馆
[步骤] 高德MCP: [2/3] MCP 连接已建立
[步骤] 高德MCP: [3/3] 成功: (121.xxx, 31.xxx)
[步骤] 高德MCP: [1/3] 计算距离和中点
[步骤] 高德MCP: [2/3] MCP 连接已建立
[步骤] 高德MCP: [3/3] 计算完成: 距离 X.XXkm, 时长 XX分钟
```

## 技术要点

### MCP 连接最佳实践

1. **短连接模式**: 每次请求建立新连接，用完即释放
2. **异步上下文**: 使用 `async with` 确保正确的清理顺序
3. **错误隔离**: 每个请求独立，避免一个失败影响其他请求

### 为什么不能复用连接？

MCP Streamable HTTP 是基于 SSE (Server-Sent Events) 的长连接：

- ❌ **不应该**: 在多个请求间复用同一个 session
- ✅ **应该**: 每个请求建立独立的连接
- **原因**: 
  - SSE 连接是单向的，服务器推送数据
  - 多个并发请求会导致消息路由混乱
  - 连接状态无法在不同的 asyncio task 间安全共享

## 相关文档

- MCP Python SDK: https://github.com/modelcontextprotocol/python-sdk
- 高德 MCP 文档: https://lbs.amap.com/api/mcp-server
- Python asyncio 上下文管理: https://docs.python.org/3/reference/datamodel.html#async-context-managers
