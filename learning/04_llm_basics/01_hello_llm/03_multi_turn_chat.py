"""01 · 多轮对话与上下文滑动窗口裁剪

用法：
    python learning/04_llm_basics/01_hello_llm/03_multi_turn_chat.py
"""

from __future__ import annotations

import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

from common.llm import deepseek_client  # noqa: E402


def trim_history(messages: list[dict[str, str]], max_turns: int = 5) -> list[dict[str, str]]:
    """保留 system 消息 + 最近 max_turns 轮（每轮含 user + assistant 共 2 条），防止超出上下文长度或费用失控。"""
    if max_turns <= 0:
        raise ValueError("max_turns 必须为正整数")
    system_msgs = [m for m in messages if m.get("role") == "system"]
    chat_msgs = [m for m in messages if m.get("role") != "system"]
    kept = chat_msgs[-(max_turns * 2) :]
    return system_msgs + kept


def run_multi_turn_demo() -> None:
    client = deepseek_client()
    # ★ 重点：大模型推理接口本身无状态（Stateless）；「多轮记忆」依赖客户端每次将历史 messages 一并回传
    messages: list[dict[str, str]] = [
        {"role": "system", "content": "你是一位地理知识助手，回答简明扼要。"},
    ]

    questions = [
        "世界上最高的山峰是哪座山？",
        "这座山横跨哪两个国家的边界？",
    ]
    for idx, q in enumerate(questions, start=1):
        messages.append({"role": "user", "content": q})
        payload_messages = trim_history(messages, max_turns=5)

        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=payload_messages,
            temperature=0.2,
        )
        reply = response.choices[0].message.content or ""
        # 踩坑：原代码直接 append(response.choices[0].message) 混入 SDK Pydantic 对象，序列化存入 Redis/DB 会失败；
        # 统一转为纯字典 {"role": "assistant", "content": ...}
        messages.append({"role": "assistant", "content": reply})
        print(f"Round {idx} Q: {q}")
        print(f"Round {idx} A: {reply}\n")


def main() -> None:
    run_multi_turn_demo()


if __name__ == "__main__":
    main()
