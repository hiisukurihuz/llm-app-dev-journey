"""02 · 多轮流量套餐客服对话系统（NLU -> DST -> 参数化 SQLite -> DialogManager）

用法：
    python learning/06_prompt_engineering/02_advanced/telecom_dialog_system.py --mock
    python learning/06_prompt_engineering/02_advanced/telecom_dialog_system.py
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sqlite3
import sys
from pathlib import Path
from typing import Any

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

INSTRUCTION = """
你的任务是识别用户对手机流量套餐产品的选择条件。
每种套餐包含属性：名称(name)、月费价格(price)、月流量(data)、身份要求(status)。
""".strip()

OUTPUT_FORMAT = """
严格以 JSON 对象输出，只包含用户明确提及的字段，禁止输出值为 null 的字段：
1. name: string，仅限 ["经济套餐", "畅游套餐", "无限套餐", "校园套餐"]
2. price: {"operator": "<=" | ">=" | "==", "value": int}
3. data: {"operator": "<=" | ">=" | "==", "value": int | "无上限"}
4. status: string，如 "在校生"
5. sort: {"ordering": "ascend" | "descend", "value": "price" | "data"}
""".strip()

FEW_SHOT = "\n".join(
    f"{q} -> {json.dumps(ans, ensure_ascii=False)}"
    for q, ans in [
        ("便宜的套餐", {"sort": {"ordering": "ascend", "value": "price"}}),
        ("有没有不限流量的", {"data": {"operator": "==", "value": "无上限"}}),
        ("流量大的", {"sort": {"ordering": "descend", "value": "data"}}),
        ("100G以上流量的套餐最便宜的是哪个", {"sort": {"ordering": "ascend", "value": "price"}, "data": {"operator": ">=", "value": 100}}),
        ("月费不超过200的", {"price": {"operator": "<=", "value": 200}}),
        ("经济套餐", {"name": "经济套餐"}),
    ]
)


class NLU:
    """自然语言理解模块：将用户文本抽取为结构化槽位字典。"""

    def __init__(self, client: Any = None, *, model: str = "deepseek-chat") -> None:
        self._client = client
        self.model = model
        self.prompt_template = f"{INSTRUCTION}\n\n{OUTPUT_FORMAT}\n\n参考示例：\n{FEW_SHOT}\n\n用户输入：\n__INPUT__"

    @property
    def client(self) -> Any:
        if self._client is None:
            from common.llm import deepseek_client

            self._client = deepseek_client()
        return self._client

    def parse(self, user_input: str) -> dict[str, Any]:
        prompt = self.prompt_template.replace("__INPUT__", user_input)
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0,
                response_format={"type": "json_object"},
            )
            semantics = json.loads(resp.choices[0].message.content or "{}")
            # 踩坑：若写 if v 会误删数值 0；过滤空值应显式判断 v is not None
            return {k: v for k, v in semantics.items() if v is not None}
        except Exception as exc:
            return {"error": str(exc)}


class MockNLU:
    """离线规则解析器（仅用于 --mock 演示多轮状态追踪与数据库查询闭环）。"""

    def parse(self, user_input: str) -> dict[str, Any]:
        slots: dict[str, Any] = {}
        for pkg in ("经济套餐", "畅游套餐", "无限套餐", "校园套餐"):
            if pkg in user_input:
                slots["name"] = pkg
        if "在校" in user_input or "学生" in user_input:
            slots["status"] = "在校生"
        if m := re.search(r"(\d+)\s*[gG]", user_input):
            slots["data"] = {"operator": ">=", "value": int(m.group(1))}
        if m := re.search(r"(?:价格|月费)?\s*(\d+)\s*(?:元|块)?(?:以下|以内|不超过)", user_input):
            slots["price"] = {"operator": "<=", "value": int(m.group(1))}
        if "便宜" in user_input:
            slots["sort"] = {"ordering": "ascend", "value": "price"}
        elif "流量大" in user_input:
            slots["sort"] = {"ordering": "descend", "value": "data"}
        return slots


class DST:
    """对话状态跟踪：在多轮对话中维护、合并与消解查询条件。"""

    def update(self, state: dict[str, Any], nlu_semantics: dict[str, Any]) -> dict[str, Any]:
        if "error" in nlu_semantics:
            return state

        new_state = copy.deepcopy(state)
        # 指定具体套餐名代表切换新目标，清空上一轮遗留条件
        if "name" in nlu_semantics:
            new_state.clear()

        # 若新意图按某字段排序，移除该字段原有的等值限制（避免冲突）
        if "sort" in nlu_semantics and isinstance(nlu_semantics["sort"], dict):
            slot = nlu_semantics["sort"].get("value")
            if slot in new_state and isinstance(new_state[slot], dict) and new_state[slot].get("operator") == "==":
                del new_state[slot]

        new_state.update(nlu_semantics)
        return new_state


class PackageDB:
    """内存 SQLite 套餐库，使用确定性参数化 SQL 查询替代二次 LLM 生成。"""

    _OP_MAP = {"<=": "<=", ">=": ">=", "==": "="}
    _SORT_COL_MAP = {"price": "price", "data": "data"}
    _SORT_DIR_MAP = {"ascend": "ASC", "descend": "DESC"}

    def __init__(self) -> None:
        self.conn = sqlite3.connect(":memory:")
        self.conn.row_factory = sqlite3.Row
        self.conn.execute(
            """
            CREATE TABLE packages (
                name        TEXT PRIMARY KEY NOT NULL,
                price       INTEGER NOT NULL,
                data        INTEGER NOT NULL,
                requirement TEXT
            )
            """
        )
        self.conn.executemany(
            "INSERT INTO packages (name, price, data, requirement) VALUES (?, ?, ?, ?)",
            [
                ("经济套餐", 50, 10, None),
                ("畅游套餐", 180, 100, None),
                ("无限套餐", 300, 1000, None),
                ("校园套餐", 150, 200, "在校生"),
            ],
        )
        self.conn.commit()

    def close(self) -> None:
        self.conn.close()

    def __enter__(self) -> "PackageDB":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def retrieve(self, **state: Any) -> list[dict[str, Any]]:
        """★ 重点：既然 NLU 已抽取结构化槽位，直接用参数化白名单拼接 SQL：
        零二次 LLM 调用延迟、零 SQL 语法幻觉、天然防 SQL 注入。
        """
        clauses: list[str] = []
        params: list[Any] = []

        if isinstance(state.get("name"), str):
            clauses.append("name = ?")
            params.append(state["name"])

        for field in ("price", "data"):
            cond = state.get(field)
            if isinstance(cond, dict) and cond.get("operator") in self._OP_MAP:
                sql_op = self._OP_MAP[cond["operator"]]
                val = 1000 if field == "data" and cond.get("value") == "无上限" else cond.get("value")
                if val is not None:
                    clauses.append(f"{field} {sql_op} ?")
                    params.append(int(val))

        status = state.get("status")
        if isinstance(status, str) and status.strip():
            clauses.append("(requirement IS NULL OR requirement = ?)")
            params.append(status.strip())
        else:
            clauses.append("requirement IS NULL")

        sql = "SELECT name, price, data, requirement FROM packages"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)

        sort_cfg = state.get("sort")
        if isinstance(sort_cfg, dict):
            col = self._SORT_COL_MAP.get(sort_cfg.get("value", ""))
            direction = self._SORT_DIR_MAP.get(sort_cfg.get("ordering", ""))
            if col and direction:
                sql += f" ORDER BY {col} {direction}"

        rows = self.conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]


class DialogManager:
    """对话总控：协调 NLU -> DST -> PackageDB -> 模板填充与生成。"""

    def __init__(
        self,
        recommend_template: str,
        not_found_template: str,
        *,
        nlu: Any = None,
        client: Any = None,
        use_mock: bool = False,
    ) -> None:
        self.state: dict[str, Any] = {}
        self.use_mock = use_mock
        self.nlu = nlu or (MockNLU() if use_mock else NLU(client=client))
        self.dst = DST()
        self.db = PackageDB()
        self._client = client
        self.recommend_template = recommend_template
        self.not_found_template = not_found_template
        self.session: list[dict[str, str]] = [
            {"role": "system", "content": "你是手机流量套餐客服代表，请依据系统提供的套餐事实客观回复，不编造价格或流量。"}
        ]

    def close(self) -> None:
        self.db.close()

    def _format_conditions(self) -> str:
        parts: list[str] = []
        for k, v in self.state.items():
            if isinstance(v, dict) and "operator" in v:
                parts.append(f"{k} {v['operator']} {v.get('value')}")
            elif isinstance(v, dict) and "ordering" in v:
                parts.append(f"按 {v.get('value')} {v.get('ordering')}")
            else:
                parts.append(f"{k}={v}")
        return ", ".join(parts) if parts else "默认条件"

    def _wrap(self, user_input: str, records: list[dict[str, Any]]) -> str:
        if records:
            r = records[0]
            prompt = self.recommend_template.replace("__INPUT__", user_input)
            for k, v in r.items():
                prompt = prompt.replace(f"__{k.upper()}__", str(v))
            return prompt
        # 踩坑：未命中时不能假定 state 里一定同时有 price 和 data，用统一 __CONDITIONS__ 占位防止残留未替换标签
        prompt = self.not_found_template.replace("__INPUT__", user_input)
        return prompt.replace("__CONDITIONS__", self._format_conditions())

    def _generate_reply(self, prompt: str, records: list[dict[str, Any]]) -> str:
        if self.use_mock:
            if records:
                r = records[0]
                return f"为您推荐「{r['name']}」，月费 {r['price']} 元，含 {r['data']}G 流量。"
            return f"暂未找到同时满足（{self._format_conditions()}）的套餐，建议适当放宽预算或流量条件。"

        if self._client is None:
            from common.llm import deepseek_client

            self._client = deepseek_client()

        messages = copy.deepcopy(self.session)
        messages.append({"role": "user", "content": prompt})
        resp = self._client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,
            temperature=0,
        )
        return resp.choices[0].message.content or ""

    def run(self, user_input: str) -> str:
        semantics = self.nlu.parse(user_input)
        self.state = self.dst.update(self.state, semantics)
        records = self.db.retrieve(**self.state)
        prompt = self._wrap(user_input, records)
        reply = self._generate_reply(prompt, records)

        self.session.append({"role": "user", "content": user_input})
        self.session.append({"role": "assistant", "content": reply})
        return reply


def main() -> None:
    parser = argparse.ArgumentParser(description="多轮流量套餐客服系统")
    parser.add_argument("--mock", action="store_true", help="使用离线规则 NLU 与模板回复，无需 API 密钥")
    args = parser.parse_args()

    recommend_tpl = "用户说：__INPUT__\n\n向用户客观介绍匹配套餐：__NAME__，月费__PRICE__元，每月流量__DATA__G。"
    not_found_tpl = "用户说：__INPUT__\n\n未找到满足条件（__CONDITIONS__）的套餐，请礼貌引导用户调整预算或流量要求。"

    dm = DialogManager(recommend_tpl, not_found_tpl, use_mock=args.mock)
    try:
        turns = [
            "我要流量50G以上，价格200块以下，有吗？",
            "有没有更便宜一点的？",
            "那价格50元以下、流量100G以上的有吗？",
        ]
        for idx, query in enumerate(turns, start=1):
            reply = dm.run(query)
            print(f"[Turn {idx}] 用户: {query}")
            print(f"          状态: {dm.state}")
            print(f"          客服: {reply}\n")
    finally:
        dm.close()


if __name__ == "__main__":
    main()
