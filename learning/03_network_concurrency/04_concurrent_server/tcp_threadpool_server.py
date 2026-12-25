"""04 · TCP 线程池并发服务器（ThreadPoolExecutor 限流 + 优雅退出）

用法：
    python learning/03_network_concurrency/04_concurrent_server/tcp_threadpool_server.py
"""

from __future__ import annotations

import socket
import threading
from concurrent.futures import ThreadPoolExecutor

HOST = "0.0.0.0"
PORT = 8894
BUFFER_SIZE = 1024
MAX_WORKERS = 8


def handle_client(conn: socket.socket, client_addr: tuple[str, int]) -> None:
    """工作线程处理单个 TCP 连接。"""
    thread_name = threading.current_thread().name
    with conn:
        while True:
            data = conn.recv(BUFFER_SIZE)
            if not data or data == b"##":
                print(f"[ThreadPoolServer {thread_name}] {client_addr} 断开")
                break
            text = data.decode("utf-8", errors="replace")
            print(f"[ThreadPoolServer {thread_name}] 收到 {client_addr}: {text}")
            conn.sendall(f"[{thread_name}] 已收到: {text}".encode("utf-8"))


def run_server(host: str = HOST, port: int = PORT, max_workers: int = MAX_WORKERS) -> None:
    # ★ 重点：生产环境不用「一个连接建一个线程」，线程池能复用线程并限制峰值并发，防止 OOM 与上下文切换风暴
    with (
        ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="tcp-worker") as pool,
        socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server,
    ):
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(128)
        server.settimeout(1.0)
        print(f"[ThreadPoolServer] 已启动 {(host, port)}，线程池大小={max_workers}（Ctrl+C 退出）")

        while True:
            try:
                conn, client_addr = server.accept()
            except socket.timeout:
                continue
            except KeyboardInterrupt:
                print("\n[ThreadPoolServer] 收到退出信号，服务关闭")
                break

            print(f"[ThreadPoolServer] 新建连接: {client_addr}")
            pool.submit(handle_client, conn, client_addr)


def main() -> None:
    run_server()


if __name__ == "__main__":
    main()
