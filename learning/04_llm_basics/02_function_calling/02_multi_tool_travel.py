"""02 · 多工具协同 Function Calling（高德 POI + 心知天气，支持 --mock 离线工具模式）

用法：
    python learning/04_llm_basics/02_function_calling/02_multi_tool_travel.py --mock
    python learning/04_llm_basics/02_function_calling/02_multi_tool_travel.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Callable

import requests

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

from common.llm import deepseek_client  # noqa: E402

AMAP_TEXT_URL = "https://restapi.amap.com/v5/place/text"
AMAP_AROUND_URL = "https://restapi.amap.com/v5/place/around"
WEATHER_NOW_URL = "https://api.seniverse.com/v3/weather/now.json"
WEATHER_DAILY_URL = "https://api.seniverse.com/v3/weather/daily.json"

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_location_coordinate",
            "description": "根据地点名称和城市，获取高德地图 POI 经纬度坐标。",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "中文地点/商圈名称，如三里屯"},
                    "city": {"type": "string", "description": "所在中文城市名，如北京"},
                },
                "required": ["location", "city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_nearby_pois",
            "description": "搜索指定经纬度坐标周边的兴趣点（如咖啡、酒店、餐厅）。",
            "parameters": {
                "type": "object",
                "properties": {
                    "longitude": {"type": "string", "description": "中心点经度"},
                    "latitude": {"type": "string", "description": "中心点纬度"},
                    "keyword": {"type": "string", "description": "搜索关键词"},
                },
                "required": ["longitude", "latitude", "keyword"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "查询指定城市的实时天气及未来 1~3 天预报。",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "中文城市名，如北京、上海"},
                    "days": {"type": "integer", "description": "预报天数（1~3），默认 3"},
                },
                "required": ["location"],
            },
        },
    },
]


def _require_env(name: str) -> str:
    val = os.getenv(name, "").strip()
    if not val:
        raise RuntimeError(f"缺少环境变量 {name}，请在仓库根 .env 填写或加 --mock 参数运行")
    return val


def normalize_days(days: object) -> int:
    """参数容错：模型偶发传入字符串类型天数，统一转整数并限幅到 1~3。"""
    try:
        parsed = int(days)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        parsed = 3
    return max(1, min(parsed, 3))


def get_location_coordinate(location: str, city: str, *, use_mock: bool = False) -> dict:
    if use_mock:
        return {"name": f"{city}{location}", "location": "116.4551,39.9373", "address": f"{city}市{location}核心区"}

    amap_key = _require_env("AMAP_API_KEY")
    resp = requests.get(
        AMAP_TEXT_URL,
        params={"key": amap_key, "keywords": location, "region": city},
        timeout=10,
    )
    resp.raise_for_status()
    pois = resp.json().get("pois") or []
    return pois[0] if pois else {"error": f"未找到 {city} 的 {location}"}


def search_nearby_pois(longitude: str, latitude: str, keyword: str, *, use_mock: bool = False) -> str:
    if use_mock:
        return (
            f"[Mock] 坐标({longitude},{latitude}) 附近「{keyword}」推荐：\n"
            f"1. 示例精选{keyword}店A | 距离 180 米\n"
            f"2. 示例优选{keyword}店B | 距离 350 米"
        )

    amap_key = _require_env("AMAP_API_KEY")
    resp = requests.get(
        AMAP_AROUND_URL,
        params={"key": amap_key, "keywords": keyword, "location": f"{longitude},{latitude}"},
        timeout=10,
    )
    resp.raise_for_status()
    pois = resp.json().get("pois") or []
    if not pois:
        return f"附近未找到「{keyword}」相关地点"

    lines = []
    for item in pois[:3]:
        lines.append(f"{item.get('name')} | {item.get('address')} | 距离 {item.get('distance')} 米")
    return "\n".join(lines)


def get_weather(location: str, days: int = 3, *, use_mock: bool = False) -> str:
    safe_days = normalize_days(days)
    if use_mock:
        return (
            f"[Mock] {location}实时天气：晴，气温 18℃\n"
            f"未来 {safe_days} 天预报：多云转晴，12~21℃，东南风 2 级"
        )

    weather_key = _require_env("SENIVERSE_API_KEY")
    now_resp = requests.get(
        WEATHER_NOW_URL,
        params={"key": weather_key, "location": location, "language": "zh-Hans", "unit": "c"},
        timeout=10,
    )
    now_resp.raise_for_status()
    now_data = now_resp.json()
    if not now_data.get("results"):
        return f"查询 {location} 天气失败：{now_data.get('status', '未知错误')}"

    info = now_data["results"][0]
    city_name = info["location"]["name"]
    now = info["now"]
    lines = [f"{city_name}实时天气：{now['text']}，气温 {now['temperature']}℃"]

    daily_resp = requests.get(
        WEATHER_DAILY_URL,
        params={"key": weather_key, "location": location, "language": "zh-Hans", "unit": "c", "start": 0, "days": safe_days},
        timeout=10,
    )
    daily_resp.raise_for_status()
    daily_results = daily_resp.json().get("results") or []
    if daily_results:
        for d in daily_results[0].get("daily", []):
            lines.append(f"{d['date']} 白天{d['text_day']}/夜间{d['text_night']} {d['low']}~{d['high']}℃")
    return "\n".join(lines)


def build_tool_registry(use_mock: bool = False) -> dict[str, Callable[..., object]]:
    """★ 重点：用注册表字典替代冗长 if/elif 分支，新增工具只需注册一条映射。"""
    return {
        "get_location_coordinate": lambda **kw: get_location_coordinate(**kw, use_mock=use_mock),
        "search_nearby_pois": lambda **kw: search_nearby_pois(**kw, use_mock=use_mock),
        "get_weather": lambda **kw: get_weather(**kw, use_mock=use_mock),
    }


def chat_with_tools(prompt: str, *, use_mock: bool = False, max_rounds: int = 6) -> str:
    client = deepseek_client()
    registry = build_tool_registry(use_mock=use_mock)
    messages: list[dict] = [
        {"role": "system", "content": "你是一个出行助手，能查询地址坐标、周边地点以及各地天气。"},
        {"role": "user", "content": prompt},
    ]

    for round_idx in range(1, max_rounds + 1):
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,
            tools=TOOLS,
            temperature=0,
        )
        msg = response.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))

        if not msg.tool_calls:
            return msg.content or ""

        for tc in msg.tool_calls:
            fn_name = tc.function.name
            args = json.loads(tc.function.arguments)
            print(f"[Round {round_idx}] {fn_name}({args})")
            fn = registry.get(fn_name)
            try:
                result = fn(**args) if fn else f"未注册的工具: {fn_name}"
            except Exception as exc:
                # 踩坑：工具调用异常应作为观测结果回传给模型，而不是直接崩溃中断对话
                result = f"工具执行失败: {exc}"

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "name": fn_name,
                    "content": str(result),
                }
            )

    raise RuntimeError(f"超过最大工具调用轮次 ({max_rounds})")


def main() -> None:
    parser = argparse.ArgumentParser(description="多工具协同出行助手")
    parser.add_argument("--mock", action="store_true", help="使用离线模拟的地图与天气工具数据")
    parser.add_argument(
        "--prompt",
        default="我明天要去北京三里屯出差，那边天气怎么样？顺便推荐附近的咖啡馆。",
        help="用户提问",
    )
    args = parser.parse_args()

    answer = chat_with_tools(args.prompt, use_mock=args.mock)
    print("\n[最终回复]\n" + answer)


if __name__ == "__main__":
    main()
