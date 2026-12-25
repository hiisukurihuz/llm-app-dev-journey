"""01 · 提示词演进与结构化 NLU（指令约束 + 合法 Few-shot + JSON Mode）

用法：
    python learning/06_prompt_engineering/01_basics/structured_nlu_prompt.py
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

# v1：仅描述任务目标（输出格式不稳定，下游难以自动解析）
INSTRUCTION_V1 = """
你的任务是识别用户对手机流量套餐产品的选择条件（名称、月费价格、月流量）。
""".strip()

# v2：明确字段名、数据类型、枚举值与缺失字段约定
OUTPUT_SCHEMA_V2 = """
请严格以 JSON 对象输出，只包含用户明确提及的字段（禁止猜测或输出值为 null 的字段）：
1. name: string，可选值仅限 ["经济套餐", "畅游套餐", "无限套餐", "校园套餐"]
2. price: {"operator": "<=" | ">=" | "==", "value": int}
3. data: {"operator": "<=" | ">=" | "==", "value": int | "无上限"}
4. data_range: {"min": int, "max": int}（当用户同时给出流量下限和上限时使用，避免重复 key）
5. sort: {"ordering": "ascend" | "descend", "value": "price" | "data"}
""".strip()

# 踩坑：Few-shot 示例里一旦写错语法（如 "ordering"="ascend" 或重复 "data" 键），模型会一比一学坏导致 json.loads 失败或字段覆盖；
# ★ 重点：工程上用 Python dict 经 json.dumps() 生成 Few-shot 示例，100% 保证样例 JSON 合法
FEW_SHOT_EXAMPLES: list[tuple[str, dict]] = [
    ("便宜的套餐", {"sort": {"ordering": "ascend", "value": "price"}}),
    ("有没有不限流量的", {"data": {"operator": "==", "value": "无上限"}}),
    ("流量大的", {"sort": {"ordering": "descend", "value": "data"}}),
    (
        "100G以上流量的套餐最便宜的是哪个",
        {"sort": {"ordering": "ascend", "value": "price"}, "data": {"operator": ">=", "value": 100}},
    ),
    ("月费不超过200的", {"price": {"operator": "<=", "value": 200}}),
    (
        "流量在10G到20G之间，价格200以下的套餐有哪些",
        {"price": {"operator": "<=", "value": 200}, "data_range": {"min": 10, "max": 20}},
    ),
    ("经济套餐", {"name": "经济套餐"}),
]


def format_examples(examples: list[tuple[str, dict]]) -> str:
    return "\n".join(
        f"{query} -> {json.dumps(expected, ensure_ascii=False)}"
        for query, expected in examples
    )


def build_nlu_prompt(user_input: str) -> str:
    """v3：任务指令 + 字段 Schema + 合法 Few-shot 示例。"""
    return (
        f"{INSTRUCTION_V1}\n\n"
        f"{OUTPUT_SCHEMA_V2}\n\n"
        f"参考示例：\n{format_examples(FEW_SHOT_EXAMPLES)}\n\n"
        f"用户输入：\n{user_input}"
    )


def parse_user_intent(user_input: str, *, model: str = "deepseek-chat") -> dict:
    client = deepseek_client()
    prompt = build_nlu_prompt(user_input)
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
        response_format={"type": "json_object"},
    )
    raw = resp.choices[0].message.content or "{}"
    parsed = json.loads(raw)
    if not isinstance(parsed, dict):
        raise ValueError(f"NLU 输出必须为 JSON 对象: {parsed}")
    return {k: v for k, v in parsed.items() if v is not None}


def main() -> None:
    sample = "我想问一下，你们那里有没有价格在150到200之间，数据大于20G的套餐包"
    print("=== 构造的提示词 ===")
    print(build_nlu_prompt(sample))
    print("\n=== 解析结果 ===")
    result = parse_user_intent(sample)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
