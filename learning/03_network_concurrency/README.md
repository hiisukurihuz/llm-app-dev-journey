# 03 · 网络编程与并发

> 状态：✅ 已完成（精简重构版） ｜ 前置：01_python_core

## 这个模块解决什么问题

写清楚"一个请求从网卡到函数"的完整链路：UDP / TCP 套接字 → 阻塞式 C/S 应用 → 进程 / 线程 / 协程并发模型 → 多进程与线程池并发服务器 → 手写 HTTP/1.1 静态服务器。

**★ 重点、踩坑与工程取舍主要写在对应脚本注释里**，本文档只做导航、模型对比与运行指引。

## 知识点

- [x] 网络基础：UDP（无连接/面向报文）vs TCP（面向连接/可靠字节流）
- [x] TCP 三次握手、四次挥手、`TIME_WAIT` 与 `SO_REUSEADDR`、`recv()` 返回 `b""` 断连语义、粘包/拆包思路
- [x] 套接字编程：`socket` / `bind` / `listen` / `accept` / `sendall` / `recv` / `shutdown(SHUT_WR)`
- [x] 应用层小案例：TCP 二进制分块文件传输（含 SHA-256 校验）、UDP 词典（SQLite DAO 隔离）、TCP 问答机器人
- [x] 进程：`Process` 创建（函数与继承）、`PID`/`PPID`、虚拟地址空间隔离、Windows `spawn` 守卫、`Queue` IPC、进程池
- [x] 线程：`Thread`、共享变量竞态、`with Lock()` 互斥、GIL 机制与适用场景、线程池
- [x] `asyncio` 协程：`gather` 并发等待与 `create_task` 后台流水线调度
- [x] 并发服务器：多进程（`Semaphore` 限流 + 父进程释放 `conn`）、线程池、带 MySQL 持久化并发 server
- [x] 手写 HTTP/1.1 服务器：请求行解析、响应头（`Content-Type` / `Content-Length`）、静态网页/图片路由与防路径穿越

## 并发模型选型对比（进程 vs 线程 vs 协程）

| 维度 | 多进程（`multiprocessing`） | 多线程（`threading`） | 协程（`asyncio`） |
|---|---|---|---|
| 资源粒度 | 操作系统分配资源的最小单位，独立内存 | 操作系统调度的最小单位，共享进程内存 | 用户态轻量任务，运行在单线程事件循环中 |
| 内存与通信 | 内存隔离，需 `Queue`/管道/Socket 跨进程通信 | 直接共享变量，必须用 `Lock` 等同步原语防竞态 | 单线程顺序切换，无锁竞争（避开阻塞调用） |
| GIL 影响 | 各进程独立解释器，绕开 GIL 真正多核并行 | 受 GIL 限制，但 I/O 阻塞时会释放 GIL | 单线程无 GIL 争抢，遇 `await` 主动让出 |
| 适用场景 | **CPU 密集型**、强隔离需求 | **I/O 密集型**（同步阻塞库、文件/数据库访问） | **高并发 I/O 密集型**（海量网络连接、异步 HTTP/LLM API） |

## 目录

| 子目录 | 文件 | 覆盖 |
|---|---|---|
| `01_socket_basic/` | `udp_server.py` / `udp_client.py` | UDP 报文收发、`SO_REUSEADDR`、`settimeout` 优雅退出 |
| `01_socket_basic/` | `tcp_server.py` / `tcp_client.py` | TCP 连接生命周期、`sendall`、断连与粘包原理解析 |
| `02_socket_apps/` | `file_transfer_server.py` / `file_transfer_client.py` | 64KB 分块传二进制文件、`shutdown(SHUT_WR)` + SHA-256 校验 |
| `02_socket_apps/` | `word_dict_server.py` / `word_dict_client.py` | UDP 词典服务（内置 `sqlite3` DAO 抽象，零外部依赖） |
| `02_socket_apps/` | `chat_robot_server.py` / `chat_robot_client.py` | TCP 关键词应答（修复断连空转、兜底失效与提前关监听 bug） |
| `03_process_thread/` | `01_process_and_ipc.py` | 进程创建、内存隔离、`Queue` 哨兵退出与进程池 |
| `03_process_thread/` | `02_thread_lock_pool.py` | 售票竞态、`with Lock()`、GIL 解析与 `ThreadPoolExecutor` |
| `03_process_thread/` | `03_asyncio_coroutine.py` | 同步 vs `asyncio.gather` 对照与 `create_task` 流水线 |
| `04_concurrent_server/` | `tcp_multiprocess_server.py` | `Semaphore` 限流、`daemon=True`、父进程及时关闭 `conn` |
| `04_concurrent_server/` | `tcp_threadpool_server.py` | `ThreadPoolExecutor` 固定池并发处理连接 |
| `04_concurrent_server/` | `tcp_concurrent_db_server.py` + `init_dict.sql` | 并发 TCP + MySQL 参数化落库（`.env` 读取配置） |
| `05_http_server/` | `http_server.py` + `static/home_page.html` / `demo.png` | 手写并发 HTTP/1.1 静态服务器（含 `404` 与路径穿越防护） |

## 怎么跑

```powershell
# 1) 进程 / 线程 / 协程（单脚本直接跑）
python learning\03_network_concurrency\03_process_thread\01_process_and_ipc.py
python learning\03_network_concurrency\03_process_thread\02_thread_lock_pool.py
python learning\03_network_concurrency\03_process_thread\03_asyncio_coroutine.py

# 2) 基础 TCP C/S（开两个终端）
python learning\03_network_concurrency\01_socket_basic\tcp_server.py
python learning\03_network_concurrency\01_socket_basic\tcp_client.py

# 3) 二进制文件传输（开两个终端，不传 --file 会自动生成并清理临时演示文件）
python learning\03_network_concurrency\02_socket_apps\file_transfer_server.py
python learning\03_network_concurrency\02_socket_apps\file_transfer_client.py

# 4) 手写 HTTP 服务器
python learning\03_network_concurrency\05_http_server\http_server.py
# 浏览器打开 http://127.0.0.1:8000/ 或 http://127.0.0.1:8000/demo.png
```

运行 `04_concurrent_server/tcp_concurrent_db_server.py` 前，需先导入 `init_dict.sql` 并在仓库根 `.env` 配置 `MYSQL_PASSWORD`。

## 验收标准（能脱稿讲清）

1. 为什么 TCP 要三次握手、四次挥手；`TIME_WAIT` 的作用与 `SO_REUSEADDR` 的关系。
2. `accept()` 返回的是什么；为什么监听 socket 和已连接 socket 要分开。
3. 一个线程阻塞在 `recv()` 时，其他线程能不能跑？GIL 到底锁的是什么？
4. 多进程和多线程各自的适用场景，进程间为什么不能直接共享变量。
5. 为什么生产环境不用"一个连接一个线程"，线程池 / 信号量限流解决了什么。
6. 手写 HTTP 服务器时，状态行、空行、`Content-Type` 与 `Content-Length` 的作用分别是什么。

## 我的改造 / 踩坑

- **合并去重与删减反模式**：合并 `Process_thread_demo` 与 `4.Internet` 中的重复实现；舍弃含个人桌面截屏的大图 `screen.png`（改为程序生成 436B `demo.png`）与每收到一个 UDP 包就 fork 子进程的 `udp_multi_process_server.py`（开销远大于收益）。
- **修复原代码真实 bug**：
  - `tcp_client.py` 原端口号 `8887` 与服务端 `8888` 不一致导致连不上；修正注释笔误"四次握手"为"四次挥手"。
  - `chat_robot_server.py` 原版把 `sock.close()` 放进 `while True` 导致首条消息后即崩、`flag = False` 放循环外导致兜底失效、未判断 `if not data` 断连空转。
  - `tcp_concurrent_db_server.py` 原版把监听 `ADDR` 当客户端地址入库、`connect()` 失败触发 `UnboundLocalError`、且漏了 `conn.close()`。
  - `http_server.py` 原版对 PNG 图片返回 `image/jpeg`，且硬编码相对路径导致从仓库根启动报 `FileNotFoundError`。
- **工程健壮性与 Windows 适配**：所有服务端统一 `SO_REUSEADDR` + `settimeout(1.0)` 轮询（确保阻塞 `accept()` 时 `Ctrl+C` 可立即退出）、`if __name__ == "__main__":` 守卫（兼容 Windows `spawn`）、禁止 `from socket import *` 与硬编码数据库密码。
