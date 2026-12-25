"""04 · Agent 工具定义与 Pydantic Schema 强校验（@tool vs StructuredTool）

用法：
    python learning/09_agent/04_tools/tool_definition_and_validation.py
"""

from __future__ import annotations

from typing import Literal

from langchain_core.tools import StructuredTool, tool
from pydantic import BaseModel, Field, ValidationError


@tool
def quick_math_tool(x: float, y: float, operation: Literal["add", "sub", "mul", "div"]) -> float:
    """使用 @tool 装饰器快速注册工具，适合轻量单层参数场景。"""
    return calculate_impl(x, y, operation)


def calculate_impl(x: float, y: float, operation: str) -> float:
    if operation == "add":
        return x + y
    if operation == "sub":
        return x - y
    if operation == "mul":
        return x * y
    if operation == "div":
        if y == 0:
            raise ValueError("除数不能为零")
        return x / y
    raise ValueError(f"不支持的运算符: {operation}")


class MathToolInput(BaseModel):
    """★ 重点：用 Literal 枚举约束取代宽泛的 str，让非法运算符在进入业务函数前即被 Schema 层拦截。"""

    x: float = Field(..., description="第一个操作数")
    y: float = Field(..., description="第二个操作数")
    operation: Literal["add", "sub", "mul", "div"] = Field(..., description="运算类型：add/sub/mul/div")


structured_math_tool = StructuredTool(
    name="structured_math_tool",
    func=calculate_impl,
    description="执行四则运算（add/sub/mul/div），并在执行前强校验参数类型与运算符枚举。",
    args_schema=MathToolInput,
)


def main() -> None:
    print("1) @tool 正常调用:")
    print("  6 + 3 =", quick_math_tool.invoke({"x": 6, "y": 3, "operation": "add"}))

    print("\n2) StructuredTool 正常调用:")
    print("  9 / 3 =", structured_math_tool.invoke({"x": 9, "y": 3, "operation": "div"}))

    print("\n3) 非法运算符拦截（Pydantic Schema 层直接拒绝，不会进入 calculate_impl）:")
    try:
        structured_math_tool.invoke({"x": 3, "y": 2, "operation": "diva"})
    except ValidationError as exc:
        print("  捕获校验异常:", exc.errors()[0]["msg"])

    print("\n4) 业务边界异常（Schema 合法但除数为 0，由业务函数抛出供 Agent 观测重试）:")
    try:
        structured_math_tool.invoke({"x": 3, "y": 0, "operation": "div"})
    except ValueError as exc:
        print("  捕获业务异常:", exc)


if __name__ == "__main__":
    main()
