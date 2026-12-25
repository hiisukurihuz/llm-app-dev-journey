"""02 · 结构化解析器：JsonOutputParser vs PydanticOutputParser（Pydantic v2）

用法：
    python learning/07_langchain/02_output_parser/02_structured_pydantic_parser.py --mock
    python learning/07_langchain/02_output_parser/02_structured_pydantic_parser.py
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from langchain_core.output_parsers import JsonOutputParser, PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda
from pydantic import BaseModel, Field

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))


class ProductInfo(BaseModel):
    product: str = Field(description="产品名称")
    price: float = Field(description="产品价格（元）")
    rating: float = Field(description="评分（1~5 之间）", ge=1.0, le=5.0)


class ReviewInfo(BaseModel):
    sentiment: str = Field(description="情感倾向，如 正向/中性/负向")
    pros: list[str] = Field(description="优点列表")
    cons: list[str] = Field(description="缺点列表")


def get_llm_or_mock(mock_json: str, use_mock: bool):
    if use_mock:
        return RunnableLambda(lambda _: mock_json)
    from common.llm import chat_model

    return chat_model(temperature=0)


def demo_json_parser(use_mock: bool) -> None:
    print("1) JsonOutputParser（返回 dict，不构造 Pydantic 实例）：")
    parser = JsonOutputParser(pydantic_object=ProductInfo)
    prompt = ChatPromptTemplate.from_template(
        "解析以下产品评价中的信息，按格式输出：\n{format_instructions}\n评价：{input}"
    ).partial(format_instructions=parser.get_format_instructions())

    mock_out = '{"product": "无线降噪耳机", "price": 399.0, "rating": 4.5}'
    chain = prompt | get_llm_or_mock(mock_out, use_mock) | parser
    result = chain.invoke({"input": "这款无线降噪耳机很好用，价格399元，我给4.5星好评。"})
    print("  结果:", result, "| 类型:", type(result).__name__)


def demo_pydantic_parser(use_mock: bool) -> None:
    # ★ 重点：PydanticOutputParser 比 JsonOutputParser 更严格，会实例化 BaseModel 并触发字段范围/类型校验
    print("\n2) PydanticOutputParser（返回强类型 BaseModel 实例并校验约束）：")
    parser = PydanticOutputParser(pydantic_object=ReviewInfo)
    prompt = ChatPromptTemplate.from_template(
        "提取用户评论的情感倾向与优缺点，按格式输出：\n{format_instructions}\n评论：{input}"
    ).partial(format_instructions=parser.get_format_instructions())

    mock_out = '{"sentiment": "正向偏中性", "pros": ["空气清新", "人少", "天空碧蓝"], "cons": ["物价高", "服务差"]}'
    chain = prompt | get_llm_or_mock(mock_out, use_mock) | parser
    result = chain.invoke(
        {"input": "九寨沟空气不错，人少景美，非常适合旅游！不过景区东西偏贵，个别服务态度一般。"}
    )
    print("  结果:", result, "| 类型:", type(result).__name__)
    print("  访问强类型字段 pros:", result.pros)


def main() -> None:
    parser = argparse.ArgumentParser(description="JsonOutputParser 与 PydanticOutputParser 演示")
    parser.add_argument("--mock", action="store_true", help="使用离线模拟输出验证 Schema 解析")
    args = parser.parse_args()

    demo_json_parser(args.mock)
    demo_pydantic_parser(args.mock)


if __name__ == "__main__":
    main()
