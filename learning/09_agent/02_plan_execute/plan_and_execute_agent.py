"""02 · Plan-and-Execute（先规划后执行）显式三阶段实现

★ 重点：ReAct vs Plan-and-Execute 对比取舍：
- ReAct：每一步都看上一步 Observation 再思考下一步，适合探索性、高度动态的任务，但长链路上下文越滚越大；
- Plan-and-Execute：先由 Planner 一次性规划出清晰步骤列表，再由 Executor 逐项执行并记录结果，最后 Synthesizer 汇总，
  结构清晰、便于断点续跑与人工审核计划，适合目标明确的多步骤分析任务。

用法：
    python learning/09_agent/02_plan_execute/plan_and_execute_agent.py --mock
    python learning/09_agent/02_plan_execute/plan_and_execute_agent.py
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

CITY_TEMPS = {"北京": 12, "上海": 25, "广州": 28, "深圳": 29}


class Plan(BaseModel):
    steps: list[str] = Field(description="按执行顺序排列的清晰子任务列表")


def get_weather(city: str) -> str:
    temp = CITY_TEMPS.get(city.strip())
    return f"{city}当前气温 {temp}°C" if temp is not None else f"暂无 {city} 气温数据"


def create_plan(goal: str, *, use_mock: bool = False) -> list[str]:
    if use_mock:
        return [
            "查询北京气温",
            "查询上海气温",
            "查询广州气温",
            "对比三地气温，找出最热城市并计算最高与最低温差",
        ]

    from common.llm import chat_model

    parser = PydanticOutputParser(pydantic_object=Plan)
    prompt = ChatPromptTemplate.from_template(
        "将用户任务拆解为最少且清晰的可执行步骤。\n{format_instructions}\n任务：{goal}"
    ).partial(format_instructions=parser.get_format_instructions())
    plan: Plan = (prompt | chat_model(temperature=0) | parser).invoke({"goal": goal})
    return plan.steps


def execute_step(step: str, past_steps: list[tuple[str, str]], *, use_mock: bool = False) -> str:
    if use_mock:
        for city in CITY_TEMPS:
            if city in step:
                return get_weather(city)
        temps = [CITY_TEMPS[c] for c in ("北京", "上海", "广州")]
        return f"最高气温 {max(temps)}°C（广州），最低 {min(temps)}°C（北京），温差 {max(temps) - min(temps)}°C"

    from common.llm import chat_model

    for city in CITY_TEMPS:
        if city in step and "查询" in step:
            return get_weather(city)

    prompt = ChatPromptTemplate.from_template(
        "已完成步骤与观测结果：\n{history}\n\n请基于已有结果完成当前步骤（简洁输出结论）：{step}"
    )
    history_text = "\n".join(f"- {s} -> {r}" for s, r in past_steps) or "无"
    resp = (prompt | chat_model(temperature=0)).invoke({"history": history_text, "step": step})
    return resp.content


def synthesize_answer(goal: str, past_steps: list[tuple[str, str]], *, use_mock: bool = False) -> str:
    if use_mock:
        return "三座城市中广州最热（28°C），北京最冷（12°C），两者温差为 16°C。"

    from common.llm import chat_model

    history_text = "\n".join(f"{idx}. {s} => {r}" for idx, (s, r) in enumerate(past_steps, start=1))
    prompt = ChatPromptTemplate.from_template(
        "原始任务：{goal}\n\n各步骤执行记录：\n{history}\n\n请汇总最终结论。"
    )
    return (prompt | chat_model(temperature=0)).invoke({"goal": goal, "history": history_text}).content


def run_plan_and_execute(goal: str, *, use_mock: bool = False, max_steps: int = 8) -> str:
    steps = create_plan(goal, use_mock=use_mock)[:max_steps]
    print("[Stage 1 · Planner 生成计划]")
    for idx, s in enumerate(steps, start=1):
        print(f"  {idx}. {s}")

    past_steps: list[tuple[str, str]] = []
    print("\n[Stage 2 · Executor 逐步执行]")
    for idx, step in enumerate(steps, start=1):
        obs = execute_step(step, past_steps, use_mock=use_mock)
        past_steps.append((step, obs))
        print(f"  Step {idx}: {step} -> {obs}")

    print("\n[Stage 3 · Synthesizer 汇总]")
    return synthesize_answer(goal, past_steps, use_mock=use_mock)


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan-and-Execute 显式三阶段 Agent 示例")
    parser.add_argument("--mock", action="store_true", help="离线运行完整规划-执行-汇总闭环")
    parser.add_argument(
        "--goal",
        default="查询北京、上海、广州三个城市的天气，找出最热的城市并计算最热与最冷的温差",
    )
    args = parser.parse_args()

    final_answer = run_plan_and_execute(args.goal, use_mock=args.mock)
    print(final_answer)


if __name__ == "__main__":
    main()
