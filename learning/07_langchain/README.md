# 07 · LangChain

> 状态：✅ 已完成（精简重构版） ｜ 前置：06_prompt_engineering

## 这个模块解决什么问题

将前序手写的大模型调用、解析、切分、检索与记忆管理统一迁移到 LangChain 0.3 框架体系下，并弄清核心工程问题：**LangChain 替我们封装了什么？哪些抽象提高了效率，哪些场景反而更隐蔽、需要显式控制？**

**★ 重点、踩坑与工程取舍主要写在对应脚本注释里**，本文档只做导航、对比与验收总结。

## 知识点

- [x] LangChain 核心抽象：Model I/O、Prompt、OutputParser、Document/Splitter、Retriever、Memory、LCEL
- [x] 三种 Message（System / Human / AI）与 `invoke` / `stream` / `batch` 统一接口
- [x] `PromptTemplate`（`partial_variables`、JSON `{{}}` 双花括号转义）、`ChatPromptTemplate`、`load_prompt`
- [x] 五类 `OutputParser`：列表、枚举、日期（注入 `today` 防相对时间幻觉）、JSON 与 Pydantic v2 强类型校验
- [x] `PyPDFLoader` 与 `RecursiveCharacterTextSplitter`（`add_start_index=True` 元数据溯源）
- [x] 检索器：`BM25` + `FAISS` 混合检索（`EnsembleRetriever` RRF 融合）、`MultiQueryRetriever` 多视角改写
- [x] Memory 策略对照：`Buffer` / `Window(k)` / `trim_messages` 预算裁剪 / 滚动摘要压缩
- [x] LCEL `|` 管道串联、`RunnablePassthrough`、`RunnableLambda` 与极简 RAG 链

## 手写 RAG（`05_rag`）vs LangChain LCEL 对比

| 维度 | 手写 RAG（`learning/05_rag`） | LangChain LCEL（`learning/07_langchain`） |
|---|---|---|
| 代码量与组装速度 | 需手写相似度排序、上下文拼接与循环重试 | `\|` 管道符串联检索、Prompt、模型与 Parser，核心链约 20~30 行 |
| 生态复用 | 切换向量库/切分器需自行改写适配器 | `Retriever` / `Embeddings` / `Splitter` 接口统一，一键替换组件 |
| 可调试性 | 每一步输入输出变量直观可见，排查零门槛 | 嵌套 Runnable 报错堆栈较深，建议拆分支或插入 `RunnableLambda` 探针 |
| 工程建议 | 简单定型链路或对首字/性能要求极高时优先手写 | 多路召回、原型迭代、接入 LangGraph 状态图时优先使用 |

## 目录

| 子目录 | 文件 | 覆盖 |
|---|---|---|
| `01_model_io/` | `01_messages_and_invoke.py` | 三类 Message、`invoke` / `stream` / `batch` |
| `01_model_io/` | `02_prompt_templates.py` + `simple_prompt.{yaml,json}` | `PromptTemplate`、`ChatPromptTemplate` 与外部模板加载 |
| `02_output_parser/` | `01_builtin_parsers.py` | `List` / `Enum` / `Datetime` 三种内置解析器（支持 `--mock`） |
| `02_output_parser/` | `02_structured_pydantic_parser.py` | `JsonOutputParser` vs `PydanticOutputParser`（Pydantic v2，`--mock`） |
| `03_document_loader/` | `pdf_loader_and_splitter.py` | `PyPDFLoader` 与 `RecursiveCharacterTextSplitter` |
| `04_retriever/` | `01_hybrid_ensemble_retriever.py` | `BM25` + `FAISS` 混合检索（支持 `--mock` 离线哈希嵌入） |
| `04_retriever/` | `02_multi_query_rag.py` | `MultiQueryRetriever` 多查询改写与来源追踪 RAG |
| `05_memory/` | `01_memory_strategies.py` | `Buffer` / `Window` / `trim_messages` 三种上下文裁剪策略 |
| `05_memory/` | `02_summary_memory.py` | `ChatMessageHistory` 超阈值触发摘要压缩（支持 `--mock`） |
| `06_lcel/` | `01_lcel_pydantic_chain.py` | `RunnablePassthrough` + Pydantic v2 LCEL 语义解析链（`--mock`） |
| `06_lcel/` | `02_lcel_rag_chain.py` | LCEL 极简 RAG 链与 `Document` 文本格式化（`--mock`） |

## 怎么跑

```powershell
cd D:\PythonProject\llm-app-dev-journey

# 1) 离线运行（无需 API 密钥或下载外部权重）
python learning\07_langchain\01_model_io\02_prompt_templates.py
python learning\07_langchain\02_output_parser\01_builtin_parsers.py --mock
python learning\07_langchain\02_output_parser\02_structured_pydantic_parser.py --mock
python learning\07_langchain\03_document_loader\pdf_loader_and_splitter.py
python learning\07_langchain\04_retriever\01_hybrid_ensemble_retriever.py --mock
python learning\07_langchain\05_memory\01_memory_strategies.py
python learning\07_langchain\05_memory\02_summary_memory.py --mock
python learning\07_langchain\06_lcel\01_lcel_pydantic_chain.py --mock
python learning\07_langchain\06_lcel\02_lcel_rag_chain.py --mock

# 2) 在线模型链路（需在 .env 配好 VOLC_API_KEY）
python learning\07_langchain\01_model_io\01_messages_and_invoke.py
python learning\07_langchain\04_retriever\02_multi_query_rag.py
```

## 验收标准（能脱稿讲清）

1. LangChain 的 `Chain` 和 `Runnable` 是什么关系？`|` 运算符在底层做了什么？
2. `PromptTemplate` 和 `ChatPromptTemplate` 各自适用场景，以及字面量 JSON 为什么要写 `{{}}`？
3. `PydanticOutputParser` 比直接 `json.loads` 多提供了哪些能力？相对时间解析为什么必须注入当前日期？
4. `BM25 + FAISS` 混合检索与 `MultiQueryRetriever` 各自解决什么痛点，代价是什么？
5. `Buffer` / `Window` / `trim_messages` / `Summary` 四种记忆策略各自的优缺点与适用对话形态。
6. 手写 RAG（`05_rag`）与 LangChain LCEL 版在代码量、可控性与排查调试成本上的核心差异。

## 我的改造 / 踩坑

- **全面升级 LangChain 0.3 + Pydantic v2**：统一迁移至 `langchain_core` / `langchain_text_splitters` 与 Pydantic v2 原生 `BaseModel`，移除旧版 `pydantic_v1` 兼容补丁与手写 `model_json_schema` monkey-patch。
- **消除常见集成坑**：
  - `02_summary_memory.py` 在回写摘要时显式提取 `summary_msg.content` 字符串，避免将 `AIMessage` 对象序列化 repr 污染上下文；
  - `06_lcel/02_lcel_rag_chain.py` 对检索结果接入 `RunnableLambda(format_docs)` 抽取正文，避免把包含大量元数据噪音的 `list[Document]` repr 直接送入 Prompt；
  - `04_retriever/02_multi_query_rag.py` 修正 `add_start_index=True` 与 `source_documents` 元数据字段追踪。
- **离线可验证与统一客户端**：所有在线调用统一走 `common.llm.chat_model()`；内置 `HashEmbeddings` 与 `RunnableLambda` 模拟分支（`--mock`），保证无外网权重和无 API 密钥环境下也能验证全流程链路。
