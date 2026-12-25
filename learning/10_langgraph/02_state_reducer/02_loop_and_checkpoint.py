"""02 · 条件循环图与 SqliteSaver Checkpoint 持久化/恢复

用法：
    python learning/10_langgraph/02_state_reducer/02_loop_and_checkpoint.py
"""

from __future__ import annotations

import argparse
import sqlite3
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AIMessage, AnyMessage, HumanMessage
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.graph.message import add_messages


class LoopState(TypedDict, total=False):
    counter: int
    max_rounds: int
    messages: Annotated[list[AnyMessage], add_messages]
    result: str


def increment_node(state: LoopState) -> dict:
    nxt = state.get("counter", 0) + 1
    print(f"  [loop] counter: {state.get('counter', 0)} -> {nxt}")
    return {"counter": nxt}


def check_loop(state: LoopState) -> Literal["continue", "finish"]:
    # ★ 重点：有环图必须通过状态阈值控制终止条件，否则会触发 GraphRecursionError
    return "finish" if state.get("counter", 0) >= state.get("max_rounds", 3) else "continue"


def finish_node(state: LoopState) -> dict:
    return {"result": f"循环结束，共执行 {state['counter']} 轮"}


def demo_loop_checkpoint(conn: sqlite3.Connection) -> None:
    print("1) 有环图 + SqliteSaver Checkpoint 状态快照与恢复：")
    builder = StateGraph(LoopState)
    builder.add_node("increment", increment_node)
    builder.add_node("finish", finish_node)
    builder.add_edge(START, "increment")
    builder.add_conditional_edges("increment", check_loop, {"continue": "increment", "finish": "finish"})
    builder.add_edge("finish", END)

    graph = builder.compile(checkpointer=SqliteSaver(conn))
    config = {"configurable": {"thread_id": "loop-session-01"}}

    first = graph.invoke({"counter": 0, "max_rounds": 3}, config=config)
    print("  首次执行:", first["result"])

    # 模拟重放/查询 Checkpoint 历史快照
    snapshot = graph.get_state(config)
    history = list(graph.get_state_history(config))
    print(f"  当前快照 counter={snapshot.values.get('counter')}, 历史快照数={len(history)}")


def demo_multi_turn_checkpoint(conn: sqlite3.Connection) -> None:
    print("\n2) 多轮对话按 thread_id 跨 invoke 恢复上下文：")

    def chat_node(state: MessagesState) -> dict:
        last = state["messages"][-1]
        if not isinstance(last, HumanMessage):
            return {}
        human_turns = sum(1 for m in state["messages"] if isinstance(m, HumanMessage))
        return {"messages": [AIMessage(content=f"已收到「{last.content}」（第 {human_turns} 轮）")]}

    builder = StateGraph(MessagesState)
    builder.add_node("chat", chat_node)
    builder.add_edge(START, "chat")
    builder.add_edge("chat", END)

    # 同一数据库连接重新 compile 新图实例，验证历史由 Checkpoint 恢复而非内存变量
    graph = builder.compile(checkpointer=SqliteSaver(conn))
    config = {"configurable": {"thread_id": "chat-session-01"}}

    for text in ["你好", "今天天气不错", "刚才聊了几轮？"]:
        res = graph.invoke({"messages": [HumanMessage(content=text)]}, config=config)
        print(f"  User: {text} -> AI: {res['messages'][-1].content}")

    restored_msgs = graph.get_state(config).values.get("messages", [])
    print(f"  Checkpoint 共保存消息条数: {len(restored_msgs)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="LangGraph 循环与 SqliteSaver Checkpoint 演示")
    parser.add_argument("--db-path", default=":memory:", help="SQLite 数据库路径，默认内存库")
    args = parser.parse_args()

    conn = sqlite3.connect(args.db_path, check_same_thread=False)
    try:
        demo_loop_checkpoint(conn)
        demo_multi_turn_checkpoint(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
