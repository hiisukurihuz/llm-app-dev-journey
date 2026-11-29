"""08 · 文件读写 / CSV / 日志 / 大文件逐行 —— 精简复习骨架

数据一律用临时目录现造现清，不在仓库里落地数据文件。
"""
import csv
import tempfile
from collections import Counter
from pathlib import Path

# ★ 重点：with 会在出块时自动 close，哪怕中间抛异常；别再手动 open/close
def basic_io(p: Path):
    with open(p, "w", encoding="utf-8") as f:        # w 覆盖写
        f.write("第一行\n第二行\n")
    with open(p, "a", encoding="utf-8") as f:        # a 追加
        f.write("第三行\n")
    with open(p, encoding="utf-8") as f:
        print(f"readline={f.readline().strip()!r} tell={f.tell()}")
    # 补充：pathlib 拼路径 / 读写比字符串路径稳，不受 cwd 影响
    print(f"read_text 行数: {len(p.read_text(encoding='utf-8').splitlines())}")

# ★ 重点（面试必问）：大文件绝不 readlines() 一次性进内存，for line in f 逐行、内存恒定
def count_lines(p: Path):
    with open(p, encoding="utf-8") as f:
        return sum(1 for _ in f)

def csv_demo(p: Path):
    with open(p, "w", newline="", encoding="utf-8") as f:   # newline="" 是 csv 模块要求
        w = csv.writer(f)
        w.writerow(["name", "score"])
        w.writerows([["张三", 88], ["李四", 95]])
    with open(p, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"CSV 平均分: {sum(int(r['score']) for r in rows) / len(rows):.1f}")

def log_demo(p: Path):
    # 补充：日志按行解析 + Counter 分级统计，是日志分析的最小骨架
    levels = Counter()
    with open(p, encoding="utf-8") as f:
        for line in f:
            for lv in ("INFO", "WARNING", "ERROR"):
                if f"[{lv}]" in line:
                    levels[lv] += 1
                    break
    print(f"日志分级: {dict(levels)}")

def main():
    with tempfile.TemporaryDirectory() as d:
        root = Path(d)
        basic_io(root / "demo.txt")
        with open(root / "big.txt", "w", encoding="utf-8") as f:
            f.writelines(f"line {i}\n" for i in range(1000))
        print(f"大文件逐行计数: {count_lines(root / 'big.txt')} 行")
        csv_demo(root / "scores.csv")
        with open(root / "app.log", "w", encoding="utf-8") as f:
            f.write("[INFO] ok\n[ERROR] db down\n[ERROR] timeout\n[INFO] retry\n")
        log_demo(root / "app.log")

if __name__ == "__main__":
    main()
