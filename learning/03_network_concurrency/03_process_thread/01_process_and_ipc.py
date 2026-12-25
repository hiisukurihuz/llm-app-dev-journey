"""03 · 多进程创建、内存隔离、Queue IPC 与进程池

用法：
    python learning/03_network_concurrency/03_process_thread/01_process_and_ipc.py
"""

from __future__ import annotations

import os
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import Process, Queue


def worker_fn(name: str, shared_attempt: list[int]) -> None:
    """子进程入口：验证 PID/PPID 以及进程间地址空间隔离。"""
    shared_attempt.append(999)
    print(f"  [子进程 {name}] pid={os.getpid()} ppid={os.getppid()} 局部列表={shared_attempt}")


class CustomWorker(Process):
    """通过继承 Process 并重写 run() 封装子进程逻辑。"""

    def __init__(self, label: str) -> None:
        super().__init__()
        self.label = label

    def run(self) -> None:
        print(f"  [CustomWorker {self.label}] pid={os.getpid()} ppid={os.getppid()}")


def producer(queue: Queue, count: int) -> None:
    for i in range(1, count + 1):
        item = f"任务-{i}"
        queue.put(item)
        print(f"  [Producer pid={os.getpid()}] 放入 {item}")
        time.sleep(0.05)


def consumer(queue: Queue) -> None:
    while True:
        item = queue.get()
        # ★ 重点：通过哨兵值 None 通知消费者安全退出，避免消费者无限阻塞在 queue.get()
        if item is None:
            print(f"  [Consumer pid={os.getpid()}] 收到结束信号，退出")
            break
        print(f"  [Consumer pid={os.getpid()}] 处理 {item}")


def cpu_heavy_square(n: int) -> tuple[int, int]:
    """模拟 CPU 计算任务（多进程可真正利用多核并行，绕开单进程 GIL 限制）。"""
    return n, sum(i * i for i in range(n))


def demo_isolation_and_creation() -> None:
    print("1) 进程创建与内存隔离：")
    parent_list: list[int] = [1, 2]
    p1 = Process(target=worker_fn, args=("fn-worker", parent_list))
    p2 = CustomWorker("class-worker")
    p1.start()
    p2.start()
    p1.join()
    p2.join()
    # ★ 重点：操作系统为每个进程分配独立虚拟地址空间，子进程修改不影响父进程列表
    print(f"  [主进程 pid={os.getpid()}] parent_list 仍为 {parent_list}")


def demo_queue_ipc() -> None:
    print("\n2) Queue 进程间通信（生产者-消费者模型）：")
    # 补充：multiprocessing.Queue 底层基于管道 + 锁 + 后台序列化线程，跨进程安全传递可 pickle 对象
    queue: Queue = Queue()
    p_prod = Process(target=producer, args=(queue, 5))
    p_cons = Process(target=consumer, args=(queue,))
    p_prod.start()
    p_cons.start()
    p_prod.join()
    queue.put(None)
    p_cons.join()


def demo_process_pool() -> None:
    print("\n3) ProcessPoolExecutor 进程池（复用进程、限制并发上限）：")
    inputs = [100_000, 200_000, 300_000]
    with ProcessPoolExecutor(max_workers=3) as pool:
        for n, result in pool.map(cpu_heavy_square, inputs):
            print(f"  sum(i^2, 0..{n - 1}) = {result}")


def main() -> None:
    demo_isolation_and_creation()
    demo_queue_ipc()
    demo_process_pool()


# ★ 重点：Windows 下 multiprocessing 默认使用 spawn 模式（子进程会重新 import 主模块）；
# 若缺少 __main__ 守卫会无限递归创建进程并直接报错
if __name__ == "__main__":
    main()
