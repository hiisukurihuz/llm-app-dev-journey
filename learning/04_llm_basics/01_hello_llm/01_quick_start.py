"""01 · 大模型基础调用：普通问答、Token 统计与流式输出

用法：
    python learning/04_llm_basics/01_hello_llm/01_quick_start.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

from common.llm import deepseek_client  # noqa: E402

# 踩坑：原练习误写无效模型名 deepseek-flash，DeepSeek 官方对话模型标识为 deepseek-chat
DEFAULT_MODEL = "deepseek-chat"


def chat_once(prompt: str, *, model: str = DEFAULT_MODEL) -> str:
    """发起一次非流式对话，并打印 Token 用量与结束原因。"""
    client = deepseek_client()
    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "你是一位精炼的技术面试官，用通俗准确的语言回答问题。"},
            {"role": "user", "content": prompt},
        ],
        temperature=0.3,
        max_tokens=512,
    )
    choice = response.choices[0]
    usage = response.usage
    print(f"[非流式] finish_reason={choice.finish_reason}, usage={usage}")
    return choice.message.content or ""


def chat_stream(prompt: str, *, model: str = DEFAULT_MODEL) -> str:
    """流式输出（SSE）：边生成边吐字，显著降低用户感知的首字延迟（TTFT）。"""
    client = deepseek_client()
    stream = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "回答请控制在 3 句话以内。"},
            {"role": "user", "content": prompt},
        ],
        stream=True,
    )
    chunks: list[str] = []
    print("[流式输出] ", end="", flush=True)
    for event in stream:
        delta = event.choices[0].delta.content
        if delta:
            print(delta, end="", flush=True)
            chunks.append(delta)
    print()
    return "".join(chunks)


def main() -> None:
    answer = chat_once("用两句话解释什么是 Transformer 的自注意力机制？")
    print(answer)
    print()
    chat_stream("大模型为什么会产生幻觉？")


if __name__ == "__main__":
    main()
