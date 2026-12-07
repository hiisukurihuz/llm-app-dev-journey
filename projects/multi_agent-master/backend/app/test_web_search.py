"""
测试阿里云百炼 Web 搜索服务（MCP 协议）
"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def test_mcp_search_service():
    """测试 MCP Web 搜索服务是否可用"""
    print("=" * 60)
    print("🔍 测试阿里云百炼 Web 搜索服务（MCP）")
    print("=" * 60)
    
    # 检查配置
    mcp_url = os.getenv("DASHSCOPE_BASE_URL")
    baidu_ak = os.getenv("BAIDUMAP_AK")
    
    print(f"✓ MCP Server URL: {mcp_url}")
    print(f"✓ 百度地图 AK: {baidu_ak[:20]}...{baidu_ak[-10:] if baidu_ak else 'None'}")
    
    if not mcp_url:
        print("❌ 错误：缺少 MCP Server URL 配置")
        return False
    
    # 尝试连接 MCP 服务器
    try:
        import requests
        
        print("\n📡 尝试连接 MCP 服务器...")
        
        # MCP 使用 SSE (Server-Sent Events) 协议
        # 这里只是测试连接，不是实际调用
        response = requests.get(
            mcp_url,
            headers={
                "Accept": "text/event-stream",
                "Authorization": f"Bearer {os.getenv('AL_BAILIAN_API_KEY')}"
            },
            timeout=5
        )
        
        if response.status_code == 200:
            print("✅ MCP 服务器连接成功！")
            print(f"   响应状态码: {response.status_code}")
            return True
        elif response.status_code == 401:
            print("⚠️ 认证失败，请检查 API Key 是否正确")
            return False
        elif response.status_code == 404:
            print("⚠️ MCP 服务端点不存在，可能服务未开通")
            print("   请在阿里云百炼控制台开通 Web 搜索服务")
            return False
        else:
            print(f"⚠️ 连接异常，状态码: {response.status_code}")
            print(f"   响应: {response.text[:200]}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ 连接超时，请检查网络连接")
        return False
    except requests.exceptions.ConnectionError:
        print("❌ 无法连接到 MCP 服务器")
        return False
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        return False


def check_bailian_console():
    """检查阿里云百炼控制台的提示"""
    print("\n" + "=" * 60)
    print(" 如何开通 Web 搜索服务")
    print("=" * 60)
    print("""
1. 访问阿里云百炼控制台：
   https://bailian.console.aliyun.com/

2. 登录你的阿里云账号

3. 在左侧导航栏找到以下任一入口：
   - "应用中心" → "插件市场"
   - "工具与服务" → "MCP 服务"
   - "能力广场" → "搜索服务"

4. 搜索关键词：
   - "Web Search"
   - "网络搜索"
   - "通义千问搜索"

5. 找到服务后点击"开通"或"启用"

6. 开通后，系统会提供 MCP Server URL
   （你已经在 .env 中配置了）

7. 重新运行此测试脚本验证
""")
    print("=" * 60)


if __name__ == "__main__":
    print("\n 开始测试 Web 搜索服务...\n")
    
    # 运行测试
    search_ok = test_mcp_search_service()
    
    # 如果失败，显示开通指南
    if not search_ok:
        check_bailian_console()
    
    # 总结
    print("\n" + "=" * 60)
    print("📊 测试结果")
    print("=" * 60)
    print(f"Web 搜索服务: {'✅ 可用' if search_ok else '❌ 需要开通'}")
    print("=" * 60)
    
    if search_ok:
        print("\n🎉 Web 搜索服务已就绪，可以在多智能体系统中使用了！")
    else:
        print("\n⚠️ 请按照上述步骤在阿里云百炼控制台开通 Web 搜索服务。")
