"""04 · TCP 多进程并发服务器（Semaphore 限流 + daemon 守护 + 优雅退出）

用法：
    python learning/03_network_concurrency/04_concurrent_server/tcp_multiprocess_server.py
"""

from __future__ import annotations

import os
import socket
from multiprocessing import Process, Semaphore

HOST = "0.0.0.0"
PORT = 8893
BUFFER_SIZE = 1024
MAX_WORKERS = 4


def handle_client(conn: socket.socket, client_addr: tuple[str, int], sem: Semaphore) -> None:
    """子进程连接处理函数。"""
    try:
        with conn:
            pid = os.getpid()
            while True:
                data = conn.recv(BUFFER_SIZE)
                if not data or data == b"##":
                    print(f"[ProcessServer pid={pid}] {client_addr} 断开")
                    break
                text = data.decode("utf-8", errors="replace")
                print(f"[ProcessServer pid={pid}] 收到 {client_addr}: {text}")
                conn.sendall(f"[pid={pid}] 已收到: {text}".encode("utf-8"))
    finally:
        sem.release()


def run_server(host: str = HOST, port: int = PORT, max_workers: int = MAX_WORKERS) -> None:
    # ★ 重点：使用 Semaphore 限制最大并发子进程数，避免海量连接瞬间打爆内存与进程表
    sem = Semaphore(max_workers)
    children: list[Process] = []

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(128)
        server.settimeout(1.0)
        print(f"[ProcessServer] 已启动 {(host, port)}，最大并发进程数={max_workers}（Ctrl+C 退出）")

        while True:
            try:
                conn, client_addr = server.accept()
            except socket.timeout:
                # 顺带清理已结束的僵尸进程句柄（Linux 下亦可监听 SIGCHLD 或主动 join/poll）
                children = [p for p in children if p.is_alive()]
                continue
            except KeyboardInterrupt:
                print("\n[ProcessServer] 收到退出信号，服务关闭")
                break

            print(f"[ProcessServer] 新建连接: {client_addr}")
            sem.acquire()
            p = Process(target=handle_client, args=(conn, client_addr, sem), daemon=True)
            try:
                p.start()
                children.append(p)
            except Exception:
                sem.release()
                raise
            finally:
                # ★ 重点：父进程必须关闭自身持有的 conn 句柄副本！
                # 否则连接引用计数不为 0，子进程 close(conn) 后客户端仍不会收到 FIN
                conn.close()


def main() -> None:
    run_server()


if __name__ == "__main__":
    main()
