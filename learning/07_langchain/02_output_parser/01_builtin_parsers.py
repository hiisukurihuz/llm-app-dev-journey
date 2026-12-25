"""02 · 内置 OutputParser：列表、枚举与日期时间解析器

用法：
    python learning/07_langchain/02_output_parser/01_builtin_parsers.py --mock
    python learning/07_langchain/02_output_parser/01_builtin_parsers.py
"""

from __future__ import annotations

import argparse
import sys
from enum import Enum
from pathlib import Path

from langchain.output_parsers import DatetimeOutputParser, EnumOutputParser
from langchain_core.output_parsers import CommaSeparatedListOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_core.runnables import RunnableLambda

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))


class Color(Enum):
    RED = "red"
    BLUE = "blue"
    YELLOW = "yellow"


def get_llm_or_mock(mock_text: str, use_mock: bool):
    if use_mock:
        return RunnableLambda(lambda _: mock_text)
    from common.llm import chat_model

    return chat_model(temperature=0)


def demo_list_parser(use_mock: bool) -> None:
    print("1) CommaSeparatedListOutputParser（输出 -> Python list[str]）：")
    parser = CommaSeparatedListOutputParser()
    prompt = PromptTemplate(
        template="提取以下句子中提到的编程语言。\n{format_instructions}\n句子：{text}",
        input_variables=["text"],
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )
    chain = prompt | get_llm_or_mock("Python, Java, C++, JavaScript", use_mock) | parser
    result = chain.invoke({"text": "他熟悉 Python、Java 和 C++，还自学过 JavaScript。"})
    print("  结果:", result, "| 类型:", type(result).__name__)


def demo_enum_parser(use_mock: bool) -> None:
    print("\n2) EnumOutputParser（强约束为预定义 Enum 成员）：")
    parser = EnumOutputParser(enum=Color)
    prompt = PromptTemplate(
        template="仅从可选值中回答颜色。\n{format_instructions}\n问题：{query}",
        input_variables=["query"],
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )
    chain = prompt | get_llm_or_mock("blue", use_mock) | parser
    result = chain.invoke({"query": "晴朗白天的天空是什么颜色？"})
    print("  结果:", repr(result), "| 类型:", type(result).__name__)


def demo_datetime_parser(use_mock: bool) -> None:
    print("\n3) DatetimeOutputParser（输出 -> datetime.datetime 对象）：")
    parser = DatetimeOutputParser()
    # 踩坑：面对「去年的今天」这类相对时间，模型没有实时时钟会产生日期幻觉；工程必须将 today 变量注入 Prompt
    prompt = PromptTemplate(
        template="已知今天是 {today}。{format_instructions}\n请推算：{query}",
        input_variables=["today", "query"],
        partial_variables={"format_instructions": parser.get_format_instructions()},
    )
    chain = prompt | get_llm_or_mock("2025-12-25T00:00:00.000000Z", use_mock) | parser
    result = chain.invoke({"today": "2026-12-25", "query": "去年的今天是哪天？"})
    print("  结果:", result, "| 类型:", type(result).__name__)


def main() -> None:
    parser = argparse.ArgumentParser(description="LangChain 内置输出解析器演示")
    parser.add_argument("--mock", action="store_true", help="使用离线模拟模型输出验证解析器")
    args = parser.parse_args()

    demo_list_parser(args.mock)
    demo_enum_parser(args.mock)
    demo_datetime_parser(args.mock)


if __name__ == "__main__":
    main()
