"""02 · TCP 关键词问答机器人服务端

用法：
    python learning/03_network_concurrency/02_socket_apps/chat_robot_server.py
"""

from __future__ import annotations

import socket

HOST = "0.0.0.0"
PORT = 8892
BUFFER_SIZE = 1024

FAQ_RULES = {
    "你好": "你好，请问有什么可以帮您？",
    "叫什么": "我是基于 TCP Socket 的问答机器人助手。",
    "几岁": "刚刚上线，还在持续学习中。",
    "再见": "再见，欢迎随时再来咨询。",
}
DEFAULT_REPLY = "抱歉，暂未匹配到相关规则，请换个关键词试试。"


def match_reply(message: str) -> str:
    for keyword, reply in FAQ_RULES.items():
        if keyword in message:
            return reply
    return DEFAULT_REPLY


def handle_session(conn: socket.socket, client_addr: tuple[str, int]) -> None:
    with conn:
        while True:
            data = conn.recv(BUFFER_SIZE)
            # 踩坑 1：原代码未检查 if not data，客户端断开后继续 decode 会陷入空转
            if not data:
                print(f"[Robot Server] 客户端 {client_addr} 断开连接")
                break
            user_msg = data.decode("utf-8", errors="replace").strip()
            print(f"[Robot Server] 收到 {client_addr}: {user_msg}")
            # 踩坑 2：原代码把 flag=False 放在 while 循环外，命中一次规则后后续未命中消息不会再走兜底回复
            reply = match_reply(user_msg)
            conn.sendall(reply.encode("utf-8"))
            # 踩坑 3：原代码把监听 sock.close() 误放进 while 内，导致处理完第一条消息服务端即崩溃


def run_server(host: str = HOST, port: int = PORT) -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(16)
        server.settimeout(1.0)
        print(f"[Robot Server] 已启动 {(host, port)}（Ctrl+C 退出）")

        while True:
            try:
                conn, client_addr = server.accept()
            except socket.timeout:
                continue
            except KeyboardInterrupt:
                print("\n[Robot Server] 服务关闭")
                break

            print(f"[Robot Server] 新连接: {client_addr}")
            handle_session(conn, client_addr)


def main() -> None:
    run_server()


if __name__ == "__main__":
    main()
