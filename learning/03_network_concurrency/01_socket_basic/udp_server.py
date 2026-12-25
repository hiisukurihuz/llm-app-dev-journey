"""01 · UDP 服务端基础示例

用法：
    python learning/03_network_concurrency/01_socket_basic/udp_server.py
"""

from __future__ import annotations

import socket

HOST = "0.0.0.0"
PORT = 8889
BUFFER_SIZE = 1024


def run_server(host: str = HOST, port: int = PORT) -> None:
    # ★ 重点：SOCK_DGRAM 表示 UDP；无连接、面向报文（每次 recvfrom 对应一次完整 sendto），不保证可靠到达与顺序
    # 适用场景：DNS、音视频流、在线状态心跳等对延迟敏感且允许少量丢包的场景
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        # 踩坑：Windows 下阻塞在 recvfrom() 时会屏蔽 Ctrl+C 信号，加超时轮询才能优雅退出
        server.settimeout(1.0)
        print(f"[UDP Server] 已启动，监听 {(host, port)}（Ctrl+C 退出）")

        while True:
            try:
                data, client_addr = server.recvfrom(BUFFER_SIZE)
            except socket.timeout:
                continue
            except KeyboardInterrupt:
                print("\n[UDP Server] 收到退出信号，服务关闭")
                break

            text = data.decode("utf-8", errors="replace")
            print(f"[UDP Server] 收到来自 {client_addr} 的报文: {text}")
            reply = f"UDP 服务端已收到: {text}"
            server.sendto(reply.encode("utf-8"), client_addr)


def main() -> None:
    run_server()


if __name__ == "__main__":
    main()
