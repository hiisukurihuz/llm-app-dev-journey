"""05 · 手写并发 HTTP/1.1 静态资源服务器

用法：
    python learning/03_network_concurrency/05_http_server/http_server.py
    浏览器访问 http://127.0.0.1:8000/ 或 http://127.0.0.1:8000/demo.png
"""

from __future__ import annotations

import socket
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOST = "0.0.0.0"
PORT = 8000
MAX_WORKERS = 8
# ★ 重点：使用 __file__ 锚定静态资源目录，确保从仓库根目录或其他工作目录启动均能找到文件
STATIC_DIR = Path(__file__).resolve().parent / "static"

ROUTES: dict[str, tuple[str, str]] = {
    "/": ("home_page.html", "text/html; charset=utf-8"),
    "/index.html": ("home_page.html", "text/html; charset=utf-8"),
    # 踩坑：原练习返回 PNG 图片却写成 Content-Type: image/jpeg，此处按真实格式修正为 image/png
    "/demo.png": ("demo.png", "image/png"),
    "/image": ("demo.png", "image/png"),
}


def build_response(status_line: str, content_type: str, body: bytes) -> bytes:
    """按 HTTP/1.1 规范组装响应头与二进制响应体。"""
    # ★ 重点：HTTP 报文由「状态行 + 响应头（每行 \r\n） + 空行 \r\n + 报文体」构成；
    # 必须提供 Content-Length 与 Content-Type，客户端（浏览器）才能准确界定响应结束并正确渲染
    headers = (
        f"HTTP/1.1 {status_line}\r\n"
        f"Content-Type: {content_type}\r\n"
        f"Content-Length: {len(body)}\r\n"
        "Connection: close\r\n"
        "\r\n"
    ).encode("ascii")
    return headers + body


def parse_request_path(raw_request: bytes) -> str:
    """解析 HTTP 请求行中的路径，去掉查询串。"""
    first_line = raw_request.decode("utf-8", errors="replace").splitlines()[0]
    parts = first_line.split()
    if len(parts) < 2:
        return "/"
    return parts[1].split("?", maxsplit=1)[0]


def handle_client(conn: socket.socket, client_addr: tuple[str, int]) -> None:
    with conn:
        raw_request = conn.recv(4096)
        if not raw_request:
            return

        path = parse_request_path(raw_request)
        print(f"[HTTP Server] {client_addr} -> {path}")

        route = ROUTES.get(path)
        if route is None:
            body = b"<h1>404 Not Found</h1><p>Available routes: /, /demo.png</p>"
            conn.sendall(build_response("404 Not Found", "text/html; charset=utf-8", body))
            return

        filename, content_type = route
        # 白名单映射 + resolve() 防止路径穿越（如 /../../etc/passwd）
        target = (STATIC_DIR / filename).resolve()
        if target.parent != STATIC_DIR.resolve() or not target.is_file():
            body = b"<h1>404 Not Found</h1>"
            conn.sendall(build_response("404 Not Found", "text/html; charset=utf-8", body))
            return

        conn.sendall(build_response("200 OK", content_type, target.read_bytes()))


def run_server(host: str = HOST, port: int = PORT, max_workers: int = MAX_WORKERS) -> None:
    with (
        ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="http-worker") as pool,
        socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server,
    ):
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((host, port))
        server.listen(128)
        server.settimeout(1.0)
        print(f"[HTTP Server] 已启动 http://127.0.0.1:{port}/（Ctrl+C 退出）")

        while True:
            try:
                conn, client_addr = server.accept()
            except socket.timeout:
                continue
            except KeyboardInterrupt:
                print("\n[HTTP Server] 服务关闭")
                break

            pool.submit(handle_client, conn, client_addr)


def main() -> None:
    run_server()


if __name__ == "__main__":
    main()
