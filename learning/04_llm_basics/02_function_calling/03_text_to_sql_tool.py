"""02 · Text-to-SQL 工具：只读白名单校验 + SQLite Authorizer 双重防护

用法：
    python learning/04_llm_basics/02_function_calling/03_text_to_sql_tool.py
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

from common.llm import deepseek_client  # noqa: E402

SCHEMA_DDL = """
CREATE TABLE orders (
    id          INTEGER PRIMARY KEY NOT NULL,
    customer_id INTEGER NOT NULL,
    product_id  TEXT    NOT NULL,
    price       REAL    NOT NULL,
    status      INTEGER NOT NULL, -- 0: 待支付, 1: 已支付, 2: 已退款
    create_time TEXT    DEFAULT CURRENT_TIMESTAMP,
    pay_time    TEXT
);
""".strip()

FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|PRAGMA|ATTACH|DETACH|VACUUM)\b",
    re.IGNORECASE,
)


def _readonly_authorizer(action: int, arg1: str | None, arg2: str | None, dbname: str | None, source: str | None) -> int:
    """数据库引擎层兜底：仅放行 SELECT、列读取与函数调用，拒绝任何写操作或元信息修改。"""
    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION):
        return sqlite3.SQLITE_OK
    return sqlite3.SQLITE_DENY


def build_demo_db() -> sqlite3.Connection:
    """初始化内存 SQLite 演示库并挂载只读权限拦截器。"""
    conn = sqlite3.connect(":memory:")
    conn.execute(SCHEMA_DDL)
    mock_rows = [
        (1, 1001, "TSHIRT_1", 50.00, 0, "2023-10-12 10:00:00", None),
        (2, 1001, "TSHIRT_2", 75.50, 1, "2023-10-16 11:00:00", "2023-10-16 12:00:00"),
        (3, 1002, "SHOES_X2", 25.25, 2, "2023-10-17 12:30:00", "2023-10-17 13:00:00"),
        (4, 1003, "HAT_Z112", 60.75, 1, "2023-10-20 14:00:00", "2023-10-20 15:00:00"),
        (5, 1002, "WATCH_X001", 90.00, 0, "2023-10-28 16:00:00", None),
    ]
    conn.executemany(
        "INSERT INTO orders (id, customer_id, product_id, price, status, create_time, pay_time) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        mock_rows,
    )
    conn.commit()
    # ★ 重点：初始化数据后再挂载 set_authorizer，从底层杜绝 Prompt Injection 删库改表
    conn.set_authorizer(_readonly_authorizer)
    return conn


def validate_readonly_sql(query: str) -> str:
    """应用层 SQL 只读白名单校验（防多语句堆叠注入、注释绕过与写关键字）。"""
    cleaned = query.strip()
    if cleaned.endswith(";"):
        cleaned = cleaned[:-1].strip()
    if not cleaned:
        raise ValueError("SQL 语句不能为空")
    if ";" in cleaned:
        raise ValueError("禁止多条 SQL 语句拼接执行")
    if "--" in cleaned or "/*" in cleaned:
        raise ValueError("禁止 SQL 注释语法")
    if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
        raise ValueError("只允许执行 SELECT / WITH 只读查询")
    if FORBIDDEN_SQL_PATTERN.search(cleaned):
        raise ValueError("检测到高危或写操作关键字，已拒绝执行")
    return cleaned


def ask_database(conn: sqlite3.Connection, query: str) -> list[tuple]:
    safe_sql = validate_readonly_sql(query)
    return conn.execute(safe_sql).fetchall()


TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "ask_database",
            "description": "执行单条只读 SQLite SELECT 查询并返回结果，用于回答订单业务统计问题。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": f"基于以下表结构的单条 SQLite SELECT 查询：\n{SCHEMA_DDL}",
                    }
                },
                "required": ["query"],
            },
        },
    }
]


def run_sql_qa(prompt: str, max_rounds: int = 3) -> str:
    client = deepseek_client()
    conn = build_demo_db()
    messages: list[dict] = [
        {"role": "system", "content": "你是一个业务数据分析师，请先生成只读 SQL 查询 orders 表再回答用户问题。"},
        {"role": "user", "content": prompt},
    ]

    try:
        for round_idx in range(1, max_rounds + 1):
            response = client.chat.completions.create(
                model="deepseek-chat",
                messages=messages,
                tools=TOOLS,
                temperature=0,
            )
            msg = response.choices[0].message
            messages.append(msg.model_dump(exclude_none=True))

            if not msg.tool_calls:
                return msg.content or ""

            for tc in msg.tool_calls:
                args = json.loads(tc.function.arguments)
                sql_query = args.get("query", "")
                print(f"[Round {round_idx}] SQL: {sql_query}")
                try:
                    records = ask_database(conn, sql_query)
                    tool_output = str(records)
                except Exception as exc:
                    # 踩坑：SQL 校验或语法错误时将报错信息反馈给模型，模型可自行修正重写（最多 max_rounds 轮）
                    tool_output = f"SQL 执行失败: {exc}"

                print(f"[Round {round_idx}] DB Result: {tool_output}")
                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "name": tc.function.name,
                        "content": tool_output,
                    }
                )
        raise RuntimeError(f"超过最大重试轮次 ({max_rounds})")
    finally:
        conn.close()


def main() -> None:
    prompt = "哪个已支付用户的消费金额最高？一共消费了多少？"
    answer = run_sql_qa(prompt)
    print("\n[最终回复]\n" + answer)


if __name__ == "__main__":
    main()
