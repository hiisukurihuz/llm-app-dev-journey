"""04 · 带 MySQL 持久化的并发 TCP 服务器（线程池 + 参数化写入 + 环境变量配置）

前置：
    1) 执行同目录 init_dict.sql 初始化 dict 库与 client_msg 表
    2) 在仓库根 .env 中配置 MYSQL_PASSWORD（及可选 MYSQL_HOST / MYSQL_PORT / MYSQL_USER）

用法：
    python learning/03_network_concurrency/04_concurrent_server/tcp_concurrent_db_server.py
"""

from __future__ import annotations

import os
import socket
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Iterator

import pymysql
from dotenv import load_dotenv
from pymysql.cursors import DictCursor

REPO_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = REPO_ROOT / ".env"
load_dotenv(ENV_FILE)

HOST = "0.0.0.0"
PORT = 8895
BUFFER_SIZE = 1024
MAX_WORKERS = 8


def get_db_config() -> dict:
    password = os.getenv("MYSQL_PASSWORD", "").strip()
    if not password:
        raise RuntimeError(
            f"环境变量 MYSQL_PASSWORD 未配置。\n"
            f"请在 {ENV_FILE} 中填写 MYSQL_PASSWORD（可参考 .env.example），避免硬编码密码。"
        )
    return {
        "host": os.getenv("MYSQL_HOST", "127.0.0.1").strip() or "127.0.0.1",
        "port": int(os.getenv("MYSQL_PORT", "3306").strip() or "3306"),
        "user": os.getenv("MYSQL_USER", "root").strip() or "root",
        "password": password,
        "database": os.getenv("MYSQL_DICT_DATABASE", "dict").strip() or "dict",
        "charset": "utf8mb4",
        "cursorclass": DictCursor,
    }


@contextmanager
def get_cursor(db_config: dict) -> Iterator[DictCursor]:
    # ★ 重点：pymysql 连接不是线程/进程安全的，不能全局共享同一连接，应每次操作独立获取并及时关闭（或使用连接池）
    conn = pymysql.connect(**db_config)
    cursor = conn.cursor()
    try:
        yield cursor
        conn.commit()
    except Exception:
        # 踩坑：原版在 connect() 失败时仍调 conn.rollback() 会触发 UnboundLocalError，且正常路径漏了 conn.close()
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()


def insert_client_msg(db_config: dict, client_ip: str, client_port: int, msg: str) -> None:
    sql = (
        "INSERT INTO client_msg (client_ip, client_port, msg, send_datetime) "
        "VALUES (%s, %s, %s, %s)"
    )
    send_datetime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_cursor(db_config) as cursor:
        cursor.execute(sql, (client_ip, client_port, msg, send_datetime))


def handle_client(conn: socket.socket, client_addr: tuple[str, int], db_config: dict) -> None:
    # 踩坑：原版误传了服务端监听 ADDR[0]/ADDR[1]，此处必须使用 accept() 返回的 client_addr
    client_ip, client_port = client_addr[0], client_addr[1]
    with conn:
        while True:
            data = conn.recv(BUFFER_SIZE)
            if not data or data == b"##":
                print(f"[DBServer] {client_addr} 断开")
                break
            text = data.decode("utf-8", errors="replace")
            try:
                insert_client_msg(db_config, client_ip, client_port, text)
                reply = f"已入库并收到: {text}"
            except Exception as exc:
                print(f"[DBServer] 写库失败 {client_addr}: {exc}")
                reply = f"写库失败: {exc}"
            conn.sendall(reply.encode("utf-8"))


def run_server(host: str = HOST, port: int = PORT, max_workers: int = MAX_WORKERS) -> None:
    # fail-fast：启动时即校验数据库密码配置
    db_config = get_db_config()

    with (
        ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="db-worker") as pool,
        socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server,
    ):
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(128)
        server.settimeout(1.0)
        print(f"[DBServer] 已启动 {(host, port)}，目标库={db_config['database']}（Ctrl+C 退出）")

        while True:
            try:
                conn, client_addr = server.accept()
            except socket.timeout:
                continue
            except KeyboardInterrupt:
                print("\n[DBServer] 收到退出信号，服务关闭")
                break

            pool.submit(handle_client, conn, client_addr, db_config)


def main() -> None:
    run_server()


if __name__ == "__main__":
    main()
