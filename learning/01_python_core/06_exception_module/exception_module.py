"""06 · 异常 / 断言 / 模块与包 —— 精简复习骨架"""
from demo_pkg import greet, __all__   # 包：带 __init__.py 的目录，import 的是模块不是路径

# ★ 重点：try/except/else/finally 分工 —— else 只在没抛异常时跑，finally 一定跑（放清理）
def flow_demo():
    try:
        result = 10 // 2
    except ZeroDivisionError as e:
        print("除零", e)
    else:
        print(f"无异常才执行 else: {result}")
    finally:
        print("finally: 关文件 / 释放连接")

    # 补充：except 按"具体到宽泛"排，别一上来 except Exception 把问题吞掉
    try:
        int("abc")
    except ValueError as e:
        print(f"精确捕获: {type(e).__name__}: {e}")

# ★ 重点：自定义异常继承 Exception，用类型区分业务错误，别只靠字符串判断
class InsufficientStock(Exception):
    def __init__(self, sku, need, stock):
        super().__init__(f"{sku} 库存不足：需要 {need}，实有 {stock}")

def custom_demo():
    try:
        raise InsufficientStock("SKU-1", 10, 3)
    except InsufficientStock as e:
        print(f"自定义异常: {e}")

def assert_demo():
    # 补充：assert 会被 python -O 跳过，只用于内部不变量，不校验外部输入
    n = 5
    assert n > 0, "内部不变量被破坏"
    print("assert 通过")

def module_demo():
    print(f"本模块 __name__={__name__} | 包导出={__all__} | {greet('LLM')}")
    # ★ 重点：__init__.py 让目录成为包并控制 __all__；if __name__ == "__main__" 守入口

def main():
    flow_demo()
    custom_demo()
    assert_demo()
    module_demo()

if __name__ == "__main__":
    main()
