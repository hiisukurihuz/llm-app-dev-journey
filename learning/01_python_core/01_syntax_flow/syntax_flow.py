"""01 · 变量与对象、分支、循环 —— 精简复习骨架，只留主干知识点"""
import copy
import math

# ★ 重点：变量是对象的"标签"；is 比身份(内存地址)，== 比值，判等一律用 ==
def identity_demo():
    a = [1, 2, 3]
    b = a                      # 同一个列表，两个标签
    c = [1, 2, 3]             # 值相同，另开一块内存
    print(f"a is b={a is b}  a is c={a is c}  a == c={a == c}")
    # 补充：小整数缓存(-5~256)与字符串驻留会让 is 偶尔"碰巧"为 True，别拿它判等

# ★ 重点：可变对象原地改会波及所有引用；不可变对象的"修改"其实生成了新对象
def mutable_demo():
    def try_change(lst, s):
        lst.append(4)
        s += "!"
        return lst, s
    lst, s = [1, 2, 3], "hi"
    out_l, out_s = try_change(lst, s)
    print(f"列表被原地改: {lst} | 字符串原值不变: {s}，返回的是新值: {out_s}")

# ★ 重点：容器嵌套时 copy() 只拷外层，deepcopy 才彻底隔离（改嵌套结构必踩）
def copy_demo():
    origin = [[1, 2], [3, 4]]
    shallow, deep = origin.copy(), copy.deepcopy(origin)
    shallow[0].append(9)
    print(f"浅拷贝后原对象被牵连: {origin} | 深拷贝独立: {deep}")

# 分支与循环：for-else 在"没 break"时执行，天生适合"找到/没找到"两支
def flow_demo():
    for n in [3, 7, 12, 5]:
        if n % 2 == 0:
            print(f"找到第一个偶数: {n}")
            break
    else:
        print("没有偶数")

    # 补充：enumerate 拿下标、zip 对齐多个序列，别再写 range(len(x))
    for i, (name, score) in enumerate(zip(["张三", "李四"], [88, 95]), start=1):
        print(f"  {i}. {name}={score}")

    # ★ 重点：浮点有精度误差，比较用 math.isclose / 容差，不写 ==
    print(f"0.1+0.2==0.3 ? {0.1 + 0.2 == 0.3} | isclose: {math.isclose(0.1 + 0.2, 0.3)}")

def main():
    identity_demo()
    mutable_demo()
    copy_demo()
    flow_demo()

# ★ 重点：顶层不留执行语句，收进 main + __main__ 守卫；被 import 时不会偷偷跑一遍
if __name__ == "__main__":
    main()
