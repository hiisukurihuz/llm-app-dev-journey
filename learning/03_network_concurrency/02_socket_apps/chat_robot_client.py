"""02 · TCP 关键词问答机器人客户端

用法：
    python learning/03_network_concurrency/02_socket_apps/chat_robot_client.py
"""

from __future__ import annotations

import socket

SERVER_ADDR = ("127.0.0.1", 8892)
BUFFER_SIZE = 1024


def main() -> None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
            client.settimeout(10.0)
            client.connect(SERVER_ADDR)
            print(f"[Robot Client] 已连接 {SERVER_ADDR}")

            while True:
                msg = input("对话（输入 quit 退出）: ").strip()
                if not msg:
                    continue
                if msg.lower() == "quit":
                    break
                client.sendall(msg.encode("utf-8"))
                reply = client.recv(BUFFER_SIZE)
                if not reply:
                    print("[Robot Client] 服务端已断开")
                    break
                print(f"[Robot] {reply.decode('utf-8')}")
    except OSError as exc:
        print(f"[Robot Client] 通信异常: {exc}")


if __name__ == "__main__":
    main()
