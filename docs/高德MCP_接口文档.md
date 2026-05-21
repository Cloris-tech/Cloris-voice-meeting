# 高德地图 MCP 服务接口文档

本文档整理了高德地图 MCP (Model Context Protocol) 服务的接入规范和使用方法。

## 1. 概述

高德地图提供了 MCP 服务，支持地理编码、路径规划、POI 搜索等功能。

### 1.1 官方资源

- MCP 服务端概述：https://lbs.amap.com/api/mcp-server
- 快速接入：https://lbs.amap.com/api/mcp-server/gettingstarted
- npm stdio 包：https://www.npmjs.com/package/@amap/amap-maps-mcp-server
- Python MCP SDK：https://github.com/modelcontextprotocol/python-sdk
- 控制台：https://console.amap.com/

## 2. 接入方式

### 2.1 Streamable HTTP（远端 MCP）

适用场景：后端长连接客户端、Cursor

**配置示例**：
```json
{
  "mcpServers": {
    "amap-maps-streamableHTTP": {
      "url": "https://mcp.amap.com/mcp?key=YOUR_API_KEY"
    }
  }
}
```

**URL 格式**：
```
https://mcp.amap.com/mcp?key={AMAP_API_KEY}
```

### 2.2 Node.js stdio（本地 MCP）

适用场景：本地 Agent、子进程 MCP 服务端

**配置示例**：
```json
{
  "mcpServers": {
    "amap-maps": {
      "command": "npx",
      "args": ["-y", "@amap/amap-maps-mcp-server"],
      "env": {
        "AMAP_MAPS_API_KEY": "YOUR_API_KEY"
      }
    }
  }
}
```

**要求**: Node v22.14.0 及以上

## 3. MCP 工具列表

### 3.1 核心工具

| 工具名 | 用途 | 输入 | 输出 |
|--------|------|------|------|
| `maps_geo` | 地理编码：地址 → 经纬度 | 地址文本、城市 | 经纬度、详细地址 |
| `maps_regeocode` | 逆地理编码：经纬度 → 地址 | 经纬度 | 地址信息 |
| `maps_distance` | 距离测量 | 起点、终点、类型 | 距离、时长 |

### 3.2 路径规划工具

| 工具名 | 用途 |
|--------|------|
| `maps_direction_walking` | 步行路径规划 |
| `maps_direction_driving` | 驾车路径规划 |
| `maps_direction_transit_integrated` | 公交路径规划 |

### 3.3 POI 工具

| 工具名 | 用途 |
|--------|------|
| `maps_text_search` | POI 文本搜索 |
| `maps_around_search` | 周边 POI 搜索 |
| `maps_search_detail` | POI 详情查询 |

## 4. 使用流程

### 4.1 推荐实现流程

1. 从 `.env` 读取 `AMAP_MCP_URL` 或用 Key 拼接 URL
2. 使用 MCP Client 连接服务器：`ClientSession.initialize()`
3. 调用 `list_tools()` 获取可用工具列表
4. 使用 `maps_geo` 将两个地址转换为经纬度
5. 调用 `maps_distance` 或路径规划工具计算相遇地点
6. 记录 MCP 交互日志到 Storage

### 4.2 Python 代码示例

```python
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# 方式 1: Streamable HTTP
from mcp.client.sse import sse_client

async def connect_mcp():
    # 创建 SSE 客户端连接
    async with sse_client(
        url="https://mcp.amap.com/mcp?key=YOUR_KEY"
    ) as streams:
        read_stream, write_stream = streams
        
        async with ClientSession(read_stream, write_stream) as session:
            # 初始化
            await session.initialize()
            
            # 列出可用工具
            tools = await session.list_tools()
            
            # 调用地理编码工具
            result = await session.call_tool(
                "maps_geo",
                arguments={"address": "西湖文化广场", "city": "杭州"}
            )
            
            return result
```

## 5. 关键工具详解

### 5.1 maps_geo (地理编码)

**输入参数**：
- `address`: 地址文本 (必选)
- `city`: 城市名称 (可选，推荐)

**输出格式 (MCP 形态)**：
```json
{
  "results": [
    {
      "location": "120.168353,30.278248",
      "formatted_address": "浙江省杭州市西湖区文化广场",
      "city": "杭州市",
      "district": "西湖区"
    }
  ]
}
```

**注意事项**：
- 短词、重名地址务必传 `city` 参数
- 可能返回多个候选结果，优先匹配指定城市
- 兜底使用首条结果时应打印告警

### 5.2 maps_distance (距离测量)

**输入参数**：
- `origins`: 起点经纬度，格式 "lng,lat"
- `destination`: 终点经纬度，格式 "lng,lat"  
- `type`: 距离类型
  - `0`: 直线距离
  - `1`: 驾车距离
  - `3`: 步行距离

**输出格式**：
```json
{
  "distance": "5280",
  "duration": "1200",
  "info": "OK"
}
```

**字段说明**：
- `distance`: 距离，单位米
- `duration`: 时长，单位秒（仅驾车/步行）

## 6. 环境变量配置

| 变量 | 说明 | 必选 |
|------|------|------|
| `AMAP_MCP_URL` | 完整的 Streamable HTTP URL | 推荐 |
| `AMAP_API_KEY` | 高德地图 API Key | 是 |
| `AMAP_MCP_ENABLED` | 是否启用 MCP (true/false) | 否 |
| `AMAP_MCP_DISTANCE_TYPE` | 默认距离类型 (0/1/3) | 否 |
| `AMAP_GEOCODE_DEFAULT_CITY` | 默认城市（如"杭州"） | 推荐 |

## 7. 返回体适配

### 7.1 MCP 形态 vs REST 形态

`maps_geo` 可能返回两种形态：

**MCP 形态**（推荐）：
```json
{
  "results": [
    {"location": "120.168,30.278", "formatted_address": "..."}
  ]
}
```

**REST 形态**：
```json
{
  "status": "1",
  "geocodes": [
    {"location": "120.168,30.278", "formatted_address": "..."}
  ]
}
```

**处理建议**：
- 以实际返回为准，兼容两种形态
- 优先检查 `results` 字段，不存在则检查 `geocodes`

### 7.2 错误处理

```json
{
  "status": "0",
  "info": "INVALID_USER_KEY",
  "infocode": "10001"
}
```

常见错误码：
- `10001`: Key 无效
- `10003`: Key 已过期
- `10004`: Key 访问超出限制
- `10044`: 输入参数错误

## 8. 踩坑与最佳实践

### 8.1 默认城市和多候选

❌ 错误做法：
```python
# 直接使用首条结果，可能定位到错误城市
location = results[0]["location"]
```

✅ 正确做法：
```python
# 优先匹配指定城市，并打印告警
default_city = "杭州"
matched = [r for r in results if r.get("city", "").startswith(default_city)]
if matched:
    location = matched[0]["location"]
else:
    logging.warning(f"未找到 {default_city} 的匹配，使用首条结果")
    location = results[0]["location"]
```

### 8.2 MCP 日志记录

**必须记录的信息**：
1. 请求时间戳
2. 工具名称和参数
3. 原始响应（完整 JSON）
4. 解析后的结果
5. 错误信息（如果有）

**日志存储路径**：
```
storage/mcp_logs/
├── 20260517_143000_request.json   # 请求日志
├── 20260517_143000_response.json  # 响应日志
└── 20260517_143000_summary.txt    # 摘要日志
```

### 8.3 回退机制

MCP 服务失败时，可回退到 REST API：

```python
try:
    # 尝试 MCP
    result = await mcp_client.call_tool("maps_geo", {...})
except Exception as e:
    logging.warning(f"MCP 失败，回退到 REST API: {e}")
    # 回退到 HTTP 地理编码
    result = await http_geocode(address)
```

## 9. 性能优化

### 9.1 连接复用

```python
# ❌ 每次调用都创建新连接
async def geocode(address):
    async with sse_client(url) as streams:
        async with ClientSession(*streams) as session:
            return await session.call_tool(...)

# ✅ 复用长连接
class MCPClient:
    def __init__(self):
        self.session = None
    
    async def initialize(self):
        self.streams = await sse_client(url).__aenter__()
        self.session = await ClientSession(*self.streams).__aenter__()
    
    async def call_tool(self, name, args):
        return await self.session.call_tool(name, arguments=args)
```

### 9.2 批量处理

一次会话中处理多个地址：
```python
async with mcp_session() as session:
    loc1 = await session.call_tool("maps_geo", {"address": addr1})
    loc2 = await session.call_tool("maps_geo", {"address": addr2})
    distance = await session.call_tool("maps_distance", {
        "origins": loc1, "destination": loc2
    })
```

## 10. 测试建议

### 10.1 冒烟测试

```python
async def smoke_test():
    async with mcp_client() as client:
        # 1. 测试连接
        await client.initialize()
        
        # 2. 测试工具列表
        tools = await client.list_tools()
        assert "maps_geo" in [t.name for t in tools]
        
        # 3. 测试地理编码
        result = await client.call_tool("maps_geo", {
            "address": "天安门", 
            "city": "北京"
        })
        assert "results" in result or "geocodes" in result
```

### 10.2 集成测试

测试完整流程：
1. 地址提取
2. 地理编码
3. 距离计算
4. 日志记录

## 11. 参考资料

- [高德开放平台](https://lbs.amap.com/)
- [MCP 协议规范](https://modelcontextprotocol.io/)
- [Python MCP SDK](https://github.com/modelcontextprotocol/python-sdk)

---

**文档更新时间**: 2026-05-17
