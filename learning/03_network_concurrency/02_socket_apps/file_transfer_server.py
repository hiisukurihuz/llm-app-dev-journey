"""02 · TCP 二进制文件传输服务端（分块写入 + SHA-256 完整性校验）

用法：
    python learning/03_network_concurrency/02_socket_apps/file_transfer_server.py
"""

from __future__ import annotations

import argparse
import hashlib
import socket
import tempfile
from pathlib import Path

HOST = "0.0.0.0"
PORT = 8890
CHUNK_SIZE = 65536


def receive_file(conn: socket.socket, output_path: Path) -> tuple[int, str]:
    """分块接收二进制流写入目标路径，返回接收字节数与 SHA-256 摘要。"""
    hasher = hashlib.sha256()
    total_bytes = 0
    with output_path.open("wb") as fp:
        while True:
            chunk = conn.recv(CHUNK_SIZE)
            if not chunk:
                break
            fp.write(chunk)
            hasher.update(chunk)
            total_bytes += len(chunk)
    return total_bytes, hasher.hexdigest()


def _default_out_dir() -> Path:
    """优先使用系统临时目录；受限环境下回退到本地 tmp/ 目录。"""
    try:
        return Path(tempfile.gettempdir())
    except FileNotFoundError:
        return Path(__file__).resolve().parent / "tmp"


def run_server(host: str = HOST, port: int = PORT, out_dir: Path | None = None) -> None:
    target_dir = out_dir or _default_out_dir()
    target_dir.mkdir(parents=True, exist_ok=True)
    output_path = target_dir / "socket_received.bin"

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(16)
        server.settimeout(1.0)
        print(f"[File Server] 已启动 {(host, port)}，接收路径: {output_path}（Ctrl+C 退出）")

        while True:
            try:
                conn, client_addr = server.accept()
            except socket.timeout:
                continue
            except KeyboardInterrupt:
                print("\n[File Server] 服务关闭")
                break

            with conn:
                print(f"[File Server] 开始接收来自 {client_addr} 的文件流")
                total_bytes, digest = receive_file(conn, output_path)
                # ★ 重点：客户端调用 shutdown(SHUT_WR) 发送 FIN 后，服务端 recv 返回 b"" 但仍可通过本连接回传校验摘要
                ack = f"OK bytes={total_bytes} sha256={digest}"
                conn.sendall(ack.encode("utf-8"))
                print(f"[File Server] 接收完成: {ack}")


def main() -> None:
    parser = argparse.ArgumentParser(description="TCP 二进制文件传输服务端")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--out-dir", type=Path, default=None, help="文件保存目录，默认系统临时目录")
    args = parser.parse_args()
    run_server(host=args.host, port=args.port, out_dir=args.out_dir)


if __name__ == "__main__":
    main()
