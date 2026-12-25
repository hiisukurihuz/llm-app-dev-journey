"""03 · 思维链（Chain-of-Thought）客服质检对比示例

用法：
    python learning/06_prompt_engineering/03_cot/cot_qa_audit.py
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

from common.llm import deepseek_client  # noqa: E402

CATALOG_FACTS = """
已知标准套餐目录：
- 经济套餐：月费 50 元，月流量 10G
- 畅游套餐：月费 180 元，月流量 100G
- 无限套餐：月费 300 元，月流量 1000G
- 校园套餐：月费 150 元，月流量 200G，限在校学生办理
""".strip()

RULE_INSTRUCTION = f"""
给定一段用户与客服的对话，判断客服介绍套餐信息是否准确：
判定标准：必须准确提及「产品名称、月费价格、月流量总量（如有办理门槛也需准确说明）」，缺失或与事实不符均判为不准确。

{CATALOG_FACTS}
""".strip()

AUDIT_CASES = [
    {
        "id": "case_ok",
        "expected": True,
        "context": "用户：你们有什么流量大的套餐\n客服：您好，推荐无限套餐，每月 300 元可享 1000G 流量。",
    },
    {
        "id": "case_missing_data",
        "expected": False,
        "context": "用户：有什么便宜的流量套餐\n客服：您好，我们有个经济套餐，每月 50 元。",
    },
    {
        "id": "case_wrong_fact",
        "expected": False,
        "context": (
            "用户：流量大的套餐有什么\n客服：推荐畅游套餐，180 元每月，100G 流量。\n"
            "用户：学生有什么优惠吗\n客服：在校生可办校园套餐，150 元每月，含 300G 流量。"
        ),
    },
]


def parse_verdict(text: str) -> bool | None:
    """★ 重点：收紧正则仅提取 {"accurate": true|false}，避免推理过程里的花括号（如公式或集合）误触发 JSONDecodeError。"""
    match = re.search(r'\{\s*"accurate"\s*:\s*(true|false)\s*\}', text, re.IGNORECASE)
    if not match:
        return None
    try:
        return bool(json.loads(match.group()).get("accurate"))
    except json.JSONDecodeError:
        return None


def build_direct_prompt(context: str) -> str:
    return (
        f"{RULE_INSTRUCTION}\n\n"
        '请直接输出 JSON：{"accurate": true} 或 {"accurate": false}。\n\n'
        f"对话记录：\n{context}"
    )


def build_cot_prompt(context: str) -> str:
    # ★ 重点：CoT 引导模型逐项核对关键字段再下结论，在多轮复合对话中显著降低漏检率；
    # 取舍：对于极简分类任务，长推理链会增加输出 Token 延迟且可能引入过度解读噪声
    return (
        f"{RULE_INSTRUCTION}\n\n"
        "请按以下步骤逐步核对（Let's think step by step）：\n"
        "1. 列出客服提及的每个套餐名称、价格、流量与办理限制；\n"
        "2. 逐项与标准目录比对，检查是否有遗漏或数值错误；\n"
        '3. 最后一行只输出 JSON：{"accurate": true} 或 {"accurate": false}。\n\n'
        f"对话记录：\n{context}"
    )


def call_llm(prompt: str, *, model: str = "deepseek-chat") -> str:
    client = deepseek_client()
    resp = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0,
    )
    return resp.choices[0].message.content or ""


def main() -> None:
    for case in AUDIT_CASES:
        print(f"=== {case['id']} (标注真值={case['expected']}) ===")
        direct_raw = call_llm(build_direct_prompt(case["context"]))
        cot_raw = call_llm(build_cot_prompt(case["context"]))
        print(f"  [Direct] verdict={parse_verdict(direct_raw)} | raw={direct_raw.strip()}")
        print(f"  [CoT]    verdict={parse_verdict(cot_raw)}")
        print(f"  [CoT 推理]\n{cot_raw.strip()}\n")


if __name__ == "__main__":
    main()
