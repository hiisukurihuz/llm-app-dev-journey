# learning · 学习过程

> 这一层是**按知识点编号的学习记录**：12 个模块，每个有目标 / 知识点 / 怎么跑 / 我的改造 / 踩过的坑。
> 想看成品项目请回到上一级 [`projects/`](../projects/)；根 [`README.md`](../README.md) 是整个仓库的门面。
> 目录整体下沉到 `learning/` 后，从仓库根执行脚本时命令要带 `learning\` 前缀。

## 阅读顺序

语言基础类为 01~03；大模型应用基础为 04~12；**综合项目**见 [`../projects/`](../projects/)。
模块内部的编号（`01_`、`02_` …）即学习顺序；「前置」写在各模块 README 顶部。

## 进度

图例：✅ 已完成 ｜ 🚧 进行中 ｜ 🏗 重写中（已学完，按本仓库规范重写）｜ ⏳ 未开始

| # | 模块 | 状态 | 一句话 |
|---|---|---|---|
| 01 | [Python 核心](01_python_core/) | ✅ | 语法 → 函数 → OOP → 异常 → 生成器 → 文件 IO → 分层小项目（精简重敲版，9 个脚本实测跑通） |
| 02 | [MySQL](02_mysql/) | ✅ | DDL/DML、单表/聚合/多表 JOIN、索引与 EXPLAIN、事务隔离与 pymysql 参数化访问 |
| 03 | [网络与并发](03_network_concurrency/) | ✅ | UDP/TCP Socket、文件传输/词典、进程/线程/asyncio、并发服务器与手写 HTTP/1.1 |
| 04 | [大模型基础](04_llm_basics/) | ✅ | Attention 直觉、DeepSeek API、JSON Mode、多轮上下文裁剪与安全 Function Calling |
| 05 | [RAG](05_rag/) | ✅ | PDF 重叠分块、ChromaDB CRUD、CrossEncoder 重排、引用校验与单元测试 |
| 06 | [提示工程](06_prompt_engineering/) | ✅ | 结构化 NLU、多轮 DST 对话系统、CoT 质检、自洽性投票与提示注入攻防 |
| 07 | [LangChain](07_langchain/) | ✅ | Model I/O、Pydantic 解析器、BM25+FAISS 混合检索、Memory 与 LCEL RAG |
| 08 | [多模态](08_multimodal/) | 🚧 | 图像审核、视频分析、原生 PDF 解析与图文联合向量检索（ASR/文生图待补） |
| 09 | [智能体](09_agent/) | 🚧 | 工具强校验、AST 安全计算器、Tool-Calling、ReAct 与 Plan-and-Execute（评测待补） |
| 10 | [LangGraph](10_langgraph/) | ✅ | 状态图、Reducer/Checkpoint、人工审批中断、Send 并行、子图与多专家客服 |
| 11 | [微调](11_finetune/) | ⏳ | LoRA / SFT 与前后对比 |
| 12 | [服务化](12_fastapi_service/) | 🚧 | FastAPI 校验、中间件追踪、SSE/WebSocket、ORM 与电商商品管理综合案例 |

> 进度按「模块」记，不按目录数记：不少子目录还是骨架（只有规划、无脚本），这是学习过程的真实状态，不是交付清单。

## 目录

```
01_python_core/      ...
12_fastapi_service/
```

每个模块的说明在各自的 `README.md`。公共代码在 [`../common/`](../common/)：密钥加载与模型客户端；引用方式见 [`../common/README.md`](../common/README.md)。

## 约定

- 模块用 `01_`~`12_` 编号（学习顺序），模块内子目录同样用 `01_`、`02_`。
- 密钥只放仓库根的 `.env`，脚本里一律 `from common.config import ...`，不在模块内复制 `global_var.py`。
- 注释写「为什么」，不写「是什么」；未实测的数字写「待测」，不填估算值。
