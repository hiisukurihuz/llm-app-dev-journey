"""生成大文件用于逐行处理测试。

★ 重点：大文件只作运行期素材，生成到系统临时目录、用完即弃，绝不提交进仓库
（README「怎么跑」里引用本脚本）。
"""
import tempfile
from pathlib import Path

def main(n=100_000):
    p = Path(tempfile.gettempdir()) / "py_core_big_file.txt"
    with open(p, "w", encoding="utf-8") as f:
        for i in range(n):
            f.write(f"line {i}: " + "x" * 40 + "\n")
    print(f"已生成 {p}（{n} 行）| 用 count_lines(p) 逐行统计，别 readlines()")

if __name__ == "__main__":
    main()
