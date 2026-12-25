"""01 · PromptTemplate、ChatPromptTemplate 与文件模板加载

用法：
    python learning/07_langchain/01_model_io/02_prompt_templates.py
    python learning/07_langchain/01_model_io/02_prompt_templates.py --call-llm
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from langchain_core.prompts import (
    ChatPromptTemplate,
    HumanMessagePromptTemplate,
    PromptTemplate,
    SystemMessagePromptTemplate,
    load_prompt,
)

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

TEMPLATE_DIR = Path(__file__).resolve().parent


def demo_prompt_template() -> None:
    print("1) PromptTemplate 基础占位符与 partial_variables 默认值：")
    pt = PromptTemplate.from_template("请用{language}回答以下问题：{question}")
    print("  ", pt.format(language="中文", question="法国的首都是哪里？"))

    # ★ 重点：partial_variables 可提前固定部分变量（如当前日期、固定格式指令）
    pt_default = PromptTemplate(
        template="今天日期是 {date}，默认查询城市是 {city}",
        input_variables=["date"],
        partial_variables={"city": "北京"},
    )
    print("  ", pt_default.format(date="2026-01-01"))

    # 踩坑：模板正文若包含字面量 JSON 花括号，必须用 {{ 和 }} 双重转义，否则会被解析为变量占位符
    json_template = """
请严格按以下 JSON 结构返回天气信息：
{{
    "city": "{city}",
    "date": "{date}",
    "weather": "{weather}"
}}
""".strip()
    pt_json = PromptTemplate.from_template(json_template)
    print("  JSON 转义渲染:\n" + pt_json.format(city="上海", date="2026-01-01", weather="多云"))


def demo_chat_template(call_llm: bool = False) -> None:
    print("\n2) ChatPromptTemplate 多角色消息组装：")
    chat_tpl = ChatPromptTemplate.from_messages(
        [
            SystemMessagePromptTemplate.from_template("你是{product}的客服代表，名字叫{name}。"),
            HumanMessagePromptTemplate.from_template("用户问题：{query}"),
        ]
    )
    msgs = chat_tpl.format_messages(product="智能体开发平台", name="小A", query="你是谁？")
    for m in msgs:
        print(f"  [{m.type}] {m.content}")

    if call_llm:
        from common.llm import chat_model

        resp = chat_model(temperature=0).invoke(msgs)
        print("  [LLM 回复]", resp.content)


def demo_load_from_file() -> None:
    print("\n3) 从 YAML / JSON 文件加载模板（便于与业务代码解耦并做版本管理）：")
    yaml_prompt = load_prompt(TEMPLATE_DIR / "simple_prompt.yaml", encoding="utf-8")
    json_prompt = load_prompt(TEMPLATE_DIR / "simple_prompt.json", encoding="utf-8")
    print("  YAML ->", yaml_prompt.format(adjective="funny", content="Python"))
    print("  JSON ->", json_prompt.format(adjective="concise", content="SQL"))


def main() -> None:
    parser = argparse.ArgumentParser(description="LangChain Prompt 模板示例")
    parser.add_argument("--call-llm", action="store_true", help="同时发起一次真实模型调用")
    args = parser.parse_args()

    demo_prompt_template()
    demo_chat_template(call_llm=args.call_llm)
    demo_load_from_file()


if __name__ == "__main__":
    main()
