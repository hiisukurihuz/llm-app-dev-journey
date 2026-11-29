# 01 · Python 核心

> 状态：✅ 已复习（精简重敲版） ｜ 前置：无

## 这个模块解决什么问题

把 Python 从"能看懂"练到"能写对"：容器选型、函数参数与作用域、类与三大特性、异常与模块化，
最后用一个**分层 MVC 的房产信息管理系统**把所有东西串起来。

## 本轮重敲说明（总结）

按知识点重敲，不照抄原来 65 个课堂 demo：每个主题一个脚本、只留主干知识点；
题目筛掉冗长/重复的部分，只保留经典算法（冒泡排序、素数生成器）与文件 IO 的典型场景。
**★ 重点、补充知识点一律写在代码注释里**，本文档不复述。9 个入口脚本均实测 `exit 0`（Python 3.10，仅标准库）。

## 知识点

- [x] 变量与对象、可变/不可变、深浅拷贝、`is` vs `==`
- [x] 分支、循环、`for-else`、`enumerate` / `zip`、浮点精度
- [x] 字符串方法、列表 / 元组 / 集合 / 字典与容器选型、四种推导式
- [x] 函数：四类参数、默认参数陷阱、LEGB 与 `global` / `nonlocal`、递归、高阶、闭包、装饰器
- [x] 类与实例属性、封装 `property`、继承、多态、ABC、`dataclass`
- [x] 异常体系、自定义异常、`assert`、模块与包、`__init__.py`、`if __name__ == "__main__"`
- [x] 迭代器协议、生成器 `yield`、`bytes`、`itertools.islice`
- [x] 文件读写、`with`、CSV、日志、大文件逐行处理
- [x] 分层设计：UI 层 / 业务层 / 数据层

## 目录

| 子目录 | 脚本 | 覆盖 |
|---|---|---|
| `01_syntax_flow/` | `syntax_flow.py` | 变量与对象、深浅拷贝、分支循环、浮点精度 |
| `02_sequence_types/` | `sequence_types.py` | 字符串、列表元组、切片、推导式、冒泡排序 |
| `03_dict_set/` | `dict_set.py` | 字典 O(1)、集合运算、`defaultdict` / `Counter` |
| `04_function/` | `functions.py` | 参数、默认参数陷阱、作用域、递归、闭包、装饰器 |
| `05_oop/` | `oop.py` | 三大特性、`property`、`dataclass`、ABC |
| `06_exception_module/` | `exception_module.py` + `demo_pkg/` | 异常、断言、最小包示例 |
| `07_iterator_generator/` | `iterator_generator.py` | 迭代器协议、生成器、素数生成器、`bytes` |
| `08_file_io/` | `file_io.py`、`gen_test_file.py` | 文件 / CSV / 日志 / 大文件逐行 |
| `09_project_house_mis/` | `main.py` + `model/dao/service/ui.py` | 阶段项目：三层解耦（MVC 精简骨架） |

## 怎么跑

从仓库根执行，无第三方依赖：

```powershell
cd D:\PythonProject\llm-app-dev-journey
python learning\01_python_core\01_syntax_flow\syntax_flow.py
# 02~08 同理，逐个直接跑；或一次跑完（排除包初始化文件）：
Get-ChildItem learning\01_python_core -Recurse -Filter *.py |
  Where-Object { $_.Name -ne '__init__.py' } | ForEach { python $_.FullName }

# 分层项目（对应验收标准 5 / 7）
python learning\01_python_core\09_project_house_mis\main.py

# 大文件素材：生成到系统临时目录，不提交
python learning\01_python_core\08_file_io\gen_test_file.py
```

`06_exception_module/demo_pkg/__init__.py` 是包初始化文件，用相对导入，
只在被 `exception_module.py` import 时加载，不单独执行（否则 `attempted relative import`）。
`08_file_io/` 的数据用临时目录现造现清，仓库里不落地数据文件；生成的大文件在系统临时目录，不提交。

## 验收标准（能脱稿讲清）

1. 列表和元组在内存与使用场景上的区别；为什么字典查找是 O(1)。
2. 默认参数为什么不能用可变对象（`def f(x, lst=[])` 的坑）。
3. `is` 和 `==` 的区别；小整数缓存、字符串驻留各是什么。
4. 闭包为什么能"记住"外层变量；装饰器如何不改原函数实现增强。
5. 继承 + 多态在房产项目里具体体现在哪一层（答：`dao.py` 的 `HouseDao` 抽象与实现）。
6. 生成器相比 `readlines()` 省的是什么资源，为什么面试必问。
7. 房产项目的三层如何解耦：换掉存储层（CSV → MySQL）要改几个文件？（答：只改 `dao.py` 一处）

## 我的改造 / 踩坑（只记有取舍的工程判断）

- 按知识点（主题目录）而非按日期重敲，题目只留主干与经典算法 —— 控制复习密度，避免逐字照抄带来的低信息量。
- 所有脚本顶层执行收进 `main()` + `__main__` 守卫 —— `import` 时不触发任何副作用，模块可被安全复用。
- 数据文件用 `TemporaryDirectory` 现造现清、大文件素材生成到临时目录 —— 保持仓库干净，不提交运行期产物。
- 大文件一律 `for line in f` 逐行 / 生成器，不 `readlines()` —— 内存恒定，与生成器知识点互相印证。
- 分层项目用 `ABC` + 依赖注入：业务层只认 `HouseDao` 抽象，换存储不动 `service` / `ui` —— 把"可替换"做成结构而非口头约定。
- 重点与补充只标在代码注释里（`# ★ 重点` / `# 补充`），文档只做总结 —— 复习时看代码即可，不维护两份内容。
