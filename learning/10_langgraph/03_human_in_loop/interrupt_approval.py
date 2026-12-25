"""03 · Human-in-the-Loop（interrupt 中断审批 + Command(resume=...) 恢复）

用法：
    python learning/10_langgraph/03_human_in_loop/interrupt_approval.py
    python learning/10_langgraph/03_human_in_loop/interrupt_approval.py --interactive
"""

from __future__ import annotations

import argparse
from typing import Literal, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class ApprovalState(TypedDict, total=False):
    request: str
    approved: bool
    final_response: str


def request_node(state: ApprovalState) -> dict:
    # ★ 重点：interrupt() 会抛出内部中断信号并由 Checkpointer 冻结现场；
    # 恢复执行时会从本节点开头重新执行（幂等注意：interrupt() 之前不要放有副作用的操作）
    user_input = interrupt(
        {
            "type": "approval",
            "request": state["request"],
            "message": "检测到高危操作，请审批是否放行？",
        }
    )
    return {"approved": bool(user_input.get("approved", False))}


def execute_node(state: ApprovalState) -> dict:
    return {"final_response": f"已批准并执行操作：{state['request']}"}


def reject_node(state: ApprovalState) -> dict:
    return {"final_response": f"已拒绝执行操作：{state['request']}"}


def route_after_approval(state: ApprovalState) -> Literal["execute", "reject"]:
    return "execute" if state.get("approved") else "reject"


def build_approval_graph():
    builder = StateGraph(ApprovalState)
    builder.add_node("request", request_node)
    builder.add_node("execute", execute_node)
    builder.add_node("reject", reject_node)
    builder.add_edge(START, "request")
    builder.add_conditional_edges(
        "request", route_after_approval, {"execute": "execute", "reject": "reject"}
    )
    builder.add_edge("execute", END)
    builder.add_edge("reject", END)
    return builder.compile(checkpointer=InMemorySaver())


def run_flow(graph, thread_id: str, request_text: str, *, decision: bool | None = None) -> str:
    config = {"configurable": {"thread_id": thread_id}}
    first = graph.invoke({"request": request_text}, config=config)

    interrupts = first.get("__interrupt__")
    if not interrupts:
        return str(first.get("final_response", ""))

    print(f"[中断挂起] thread={thread_id} | 审批内容: {interrupts[0].value}")
    if decision is None:
        choice = input("请审批（Y 通过 / N 拒绝）: ").strip().upper()
        approved = choice == "Y"
    else:
        approved = decision
        print(f"[自动审批模拟] decision={'通过' if approved else '拒绝'}")

    resumed = graph.invoke(Command(resume={"approved": approved}), config=config)
    print(f"[恢复完成] {resumed['final_response']}\n")
    return str(resumed["final_response"])


def main() -> None:
    parser = argparse.ArgumentParser(description="LangGraph 人工审批中断与恢复示例")
    parser.add_argument("--interactive", action="store_true", help="启用终端键盘交互输入审批")
    args = parser.parse_args()

    graph = build_approval_graph()
    if args.interactive:
        run_flow(graph, "approval-interactive", "删除生产库过期归档数据", decision=None)
    else:
        run_flow(graph, "approval-approve-01", "导出脱敏报表", decision=True)
        run_flow(graph, "approval-reject-02", "删除所有用户数据", decision=False)


if __name__ == "__main__":
    main()
