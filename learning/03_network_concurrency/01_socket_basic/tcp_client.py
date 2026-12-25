"""01 · TCP 客户端基础示例

用法：
    python learning/03_network_concurrency/01_socket_basic/tcp_client.py
"""

from __future__ import annotations

import socket

# 踩坑：原练习端口写成 8887 与服务端 8888 不一致导致 ConnectionRefusedError，此处统一为 8888
SERVER_ADDR = ("127.0.0.1", 8888)
BUFFER_SIZE = 1024


def main() -> None:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
            client.settimeout(10.0)
            client.connect(SERVER_ADDR)
            print(f"[TCP Client] 已连接 {SERVER_ADDR}")

            while True:
                msg = input("输入发送内容（输入 ## 或 quit 退出）: ").strip()
                if not msg:
                    continue
                if msg.lower() == "quit":
                    msg = "##"

                # ★ 重点：send() 在缓冲区满时可能只发送部分字节；工程一律用 sendall() 确保完整写出
                client.sendall(msg.encode("utf-8"))
                if msg == "##":
                    break
                data = client.recv(BUFFER_SIZE)
                if not data:
                    print("[TCP Client] 服务端已关闭连接")
                    break
                print(f"[TCP Client] 服务端响应: {data.decode('utf-8')}")
        # 退出 with 块自动调用 close()，触发 TCP 四次挥手释放连接
    except OSError as exc:
        print(f"[TCP Client] 连接或通信异常: {exc}")


if __name__ == "__main__":
    main()
