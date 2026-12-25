"""04 · Tool-Calling Agent 与安全 AST 数学表达式求值器

用法：
    python learning/09_agent/04_tools/tool_calling_agent.py --mock
    python learning/09_agent/04_tools/tool_calling_agent.py
"""

from __future__ import annotations

import argparse
import ast
import operator
import sys
from pathlib import Path
from typing import Callable

from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.tools import tool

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
    """★ 重点：使用标准库 ast 递归求值，彻底禁用 eval() 与幂运算 **（防代码注入与大数指数 DoS）。"""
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
        raise ValueError(f"包含不允许的语法节点: {type(node).__name__}")

    return _eval(tree)


@tool
def get_weather(city: str) -> str:
    """查询指定城市的模拟实时天气。"""
    weather_data = {
        "北京": "晴，25°C，湿度 40%",
        "上海": "多云，28°C，湿度 65%",
        "广州": "小雨，30°C，湿度 80%",
        "深圳": "阴，29°C，湿度 75%",
    }
    return weather_data.get(city.strip(), f"暂无「{city}」的天气数据")


@tool
def calculate(expression: str) -> str:
    """安全执行四则混合运算表达式（仅支持数字与 + - * / 和括号）。"""
    try:
        result = safe_eval_math(expression)
        return f"计算结果：{result:g}"
    except Exception as exc:
        # 工具错误返回给模型观察而非抛出中断进程，便于模型自纠参数
        return f"计算失败：{exc}"


def run_mock_checks() -> None:
    print("1) AST 安全计算器正常表达式:")
    print("  (25 + 15) * 3 - 20 ->", calculate.invoke({"expression": "(25 + 15) * 3 - 20"}))

    print("\n2) AST 安全计算器拦截恶意注入与指数 DoS:")
    for bad in ("__import__('os').system('echo hack')", "9**9**9", "10 / 0"):
        print(f"  {bad!r} -> {calculate.invoke({'expression': bad})}")

    print("\n3) 天气工具调用:")
    print("  上海 ->", get_weather.invoke({"city": "上海"}))


def run_agent(question: str) -> dict:
    from common.llm import chat_model

    llm = chat_model(temperature=0)
    tools = [get_weather, calculate]
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "你是一个严谨的智能助手，可以调用工具回答问题；"
                "对于工具不支持的功能（如查询实时航班），必须坦诚说明无法查询，禁止编造。",
            ),
            ("human", "{input}"),
            MessagesPlaceholder(variable_name="agent_scratchpad"),
        ]
    )
    agent = create_tool_calling_agent(llm=llm, tools=tools, prompt=prompt)
    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        max_iterations=5,
        verbose=True,
        handle_parsing_errors=True,
        return_intermediate_steps=True,
    )
    return executor.invoke({"input": question})


def main() -> None:
    parser = argparse.ArgumentParser(description="Tool-Calling Agent 与安全计算器")
    parser.add_argument("--mock", action="store_true", help="离线验证 AST 安全求值器与工具")
    parser.add_argument(
        "--question",
        default="上海天气如何？顺便帮我计算一下 (25 + 15) * 3 - 20 等于多少？",
    )
    args = parser.parse_args()

    if args.mock:
        run_mock_checks()
        return

    resp = run_agent(args.question)
    print("\n[最终回复]\n", resp["output"])


if __name__ == "__main__":
    main()
