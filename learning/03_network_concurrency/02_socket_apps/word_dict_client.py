"""02 · UDP 英汉词典客户端

用法：
    python learning/03_network_concurrency/02_socket_apps/word_dict_client.py
"""

from __future__ import annotations

import socket

SERVER_ADDR = ("127.0.0.1", 8891)
BUFFER_SIZE = 1024


def query_word(sock: socket.socket, word: str, server_addr: tuple[str, int] = SERVER_ADDR) -> str:
    sock.sendto(word.encode("utf-8"), server_addr)
    data, _ = sock.recvfrom(BUFFER_SIZE)
    return data.decode("utf-8")


def main() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as client:
        client.settimeout(5.0)
        while True:
            word = input("请输入要查询的英文单词（直接回车退出）: ").strip()
            if not word:
                break
            try:
                meaning = query_word(client, word)
                print(f"{word}: {meaning}")
            except socket.timeout:
                print("[WordDict Client] 查询超时，请确认 word_dict_server.py 已启动")


if __name__ == "__main__":
    main()
