"""02 · Send API 动态扇出与 Map-Reduce 并行聚合

用法：
    python learning/10_langgraph/02_state_reducer/03_map_reduce_send.py
"""

from __future__ import annotations

import operator
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send


class OverallState(TypedDict):
    cities: list[str]
    # ★ 重点：并行节点各自返回 {"weathers": [item]}，由 operator.add Reducer 自动汇总为一个列表
    weathers: Annotated[list[str], operator.add]


class CityState(TypedDict):
    city: str


def fetch_weather(state: CityState) -> dict:
    fake = {"北京": "晴，25°C", "上海": "多云，28°C", "深圳": "雷阵雨，30°C"}
    city = state["city"]
    record = f"{city}: {fake.get(city, '未知')}"
    print(f"  [Worker] {record}")
    return {"weathers": [record]}


def fan_out_cities(state: OverallState) -> list[Send]:
    """根据运行时输入列表长度，动态派发对应数量的子任务节点。"""
    return [Send("fetch_weather", {"city": c}) for c in state["cities"]]


def build_map_reduce_graph():
    builder = StateGraph(OverallState)
    builder.add_node("fetch_weather", fetch_weather)
    builder.add_conditional_edges(START, fan_out_cities, ["fetch_weather"])
    builder.add_edge("fetch_weather", END)
    return builder.compile()


def main() -> None:
    graph = build_map_reduce_graph()
    result = graph.invoke({"cities": ["北京", "上海", "深圳"], "weathers": []})
    print("\n聚合结果:")
    for item in result["weathers"]:
        print(" ", item)


if __name__ == "__main__":
    main()
