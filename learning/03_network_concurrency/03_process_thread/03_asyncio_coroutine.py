"""03 · asyncio 异步协程：并发等待与后台 Task 调度

用法：
    python learning/03_network_concurrency/03_process_thread/03_asyncio_coroutine.py
"""

from __future__ import annotations

import asyncio
import time


def sync_demo() -> None:
    """同步串行等待：总耗时为各步骤耗时之和。"""
    start = time.perf_counter()
    for _ in range(3):
        time.sleep(0.2)
    print(f"1) 同步串行 3 次 0.2s 耗时: {time.perf_counter() - start:.2f}s")


async def async_gather_demo() -> None:
    """协程并发等待：遇 await 主动让出控制权给事件循环，适合高并发 I/O。"""
    start = time.perf_counter()
    await asyncio.gather(
        asyncio.sleep(0.2),
        asyncio.sleep(0.2),
        asyncio.sleep(0.2),
    )
    print(f"2) asyncio.gather 并发 3 次 0.2s 耗时: {time.perf_counter() - start:.2f}s")


async def make_burger() -> str:
    print("  [后台任务] 开始制作汉堡（预计 0.4s）")
    await asyncio.sleep(0.4)
    print("  [后台任务] 汉堡制作完成")
    return "经典牛肉堡"


async def task_pipeline_demo() -> None:
    """create_task 后台并发：在等待耗时的同时并行推进其他步骤。"""
    print("3) asyncio.create_task 流水线调度：")
    start = time.perf_counter()
    burger_task = asyncio.create_task(make_burger())
    print("  [主协程] 下单成功，去找座位并点饮料（0.15s）")
    await asyncio.sleep(0.15)
    # ★ 重点：await 会挂起当前协程等待结果，但事件循环可继续驱动其他就绪协程，不会阻塞整个线程
    burger = await burger_task
    print(f"  [主协程] 拿到 {burger}，总耗时: {time.perf_counter() - start:.2f}s")


async def main() -> None:
    sync_demo()
    await async_gather_demo()
    await task_pipeline_demo()


if __name__ == "__main__":
    asyncio.run(main())
