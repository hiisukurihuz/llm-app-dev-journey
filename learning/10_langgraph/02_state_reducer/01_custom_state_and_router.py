"""02 · 自定义 State、Reducer（add_messages vs 覆盖）与条件边路由

用法：
    python learning/10_langgraph/02_state_reducer/01_custom_state_and_router.py
"""

from __future__ import annotations

from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages


class RouterState(TypedDict):
    """★ 重点：带 add_messages 的字段执行「追加合并」，普通标量字段默认「后写覆盖前写」。"""

    messages: Annotated[list[AnyMessage], add_messages]
    user_name: str
    turn_count: int
    intent: str


def classify_intent(state: RouterState) -> dict:
    user_msg = state["messages"][-1].content
    if "天气" in user_msg or "weather" in user_msg.lower():
        intent = "weather"
    elif "你好" in user_msg or "hello" in user_msg.lower():
        intent = "greeting"
    else:
        intent = "unknown"
    return {"intent": intent, "turn_count": state.get("turn_count", 0) + 1}


def weather_node(state: RouterState) -> dict:
    return {"messages": [AIMessage(content="今天天气晴朗，气温 25°C。")]}


def greeting_node(state: RouterState) -> dict:
    name = state.get("user_name", "访客")
    return {"messages": [AIMessage(content=f"你好 {name}！这是第 {state['turn_count']} 轮对话。")]}


def fallback_node(state: RouterState) -> dict:
    return {"messages": [AIMessage(content="暂不支持该意图，请尝试询问天气或打招呼。")]}


def route_by_intent(state: RouterState) -> Literal["weather", "greeting", "unknown"]:
    return state["intent"]  # type: ignore[return-value]


def build_router_graph():
    builder = StateGraph(RouterState)
    builder.add_node("classify", classify_intent)
    builder.add_node("weather", weather_node)
    builder.add_node("greeting", greeting_node)
    builder.add_node("fallback", fallback_node)

    builder.add_edge(START, "classify")
    builder.add_conditional_edges(
        "classify",
        route_by_intent,
        {"weather": "weather", "greeting": "greeting", "unknown": "fallback"},
    )
    builder.add_edge("weather", END)
    builder.add_edge("greeting", END)
    builder.add_edge("fallback", END)
    return builder.compile()


def main() -> None:
    graph = build_router_graph()
    for idx, query in enumerate(["你好", "今天天气如何？", "帮我讲个笑话"], start=1):
        result = graph.invoke(
            {
                "messages": [HumanMessage(content=query)],
                "user_name": "Alice",
                "turn_count": idx - 1,
                "intent": "",
            }
        )
        print(f"用户: {query} -> intent={result['intent']} | turn={result['turn_count']}")
        print(f"  AI: {result['messages'][-1].content}")


if __name__ == "__main__":
    main()
