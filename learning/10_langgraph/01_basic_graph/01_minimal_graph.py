"""01 · LangGraph 最小状态图（StateGraph + MessagesState + START/END）

用法：
    python learning/10_langgraph/01_basic_graph/01_minimal_graph.py --mock
    python learning/10_langgraph/01_basic_graph/01_minimal_graph.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from langchain_core.messages import AIMessage
from langgraph.graph import END, START, MessagesState, StateGraph

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))


def build_graph(use_mock: bool = False):
    if use_mock:
        def chatbot_node(state: MessagesState) -> dict:
            last = state["messages"][-1].content
            return {"messages": [AIMessage(content=f"[Mock] 已收到你的消息：{last}")]}
    else:
        from common.llm import chat_model

        llm = chat_model(temperature=0)

        def chatbot_node(state: MessagesState) -> dict:
            return {"messages": [llm.invoke(state["messages"])]}

    # ★ 重点：StateGraph 以状态结构为核心，节点返回增量更新字典，框架自动按 Reducer 合并后流转下一节点
    builder = StateGraph(MessagesState)
    builder.add_node("chat", chatbot_node)
    builder.add_edge(START, "chat")
    builder.add_edge("chat", END)
    return builder.compile()


def main() -> None:
    parser = argparse.ArgumentParser(description="LangGraph 最小对话图")
    parser.add_argument("--mock", action="store_true", help="离线运行节点流转，不调用外部 LLM")
    parser.add_argument("--query", default="你好，请用一句话介绍 LangGraph 的核心作用。")
    args = parser.parse_args()

    graph = build_graph(use_mock=args.mock)
    result = graph.invoke({"messages": [("user", args.query)]})
    print("最终输出:", result["messages"][-1].content)


if __name__ == "__main__":
    main()
