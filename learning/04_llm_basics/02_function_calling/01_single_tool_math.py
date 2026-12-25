"""02 · 单工具 Function Calling 闭环（数学求和）

用法：
    python learning/04_llm_basics/02_function_calling/01_single_tool_math.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

from common.llm import deepseek_client  # noqa: E402


def sum_numbers(numbers: list[float]) -> float:
    """实际在本地执行的工具函数（不遮蔽 Python 内置 sum）。"""
    return float(sum(numbers))


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "sum_numbers",
            "description": "计算一组数值的总和，仅用于数值加法场景。",
            "parameters": {
                "type": "object",
                "properties": {
                    "numbers": {
                        "type": "array",
                        "items": {"type": "number"},
                        "description": "需要求和的数字列表",
                    }
                },
                "required": ["numbers"],
            },
        },
    }
]


def run_math_agent(prompt: str, max_rounds: int = 5) -> str:
    """★ 重点：Function Calling 四步闭环：
    1) 随请求传入 tools JSON Schema；
    2) 模型返回 tool_calls（模型本身不执行代码，只决策调用哪个函数及参数）；
    3) 本地解析参数执行函数；
    4) 将结果以 role="tool" + tool_call_id 回传模型，由模型汇总生成最终自然语言回复。
    """
    client = deepseek_client()
    messages: list[dict] = [
        {"role": "system", "content": "你是一位严谨的数学助手，需要计算求和时请调用 sum_numbers 工具。"},
        {"role": "user", "content": prompt},
    ]

    for round_idx in range(1, max_rounds + 1):
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,
            tools=TOOLS,
            temperature=0,
        )
        msg = response.choices[0].message
        messages.append(msg.model_dump(exclude_none=True))

        if not msg.tool_calls:
            return msg.content or ""

        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments)
            print(f"[Round {round_idx}] 调用 {tc.function.name}({args})")
            if tc.function.name == "sum_numbers":
                result = sum_numbers(**args)
            else:
                result = f"未知工具: {tc.function.name}"

            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc.id,
                    "name": tc.function.name,
                    "content": str(result),
                }
            )

    raise RuntimeError(f"超过最大工具调用轮次 ({max_rounds})")


def main() -> None:
    prompt = "桌上有 2 个苹果、4 个桃子和 3 本书，一共有多少个水果？"
    answer = run_math_agent(prompt)
    print("\n[最终回复]", answer)


if __name__ == "__main__":
    main()
