"""01 · ReAct（Reasoning + Acting）健康出行顾问 Agent

用法：
    python learning/09_agent/01_react/react_health_agent.py --mock
    python learning/09_agent/01_react/react_health_agent.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import requests
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from langchain_core.tools import Tool

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

WEATHER_NOW_URL = "https://api.seniverse.com/v3/weather/now.json"
WEATHER_DAILY_URL = "https://api.seniverse.com/v3/weather/daily.json"
WEATHER_AIR_URL = "https://api.seniverse.com/v3/air/now.json"
AMAP_TEXT_URL = "https://restapi.amap.com/v5/place/text"
AMAP_AROUND_URL = "https://restapi.amap.com/v5/place/around"

REACT_TEMPLATE = """请尽可能回答以下问题。您可以使用以下工具：

{tools}

请严格按照以下格式操作：

Question: 需要回答的输入问题
Thought: 您应该思考要做什么
Action: 要执行的动作，应为 [{tool_names}] 之一
Action Input: 动作的输入
Observation: 动作的结果
...（此 Thought / Action / Action Input / Observation 可重复 N 次）
Thought: 我现在知道最终答案了
Final Answer: 原始问题的最终答案

开始！

Question: {input}
Thought: {agent_scratchpad}"""


def _get_json(url: str, params: dict) -> dict:
    """统一 HTTP GET 封装：超时控制与脱敏报错（绝不将携带密钥参数的完整 URL 写入日志）。"""
    resp = requests.get(url, params=params, timeout=10)
    if resp.status_code >= 400:
        try:
            body = resp.json()
            detail = (body.get("info") or body.get("status") or "").strip()
            code = body.get("status_code") or body.get("infocode") or ""
            detail = f"{detail}（{code}）" if code else detail
        except (ValueError, AttributeError):
            detail = resp.text[:100]
        raise requests.HTTPError(f"接口返回 HTTP {resp.status_code}：{detail or '无详细信息'}")
    return resp.json()


def get_air_quality(city: str, *, use_mock: bool = False) -> str:
    """获取城市天气与环境 JSON（AQI 缺失时明确置 null 并说明，绝不编造数值）。"""
    if use_mock:
        return json.dumps(
            {
                "city": city,
                "weather": "小雨",
                "temperature": 24.0,
                "humidity": "82",
                "precip": "3.2",
                "wind": "东南 3级",
                "aqi": None,
                "notes": ["未启用空气质量接口：免费套餐无权限，AQI 数据缺失"],
            },
            ensure_ascii=False,
        )

    weather_key = os.getenv("SENIVERSE_API_KEY", "").strip()
    if not weather_key:
        return json.dumps({"city": city, "error": "缺少环境变量 SENIVERSE_API_KEY"}, ensure_ascii=False)

    air_enabled = os.getenv("AIR_QUALITY_ENABLED", "false").lower() == "true"
    result: dict = {
        "city": city,
        "weather": None,
        "temperature": None,
        "humidity": None,
        "precip": None,
        "wind": None,
        "aqi": None,
        "notes": [],
    }

    try:
        data = _get_json(
            WEATHER_NOW_URL, {"key": weather_key, "location": city, "language": "zh-Hans", "unit": "c"}
        )
        results = data.get("results") or []
        if results:
            item = results[0]
            result["city"] = item["location"]["name"]
            result["weather"] = item["now"].get("text")
            try:
                result["temperature"] = float(item["now"].get("temperature"))
            except (TypeError, ValueError):
                pass
    except Exception as exc:
        result["notes"].append(f"实时天气请求失败: {exc}")

    try:
        data = _get_json(
            WEATHER_DAILY_URL,
            {"key": weather_key, "location": city, "language": "zh-Hans", "unit": "c", "start": 0, "days": 1},
        )
        daily = (data.get("results") or [{}])[0].get("daily") or []
        if daily:
            d = daily[0]
            result["humidity"] = d.get("humidity")
            result["precip"] = d.get("precip")
            if d.get("wind_direction") or d.get("wind_scale"):
                result["wind"] = f"{d.get('wind_direction') or ''} {d.get('wind_scale') or ''}级".strip()
    except Exception as exc:
        result["notes"].append(f"逐日预报请求失败: {exc}")

    if air_enabled:
        try:
            data = _get_json(
                WEATHER_AIR_URL, {"key": weather_key, "location": city, "language": "zh-Hans", "scope": "city"}
            )
            air = (data.get("results") or [{}])[0].get("air", {}).get("city", {})
            result["aqi"] = air.get("aqi")
        except Exception as exc:
            result["notes"].append(f"AQI 请求失败: {exc}")
    else:
        result["notes"].append("未启用空气质量接口（AIR_QUALITY_ENABLED=false），AQI 数据缺失")

    return json.dumps(result, ensure_ascii=False)


def find_gyms_tool(params: str | dict, *, use_mock: bool = False) -> str:
    """查找指定城市与类型的运动场所（兼容 JSON 字符串或字典入参）。"""
    try:
        args = json.loads(params) if isinstance(params, str) else (params or {})
        location = str(args["location"])
        gym_type = str(args.get("gym_type", "室内"))
    except (json.JSONDecodeError, KeyError, TypeError) as exc:
        return f"find_gyms 参数错误，应传包含 location 的 JSON：{exc}"

    if use_mock:
        return (
            f"{location}天河体育中心{gym_type}健身馆 | 天河路 299 号 | 距离 420 米\n"
            f"{location}力美健{gym_type}运动中心 | 体育西路 101 号 | 距离 680 米"
        )

    amap_key = os.getenv("AMAP_API_KEY", "").strip()
    if not amap_key:
        return "缺少环境变量 AMAP_API_KEY，无法调用高德地图查询"

    try:
        text_res = _get_json(AMAP_TEXT_URL, {"key": amap_key, "keywords": location, "region": location})
        pois = text_res.get("pois") or []
        if not pois:
            return f"未找到位置：{location}"
        around_res = _get_json(
            AMAP_AROUND_URL, {"key": amap_key, "keywords": gym_type, "location": pois[0]["location"]}
        )
        near = around_res.get("pois") or []
        lines = [f"{p.get('name', '')} | {p.get('address', '')} | 距离 {p.get('distance', '')} 米" for p in near[:3]]
        return "\n".join(lines) if lines else "附近未找到相关场所"
    except Exception as exc:
        return f"场所查询失败: {exc}"


def health_recommendation(env_data: str | dict) -> str:
    """根据 air_quality_check 输出的 JSON 生成运动建议。"""
    try:
        data = json.loads(env_data) if isinstance(env_data, str) else dict(env_data or {})
    except (json.JSONDecodeError, TypeError, ValueError):
        return "无法解析环境数据，请传入 air_quality_check 返回的原始 JSON。"

    city = data.get("city") or "该城市"
    weather = data.get("weather") or "天气未知"
    parts = [f"{city}当前{weather}"]
    if data.get("temperature") is not None:
        parts.append(f"气温 {data['temperature']}℃")
    if data.get("humidity"):
        parts.append(f"湿度 {data['humidity']}%")

    aqi_raw = data.get("aqi")
    try:
        aqi_val = int(aqi_raw) if aqi_raw is not None else None
    except (TypeError, ValueError):
        aqi_val = None

    if aqi_val is None:
        aqi_advice = "缺少真实 AQI 数据，无法评定空气质量等级（绝不编造）。"
    elif aqi_val <= 50:
        aqi_advice = f"空气质量优（AQI {aqi_val}），适合户外运动。"
    elif aqi_val <= 100:
        aqi_advice = f"空气质量良好（AQI {aqi_val}），可适度户外运动。"
    else:
        aqi_advice = f"空气质量较差（AQI {aqi_val}），建议减少户外锻炼。"

    raining = "雨" in weather or "雪" in weather or float(data.get("precip") or 0) > 0
    rain_advice = "当前有降水，建议优先选择室内运动场所。" if raining else "无明显降水。"
    return f"{'，'.join(parts)}。{aqi_advice}{rain_advice}"


def run_mock_workflow() -> None:
    print("=== [Mock 模式] ReAct 三工具协同链路 ===")
    env_missing_aqi = get_air_quality("广州", use_mock=True)
    print("1) air_quality_check(缺失 AQI):", env_missing_aqi)
    print("   health_advisor ->", health_recommendation(env_missing_aqi))

    env_with_aqi = json.dumps({"city": "北京", "weather": "晴", "temperature": 22, "aqi": 42, "precip": "0"})
    print("\n2) health_advisor(有 AQI=42):", health_recommendation(env_with_aqi))

    print("\n3) find_gyms ->\n" + find_gyms_tool({"location": "广州", "gym_type": "室内健身"}, use_mock=True))


def main() -> None:
    parser = argparse.ArgumentParser(description="ReAct 健康出行顾问 Agent")
    parser.add_argument("--mock", action="store_true", help="离线串联三工具逻辑，无需外部 API")
    parser.add_argument("--question", default="今天广州适合户外跑步吗？如果不适合请推荐室内运动场所。")
    args = parser.parse_args()

    if args.mock:
        run_mock_workflow()
        return

    from common.llm import chat_model

    tools = [
        Tool(
            name="air_quality_check",
            func=get_air_quality,
            description="获取城市实时天气、温度、湿度、降水与 AQI（返回 JSON 字符串），入参为中文城市名。",
        ),
        Tool(
            name="health_advisor",
            func=health_recommendation,
            description="依据 air_quality_check 返回的原始 JSON 生成运动建议。",
        ),
        Tool(
            name="find_gyms",
            func=find_gyms_tool,
            description='查找运动场所，入参为 JSON 字符串，如 {"location": "广州", "gym_type": "室内"}',
        ),
    ]
    agent = create_react_agent(
        llm=chat_model(temperature=0),
        tools=tools,
        prompt=PromptTemplate.from_template(REACT_TEMPLATE),
    )
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        max_iterations=8,
        handle_parsing_errors=True,
    )
    result = executor.invoke({"input": args.question})
    print("\n[最终答案]\n", result["output"])


if __name__ == "__main__":
    main()
