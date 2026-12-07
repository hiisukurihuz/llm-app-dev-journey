"""
测试高德地图 API Key 是否有效
"""
import os
from dotenv import load_dotenv
import requests

# 加载环境变量
load_dotenv()


def test_amap_api():
    """测试高德地图 API"""
    print("=" * 60)
    print("🗺️ 测试高德地图 API")
    print("=" * 60)
    
    # 获取配置
    amap_key = os.getenv("AMAP_KEY")
    
    if not amap_key:
        print("❌ 错误：未找到 AMAP_KEY 环境变量")
        return False
    
    print(f"✓ API Key: {amap_key[:20]}...{amap_key[-10:]}")
    
    try:
        # 测试高德地图 POI 搜索 API（地点搜索）
        url = "https://restapi.amap.com/v3/place/text"
        params = {
            "keywords": "天安门",
            "city": "北京",
            "output": "JSON",
            "key": amap_key
        }
        
        print("\n📡 发送测试请求到高德地图 API...")
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            data = response.json()
            
            if data.get("status") == "1":
                print("✅ 高德地图 API 调用成功！")
                print(f"   状态码: {data['status']}")
                print(f"   消息: {data.get('info', 'success')}")
                
                # 显示第一条结果
                pois = data.get("pois", [])
                if pois:
                    first_poi = pois[0]
                    print(f"\n📍 示例结果:")
                    print(f"   名称: {first_poi.get('name')}")
                    print(f"   地址: {first_poi.get('address')}")
                    print(f"   电话: {first_poi.get('tel', '无')}")
                
                return True
            else:
                print(f"❌ 高德地图 API 返回错误:")
                print(f"   状态码: {data['status']}")
                print(f"   消息: {data.get('info', '未知错误')}")
                
                # 常见错误码说明
                error_codes = {
                    "10001": "Key 不正确或过期",
                    "10002": "Key 不存在",
                    "10003": "访问已受限",
                    "10004": "服务不可用",
                    "10005": "请求超过 QPS 限制",
                    "10006": "请求超过日限额",
                    "10007": "IP 白名单校验失败",
                    "10008": "域名白名单校验失败",
                }
                
                status = data['status']
                if status in error_codes:
                    print(f"   错误说明: {error_codes[status]}")
                
                return False
        else:
            print(f"❌ HTTP 请求失败: {response.status_code}")
            return False
            
    except requests.exceptions.Timeout:
        print("❌ 请求超时，请检查网络连接")
        return False
    except requests.exceptions.RequestException as e:
        print(f"❌ 网络请求异常: {e}")
        return False
    except Exception as e:
        print(f"❌ 未知错误: {e}")
        return False


if __name__ == "__main__":
    test_amap_api()
