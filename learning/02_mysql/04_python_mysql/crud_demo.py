"""04 · pymysql 参数化 CRUD 与上下文管理示例

依赖：
    1) 已导入 learning/02_mysql/data/tedu.sql
    2) 仓库根 .env 中配置 MYSQL_PASSWORD（及可选的 MYSQL_HOST / MYSQL_PORT / MYSQL_USER / MYSQL_DATABASE）
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

import pymysql
from dotenv import load_dotenv
from pymysql.cursors import DictCursor

# 锚定仓库根目录读取 .env；不直接 import common.config，避免强依赖大模型 API 密钥
REPO_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = REPO_ROOT / ".env"
load_dotenv(ENV_FILE)


def get_db_config() -> dict:
    """从环境变量加载 MySQL 连接配置，缺失密码时 fail-fast 报错。"""
    password = os.getenv("MYSQL_PASSWORD", "").strip()
    if not password:
        raise RuntimeError(
            f"环境变量 MYSQL_PASSWORD 未配置。\n"
            f"请在 {ENV_FILE} 中补充 MYSQL_PASSWORD（可参考 .env.example），避免在源码中硬编码密钥。"
        )
    return {
        "host": os.getenv("MYSQL_HOST", "127.0.0.1").strip() or "127.0.0.1",
        "port": int(os.getenv("MYSQL_PORT", "3306").strip() or "3306"),
        "user": os.getenv("MYSQL_USER", "root").strip() or "root",
        "password": password,
        "database": os.getenv("MYSQL_DATABASE", "tedu").strip() or "tedu",
        "charset": "utf8mb4",
        # ★ 重点：DictCursor 返回 dict 而非 tuple，避免表结构增删字段导致下标取值错位
        "cursorclass": DictCursor,
    }


@contextmanager
def get_cursor() -> Iterator[DictCursor]:
    """统一管理数据库连接、事务提交/回滚与资源释放。"""
    conn = pymysql.connect(**get_db_config())
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except Exception:
        # 踩坑：必须显式 rollback 释放未决事务与行锁，再向上抛出异常
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


# ★ 重点：一律使用 %s 占位符进行参数化查询，严禁 f-string / + 拼接 SQL（防止 SQL 注入并利于预编译计划复用）
def list_teachers(limit: int = 5) -> list[dict]:
    """查询前 N 位教师信息。"""
    sql = "SELECT id, name, title, salary FROM teacher ORDER BY id ASC LIMIT %s"
    with get_cursor() as cursor:
        cursor.execute(sql, (limit,))
        return list(cursor.fetchall())


def insert_location(name: str) -> int:
    """插入一条城市记录并返回自增主键 ID。"""
    sql = "INSERT INTO location (name) VALUES (%s)"
    with get_cursor() as cursor:
        cursor.execute(sql, (name,))
        return cursor.lastrowid


def update_location(loc_id: int, new_name: str) -> int:
    """按主键修改城市名称，返回受影响行数。"""
    sql = "UPDATE location SET name = %s WHERE id = %s"
    with get_cursor() as cursor:
        return cursor.execute(sql, (new_name, loc_id))


def delete_location(loc_id: int) -> int:
    """按主键删除城市记录，返回受影响行数。"""
    sql = "DELETE FROM location WHERE id = %s"
    with get_cursor() as cursor:
        return cursor.execute(sql, (loc_id,))


def main() -> None:
    teachers = list_teachers(limit=5)
    print("前 5 位教师:", teachers)

    # 自闭环写入验证：插入 -> 更新 -> 删除，执行完毕后不污染 tedu 原表数据
    new_id = insert_location("测试城市_A")
    print(f"插入成功, id={new_id}")

    updated = update_location(new_id, "测试城市_B")
    print(f"更新行数: {updated}")

    deleted = delete_location(new_id)
    print(f"删除行数: {deleted}")


if __name__ == "__main__":
    main()
