# 高德 MCP stdio 模式使用说明

## 问题背景

Streamable HTTP 模式的高德 MCP 服务（`https://mcp.amap.com`）连接失败：
- `httpcore.ConnectError` - TLS 握手失败
- 可能原因：网络防火墙、代理设置、服务器不可达

## 解决方案：使用本地 stdio 模式

stdio 模式通过本地 Node.js 进程运行高德 MCP 服务器，避免网络问题。

### 工作原理

```
Python FastAPI
    ↓ (stdio: 标准输入/输出)
本地 npx 进程 (@amap/amap-maps-mcp-server)
    ↓ (HTTP)
高德地图 API
```

### 前置要求

**必须安装 Node.js v22.14.0 或更高版本**

#### 检查 Node.js 版本

```bash
node --version
```

#### 安装 Node.js（如果需要）

下载链接：https://nodejs.org/

建议安装 LTS 版本（Long Term Support）

### 使用步骤

#### 1. 确认 Node.js 已安装

```bash
# 检查 Node.js
node --version
# 应该显示：v22.x.x 或更高

# 检查 npx
npx --version
# 应该显示版本号
```

#### 2. 测试高德 MCP 包

```bash
# 测试安装（会自动下载）
npx -y @amap/amap-maps-mcp-server --help
```

#### 3. 重启后端服务

```bash
cd C:\Users\77908\Desktop\Vibecoding\meeting\backend
python run.py
```

#### 4. 测试

使用前端录音测试，观察日志：

```
[步骤] 高德MCP-Stdio: [1/3] 地理编码: 上海游泳馆
[步骤] 高德MCP-Stdio: [2/3] MCP stdio 连接已建立
[步骤] 高德MCP-Stdio: [3/3] 成功: (121.xxx, 31.xxx)
```

### 代码更改

#### 新建文件

- `backend/app/services/amap_mcp_stdio.py` - stdio 模式 MCP 服务

#### 修改文件

- `backend/app/api.py` - 切换到 stdio 服务

```python
# 修改前
from app.services.amap_mcp_service import get_amap_mcp_service
mcp_service = get_amap_mcp_service()

# 修改后
from app.services.amap_mcp_stdio import get_amap_mcp_stdio_service
mcp_service = get_amap_mcp_stdio_service()
```

### 优势

✅ 避免网络连接问题
✅ 不需要配置代理
✅ 本地进程通信更稳定
✅ 自动管理生命周期

### 注意事项

1. **每次调用会启动新的 npx 进程**
   - 第一次调用会自动下载 `@amap/amap-maps-mcp-server`
   - 后续调用使用缓存，速度较快

2. **性能考虑**
   - stdio 模式比 HTTP 稍慢（需要启动进程）
   - 但比网络连接超时快得多

3. **环境变量**
   - API Key 通过环境变量 `AMAP_MAPS_API_KEY` 传递给 npx 进程
   - 从 `.env` 文件的 `AMAP_API_KEY` 读取

### 故障排查

#### 问题 1: npx 命令不存在

```bash
# 解决：安装 Node.js
https://nodejs.org/
```

#### 问题 2: Node.js 版本过低

```bash
# 检查版本
node --version

# 升级到 v22.14.0+
```

#### 问题 3: npx 下载失败

```bash
# 手动安装
npm install -g @amap/amap-maps-mcp-server

# 或配置 npm 镜像
npm config set registry https://registry.npmmirror.com
```

#### 问题 4: 仍然连接失败

检查日志文件：
- `storage/YYYYMMDD_HHMMSS_xxxxxx_mcp_stdio_geo_error.json`
- `storage/logs/YYYYMMDD.log`

### 参考资料

- 高德 MCP 官方文档：https://lbs.amap.com/api/mcp-server
- npm 包地址：https://www.npmjs.com/package/@amap/amap-maps-mcp-server
- Node.js 下载：https://nodejs.org/

### 切换回 HTTP 模式（可选）

如果网络问题解决，可以切换回 Streamable HTTP 模式：

在 `backend/app/api.py` 中：

```python
# HTTP 模式（需要网络）
from app.services.amap_mcp_service import get_amap_mcp_service
mcp_service = get_amap_mcp_service()
```
