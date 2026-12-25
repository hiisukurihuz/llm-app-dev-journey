"""06 · LCEL（LangChain Expression Language）结构化语义解析链

用法：
    python learning/07_langchain/06_lcel/01_lcel_pydantic_chain.py --mock
    python learning/07_langchain/06_lcel/01_lcel_pydantic_chain.py
"""

from __future__ import annotations

import argparse
import sys
from enum import Enum
from pathlib import Path
from typing import Optional

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough
from pydantic import BaseModel, Field

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))


class SortEnum(str, Enum):
    DATA = "data"
    PRICE = "price"


class OrderingEnum(str, Enum):
    ASCEND = "ascend"
    DESCEND = "descend"


class Semantics(BaseModel):
    """Pydantic v2 流量套餐查询意图结构。"""

    name: Optional[str] = Field(default=None, description="流量包名称")
    price_lower: Optional[int] = Field(default=None, description="价格下限")
    price_upper: Optional[int] = Field(default=None, description="价格上限")
    data_lower: Optional[int] = Field(default=None, description="流量下限（GB）")
    data_upper: Optional[int] = Field(default=None, description="流量上限（GB）")
    sort_by: Optional[SortEnum] = Field(default=None, description="按价格或流量排序")
    ordering: Optional[OrderingEnum] = Field(default=None, description="升序或降序")


def build_chain(use_mock: bool):
    parser = PydanticOutputParser(pydantic_object=Semantics)
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "将用户输入解析为 JSON 对象：\n{format_instructions}\n不要输出未提及的字段。"),
            ("human", "{query}"),
        ]
    ).partial(format_instructions=parser.get_format_instructions())

    if use_mock:
        mock_json = '{"price_upper": 100, "sort_by": "data", "ordering": "descend"}'
        llm = RunnableLambda(lambda _: mock_json)
    else:
        from common.llm import chat_model

        llm = chat_model(temperature=0)

    # ★ 重点：| 运算符本质是构造 RunnableSequence，上游输出自动作为下游输入，统一支持 invoke / stream / batch
    return {"query": RunnablePassthrough()} | prompt | llm | parser


def main() -> None:
    parser = argparse.ArgumentParser(description="LCEL + PydanticOutputParser 示例")
    parser.add_argument("--mock", action="store_true", help="离线模拟模型输出 JSON")
    parser.add_argument("--query", default="不超过 100 元的流量大的套餐有哪些")
    args = parser.parse_args()

    chain = build_chain(args.mock)
    result: Semantics = chain.invoke(args.query)
    print("解析对象类型:", type(result).__name__)
    print("JSON 输出:\n" + result.model_dump_json(indent=2, exclude_none=True))


if __name__ == "__main__":
    main()
