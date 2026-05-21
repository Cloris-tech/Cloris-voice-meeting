"""
网络连接诊断脚本
测试 Deepseek API 和高德 MCP 的连接
"""
import asyncio
import httpx
from app.config import settings

async def test_deepseek():
    """测试 Deepseek API 连接"""
    print("\n=== 测试 Deepseek API 连接 ===")
    print(f"端点: {settings.DEEPSEEK_API_ENDPOINT}")
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # 简单的 ping 测试
            response = await client.post(
                f"{settings.DEEPSEEK_API_ENDPOINT}/chat/completions",
                headers={"Authorization": f"Bearer {settings.DEEPSEEK_API_KEY}"},
                json={
                    "model": "deepseek-v4-flash",
                    "messages": [{"role": "user", "content": "hi"}],
                    "max_tokens": 10
                }
            )
            print(f"✅ 连接成功! 状态码: {response.status_code}")
            if response.status_code == 402:
                print("⚠️  账户余额不足")
            return True
    except httpx.ConnectError as e:
        print(f"❌ 连接失败: {e}")
        print("可能原因:")
        print("  1. 网络连接问题")
        print("  2. 防火墙/代理阻止")
        print("  3. DNS 解析失败")
        return False
    except httpx.TimeoutException:
        print("❌ 连接超时")
        return False
    except Exception as e:
        print(f"❌ 未知错误: {e}")
        return False


async def test_amap_mcp():
    """测试高德 MCP 连接"""
    print("\n=== 测试高德 MCP 连接 ===")
    mcp_url = f"https://mcp.amap.com/mcp?key={settings.AMAP_API_KEY}"
    print(f"端点: {mcp_url[:50]}...")
    
    try:
        from mcp.client.streamable_http import streamable_http_client
        from mcp import ClientSession
        
        print("正在建立 MCP 连接...")
        async with streamable_http_client(mcp_url) as streams:
            read_stream, write_stream, *_ = streams
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                print("✅ MCP 连接成功!")
                
                tools = await session.list_tools()
                tool_names = [tool.name for tool in tools.tools]
                print(f"可用工具: {', '.join(tool_names[:5])}...")
                return True
    except Exception as e:
        print(f"❌ MCP 连接失败: {type(e).__name__}")
        
        # 详细错误信息
        import traceback
        error_detail = traceback.format_exc()
        print("\n详细错误:")
        print(error_detail)
        
        # 尝试提取根本原因
        if "ConnectTimeout" in str(error_detail):
            print("❌ 根本原因: 连接超时 (TLS 握手失败)")
            print("  - 可能是网络问题或服务端不可达")
        elif "405" in str(error_detail):
            print("❌ 根本原因: HTTP 405 Method Not Allowed")
            print("  - MCP 端点不支持当前请求方法")
            print("  - 可能 MCP URL 不正确")
        elif "401" in str(error_detail) or "403" in str(error_detail):
            print("❌ 根本原因: 认证失败")
            print("  - API Key 可能无效或过期")
        
        return False


async def main():
    print("========== 网络连接诊断 ==========")
    print(f"Deepseek API Key: {settings.DEEPSEEK_API_KEY[:20]}...")
    print(f"高德 API Key: {settings.AMAP_API_KEY[:20]}...")
    
    # 测试 Deepseek
    deepseek_ok = await test_deepseek()
    
    # 测试高德 MCP
    amap_ok = await test_amap_mcp()
    
    # 总结
    print("\n========== 诊断结果 ==========")
    print(f"Deepseek API: {'✅ 可用' if deepseek_ok else '❌ 不可用'}")
    print(f"高德 MCP: {'✅ 可用' if amap_ok else '❌ 不可用'}")
    
    if not deepseek_ok or not amap_ok:
        print("\n建议:")
        print("1. 检查网络连接")
        print("2. 确认 API Key 有效")
        print("3. 检查防火墙/代理设置")
        print("4. 如果使用代理，请配置或禁用代理")


if __name__ == "__main__":
    asyncio.run(main())
