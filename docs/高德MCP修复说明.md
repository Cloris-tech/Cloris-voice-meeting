# 高德 MCP 修复说明

## 问题原因

之前使用了错误的 MCP 客户端（`sse_client`），导致连接超时。高德 MCP 服务需要使用 `streamable_http_client`。

## 修复内容

### 1. 修正 MCP 客户端类型

**文件**: `backend/app/services/amap_mcp_service.py`

- **修改前**: 使用 `sse_client`
- **修改后**: 使用 `streamable_http_client`
- **原因**: 高德 MCP 服务是 Streamable HTTP 模式，不是 SSE 模式

### 2. 修正 streams 解包方式

**文件**: `backend/app/services/amap_mcp_service.py`

- **修改前**: `read_stream, write_stream = self.streams[0], self.streams[1]`
- **修改后**: `read_stream, write_stream, *_ = self.streams`
- **原因**: 避免 SDK 升级后出现 "too many values to unpack" 错误

### 3. 移除 HTTP REST API 回退逻辑

**文件**: `backend/app/api.py`

- **修改**: 完全移除 HTTP REST API 回退，只使用 MCP
- **原因**: 按用户要求，只使用高德 MCP，不使用 API

### 4. 升级 MCP 版本要求

**文件**: `backend/requirements.txt`

- **修改前**: `mcp>=1.0.0`
- **修改后**: `mcp>=1.14.0`
- **原因**: 确保使用稳定版本，支持 `streamable_http_client`

## 使用步骤

### 1. 升级 MCP 包

```bash
pip install --upgrade mcp>=1.14.0
```

### 2. 重启后端服务

```bash
# 按 Ctrl+C 停止当前服务
python run.py
```

### 3. 测试 MCP 连接

启动后应该看到类似日志：

```
[步骤] 高德MCP: [1/1] 建立 MCP 连接
[成功] 高德MCP: 连接建立成功
[信息] 高德MCP: 可用工具: maps_geo, maps_distance, maps_regeocode, ...
```

## 预期行为

### 成功情况

1. MCP 连接建立成功
2. 列出可用工具（`maps_geo`, `maps_distance` 等）
3. 地理编码成功
4. 计算距离成功
5. 生成语音响应
6. 返回音频文件

### 失败处理

如果 MCP 连接失败：
- 不再回退到 HTTP REST API
- 直接抛出异常，返回 500 错误
- 日志中会显示详细的错误堆栈

## 参考资料

- 高德 MCP 技能文档: `.cursor/skills/amap-mcp-service/SKILL.md`
- MCP Python SDK: https://github.com/modelcontextprotocol/python-sdk
