"""01 · LangGraph 工具调用循环图（bind_tools + ToolNode + 条件边回环）

用法：
    python learning/10_langgraph/01_basic_graph/02_tool_node_graph.py --mock
    python learning/10_langgraph/01_basic_graph/02_tool_node_graph.py
"""

from __future__ import annotations

import argparse
import ast
import operator
import sys
from pathlib import Path
from typing import Callable, Literal

from langchain_core.messages import AIMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

_BIN_OPS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}
_UNARY_OPS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def safe_eval_math(expression: str) -> float:
    """使用 ast 白名单安全求值，禁用 eval() 与幂运算防代码注入和指数 DoS。"""
    tree = ast.parse(expression.strip(), mode="eval")

    def _eval(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _eval(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY_OPS:
            return _UNARY_OPS[type(node.op)](_eval(node.operand))
        if isinstance(node, ast.BinOp) and type(node.op) in _BIN_OPS:
            right = _eval(node.right)
            if isinstance(node.op, ast.Div) and right == 0:
                raise ValueError("除数不能为零")
            return _BIN_OPS[type(node.op)](_eval(node.left), right)
        raise ValueError(f"不允许的表达式节点: {type(node).__name__}")

    return _eval(tree)


@tool
def get_weather(city: str) -> str:
    """查询指定城市的天气（模拟）。"""
    data = {"北京": "晴，25°C", "上海": "多云，28°C", "深圳": "雷阵雨，30°C"}
    return data.get(city.strip(), f"未找到 {city} 的天气数据")


@tool
def calculate(expression: str) -> str:
    """计算四则数学表达式（仅支持数字与 + - * /）。"""
    try:
        return f"计算结果：{safe_eval_math(expression):g}"
    except Exception as exc:
        return f"计算失败：{exc}"


def build_graph(use_mock: bool = False):
    tools = [get_weather, calculate]
    # ★ 重点：ToolNode 会读取最后一条 AIMessage.tool_calls，执行对应工具并将结果包装为 ToolMessage 追加进 messages
    tool_node = ToolNode(tools)

    if use_mock:
        def agent_node(state: MessagesState) -> dict:
            has_tool_result = any(isinstance(m, ToolMessage) for m in state["messages"])
            if not has_tool_result:
                return {
                    "messages": [
                        AIMessage(
                            content="",
                            tool_calls=[
                                {"id": "call_w1", "name": "get_weather", "args": {"city": "北京"}},
                                {"id": "call_c1", "name": "calculate", "args": {"expression": "3 + 5 * 2"}},
                            ],
                        )
                    ]
                }
            tool_obs = [m.content for m in state["messages"] if isinstance(m, ToolMessage)]
            return {"messages": [AIMessage(content=f"[Mock 总结] {'；'.join(tool_obs)}")]}
    else:
        from common.llm import chat_model

        llm_with_tools = chat_model(temperature=0).bind_tools(tools)

        def agent_node(state: MessagesState) -> dict:
            return {"messages": [llm_with_tools.invoke(state["messages"])]}

    def should_continue(state: MessagesState) -> Literal["tools", "end"]:
        last_msg = state["messages"][-1]
        if getattr(last_msg, "tool_calls", None):
            return "tools"
        return "end"

    builder = StateGraph(MessagesState)
    builder.add_node("agent", agent_node)
    builder.add_node("tools", tool_node)
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", should_continue, {"tools": "tools", "end": END})
    builder.add_edge("tools", "agent")
    return builder.compile()


def main() -> None:
    parser = argparse.ArgumentParser(description="LangGraph ToolNode 循环图")
    parser.add_argument("--mock", action="store_true", help="离线模拟 tool_calls 闭环执行")
    parser.add_argument("--query", default="北京今天天气怎么样？顺便算一下 3+5*2。")
    args = parser.parse_args()

    graph = build_graph(use_mock=args.mock)
    result = graph.invoke({"messages": [("user", args.query)]})
    for msg in result["messages"]:
        print(f"[{msg.type}] {msg.content or getattr(msg, 'tool_calls', '')}")


if __name__ == "__main__":
    main()
