"""07 · 迭代器协议 / 生成器 / bytes —— 精简复习骨架"""
from itertools import islice

# ★ 重点：迭代器协议 = __iter__ 返回自身 + __next__ 抛 StopIteration；for 循环就是不停 next
class Countdown:
    def __init__(self, n):
        self.n = n
    def __iter__(self):
        return self
    def __next__(self):
        if self.n <= 0:
            raise StopIteration
        self.n -= 1
        return self.n + 1

# ★ 重点：生成器带 yield，调用时并不执行、只在 next 时才产一个，内存恒定
def gen_primes(n):
    """经典算法：n 以内素数，for-else 判因子"""
    for x in range(2, n + 1):
        for d in range(2, int(x ** 0.5) + 1):
            if x % d == 0:
                break
        else:
            yield x

def bytes_demo():
    # ★ 重点：str 是字符、bytes 是字节；encode/decode 要成对，跨网络/存文件必须显式编码
    raw = "大模型".encode("utf-8")
    print(f"bytes={raw} len={len(raw)} | 解码={raw.decode('utf-8')}")

def main():
    print(f"自定义迭代器: {list(Countdown(3))}")
    print(f"素数生成器(30以内): {list(gen_primes(30))}")
    # 补充：生成器表达式 () 惰性；islice 能切生成器，仍不落盘
    print(f"生成器表达式: {sum(n * n for n in range(5))} | islice: {list(islice(gen_primes(50), 3))}")
    # ★ 重点（面试必问）：生成器比 readlines() 省的是内存 —— 一次只留一行，不把整文件装进列表
    import sys
    print(f"内存对比: list={sys.getsizeof([n for n in range(1000)])}B gen={sys.getsizeof(n for n in range(1000))}B")
    bytes_demo()

if __name__ == "__main__":
    main()
