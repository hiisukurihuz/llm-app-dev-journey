"""01 · UDP 客户端基础示例

用法：
    python learning/03_network_concurrency/01_socket_basic/udp_client.py
"""

from __future__ import annotations

import socket

SERVER_ADDR = ("127.0.0.1", 8889)
BUFFER_SIZE = 1024


def main() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
        # 防止服务端未启动时 recvfrom 永久挂起
        client.settimeout(5.0)
        while True:
            msg = input("输入发送内容（直接回车或输入 quit 退出）: ").strip()
            if not msg or msg.lower() == "quit":
                break
            client.sendto(msg.encode("utf-8"), SERVER_ADDR)
            try:
                resp_data, server_addr = client.recvfrom(BUFFER_SIZE)
                print(f"[UDP Client] 来自 {server_addr} 的响应: {resp_data.decode('utf-8')}")
            except socket.timeout:
                print("[UDP Client] 等待响应超时，请确认 udp_server.py 已启动")


if __name__ == "__main__":
    main()
