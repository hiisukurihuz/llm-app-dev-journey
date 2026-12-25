"""01 · TCP 服务端基础示例（单客户端顺序处理）

用法：
    python learning/03_network_concurrency/01_socket_basic/tcp_server.py
"""

from __future__ import annotations

import socket

HOST = "0.0.0.0"
PORT = 8888
BUFFER_SIZE = 1024


def handle_client(conn: socket.socket, client_addr: tuple[str, int]) -> None:
    """处理单个 TCP 连接的消息收发；退出 with 块自动关闭连接（触发四次挥手）。"""
    with conn:
        while True:
            data = conn.recv(BUFFER_SIZE)
            # ★ 重点：TCP 中对端正常关闭连接后，recv() 返回空字节串 b""，必须据此跳出循环避免死循环空转
            if not data or data == b"##":
                print(f"[TCP Server] 客户端 {client_addr} 断开连接")
                break
            text = data.decode("utf-8", errors="replace")
            print(f"[TCP Server] 收到 {client_addr}: {text}")
            conn.sendall(f"已收到: {text}".encode("utf-8"))


def run_server(host: str = HOST, port: int = PORT) -> None:
    # ★ 重点：SOCK_STREAM 表示 TCP（面向连接、可靠字节流）
    # 1) 三次握手发生在客户端 connect() 与服务端内核全连接队列之间，accept() 只是从全连接队列取出已建好连接的套接字
    # 2) accept() 返回全新的 connfd（绑定客户端四元组），监听 socket 仅负责继续接收新连接，从而区分不同客户端
    # 3) 主动关闭连接的一方会进入 TIME_WAIT（2MSL），确保最后一个 ACK 到达对端并让旧报文在网络中消逝；
    #    服务端设置 SO_REUSEADDR 可避免重启时因端口处于 TIME_WAIT 报 Address already in use
    # 4) 面向字节流无消息边界，连续 send() 可能粘包/拆包；生产需通过定长包头、分隔符（如 \n）或长度前缀分帧
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(128)
        server.settimeout(1.0)
        print(f"[TCP Server] 已启动，监听 {(host, port)}（Ctrl+C 退出）")

        while True:
            try:
                conn, client_addr = server.accept()
            except socket.timeout:
                continue
            except KeyboardInterrupt:
                print("\n[TCP Server] 收到退出信号，服务关闭")
                break

            print(f"[TCP Server] 建立连接: {client_addr}")
            handle_client(conn, client_addr)


def main() -> None:
    run_server()


if __name__ == "__main__":
    main()
