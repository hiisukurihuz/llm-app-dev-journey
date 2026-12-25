# 05 · RAG 检索增强生成

> 状态：✅ 已完成（精简重构版） ｜ 前置：04_llm_basics

## 这个模块解决什么问题

让模型基于私有资料回答问题：PDF 文本解析与句子级重叠分块 → 文本向量化与余弦检索 → ChromaDB 增删改查 → CrossEncoder 精排与带引用出处约束生成，并补齐核心边界的离线单元测试。

**★ 重点、踩坑与工程取舍主要写在对应脚本注释里**，本文档只做导航与验收总结。

## 知识点

- [x] RAG 核心对比：全量上下文 vs 向量检索生成（[native_rag.py](01_naive_rag/native_rag.py)）
- [x] PDF 文本抽取（`pdfminer`）、页眉短行过滤、英文行末连字符拼接、段落合并
- [x] 分块策略：中英文双语分句、前向重叠（`overlap`）、超长单句滑窗兜底
- [x] Embedding 与相似度：余弦相似度计算、SDK 响应兼容与离线哈希向量测试替身
- [x] ChromaDB 集合全生命周期：兼容 `0.4+/1.x` 与 `0.3.x` 客户端初始化、增/查/改/删
- [x] 两阶段检索：Bi-Encoder 粗排召回 + `CrossEncoder` 交叉精排
- [x] 防幻觉机制：强制 `[n]` 引用编号 Prompt 与引用越界校验（`verify_citations`）
- [x] 离线单元测试：分块边界、ChromaDB 召回命中、引用校验
- [ ] Multi-Query / RAG Fusion
- [ ] 批量评测集（Recall@K、忠实度与延迟基准）

## 目录

| 子目录 | 文件 | 覆盖 |
|---|---|---|
| `01_naive_rag/` | `native_rag.py` | 全量上下文 vs RAG 检索对照（需配置 `.env`） |
| `02_pdf_parse_chunk/` | `pdf_chunker.py` | PDF 抽取、行末连字符拼接、中英文句子级重叠分块 |
| `03_vectordb/` | `01_embedding_similarity.py` | 火山文本向量化、余弦相似度排序（支持 `--mock`） |
| `03_vectordb/` | `02_chromadb_crud.py` | ChromaDB 增删改查封装（支持 `--mock` / `--interactive`） |
| `04_rerank/` | `rag_with_rerank.py` | 完整链路：分块 → 粗排 → CrossEncoder 精排 → 引用校验生成 |
| `data/` | `README.md` | 示例语料放置规范（PDF 不入库） |
| `tests/` | `test_rag_pipeline.py` | 3 项核心离线单元测试（分块、召回命中、引用越界拦截） |

## 怎么跑

```powershell
# 1) 离线运行 PDF 分块、向量排序与 ChromaDB CRUD（无需 API 密钥）
python learning\05_rag\02_pdf_parse_chunk\pdf_chunker.py
python learning\05_rag\03_vectordb\01_embedding_similarity.py --mock
python learning\05_rag\03_vectordb\02_chromadb_crud.py --mock

# 2) 运行离线单元测试（验证分块边界、ChromaDB 召回、引用校验）
python -m unittest discover -s learning\05_rag\tests -v

# 3) 在线完整链路（需 .env 配好 DEEPSEEK_API_KEY / VOLC_API_KEY）
python learning\05_rag\01_naive_rag\native_rag.py
python learning\05_rag\04_rerank\rag_with_rerank.py
```

## 验收标准

1. 完整链路六步：解析 → 分块 → 向量化 → 入库 → 检索 → 生成，每步的输入输出是什么。
2. `chunk_size` 和 `overlap` 怎么定？小了会怎样、大了会怎样？为什么优先按句子边界切分？
3. 为什么要两阶段检索（向量粗排 + `CrossEncoder` 精排）？二者在精度与耗时上的权衡是什么？
4. 检索不准时的工程排查顺序是什么（解析噪声 → 分块边界 → Embedding 一致性 → TopK/重排 → Prompt）？
5. 怎么抑制模型幻觉？"答案必须带出处"在 Prompt 与后处理校验侧如何配合落地？

## 我的改造 / 踩坑

- **中英文双语分句与兜底切分**：`pdf_chunker.py` 使用正则覆盖中文（`。！？；`）与英文（`.!?`）句末边界，避免依赖 `nltk` 在线下载 `punkt_tab` 及对中文长段无法切分的问题；对超长无标点单句补充滑窗截断，保证每块长度严格不超过 `chunk_size`。
- **ChromaDB 跨版本兼容与模型一致性**：`02_chromadb_crud.py` 封装 `create_chroma_client` 兼容新旧版本客户端 API，并将自定义 Embedding 适配器 `__call__` 参数名统一命名为 `input`（`chromadb 0.5+/1.x` 会校验参数签名）。入库与检索必须使用相同 Embedding 模型与 `hnsw:space: cosine` 度量。
- **模块化复用与离线可测性**：`04_rerank/rag_with_rerank.py` 直接复用 `pdf_chunker.py` 与 `VectorStore`，消除重复封装；通过 `--mock` 确定性哈希向量让 ChromaDB CRUD 与单元测试可脱离外部密钥独立运行。
- **成本与幂等控制**：所有 API 调用收进 `main()` + `if __name__ == "__main__":` 守卫防止 `import` 触发计费；示例向量库默认走内存模式，不向仓库提交运行期持久化文件。
