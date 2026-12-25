"""03 · 多线程共享状态、互斥锁 Lock、GIL 机制与线程池

用法：
    python learning/03_network_concurrency/03_process_thread/02_thread_lock_pool.py
"""

from __future__ import annotations

import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def demo_race_and_lock() -> None:
    print("1) 共享状态竞态与 Lock 互斥保护（售票模拟）：")
    tickets = 20
    lock = threading.Lock()
    sold_by: dict[str, int] = {}

    def sell_worker(window_name: str) -> None:
        nonlocal tickets
        local_count = 0
        while True:
            # ★ 重点：用 with lock 替代裸 acquire()/release()，即使临界区抛出异常也能确保释放锁避免死锁
            with lock:
                if tickets <= 0:
                    break
                current = tickets
                # 模拟读-改-写间隙让出时间片；若无锁保护，多线程会重复卖出同一张票（超卖）
                time.sleep(0.005)
                tickets = current - 1
                local_count += 1
        with lock:
            sold_by[window_name] = local_count

    threads = [
        threading.Thread(target=sell_worker, args=(f"窗口-{i}",), name=f"window-{i}")
        for i in range(1, 4)
    ]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    total_sold = sum(sold_by.values())
    print(f"  各窗口售出: {sold_by}，总计={total_sold}（剩余票数={tickets}）")


def io_task(task_id: int, delay: float) -> str:
    """模拟网络/磁盘 I/O 任务。

    ★ 重点：GIL（全局解释器锁）锁的是同一时刻只有一个线程执行 Python 字节码；
    当线程阻塞在 sleep / socket.recv / 文件读写等 I/O 系统调用时会自动释放 GIL，因此多线程适合 I/O 密集型并发；
    CPU 密集型计算无法靠多线程提速，应改用多进程（multiprocessing）。
    """
    time.sleep(delay)
    return f"task-{task_id} 在 {threading.current_thread().name} 完成（耗时 {delay:.2f}s）"


def demo_thread_pool() -> None:
    print("\n2) ThreadPoolExecutor 线程池（限制线程数，复用线程）：")
    start = time.perf_counter()
    # 生产禁止"来一个连接建一个线程"，无界线程会导致内存膨胀与上下文切换风暴
    with ThreadPoolExecutor(max_workers=3, thread_name_prefix="worker") as executor:
        futures = [executor.submit(io_task, i, 0.15) for i in range(1, 7)]
        for fut in as_completed(futures):
            print(f"  {fut.result()}")
    elapsed = time.perf_counter() - start
    print(f"  6 个 0.15s 任务由 3 线程并发完成，总耗时 {elapsed:.2f}s")


def main() -> None:
    demo_race_and_lock()
    demo_thread_pool()


if __name__ == "__main__":
    main()
