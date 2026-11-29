"""02 · 字符串 / 列表 / 元组 / 推导式 —— 精简复习骨架"""

# ★ 重点：容器选型 —— 要改动用 list，不可变/当 key 用 tuple，去重交并差用 set，键值映射用 dict

def str_demo():
    s = " Hello,Python "
    print(f"链式处理: {s.strip().lower().replace('python', 'LLM')}")
    print(f"切分/拼接: {'-'.join('a,b,c'.split(','))}")
    # 补充：字符串不可变，所有"修改"方法都返回新串；格式化优先用 f-string

def seq_demo():
    lst = [3, 1, 2]
    lst.append(4)          # list 可变
    tpl = (3, 1, 2)       # tuple 不可变、可哈希 → 能当 dict 的 key
    print(f"list={lst} tuple={tpl} 切片反转={lst[::-1]} 隔位={lst[::2]}")
    # ★ 重点：切片是浅拷贝，嵌套结构仍共享同一份（见 01 的 deepcopy）

def comprehension_demo():
    squares = [n * n for n in range(10) if n % 2 == 0]     # 列表推导
    mapping = {n: n * n for n in range(3)}                  # 字典推导
    uniq = {n % 3 for n in range(10)}                       # 集合推导
    print(f"三种推导式: {squares} / {mapping} / {uniq}")
    # 补充：把 [] 换成 () 就是生成器表达式，省内存（见 07）

# ★ 经典算法：冒泡排序（作业里值得留的一题，面试考"写得出 + 说得清"）
def bubble_sort(arr):
    a = list(arr)
    for i in range(len(a) - 1):
        swapped = False
        for j in range(len(a) - 1 - i):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                swapped = True
        if not swapped:      # 补充：提前终止，最好情况降到 O(n)
            break
    return a

def main():
    str_demo()
    seq_demo()
    comprehension_demo()
    print(f"冒泡排序: {bubble_sort([5, 3, 8, 1, 9])}")

if __name__ == "__main__":
    main()
