"""04 · Subgraph 子图组合（将编译后的子图作为父图节点嵌套复用）

用法：
    python learning/10_langgraph/04_multi_agent/01_subgraph_composition.py
"""

from __future__ import annotations

from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages


class ProfileState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    name: str
    age: int


def extract_name(state: ProfileState) -> dict:
    return {"name": "Alice"}


def extract_age(state: ProfileState) -> dict:
    return {"age": 25}


def build_extract_subgraph():
    sub = StateGraph(ProfileState)
    sub.add_node("extract_name", extract_name)
    sub.add_node("extract_age", extract_age)
    sub.add_edge(START, "extract_name")
    sub.add_edge("extract_name", "extract_age")
    sub.add_edge("extract_age", END)
    return sub.compile()


def greet_node(state: ProfileState) -> dict:
    return {"messages": [AIMessage(content=f"你好，{state['name']}！已记录你的年龄为 {state['age']} 岁。")]}


def build_parent_graph():
    # ★ 重点：当子图与父图共享 State 字段时，可直接把 compiled subgraph 作为 add_node 的节点嵌入父图
    builder = StateGraph(ProfileState)
    builder.add_node("extract_profile", build_extract_subgraph())
    builder.add_node("greet", greet_node)
    builder.add_edge(START, "extract_profile")
    builder.add_edge("extract_profile", "greet")
    builder.add_edge("greet", END)
    return builder.compile()


def main() -> None:
    graph = build_parent_graph()
    result = graph.invoke(
        {"messages": [HumanMessage(content="我叫 Alice，今年 25 岁")], "name": "", "age": 0}
    )
    for msg in result["messages"]:
        print(f"[{msg.type}] {msg.content}")


if __name__ == "__main__":
    main()
