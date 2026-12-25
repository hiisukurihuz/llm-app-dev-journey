"""05 · Memory 上下文截断策略对照（Buffer / Window / Token 字符预算裁剪）

用法：
    python learning/07_langchain/05_memory/01_memory_strategies.py
"""

from __future__ import annotations

from langchain.memory import ConversationBufferMemory, ConversationBufferWindowMemory
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, trim_messages


def char_token_counter(messages: list[BaseMessage]) -> int:
    """离线字符数近似计数器（生产可替换为 tiktoken / 模型原生 tokenizer）。"""
    return sum(len(str(m.content)) for m in messages)


def demo_buffer_and_window() -> None:
    print("1) ConversationBufferMemory（全量保留所有历史，长对话会撑爆上下文与账单）：")
    buf = ConversationBufferMemory()
    buf.save_context({"input": "你好"}, {"output": "你好，请问有什么可以帮您？"})
    buf.save_context({"input": "我叫小张"}, {"output": "记住了，小张。"})
    print("  ", buf.load_memory_variables({}))

    print("\n2) ConversationBufferWindowMemory(k=2)（只保留最近 2 轮对话）：")
    win = ConversationBufferWindowMemory(k=2)
    for idx in range(1, 5):
        win.save_context({"input": f"第{idx}轮提问"}, {"output": f"第{idx}轮回答"})
    print("  ", win.load_memory_variables({}))


def demo_trim_messages() -> None:
    # ★ 重点：LangChain 0.3+ 推荐直接对 BaseMessage 列表使用 trim_messages 按预算截断，无需绑定特定厂商模型名
    print("\n3) trim_messages（按 max_tokens 预算从最近消息向前截断）：")
    history: list[BaseMessage] = [
        HumanMessage(content="你好，请问你是谁？"),
        AIMessage(content="我是您的智能客服助手。"),
        HumanMessage(content="帮我查一下附近的博物馆有哪些？"),
        AIMessage(content="附近有故宫博物院和国家博物馆。"),
        HumanMessage(content="坐哪路公交可以到达？"),
        AIMessage(content="乘坐 1 路或 52 路公交车即可直达。"),
    ]
    trimmed = trim_messages(
        history,
        max_tokens=45,
        strategy="last",
        token_counter=char_token_counter,
        start_on="human",
        allow_partial=False,
    )
    print(f"  原始消息条数={len(history)} -> 裁剪后条数={len(trimmed)} (总字符={char_token_counter(trimmed)})")
    for msg in trimmed:
        print(f"    [{msg.type}] {msg.content}")


def main() -> None:
    demo_buffer_and_window()
    demo_trim_messages()


if __name__ == "__main__":
    main()
