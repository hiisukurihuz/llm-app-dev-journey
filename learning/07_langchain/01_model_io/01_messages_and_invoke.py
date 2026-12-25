"""01 · LangChain Model I/O：Message 类型与 invoke / stream / batch 调用

用法：
    python learning/07_langchain/01_model_io/01_messages_and_invoke.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

from common.llm import chat_model  # noqa: E402


def main() -> None:
    llm = chat_model(temperature=0.2)

    print("1) 单次 invoke（字符串直接转为 HumanMessage）：")
    resp = llm.invoke("用一句话解释 LangChain 的 Runnable 接口是什么？")
    print("  ", resp.content)

    print("\n2) 多轮消息体 invoke（System / Human / AI 三类消息）：")
    messages = [
        SystemMessage(content="你是大模型全栈工程师助教，回答简洁准确。"),
        HumanMessage(content="我是学员张大大。"),
        AIMessage(content="你好，张大大！有什么可以帮你？"),
        HumanMessage(content="我叫什么名字？"),
    ]
    print("  ", llm.invoke(messages).content)

    # ★ 重点：所有 Runnable（Model / Prompt / Chain）共享同一套 invoke / stream / batch 接口
    print("\n3) stream 流式输出：")
    print("   ", end="", flush=True)
    for chunk in llm.stream("列出 RAG 系统的三个核心阶段（用逗号分隔）"):
        print(chunk.content, end="", flush=True)
    print()

    print("\n4) batch 批量并发调用：")
    batch_results = llm.batch(["用 5 个字概括 Python", "用 5 个字概括 SQL"])
    for item in batch_results:
        print("  ", item.content)


if __name__ == "__main__":
    main()
