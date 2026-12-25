"""02 · TCP 二进制文件传输客户端（分块发送 + shutdown 半关闭收校验）

用法：
    python learning/03_network_concurrency/02_socket_apps/file_transfer_client.py
    python learning/03_network_concurrency/02_socket_apps/file_transfer_client.py --file path/to/file.bin
"""

from __future__ import annotations

import argparse
import hashlib
import socket
import tempfile
from pathlib import Path

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 8890
CHUNK_SIZE = 65536


def calc_sha256(file_path: Path) -> tuple[int, str]:
    """流式计算文件大小与 SHA-256，避免大文件一次性读入内存。"""
    hasher = hashlib.sha256()
    size = 0
    with file_path.open("rb") as fp:
        while chunk := fp.read(CHUNK_SIZE):
            hasher.update(chunk)
            size += len(chunk)
    return size, hasher.hexdigest()


def send_file(file_path: Path, host: str = SERVER_HOST, port: int = SERVER_PORT) -> str:
    local_size, local_digest = calc_sha256(file_path)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as client:
        client.settimeout(10.0)
        client.connect((host, port))

        with file_path.open("rb") as fp:
            while chunk := fp.read(CHUNK_SIZE):
                client.sendall(chunk)

        # ★ 重点：半关闭写端（发送 FIN 告知服务端数据已发完），同时保留读端接收服务端校验回执
        client.shutdown(socket.SHUT_WR)
        ack = client.recv(1024).decode("utf-8", errors="replace")

    expected = f"OK bytes={local_size} sha256={local_digest}"
    print(f"[File Client] 本地校验: {expected}")
    print(f"[File Client] 服务端回执: {ack}")
    if ack != expected:
        raise RuntimeError(f"文件校验不一致: expected={expected}, got={ack}")
    return ack


def main() -> None:
    parser = argparse.ArgumentParser(description="TCP 二进制文件传输客户端")
    parser.add_argument("--host", default=SERVER_HOST)
    parser.add_argument("--port", type=int, default=SERVER_PORT)
    parser.add_argument("--file", type=Path, default=None, help="待传输文件路径；不传则自动生成临时演示文件")
    args = parser.parse_args()

    if args.file is not None:
        send_file(args.file, host=args.host, port=args.port)
        return

    # 踩坑：原练习硬编码 D:\cat.mp4 导致跨机器无法复现，默认改用临时目录生成演示二进制文件并随用随清
    try:
        tmp_dir = Path(tempfile.gettempdir())
        created_local_tmp = False
    except FileNotFoundError:
        tmp_dir = Path(__file__).resolve().parent / "tmp"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        created_local_tmp = True

    tmp_path = tmp_dir / "socket_demo_send.bin"
    tmp_path.write_bytes(b"LLM-App-Dev-Journey Socket File Transfer Demo\n" * 2048)

    try:
        send_file(tmp_path, host=args.host, port=args.port)
    finally:
        tmp_path.unlink(missing_ok=True)
        if created_local_tmp and tmp_dir.exists() and not any(tmp_dir.iterdir()):
            tmp_dir.rmdir()


if __name__ == "__main__":
    main()
