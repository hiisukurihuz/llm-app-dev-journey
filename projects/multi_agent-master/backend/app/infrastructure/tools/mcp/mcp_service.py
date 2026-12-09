#MCP服务客户端
#百炼搜索的MCP服务配置
import httpx
from app.config.settings import settings
from infrastructure.logging.logger import logger
from langchain_mcp_adapters.client import MultiServerMCPClient
import json

#=============================== 百炼搜索 ===============================
DASHSCOPE_MCP_CONNECTION = {
    "dashscope_web_search": {
        "transport": "streamable-http",  # 改为 streamable-http
        "url": settings.DASHSCOPE_BASE_URL,
        "headers": {
            "Authorization": f"Bearer {settings.AL_BAILIAN_API_KEY}",
            "Content-Type": "application/json"
        },
        "timeout": 60,
    }
}

#=============================== 高德地图 ===============================
AMAP_MCP_CONNECTION = {
    "amap_maps": {
        "transport": "streamable-http",
        "url": f"https://mcp.amap.com/mcp?key={settings.AMAP_KEY}",
        "timeout": 60,
    }
}


_mcp_tools_cache=None

async def get_mcp_tools():
    """
    异步获取MCP服务配置
    """
    global _mcp_tools_cache
    if _mcp_tools_cache is not None:  # 已缓存则直接返回
        return _mcp_tools_cache
    try:
        all_connections ={}

        all_connections.update(DASHSCOPE_MCP_CONNECTION)  #百炼URL和KEY

        if settings.AMAP_KEY: #如果高德地图key存在
            all_connections.update(AMAP_MCP_CONNECTION)
        else:
            logger.warning("[MCP] 高德地图服务需要配置AMAP_KEY")

        client=MultiServerMCPClient(
            connections=all_connections,
        )
        tools= await client.get_tools()
        _mcp_tools_cache=tools
        print(f"成功加载{len(tools)}个MCP工具")
        return tools


    except Exception as e:
        logger.warning(f"[MCP] 获取MCP工具配置失败: {e}")
        _mcp_tools_cache=[]
        return []

def reset_mcp_tools_cache():
    global _mcp_tools_cache
    _mcp_tools_cache=None



async def run_web_search_test(tools):
    """测试百炼搜索功能"""
    print("\n" + "=" * 60)
    print("[测试 3] 真实搜索测试 - 南京天气")
    print("=" * 60)

    search_tool = next((t for t in tools if 'search' in t.name.lower() or 'web' in t.name.lower()), None)

    if not search_tool:
        print("\n[WARN] 未找到搜索工具")
        return

    print(f"\n使用工具: {search_tool.name}")
    print(f"查询问题: 今天南京的天气如何？")
    print("-" * 60)

    try:
        result = await search_tool.ainvoke({"query": "今天南京的天气如何？"})
        print(f"\n[OK] 搜索结果:")
        print(result)
        import json
        if isinstance(result, list) and len(result) > 0:
            result_item = result[0]
            if isinstance(result_item, dict) and 'text' in result_item:
                try:
                    search_data = json.loads(result_item['text'])
                    if 'tools' in search_data and len(search_data['tools']) > 0:
                        weather_info = search_data['tools'][0]
                        if weather_info.get('type') == 'weather':
                            print("\n[WEATHER] 天气信息:")
                            print(weather_info.get('result', ''))
                except json.JSONDecodeError as e:
                    print(f"\n[ERROR] JSON 解析失败: {e}")
            else:
                print(json.dumps(result, ensure_ascii=False, indent=2)[:500])
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2)[:500])
    except Exception as e:
        print(f"\n[ERROR] 搜索失败: {e}")


async def run_geo_location_test(tools):
    """测试高德地图地理编码功能"""
    print("\n" + "=" * 60)
    print("[测试 4] 高德地图测试 - 获取南京夫子庙坐标")
    print("=" * 60)

    geo_tool = next((t for t in tools if t.name == 'maps_geo'), None)

    if not geo_tool:
        print("\n[WARN] 未找到 maps_geo 工具")
        return

    print(f"\n使用工具: {geo_tool.name}")
    print(f"查询: 南京夫子庙")
    print("-" * 60)

    try:
        result = await geo_tool.ainvoke({
            "address": "南京夫子庙",
            "city": "南京"
        })

        print(f"\n[OK] 原始结果:")
        print(json.dumps(result, ensure_ascii=False, indent=2)[:1500])

        # 提取经纬度
        print("\n" + "=" * 60)
        print("[坐标提取]")
        print("=" * 60)

        try:
            data = json.loads(result[0]['text'])
            results = data.get('geocodes') or data.get('results') or []

            if results:
                loc = results[0].get('location', '')
                if ',' in loc:
                    lng, lat = loc.split(',')
                    addr = results[0].get('formatted_address') or \
                           f"{results[0].get('province', '')}{results[0].get('city', '')}{results[0].get('district', '')}"
                    print(f"\n地点: {addr}")
                    print(f"坐标: {loc}")
                    print(f"  - 经度: {lng}")
                    print(f"  - 纬度: {lat}")
                else:
                    print(f"\n[WARN] 坐标格式错误: {loc}")
            else:
                print(f"\n[WARN] 无地理编码结果")
        except Exception as e:
            print(f"\n[ERROR] 解析失败: {e}")
    except Exception as e:
        print(f"\n[ERROR] 搜索失败: {e}")


async def run_ip_location_test(tools):
    """测试IP定位功能"""
    print("\n" + "=" * 60)
    print("[测试 5] 高德地图测试 - IP定位")
    print("=" * 60)

    ip_tool = next((t for t in tools if t.name == 'maps_ip_location'), None)

    if not ip_tool:
        print("\n[WARN] 未找到 maps_ip_location 工具")
        return

    test_ip = "114.249.132.199"
    print(f"\n使用工具: {ip_tool.name}")
    print(f"测试IP: {test_ip}")
    print("-" * 60)

    try:
        result = await ip_tool.ainvoke({"ip": test_ip})

        print(f"\n[OK] 原始结果:")
        print(json.dumps(result, ensure_ascii=False, indent=2)[:1500])

        # 提取地址信息
        print("\n" + "=" * 60)
        print("[位置信息提取]")
        print("=" * 60)

        try:
            data = json.loads(result[0]['text'])

            if 'rectangle' in data or 'province' in data:
                province = data.get('province', '')
                city = data.get('city', '')
                adcode = data.get('adcode', '')
                rect = data.get('rectangle', '')

                print(f"\n省份: {province}")
                print(f"城市: {city}")
                print(f"区域代码: {adcode}")
                print(f"坐标范围: {rect}")
            else:
                print(f"\n[WARN] 数据格式异常")
                print(json.dumps(data, ensure_ascii=False, indent=2))
        except Exception as e:
            print(f"\n[ERROR] 解析失败: {e}")
    except Exception as e:
        print(f"\n[ERROR] 查询失败: {e}")


async def run_schema_navi_test(tools):
    """测试高德地图URI唤起功能"""
    print("\n" + "=" * 60)
    print("[测试 6] 高德地图测试 - URI唤起导航")
    print("=" * 60)

    navi_tool = next((t for t in tools if t.name == 'maps_schema_navi'), None)

    if not navi_tool:
        print("\n[WARN] 未找到 maps_schema_navi 工具")
        return

    # 使用南京夫子庙的坐标作为测试终点
    test_lon = "118.790958"
    test_lat = "32.020935"

    print(f"\n使用工具: {navi_tool.name}")
    print(f"终点坐标: {test_lon}, {test_lat}")
    print(f"地点: 南京夫子庙")
    print("-" * 60)

    try:
        result = await navi_tool.ainvoke({
            "lon": test_lon,
            "lat": test_lat
        })

        print(f"\n[OK] 原始结果:")
        print(json.dumps(result, ensure_ascii=False, indent=2))

        # 生成网页版地图链接
        print("\n" + "=" * 60)
        print("[网页版地图链接]")
        print("=" * 60)

        web_url = f"https://www.amap.com/place/{test_lon},{test_lat}"
        print(f"\n浏览器打开链接:")
        print(web_url)
    except Exception as e:
        print(f"\n[ERROR] 生成失败: {e}")



# ==================== 测试代码 ====================

if __name__ == '__main__':
    import asyncio

    print("=" * 60)
    print("MCP 工具加载与真实搜索测试")
    print("=" * 60)


    async def run_tests():
        # 测试 1: 加载 MCP 工具
        print("\n[测试 1] 加载 MCP 工具...")
        tools = await get_mcp_tools()

        if tools:
            print(f"\n[OK] 成功加载 {len(tools)} 个 MCP 工具:")
            for i, tool in enumerate(tools, 1):
                print(f"\n{i}. 工具名称: {tool.name}")
                print(f"   描述: {tool.description[:200]}...")
                # 检查参数架构
                if hasattr(tool, 'args_schema'):
                    schema = tool.args_schema
                    print(type(schema))
                    if isinstance(schema, dict):
                        print(f"   参数: {list(schema.keys())}")
                    elif hasattr(schema, 'model_fields'):
                        print(f"   参数: {list(schema.model_fields.keys())}")
        else:
            print("\n[WARN] 未加载到任何 MCP 工具")
            print("\n请检查:")
            print("  1. DASHSCOPE_BASE_URL 是否正确")
            print("  2. AL_BAILIAN_API_KEY 是否有效")
            print("  3. 网络连接是否正常")

        # 测试 3: 百炼搜索
        if tools:
            await run_web_search_test(tools)

        # 测试 4: 高德地图地理编码
            await run_geo_location_test(tools)

            # 测试 5: IP定位
            await run_ip_location_test(tools)

            # 测试 6: URI唤起导航
            await run_schema_navi_test(tools)

        # 测试 7: 清除缓存并重新加载
        print("\n" + "=" * 60)
        print("[测试 7] 清除缓存并重新加载...")
        reset_mcp_tools_cache()
        tools3 = await get_mcp_tools()
        print(f"清除缓存后重新加载: {len(tools3)} 个工具")

        print("\n" + "=" * 60)
        print("测试完成!")
        print("=" * 60)


    # 运行异步测试
    asyncio.run(run_tests())
