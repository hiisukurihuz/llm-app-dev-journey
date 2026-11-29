"""03 · 字典与集合 —— 精简复习骨架"""
from collections import Counter, defaultdict

# ★ 重点：dict 查找 O(1) 靠哈希表，key 必须可哈希（不可变）；list/dict 不能当 key

def dict_demo():
    d = {"张三": 88, "李四": 95}
    print(f"get 带默认值: {d.get('王五', 0)} | setdefault: {d.setdefault('王五', 0)}")
    print(f"items 遍历: {list(d.items())} | 字典推导: { {k: v * 2 for k, v in d.items()} }")
    # 补充：按 value 排序用 sorted(d.items(), key=lambda kv: kv[1])，别只排 key
    print(f"按分数排序: {sorted(d.items(), key=lambda kv: kv[1])}")

def nested_demo():
    # ★ 重点（常用）：defaultdict 省掉"key 不存在先初始化"的样板；Counter 一行做词频
    grouped = defaultdict(list)
    for name, dept in [("张三", "研发"), ("李四", "产品"), ("王五", "研发")]:
        grouped[dept].append(name)
    print(f"分组: {dict(grouped)} | 词频: {Counter('abracadabra').most_common(2)}")

def set_demo():
    a, b = {1, 2, 3}, {3, 4, 5}
    print(f"交={a & b} 并={a | b} 差={a - b} | 去重: {list(set([1, 1, 2]))}")
    # ★ 重点：set 去重会丢顺序，要保序用 dict.fromkeys(可迭代对象)
    print(f"保序去重: {list(dict.fromkeys([3, 1, 3, 2]))}")

def key_demo():
    try:
        {[1, 2]: "value"}     # list 不可哈希
    except TypeError as e:
        print(f"不可哈希的 key: {type(e).__name__}")

def main():
    dict_demo()
    nested_demo()
    set_demo()
    key_demo()

if __name__ == "__main__":
    main()
