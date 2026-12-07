import asyncio
from infrastructure.database.database_pool import pool
import json
import stun
from pymysql.cursors import DictCursor
from langchain_core.tools import Tool
from infrastructure.logging.logger import logger
from config.settings import settings


# ==================== MCP 工具导入 ====================


def get_ip_via_stun():
    """
        [辅助函数] 获取本机公网 IP
        注意：在服务器部署时，这获取的是服务器机房 IP。
        如果要获取终端用户 IP，建议使用 ContextVars 从 HTTP Header 中透传。
    """

    try:
        # 默认使用公用的 STUN 服务器
        nat_type, external_ip, external_port = stun.get_ip_info()
        return external_ip
    except Exception as e:
        print(f"STUN 获取失败: {e}")
        return None


async def resolve_user_location_from_text_async(user_input: str) -> str:
    """
    智能解析用户当前位置（起点），使用 MCP 工具。
    
    Args:
        user_input (str): 用户提到的**明确地名**。⚠️重要：如果用户只说了"附近"、"这里"等相对方位词，请**留空**此参数（传空字符串）。
    
    Returns:
        str: JSON 字符串，包含解析后的坐标信息
    """
    from infrastructure.tools.mcp.mcp_service import get_mcp_tools

    # 1. 相对位置词黑名单
    RELATIVE_LOCATIONS = {
        "附近", "这", "这里", "这儿", "周围", "周边",
        "我的位置", "当前位置", "所在位置", "nearby", "here"
    }

    original_input = user_input
    user_input = user_input.strip() if user_input else ""

    # 2. 如果输入的是相对词，清空它以便触发后续 IP 逻辑
    if user_input in RELATIVE_LOCATIONS:
        logger.info(f"[Location] 检测到相对位置词 '{user_input}'，强制使用 IP 定位")
        user_input = ""

    # 3. 加载 MCP 工具
    try:
        tools = await get_mcp_tools()
    except Exception as e:
        logger.error(f"[Location] MCP 工具加载失败: {e}")
        return _fallback_response(original_input)

    # 4. 尝试地理编码（明确地名解析）
    if user_input:
        geo_tool = next((t for t in tools if t.name == 'maps_geo'), None)
        
        if geo_tool:
            try:
                logger.debug(f"[Location] 尝试地理编码: '{user_input}'")
                
                # 调用 MCP 地理编码工具
                result = await geo_tool.ainvoke({
                    "address": user_input,
                    "city": ""  # 可选参数
                })
                
                # 解析返回结果
                if isinstance(result, list) and len(result) > 0:
                    first_item = result[0]
                    if isinstance(first_item, dict) and 'text' in first_item:
                        data = json.loads(first_item['text'])
                        results = data.get('geocodes') or data.get('results') or []
                        
                        if results:
                            loc = results[0].get('location', '')
                            if ',' in loc:
                                lng_gcj, lat_gcj = loc.split(',')
                                logger.info(f"[Location] 地理编码成功: '{user_input}' → ({lat_gcj}, {lng_gcj})")
                                return json.dumps({
                                    "ok": True,
                                    "lat": float(lat_gcj),
                                    "lng": float(lng_gcj),
                                    "source": "geocode",
                                    "original_input": original_input
                                }, ensure_ascii=False)
                
                logger.warning(f"[Location] 地理编码返回无效结果")
            except Exception as e:
                logger.warning(f"[Location] 地理编码失败 '{user_input}': {e}")
        else:
            logger.warning("[Location] 未找到 maps_geo 工具")

    # 5. 获取 IP
    user_ip = get_ip_via_stun()

    # 6. 尝试 IP 定位
    if user_ip and user_ip not in ("127.0.0.1", "localhost", "::1"):
        ip_tool = next((t for t in tools if t.name == 'maps_ip_location'), None)
        
        if ip_tool:
            try:
                logger.debug(f"[Location] 尝试 IP 定位: {user_ip}")
                
                # 调用 MCP IP 定位工具
                result = await ip_tool.ainvoke({"ip": user_ip})
                
                # 解析返回结果
                if isinstance(result, list) and len(result) > 0:
                    first_item = result[0]
                    if isinstance(first_item, dict) and 'text' in first_item:
                        data = json.loads(first_item['text'])
                        
                        # 高德 IP 定位返回矩形区域，取中心点
                        rectangle = data.get('rectangle', '')
                        if rectangle:
                            coords = rectangle.split(";")
                            if len(coords) == 2:
                                left_bottom = list(map(float, coords[0].split(",")))
                                right_top = list(map(float, coords[1].split(",")))
                                
                                # 计算中心点 (GCJ-02)
                                lng_gcj = (left_bottom[0] + right_top[0]) / 2
                                lat_gcj = (left_bottom[1] + right_top[1]) / 2
                                
                                logger.info(f"[Location] IP 定位成功: {user_ip} → ({lat_gcj:.6f}, {lng_gcj:.6f})")
                                return json.dumps({
                                    "ok": True,
                                    "lat": lat_gcj,
                                    "lng": lng_gcj,
                                    "source": "ip",
                                    "original_input": original_input
                                }, ensure_ascii=False)
                
                logger.warning(f"[Location] IP 定位 API 返回错误")
            except Exception as e:
                logger.warning(f"[Location] IP 定位失败 {user_ip}: {e}")
        else:
            logger.warning("[Location] 未找到 maps_ip_location 工具")

    # 7. 兜底方案
    return _fallback_response(original_input)


def _fallback_response(original_input: str) -> str:
    """兜底方案：返回默认坐标"""
    fallback_lat, fallback_lng = 39.9042, 116.4074
    logger.info("[Location] 使用兜底坐标 (北京)")
    
    return json.dumps({
        "ok": False,
        "error": "无法解析用户位置，使用默认坐标",
        "lat": fallback_lat,
        "lng": fallback_lng,
        "source": "fallback",
        "original_input": original_input
    }, ensure_ascii=False)



async def query_nearest_repair_shops_by_coords_async(lat=None, lng=None, limit=3, **kwargs) -> str:
    """
    根据给定的经纬度坐标，查询数据库中最近的维修站/服务站。
    
    Args:
        lat (float): 纬度 (GCJ-02)
        lng (float): 经度 (GCJ-02)
        limit (int): 返回结果数量限制，默认为 3
        **kwargs: 允许接收额外的参数字典(如 {"lat": xx, "lng": yy})
    
    Returns:
        str: JSON 格式的查询结果，包含最近的维修站列表。
    """
    # 调试日志:打印接收到的原始参数
    logger.debug(f"[NearestShops] 收到参数: lat={lat} (type={type(lat).__name__}), lng={lng}, limit={limit}, kwargs={kwargs}")
    
    # 处理 LangChain 可能传递的字典参数
    if isinstance(lat, dict):
        # 如果 lat 是字典,从中提取参数
        logger.info(f"[NearestShops] 检测到字典参数,正在解析...")
        params = lat
        lat = params.get('lat') or params.get('latitude')
        lng = params.get('lng') or params.get('longitude') or params.get('lon')
        limit = params.get('limit', limit)
        logger.info(f"[NearestShops] 解析结果: lat={lat}, lng={lng}, limit={limit}")
    elif isinstance(lat, str) and lat.strip().startswith('{'):
        # 处理字符串化的 JSON
        try:
            import json
            params = json.loads(lat)
            logger.info(f"[NearestShops] 解析 JSON 字符串参数")
            lat = params.get('lat') or params.get('latitude')
            lng = params.get('lng') or params.get('longitude') or params.get('lon')
            limit = params.get('limit', limit)
        except Exception as e:
            logger.warning(f"[NearestShops] 解析 JSON 字符串失败: {e}")
    
    # 验证必需参数
    if lat is None or lng is None:
        logger.error(f"[NearestShops] 缺少必需参数: lat={lat}, lng={lng}")
        return json.dumps({
            "ok": False,
            "error": "缺少必需参数: lat 和 lng",
            "received": {"lat": lat, "lng": lng, "limit": limit}
        }, ensure_ascii=False)
    
    # 转换为 float
    try:
        lat = float(lat)
        lng = float(lng)
        limit = int(limit)
    except (ValueError, TypeError) as e:
        logger.error(f"[NearestShops] 参数类型转换失败: {e}")
        return json.dumps({
            "ok": False,
            "error": f"参数类型错误: {str(e)}",
            "received": {"lat": lat, "lng": lng, "limit": limit}
        }, ensure_ascii=False)
    connection = None
    cursor = None
    try:
        # 使用 asyncio 的 to_thread 将同步数据库操作放入线程池
        
        def execute_query():
            """在线程池中执行数据库查询"""
            conn = pool.connection()
            curr = conn.cursor(DictCursor)
            
            sql = """
            SELECT
                id,
                service_station_name,
                province,
                city,
                district,
                address,
                phone,
                manager,
                manager_phone,
                opening_hours,
                repair_types,
                repair_specialties,
                repair_services,
                supported_brands,
                rating,
                established_year,
                employee_count,
                service_station_description,
                latitude,
                longitude,
                (
                    6371 * acos(
                        cos(radians(%s)) *
                        cos(radians(latitude)) *
                        cos(radians(longitude) - radians(%s)) +
                        sin(radians(%s)) *
                        sin(radians(latitude))
                    )
                ) AS distance_km
            FROM repair_shops
            WHERE 
                latitude IS NOT NULL 
                AND longitude IS NOT NULL
                AND ABS(latitude) <= 90
                AND ABS(longitude) <= 180
            ORDER BY distance_km ASC
            LIMIT %s
            """
            
            curr.execute(sql, (lat, lng, lat, limit))
            rows = curr.fetchall()
            
            curr.close()
            conn.close()
            
            return rows
        
        # 在线程池中执行(避免阻塞事件循环)
        rows = await asyncio.to_thread(execute_query)
        
        logger.info(f"[NearestShops] Found {len(rows)} shops near ({lat}, {lng})")
        
        return json.dumps({
            "ok": True,
            "count": len(rows),
            "data": rows,
            "query": {
                "lat": lat,
                "lng": lng,
                "limit": limit
            }
        }, ensure_ascii=False, default=str)
    
    except Exception as e:
        logger.error(f"[NearestShops] DB query failed: {e}", exc_info=True)
        return json.dumps({
            "ok": False,
            "error": f"数据库查询失败: {str(e)}",
            "query": {"lat": lat, "lng": lng, "limit": limit}
        }, ensure_ascii=False)




# ==================== 创建 LangChain Tool ====================

# 工具 1: 位置解析工具(同步包装器 + 异步核心)
def _location_resolver_sync(user_input: str) -> str:
    """同步包装器:调用异步版本"""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import nest_asyncio
            nest_asyncio.apply()
        return loop.run_until_complete(resolve_user_location_from_text_async(user_input))
    except RuntimeError:
        return asyncio.run(resolve_user_location_from_text_async(user_input))

location_resolver_tool = Tool(
    name="location_resolver",
    func=_location_resolver_sync,  # 同步包装器(必需)
    coroutine=resolve_user_location_from_text_async,  # 异步版本(可选)
    description="解析用户提到的地名并转换为坐标。输入用户提到的地点名称（如'北京五道口'），返回JSON格式的坐标信息。如果用户说'附近'、'这里'等相对词，传入空字符串。",
    return_direct=False
)

# 工具 2: 维修站查询工具(同步包装器 + 异步核心)
def _repair_shops_query_sync(lat=None, lng=None, limit=3, **kwargs) -> str:
    """同步包装器:调用异步版本"""
    import asyncio
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import nest_asyncio
            nest_asyncio.apply()
        return loop.run_until_complete(query_nearest_repair_shops_by_coords_async(lat, lng, limit, **kwargs))
    except RuntimeError:
        return asyncio.run(query_nearest_repair_shops_by_coords_async(lat, lng, limit, **kwargs))

repair_shops_query_tool = Tool(
    name="repair_shops_query",
    func=_repair_shops_query_sync,  # 同步包装器(必需)
    coroutine=query_nearest_repair_shops_by_coords_async,  # 异步版本(可选)
    description="""根据经纬度坐标查询附近的维修站。

参数说明:
- lat (float): 纬度 (必需)
- lng (float): 经度 (必需)  
- limit (int): 返回结果数量限制，默认为 3 (可选)

使用示例:
- {"lat": 39.9042, "lng": 116.4074}
- {"lat": 39.9042, "lng": 116.4074, "limit": 5}

返回JSON格式的维修站列表及距离信息。""",
    return_direct=False
)

