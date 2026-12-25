"""02 · UDP 英汉词典服务端（内置 SQLite 内存词库，零外部依赖）

用法：
    python learning/03_network_concurrency/02_socket_apps/word_dict_server.py
"""

from __future__ import annotations

import socket
import sqlite3

HOST = "0.0.0.0"
PORT = 8891
BUFFER_SIZE = 1024

SEED_WORDS = [
    ("hello", "你好"),
    ("student", "学生"),
    ("apple", "苹果"),
    ("orange", "橙子"),
    ("grape", "葡萄"),
    ("car", "小汽车"),
    ("banana", "香蕉"),
    ("dog", "狗"),
]


class WordDao:
    """词库数据访问层。

    ★ 重点：通过 DAO 隔离存储实现；若将底层从内置 sqlite3 切换为 MySQL（pymysql），
    只需替换本类内部连接与占位符（? -> %s），网络服务层代码零改动。
    """

    def __init__(self) -> None:
        self._conn = sqlite3.connect(":memory:")
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.execute(
            "CREATE TABLE words (id INTEGER PRIMARY KEY AUTOINCREMENT, word TEXT UNIQUE, mean TEXT)"
        )
        self._conn.executemany("INSERT INTO words (word, mean) VALUES (?, ?)", SEED_WORDS)
        self._conn.commit()

    def get_meaning(self, word: str) -> str:
        # 参数化查询防止 SQL 注入
        row = self._conn.execute(
            "SELECT mean FROM words WHERE word = ?", (word.strip().lower(),)
        ).fetchone()
        return row[0] if row else "Not Found"

    def close(self) -> None:
        self._conn.close()


def run_server(host: str = HOST, port: int = PORT) -> None:
    dao = WordDao()
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind((host, port))
            server.settimeout(1.0)
            print(f"[WordDict Server] 已启动 {(host, port)}（Ctrl+C 退出）")

            while True:
                try:
                    data, client_addr = server.recvfrom(BUFFER_SIZE)
                except socket.timeout:
                    continue
                except KeyboardInterrupt:
                    print("\n[WordDict Server] 服务关闭")
                    break

                word = data.decode("utf-8", errors="replace").strip()
                meaning = dao.get_meaning(word)
                print(f"[WordDict Server] {client_addr} 查询 {word!r} -> {meaning}")
                server.sendto(meaning.encode("utf-8"), client_addr)
    finally:
        dao.close()


def main() -> None:
    run_server()


if __name__ == "__main__":
    main()
