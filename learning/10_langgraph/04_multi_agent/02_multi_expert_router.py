"""04 · 多专家客服路由图（Runtime Context + InMemoryStore 长期记忆 + 投诉审批中断）

用法：
    python learning/10_langgraph/04_multi_agent/02_multi_expert_router.py --mock
    python learning/10_langgraph/04_multi_agent/02_multi_expert_router.py
"""

from __future__ import annotations

import argparse
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal, TypedDict

from langchain_core.messages import AIMessage, AnyMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.runtime import Runtime
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command, interrupt

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))


@tool
def search_knowledge_base(query: str) -> str:
    """搜索产品与售后知识库。"""
    kb = {
        "退货": "支持 7 天无理由退货，需保持商品及包装完好。",
        "保修": "电子产品享 1 年官方质保，需提供购买凭证。",
        "充电": "请检查原装适配器与充电线接口接触是否正常。",
    }
    for k, v in kb.items():
        if k in query:
            return v
    return "知识库暂未命中对应词条。"


@tool
def query_order(order_id: str) -> str:
    """查询订单状态。"""
    orders = {"12345": "已发货，预计 3 天后送达", "67890": "已签收"}
    return orders.get(order_id.strip(), f"未找到订单 {order_id}")


class AgentState(TypedDict, total=False):
    messages: Annotated[list[AnyMessage], add_messages]
    intent: str
    current_agent: str
    needs_approval: bool
    approved: bool
    # 踩坑：单独保存原始投诉正文，避免人工审批节点把前序助手安抚消息当成投诉原文
    complaint_text: str
    final_response: str


@dataclass
class CustomerContext:
    user_id: str
    session_id: str


def build_customer_graph(*, use_mock: bool = False):
    store = InMemoryStore()
    checkpointer = InMemorySaver()
    llm_with_tools = None
    base_llm = None

    if not use_mock:
        from common.llm import chat_model

        base_llm = chat_model(temperature=0.2)
        llm_with_tools = base_llm.bind_tools([search_knowledge_base, query_order])

    def classify_intent(state: AgentState, runtime: Runtime[CustomerContext]) -> dict:
        user_msg = state["messages"][-1].content
        if any(kw in user_msg for kw in ("产品", "功能", "价格", "推荐")):
            intent = "product"
        elif any(kw in user_msg for kw in ("技术", "故障", "充不进电", "无法")):
            intent = "tech"
        elif any(kw in user_msg for kw in ("账单", "付款", "退款", "订单")):
            intent = "billing"
        elif any(kw in user_msg for kw in ("投诉", "差评", "不满")):
            intent = "complaint"
        else:
            intent = "general"

        # ★ 重点：Runtime[CustomerContext] 在节点中注入跨会话 InMemoryStore，按 user_id 隔离长期记忆
        namespace = (runtime.context.user_id, "preferences")
        runtime.store.put(namespace, str(uuid.uuid4()), {"last_intent": intent})
        return {"intent": intent, "current_agent": intent}

    def _run_expert(role_desc: str, state: AgentState, runtime: Runtime[CustomerContext], mock_reply: str) -> dict:
        namespace = (runtime.context.user_id, "preferences")
        memories = runtime.store.search(namespace, limit=3)
        mem_text = "; ".join(str(m.value) for m in memories)
        if use_mock:
            return {"messages": [AIMessage(content=f"[{role_desc} | 记忆:{mem_text}] {mock_reply}")]}
        resp = llm_with_tools.invoke([("system", f"你是{role_desc}。用户历史偏好：{mem_text}"), *state["messages"]])  # type: ignore[union-attr]
        return {"messages": [resp]}

    def product_agent(state: AgentState, runtime: Runtime[CustomerContext]) -> dict:
        return _run_expert("产品专家", state, runtime, "推荐关注高性价比系列，支持 7 天无理由退货。")

    def tech_agent(state: AgentState, runtime: Runtime[CustomerContext]) -> dict:
        return _run_expert("技术支持专家", state, runtime, search_knowledge_base.invoke({"query": "充电"}))

    def billing_agent(state: AgentState, runtime: Runtime[CustomerContext]) -> dict:
        return _run_expert("账单订单专家", state, runtime, query_order.invoke({"order_id": "12345"}))

    def general_agent(state: AgentState, runtime: Runtime[CustomerContext]) -> dict:
        return _run_expert("综合客服专家", state, runtime, "客服工作时间为每天 9:00-21:00，请问还有什么可以帮您？")

    def complaint_agent(state: AgentState, runtime: Runtime[CustomerContext]) -> dict:
        complaint_text = str(state["messages"][-1].content)
        runtime.store.put(
            (runtime.context.user_id, "complaints"),
            str(uuid.uuid4()),
            {"complaint": complaint_text, "session_id": runtime.context.session_id},
        )
        return {
            "complaint_text": complaint_text,
            "needs_approval": True,
            "messages": [AIMessage(content="已受理您的投诉升级，正在等待主管审批处理...")],
        }

    def human_approval_node(state: AgentState) -> dict:
        decision = interrupt(
            {
                "type": "complaint_approval",
                "complaint": state.get("complaint_text", ""),
                "message": "请主管审批该升级投诉是否立即补偿处理？",
            }
        )
        approved = bool(decision.get("approved", False))
        tip = "投诉升级已获主管批准，进入补偿处理。" if approved else "主管暂未批准自动补偿，已转人工专员回访。"
        return {"approved": approved, "messages": [AIMessage(content=tip)]}

    def process_complaint_node(state: AgentState) -> dict:
        if use_mock:
            content = f"已针对投诉「{state.get('complaint_text', '')}」发放 20 元无门槛补偿券并安排质检复核。"
        else:
            resp = base_llm.invoke([("system", "你是资深投诉处理专家，给出安抚与补偿方案。"), *state["messages"]])  # type: ignore[union-attr]
            content = str(resp.content)
        return {"messages": [AIMessage(content=content)], "final_response": content}

    builder = StateGraph(AgentState)
    builder.add_node("classify_intent", classify_intent)
    builder.add_node("product_agent", product_agent)
    builder.add_node("tech_agent", tech_agent)
    builder.add_node("billing_agent", billing_agent)
    builder.add_node("complaint_agent", complaint_agent)
    builder.add_node("general_agent", general_agent)
    builder.add_node("human_approval", human_approval_node)
    builder.add_node("process_complaint", process_complaint_node)

    builder.add_edge(START, "classify_intent")
    builder.add_conditional_edges(
        "classify_intent",
        lambda s: s["intent"],
        {
            "product": "product_agent",
            "tech": "tech_agent",
            "billing": "billing_agent",
            "complaint": "complaint_agent",
            "general": "general_agent",
        },
    )
    for node_name in ("product_agent", "tech_agent", "billing_agent", "general_agent"):
        builder.add_edge(node_name, END)

    builder.add_conditional_edges(
        "complaint_agent",
        lambda s: "human_approval" if s.get("needs_approval") else "end",
        {"human_approval": "human_approval", "end": END},
    )
    builder.add_conditional_edges(
        "human_approval",
        lambda s: "process_complaint" if s.get("approved") else "end",
        {"process_complaint": "process_complaint", "end": END},
    )
    builder.add_edge("process_complaint", END)

    return builder.compile(checkpointer=checkpointer, store=store)


def run_customer_service(graph, user_id: str, session_id: str, user_message: str, *, auto_approve: bool = True) -> dict:
    config = {"configurable": {"thread_id": session_id}}
    context = CustomerContext(user_id=user_id, session_id=session_id)
    result = graph.invoke({"messages": [("user", user_message)]}, config=config, context=context)

    if result.get("__interrupt__"):
        print(f"  [投诉审批中断] {result['__interrupt__'][0].value}")
        result = graph.invoke(Command(resume={"approved": auto_approve}), config=config, context=context)

    print(f"[user={user_id}] Q: {user_message}")
    print(f"           A: {result['messages'][-1].content}\n")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="LangGraph 多专家客服路由图")
    parser.add_argument("--mock", action="store_true", help="离线运行 5 类意图路由与投诉中断恢复")
    args = parser.parse_args()

    graph = build_customer_graph(use_mock=args.mock)
    cases = [
        ("alice_001", "s1", "我想了解一下你们有哪些电子产品推荐？"),
        ("bob_002", "s2", "手机充不进电了怎么办？"),
        ("carol_003", "s3", "帮我查一下订单 12345 的发货状态"),
        ("dave_004", "s4", "我对产品质量非常不满，我要投诉！"),
        ("eve_005", "s5", "请问你们客服营业时间是什么时候？"),
    ]
    for uid, sid, msg in cases:
        run_customer_service(graph, uid, sid, msg)


if __name__ == "__main__":
    main()
