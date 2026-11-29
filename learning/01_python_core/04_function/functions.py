"""04 · 函数：参数 / 作用域 / 递归 / 高阶 / 闭包 / 装饰器"""
from functools import wraps

# ★ 重点：参数顺序固定 —— 位置 → 默认 → *args → **kwargs
def signature_demo(a, b=2, *args, **kwargs):
    return f"a={a} b={b} args={args} kwargs={kwargs}"

# ★ 重点（面试必问）：默认参数不能用可变对象 —— 默认值在函数定义时只创建一次，跨调用共享
def bad_append(x, bucket=[]):
    bucket.append(x)
    return bucket

def good_append(x, bucket=None):
    if bucket is None:
        bucket = []
    bucket.append(x)
    return bucket

# ★ 重点：LEGB 作用域；global 改全局，nonlocal 改外层闭包变量
GLOBAL_N = 0
def global_demo():
    global GLOBAL_N
    GLOBAL_N += 1

# ★ 重点：闭包 = 内层函数 + 被"记住"的外层变量；装饰器就是返回函数的函数
def make_counter():
    n = 0
    def counter():
        nonlocal n
        n += 1
        return n
    return counter

def log_call(func):
    @wraps(func)   # 补充：保留原函数名/文档，不加会被 wrapper 覆盖
    def wrapper(*args, **kwargs):
        print(f"  [log] 调用 {func.__name__}{args}")
        return func(*args, **kwargs)
    return wrapper

@log_call
def factorial(n):        # 递归：自己调自己，必须有出口
    return 1 if n <= 1 else n * factorial(n - 1)

def main():
    print(signature_demo(1, 3, 9, 9, k="v"))
    print(f"默认参数坑: {bad_append(1)} {bad_append(2)} | 正解: {good_append(1)} {good_append(2)}")
    global_demo()
    c = make_counter()
    print(f"global={GLOBAL_N} | 闭包计数: {c()} {c()}")
    print(f"递归+装饰器: 5! = {factorial(5)} | 名字保留: {factorial.__name__}")
    # 补充：高阶函数 —— 函数可当参数传，sorted/map/filter 都吃 key 或函数
    print(f"高阶: {sorted(['aaa', 'b', 'cc'], key=len)} | {list(map(lambda x: x * 2, [1, 2, 3]))}")

if __name__ == "__main__":
    main()
