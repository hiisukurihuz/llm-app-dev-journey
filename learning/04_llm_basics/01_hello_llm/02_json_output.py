"""01 · 结构化 JSON 输出：System 约束 + JSON Mode + 解析校验

用法：
    python learning/04_llm_basics/01_hello_llm/02_json_output.py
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

SYSTEM_PROMPT = """
请从用户输入文本中抽取「问题」和「答案」，严格以 JSON 对象返回，包含 question 和 answer 两个字符串字段。

示例输入：世界上最高的山是哪座？珠穆朗玛峰。
示例输出：
{
    "question": "世界上最高的山是哪座？",
    "answer": "珠穆朗玛峰"
}
""".strip()


def extract_qa_json(text: str, *, model: str = "deepseek-chat") -> dict[str, str]:
    """抽取结构化问答并做必填字段校验。

    ★ 重点：仅靠 prompt 写「请输出 JSON」或设 temperature=0 并不能保证可解析（模型常包裹 ```json 代码块或附带解释）；
    生产必须同时开启 response_format={"type": "json_object"} 并在代码侧做 JSON 解析 + Schema 字段校验。
    """
    client = deepseek_client()
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": text},
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content or ""
    parsed = json.loads(raw)
    if not isinstance(parsed, dict) or not {"question", "answer"}.issubset(parsed):
        raise ValueError(f"JSON 结构不符合预期: {parsed}")
    return {"question": str(parsed["question"]), "answer": str(parsed["answer"])}


def main() -> None:
    sample_text = "《红楼梦》是我国四大名著之一，作者是曹雪芹。"
    result = extract_qa_json(sample_text)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
