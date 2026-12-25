"""05 · 滚动摘要记忆（ChatMessageHistory + 阈值触发摘要压缩）

用法：
    python learning/07_langchain/05_memory/02_summary_memory.py --mock
    python learning/07_langchain/05_memory/02_summary_memory.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

MAX_HISTORY_MESSAGES = 6


class RollingSummaryChat:
    """当历史消息达到阈值时，将其压缩为一条摘要，兼顾长程记忆与上下文成本控制。"""

    def __init__(self, *, use_mock: bool = False, max_messages: int = MAX_HISTORY_MESSAGES) -> None:
        self.use_mock = use_mock
        self.max_messages = max_messages
        self.history = ChatMessageHistory()

        if use_mock:
            self.llm = RunnableLambda(self._mock_llm)
        else:
            from common.llm import chat_model

            self.llm = chat_model(temperature=0)

        self.chat_prompt = ChatPromptTemplate.from_messages(
            [
                ("system", "你是一个贴心的助手，请结合对话历史（可能含摘要）准确回答用户问题。"),
                ("placeholder", "{chat_history}"),
                ("user", "{input}"),
            ]
        )
        self.summary_prompt = ChatPromptTemplate.from_messages(
            [
                ("placeholder", "{chat_history}"),
                ("user", "请将以上对话压缩为简洁摘要，务必保留姓名、喜好与关键事件。"),
            ]
        )
        self.chat_chain = self.chat_prompt | self.llm
        self.summary_chain = self.summary_prompt | self.llm

    @staticmethod
    def _mock_llm(prompt_value: object) -> AIMessage:
        text = str(prompt_value)
        if "压缩为简洁摘要" in text:
            return AIMessage(content="用户叫张三，喜欢打篮球，买了一颗斯伯丁新篮球并咨询了保养建议。")
        if "我叫什么" in text or "什么运动" in text:
            return AIMessage(content="根据对话记录，您叫张三，喜欢打篮球。")
        return AIMessage(content="好的，已记录您的信息并为您提供相应建议。")

    def maybe_summarize(self) -> bool:
        messages: list[BaseMessage] = self.history.messages
        if len(messages) < self.max_messages:
            return False

        print(f"  [触发摘要压缩] 当前历史消息数={len(messages)} >= 阈值 {self.max_messages}")
        summary_msg = self.summary_chain.invoke({"chat_history": messages})
        # 踩坑：必须提取 summary_msg.content（str），直接 f"{summary_msg}" 会把 AIMessage 对象 repr 写入上下文
        summary_text = getattr(summary_msg, "content", str(summary_msg))

        self.history.clear()
        self.history.add_ai_message(f"[历史对话摘要] {summary_text}")
        return True

    def chat(self, user_input: str) -> str:
        self.maybe_summarize()
        resp = self.chat_chain.invoke({"chat_history": self.history.messages, "input": user_input})
        reply = getattr(resp, "content", str(resp))

        self.history.add_user_message(user_input)
        self.history.add_ai_message(reply)
        return reply


def main() -> None:
    parser = argparse.ArgumentParser(description="滚动摘要记忆示例")
    parser.add_argument("--mock", action="store_true", help="离线模拟生成与摘要压缩")
    args = parser.parse_args()

    bot = RollingSummaryChat(use_mock=args.mock)
    turns = [
        "你好，我叫张三，平时喜欢打篮球。",
        "我昨天买了一个斯伯丁新篮球。",
        "平时应该怎么保养篮球？",
        "下周末我要参加篮球赛，有什么热身建议？",
        "你还记得我叫什么名字、喜欢什么运动吗？",
    ]
    for idx, query in enumerate(turns, start=1):
        reply = bot.chat(query)
        print(f"[Turn {idx}] Q: {query}")
        print(f"          A: {reply} (当前消息条数={len(bot.history.messages)})\n")

    print("=== 最终保留的对话历史 ===")
    for i, m in enumerate(bot.history.messages, start=1):
        print(f"  {i}. [{m.type}] {m.content}")


if __name__ == "__main__":
    main()
