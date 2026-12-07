# ITS 智能客服系统 —— 知识库查询实战

**主题**:  从检索到生成 —— 构建高精度 RAG 问答系统

**时长**: 1 天  

**讲师**：张鹏

**版本**：v2.0 



## 1、任务目标

**理论知识：**

1. 深入理解 **混合检索 (Hybrid Search)** 策略,解决单一向量检索的痛点。

2. 掌握 **Prompt Engineering (提示词工程)** 在 RAG 中的应用。

3. 理解 **重排序 (Re-ranking)** 的核心作用。



**动手实战**: 基于 Python + LangChain + HuggingFace 实现"检索 + 生成"的完整闭环。

1. 实现对知识库文件标题基于 Jieba 分词与字符匹配的**粗排算法**。

2. 实现基于向量余弦相似度的**精排算法**。

3. 编写 **Prompt 模板**,实现上下文注入与防幻觉控制。

4. 开发 `/query` 接口,完成端到端的问答测试。



## 2、核心概念扫盲 

### 2.1 混合检索 (Hybrid Search)

#### 1. 什么是混合检索？

在前面,我们学习了向量检索(Embedding)概念。它很强,能懂"苹果"和"红富士"是一个东西。但是,它也有弱点：

单一的向量检索虽然能理解语义,但存在两个问题：

- **关键词丢失**：用户提问含具体术语（如"U盘启动"）,但向量空间中未充分捕捉。
- **长尾覆盖弱**：冷门文档因训练数据少,Embedding 表示不准确。

混合检索 = **关键词/标题召回（广度） + 向量语义排序（精度）**,兼顾召回率与准确率。



#### 2. 为什么要用混合检索？

单纯依赖向量检索,经常会遇到"答非所问"的情况,特别是当用户的问题非常具体（如涉及型号、错误码、专有名词）时。单纯依赖关键词检索,又无法理解用户的自然语言描述（如"电脑总是死机"）。

混合检索结合了两者的优点：**既懂语义,又懂关键词**。



#### 3. 如何实现？

通常的流程是：

1. **多路召回**：同时发起向量检索和关键词检索,分别拿到一批候选文档。

2. **去重合并**：把两边的结果放在一起,去掉重复的。

3. **综合排序**：使用统一的标准对所有结果重新打分。

我们的流程是：

1. **第一路**：Chroma 向量库直接检索 chunk（语义粒度细）
2. **第二路**：基于原始 `.md` 文件**标题**做关键词+分词粗筛 → 再用 Embedding 精排（文档粒度全）
3. 最终将两路结果**合并去重 + 统一重排序**,取 Top-K 返回



**为什么标题很重要？**

联想知识库的标题高度概括（如"电脑蓝屏怎么办"）,天然包含核心意图。利用标题做初筛,可快速过滤无关文档,提升整体效率。



### 2.2 提示词工程（Prompt） 

#### 1. 什么是 Prompt Engineering

大模型 (LLM) 就像一个非常有才华但需要明确指令的实习生。**Prompt (提示词)** 就是你发给实习生的工作派单。

**Prompt Engineering** 就是研究"怎么说话",才能让大模型输出我们想要的结果。



#### 2. 为什么要用它？

在 RAG 系统中,我们不仅仅是把文档丢给模型,还需要约束它的行为：


**明确指令防幻觉**: 明确告诉它"只能用我给你的资料,不要自己瞎编"。

**格式控制**: 要求它输出特定的格式（如禁止使用 `[描述](url)`,改为纯 URL 换行展示,适配前端渲染

**风格统一**: 要求它用"专业的客服语气"回答。



**为什么不用 LangChain 的默认 Prompt？**

默认模板过于通用,无法满足企业级需求（如图片处理、品牌脱敏、格式统一）,自定义 Prompt 是 RAG 效果调优的核心手段。



#### 3. 好的 Prompt 长什么样？

一个标准的  Prompt 通常包含：

**角色设定**: "你是一个专业的技术支持..."

**上下文 (Context)**: "这是我查到的资料：..."

**约束条件**: "如果资料里没有,就说不知道..."

**用户问题**: "用户问：...



### 2.3 重排序（Re-ranking）

#### 1. 什么是重排序？

初步检索可能返回 50 个候选,但只有前 3~5 个真正相关,Re-ranking 就是在初筛结果上,用更精细的模型或规则**重新打分排序**。



#### 2. 为什么要进行重排序？

**向量检索存在"语义漂移"问题**

单纯依赖 embedding 相似度时,可能召回语义相近但**事实不相关**的内容（例如"蓝屏" vs "黑屏"）,尤其在知识条目短、关键词稀疏时更明显。

**单一检索路径覆盖不全**

- 向量检索擅长语义匹配,但对**标题、关键词等显式信息不敏感**
- 纯文本关键词匹配能抓住关键术语,但**无法理解同义表达**（如"开机失败" vs "无法启动"）
  → 任一路径单独使用都会漏掉部分高质量结果



 **提升 Top-K 结果质量**

RAG 系统通常只将 Top 3~5 的 chunk 输入大模型生成答案。若这些 chunk 包含噪声或次相关信息,会直接导致**答案错误或幻觉**

重排序通过多路信号融合,确保送入生成模型的是**最相关、最完整、最可靠**的知识片段



**混合检索策略落地** 

重排序是融合"向量检索 + 标题关键词匹配"等多路召回结果的关键环节,实现**1+1 > 2**的效果。

重排序不是可选项,而是高精度问答系统的必要环节**——它把"找得到"升级为"找得准"



#### 3. 重排序如何使用？

**向量检索 (Route 1)：**
 Chroma 向量库直接检索 chunk（语义粒度细,适合内容匹配）

**标题匹配 (Route 2)：**

1. 扫描所有 `.md` 文件标题（来自 `./data/crawl/`）
2. **粗排**：计算问题与标题的 Jieba 分词重合度 + 字符重合度,取 Top 50 标题
3. **精排**：对粗排 Top 5 的标题,计算其向量与问题向量的余弦相似度
4. 读取精排 Top 5 对应的完整文件内容（作为高置信度候选）

**合并去重：**

- 将 Route 1（向量 chunk）和 Route 2（整篇文档）的结果合并
- 基于 `(source路径, 内容前100字)` 去重,避免重复输入

**最终排序：**

- 对合并后的所有候选文档,统一使用**高精度 embedding 模型**重新计算与问题的相似度
- 返回最终 Top 2 结果,供生成模块使用

> 该策略兼顾**召回广度**（多路检索）与**排序精度**（重排序）,显著提升问答准确率,尤其在短文档、专业术语场景下效果突出。



## 3、项目环境与结构（续）

本节延续第三章的架构,新增模块如下：

```python
knowledge/
├── api/
│   ├── __init__.py   
│   ├── main.py       #	FastAPI 应用入口
│   └── routers.py    # ← 新增 /query 接口

├── services/         
│   ├── __init__.py   
│   ├── retrieval_service.py    # ← 新增：实现混合检索与重排序
│   └── ingestion/    
│       ├── __init__.py  
│       ├── ingestion_processor.py  #  文档摄入处理器
│       └── query_service.py      # ← 新增：实现 Prompt 构造与 LLM 调用

├── schemas/            # 数据模型定义
│   ├── __init__.py   
│   └── schema.py       # QueryRequest, QueryResponse, UploadResponse

├── utils/            
│   ├── __init__.py				
│   └── markdown_utils.py           #	MD元数据提取工具(collect_md_metadata)

├── repositories/     
│   ├── __init__.py   
│   └── vector_store_repository.py #	向量数据库操作封装

├── config/           
│   ├── __init__.py 			
│   └── settings.py 	#	新增 TOP_ROUGH, TOP_FINAL 配置

└── data/             
    └── crawl/        # MD文件存放目录
```

- **`retrieval_service.py`**：负责"找资料",融合向量检索与标题匹配
- **`query_service.py`**：负责"答问题",构造安全 Prompt 并调用 LLM
- **`/query` 接口**：对外提供问答服务,输入问题,输出答案



## 4、构建查询流水线

构建搜索服务的过程,就像**组装一条流水线**,数据从用户问题流入,经过层层筛选和加工,最终流出为完美的答案。

我们将分为三个阶段来实现：

1. **检索服务 (Retrieval Service)**：负责"找",从海量数据中捞出最相关的几条。
2. **问答服务 (Query Service)**：负责"答",结合找到的资料生成回复。
3.  **接口层 (Presentation)**：负责"接",暴露 API 供前端调用。



### 4.1 检索服务 (Retrieval Service)

#### 1. 目标

实现一个智能检索器,能够根据用户的问题,从 ChromaDB 和本地 Markdown 文件中,精准地找出最相关的文档片段。



#### 2. 需求分析

**1. 如何平衡速度与精度？**

- 先用**标题粗排**快速缩小范围（从 1000+ 文档 → 50 个）
- 再用**向量精排**提升相关性（50 → 5）

**2. 为何要两路召回？**

- **向量路**：擅长语义匹配（"开不了机" ≈ "无法启动"）
- **标题路**：擅长关键词命中（"U盘安装Win7" → 精准匹配标题）
- 两者互补,避免漏检

**3. 如何防止重复？**

- 使用 `(title, content[:100])` 作为去重 key
- 确保同一知识不被多次返回

#### 3. 实现流程

当用户提问时,`RetrievalService.retrieval()` 按以下步骤执行：

**1. 第一路：向量库检索**

- 调用 `VectorStoreRepository.search_similarity_search(question)`
- 返回 top-5 个语义最相近的 **chunk**

**2. 第二路：标题匹配召回**

- 调用 `MarkdownUtils.collect_md_metadata(settings.CRAWL_OUTPUT_DIR)` 收集所有MD文件元数据
- 进行 **粗排（Jieba + 字符匹配）** → top-50
- 对粗排结果进行 **精排（Embedding 语义打分）** → top-5
- 读取这 5 个标题对应的完整文档内容,转为 `Document` 对象

**3. 合并与去重**

- 将两路结果合并为候选集（标题路径在前,确保带精排分数的版本优先）
- 基于 `(title, content[:100])` 去重

**4. 统一重排序**

- 对所有候选计算与问题的 **余弦相似度**
- 结合精排分数(主信号*0.7)和内容相似度(辅助信号*0.3)
- 按分数降序,返回 top-2（如 2 条）



> 该设计兼顾**语义泛化能力**与**关键词精确匹配**,显著提升实际问答准确率。



#### 4. 代码实现

**模块位置**: `services/retrieval_service.py`

```python
"""
检索服务模块 (Retrieval Service)
==========================================
本模块实现了一个「多阶段排序检索」 pipeline，核心思想是：
    粗排（廉价信号，快速缩小范围）→ 精排（语义信号，精选候选）→ 重排（综合信号，最终排序）

检索流程总览：
    用户提问
      ├─ 第一路：向量检索（Chroma 语义搜索）→ top-5 文档
      └─ 第二路：标题匹配
           ├─ 粗排 rough_ranking：jieba 分词 + 字符匹配 → top-50 标题
           ├─ 精排 fine_ranking：embedding 标题相似度 → top-5 标题
           └─ 读取这 5 个标题对应的文档内容
      ↓
    合并两路 → 去重
      ↓
    重排序 _reranking：精排分数为主 + 内容相似度为辅 → 最终 top-2
"""

import logging
from typing import List, Dict, Any
import re
import jieba
from langchain_core.documents import Document
from sklearn.metrics.pairwise import cosine_similarity

from config.settings import settings
from utils.markdown_utils import MarkdownUtils
from repositories.vector_store_repository import VectorStoreRepository
from services.ingestion.ingestion_processor import IngestionProcessor

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RetrievalService:
    """
    检索服务类
    职责：接收用户问题，通过多阶段排序返回最相关的文档列表
    """

    def __init__(self):
        # 向量数据库（负责 embedding 和 Chroma 检索）
        self.chroma_vector = VectorStoreRepository()
        # 文档切器（用于长文档的分块处理）
        self.splitter = IngestionProcessor()

    # ========================================================================
    #  第一层：粗排（Rough Ranking）
    #  目的：用廉价的关键词匹配，从 700+ 标题中快速筛出 top-50
    # ========================================================================
    def rough_ranking(self, user_query: str, mds_metadata: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        粗排：基于 jieba 分词的关键词匹配打分
        公式：roughing_score = word_score * 0.7 + char_score * 0.3
              - char_score：用户 query 有多少「字符」在标题中命中（字符级 Recall）
              - word_score：用户 query 有多少「词语」在标题中命中（词级 Recall）
              - 侧重词级匹配（0.7），字符级作为补充（0.3）
        Args:
            user_query:     用户的问题
            mds_metadata:   所有 md 文件的元数据列表 [{'title': ..., 'path': ...}, ...]
        Returns:
            粗排后 top-50 的元数据列表（每个元素新增了 'roughing_score' 字段）
        """
        if not user_query:
            return []

        WORD_WEIGHT = 0.7  # 词级匹配权重（字符级权重 = 1 - 0.7 = 0.3）

        for md_metadata in mds_metadata:
            title = md_metadata['title']
            if not title or not title.strip():
                continue

            # --- 字符级 Recall：query 中有多少「不重复字符」出现在标题中 ---
            # 例：query="开机无反应" → {'开','机','无','反','应'}
            #     title="开机之后无任何反应怎么办" → 命中 5/5 = 1.0
            query_chars = set(user_query)
            title_chars = set(title)
            char_score = len(query_chars & title_chars) / len(query_chars)

            # --- 词级 Recall：query 经 jieba 切词后有多少「词」出现在标题中 ---
            # 例：query="我的电脑开机没有任何反应" → ['我','的','电脑','开机','没有','任何','反应']
            #     title="开机之后无任何反应怎么办？" → 命中 '开机','反应' = 2/7 ≈ 0.286
            query_words = set(jieba.lcut(user_query))
            title_words = set(jieba.lcut(title))
            word_score = len(query_words & title_words) / len(query_words)

            # --- 加权求和 ---
            roughing_score = word_score * WORD_WEIGHT + char_score * (1 - WORD_WEIGHT)
            md_metadata['roughing_score'] = float(roughing_score)

        # 按粗排分数降序排列，取 top-50
        return sorted(mds_metadata, key=lambda x: x['roughing_score'], reverse=True)[:50]

    # ========================================================================
    #  第二层：精排（Fine Ranking）
    #  目的：用 embedding 语义相似度，从 top-50 中精选 top-5
    # ========================================================================
    def fine_ranking(self, rough_mds_metadata: List[Dict[str, Any]], user_query: str) -> List[Dict[str, Any]]:
        """
        精排：用 embedding 模型计算 query 与每个标题的余弦相似度，结合粗排分数得到综合分
        公式：fine_score = roughing_score * 0.3 + title_sim * 0.7
              - 粗排分数保留 30% 权重（关键词匹配信号）
              - 标题语义相似度占 70% 权重（语义信号）
        Args:
            rough_mds_metadata: 粗排后的 top-50 元数据
            user_query:         用户的问题
        Returns:
            精排后 top-5 的元数据列表（每个元素新增了 'sim_score' 和 'fine_score' 字段）
        """
        if not rough_mds_metadata:
            return []

        # 1. 将用户问题转为向量
        query_embedding = self.chroma_vector.embedding_query(user_query)

        # 2. 将粗排后的所有标题转为向量
        titles = [md['title'] for md in rough_mds_metadata]
        title_embeddings = self.chroma_vector.embedding_documents(titles)

        # 3. 计算 query 向量与每个标题向量的余弦相似度
        similarity = cosine_similarity([query_embedding], title_embeddings).flatten()

        # 4. 计算综合分数
        ROUGH_WEIGHT = 0.3   # 粗排分数权重
        SIM_WEIGHT = 0.7     # 语义相似度权重

        for index, md_metadata in enumerate(rough_mds_metadata):
            sim = max(similarity[index], 0)  # 负值截断为 0
            roughing_score = md_metadata['roughing_score']
            fine_score = roughing_score * ROUGH_WEIGHT + sim * SIM_WEIGHT

            md_metadata['sim_score'] = float(sim)           # 标题语义相似度
            md_metadata['fine_score'] = float(fine_score)    # 精排综合分

        # 5. 按精排分数降序排列，取 top-5
        return sorted(rough_mds_metadata, key=lambda x: x['fine_score'], reverse=True)[:5]

    # ========================================================================
    #  检索主流程
    # ========================================================================
    def retrieval(self, user_question: str) -> List[Document]:
        """
        检索主入口：双路召回 → 合并去重 → 重排序
        Args:
            user_question: 用户输入的问题
        Returns:
            排序后的 top-2 文档列表
        """
        # ---- 第一路：向量语义检索 ----
        based_vector_candidates = self._search_based_vector(user_question)

        # ---- 第二路：标题关键词匹配检索（含粗排+精排） ----
        based_title_candidates = self._search_based_title(user_question)

        # ---- 合并两路（标题路径在前，确保带精排分数的版本优先通过去重） ----
        total_candidates = based_title_candidates + based_vector_candidates

        # ---- 去重 ----
        unique_candidates = self._deduplicate(total_candidates)

        # ---- 重排序 ----
        top_documents = self._reranking(unique_candidates, user_question)
        return top_documents

    # ========================================================================
    #  第一路：向量语义检索
    # ========================================================================
    def _search_based_vector(self, user_question: str) -> List[Document]:
        """
        基于 Chroma 向量数据库的语义相似度检索
        将用户问题 embedding 后，在向量空间中找最近的 top-5 文档块
        """
        documents_with_score = self.chroma_vector.search_similarity_search(user_question)
        # 只需要 Document 对象，不需要向量数据库返回的 L2 距离分数
        return [document for document, score in documents_with_score]

    # ========================================================================
    #  第二路：标题关键词匹配检索（粗排 → 精排 → 读取文档内容）
    # ========================================================================
    def _search_based_title(self, user_query: str) -> List[Document]:
        """
        基于标题匹配的检索流程：
        1. 收集所有 md 文件的标题元数据
        2. 粗排：jieba 关键词匹配 → top-50
        3. 精排：embedding 语义相似度 → top-5
        4. 读取 top-5 标题对应的文档内容，构建 Document 对象
        """
        # 1. 扫描目录，收集所有 md 文件的 title 和 path
        mds_metadata = MarkdownUtils.collect_md_metadata(settings.CRAWL_OUTPUT_DIR)

        # 2. 粗排 → 精排
        rough_mds_metadata = self.rough_ranking(user_query, mds_metadata)
        fine_mds_metadata = self.fine_ranking(rough_mds_metadata, user_query)

        # 3. 读取精排 top-5 对应的文档内容
        candidates = []
        for fine_md in fine_mds_metadata:
            try:
                with open(fine_md['path'], 'r', encoding='utf-8') as f:
                    content = f.read().strip()
                    if len(content) < 3000:
                        # ---- 小文件：整篇作为一个 Document ----
                        doc = Document(
                            page_content=content,
                            metadata={
                                'path': fine_md['path'],
                                'title': fine_md['title'],
                                # 将精排阶段的分数透传到 Document 中，供重排使用
                                'roughing_score': float(fine_md.get('roughing_score', 0)),
                                'sim_score': float(fine_md.get('sim_score', 0)),
                                'fine_score': float(fine_md.get('fine_score', 0)),
                            }
                        )
                        candidates.append(doc)
                    else:
                        # ---- 大文件：切块后只取最相关的 top-3 块 ----
                        long_docs = self._deal_long_title_content(content, fine_md, user_query)
                        candidates.extend(long_docs)
            except Exception as e:
                logger.error(f"打开文件失败: {e}")
                return []
        return candidates

    # ========================================================================
    #  去重
    # ========================================================================
    def _deduplicate(self, total_candidates: List[Document]) -> List[Document]:
        """
        对合并后的文档列表去重
        去重 key = (标题, 文档内容前 100 字符)
        同一文档同时出现在两路时，保留先出现的（标题路径的版本，带精排分数）
        """
        if not total_candidates:
            return []

        seen = set()
        unique = []
        for doc in total_candidates:
            # 【修复】清除前缀后做空白规范化，一行搞定
            clear_content = re.sub(r'\s+', ' ', re.sub(r'^文档来源:[^#]*', '', doc.page_content)).strip()
            key = (doc.metadata['title'], clear_content[:100])
            if key not in seen:
                seen.add(key)
                unique.append(doc)
        return unique

    # ========================================================================
    #  第三层：重排序（Re-ranking）
    #  目的：以精排分数为主信号，内容相似度为辅信号，对合并后的候选做最终排序
    # ========================================================================
    def _reranking(self, unique_candidates: List[Document], user_question: str) -> List[Document]:
        """
        重排序：精排分数 * 0.7 + 内容相似度 * 0.3
        - 标题路径的文档：直接使用精排阶段算好的 fine_score
        - 向量路径的文档：没有精排分数，补算一个（关键词匹配 * 0.3 + 标题语义 * 0.7）
        - 所有文档统一用「内容相似度」作为辅助信号
        设计原则：每一层在前一层的基础上叠加，而不是替换
        """
        if not unique_candidates:
            return []

        # 1. 计算每个候选文档的「内容相似度」（query embedding vs content embedding）
        query_embedding = self.chroma_vector.embedding_query(user_question)
        contents = [doc.page_content for doc in unique_candidates]
        content_embeddings = self.chroma_vector.embedding_documents(contents)
        content_sim = cosine_similarity([query_embedding], content_embeddings).flatten()

        # 2. 对每个候选文档计算最终分数
        score_doc = []
        for i, doc in enumerate(unique_candidates):
            if 'fine_score' in doc.metadata:
                # ---- 标题路径：已有精排分数，直接复用 ----
                fine_score = doc.metadata['fine_score']
            else:
                # ---- 向量路径：补算精排级别的分数 ----
                title = doc.metadata.get('title', '')
                # 标题语义相似度
                title_emb = self.chroma_vector.embedding_documents([title])
                title_sim = cosine_similarity([query_embedding], title_emb).flatten()[0]
                # 关键词匹配分（jieba 词级 Recall）
                query_words = set(jieba.lcut(user_question))
                title_words = set(jieba.lcut(title))
                roughing = len(query_words & title_words) / len(query_words) if query_words else 0
                # 补算的 fine_score，公式与精排阶段一致
                fine_score = roughing * 0.3 + float(title_sim) * 0.7

            # 最终分数 = 精排分数(主信号) * 0.7 + 内容相似度(辅助信号) * 0.3
            final = fine_score * 0.7 + float(content_sim[i]) * 0.3
            score_doc.append((doc, final))

        # 3. 按最终分数降序排列，取 top-2
        sorted_docs = sorted(score_doc, key=lambda x: x[1], reverse=True)
        return [doc for doc, _ in sorted_docs[:2]]


    # ========================================================================
    #  长文档处理：切块 → 选最相关的 top-3
    # ========================================================================
    def _deal_long_title_content(
        self, content: str, fine_md_metadata: Dict[str, Any], user_query: str
    ) -> List[Document]:
        """
        处理精排选中的大文件（>= 3000 字符）
        流程：切分 → 标题注入 → 计算每个块与 query 的相似度 → 取 top-3
        目的：大文件整篇传入噪音太多，只取最相关的几个块
        """
        # 1. 用文档切器将长文本切分成多个 chunk
        chunks = self.splitter.document_spliter.split_text(content)

        # 2. 给每个 chunk 注入标题（保留上下文背景）
        title = fine_md_metadata['title']
        injected_chunks = [f"文档来源:{title}\n{chunk}" for chunk in chunks]

        # 3. 计算 query 与每个 chunk 的余弦相似度
        query_embedding = self.chroma_vector.embedding_query(user_query)
        chunk_embeddings = self.chroma_vector.embedding_documents(injected_chunks)
        chunk_similarity = cosine_similarity([query_embedding], chunk_embeddings).flatten()

        # 4. 取相似度最高的 top-3 个 chunk
        top_indices = chunk_similarity.argsort()[-3:][::-1]

        # 5. 构建 Document 对象列表
        docs = []
        for chunk_index in top_indices:
            doc = Document(
                page_content=injected_chunks[chunk_index],
                metadata={
                    'path': fine_md_metadata['path'],
                    'title': title,
                    'roughing_score': float(fine_md_metadata.get('roughing_score', 0)),
                    'sim_score': float(fine_md_metadata.get('sim_score', 0)),
                    'fine_score': float(fine_md_metadata.get('fine_score', 0)),
                    'chunk_index': int(chunk_index),
                    'chunk_similarity': float(chunk_similarity[chunk_index]),
                }
            )
            docs.append(doc)
        return docs
```



### 4.2 问答服务 (Query Service)

#### 1. 目标

基于检索结果,生成准确、安全、格式规范的回答,也即将检索到的"死"资料,转化为"活"的回答。

#### 2. 需求分析

**1. 如何防止幻觉？**

- 明确指令："不能基于资料中未提及的信息"
- 设置兜底话术："资料中未提及相关信息"

**2. 如何处理图片？**

- 原始 Markdown 图片语法 `![描述](url)` 不适合直接展示
- 后处理替换为纯 URL,每张图独占一行,便于前端解析

**3. 为何设置 temperature=0？**

- 技术支持场景要求**确定性输出**,避免随机性导致答案不一致



#### 3. 实现流程

**1.判空**：如果检索结果为空,直接返回"未找到相关资料"。

**2.拼接上下文**：`context = doc1 + "\n" + doc2 ...`

**3.填充 Prompt**：将 `context` 和 `user_question` 填入模板。

**4.调用 LLM**：使用 `ChatOpenAI.invoke()` 获取回复。

**5.后处理**：正则匹配清洗Markdown 图片语法 ,转为纯 URL



#### 4. 代码实现

**模块位置**: `services/ingestion/query_service.py`

```python
from typing import List
from langchain_core.documents import  Document
from config.settings import settings
from langchain_openai import ChatOpenAI


class QueryService:
    def __init__(self):
        self.llm = ChatOpenAI(model_name=settings.LLM_MODEL, openai_api_key=settings.LLM_API_KEY, openai_api_base=settings.LLM_BASE_URL,temperature=0)


    def generate_answer(self,user_question: str,retrival_context:List[Document]) -> str:
        if not retrival_context:
            return ("未检索到相关文档,无法提供回答")
        prompt = f"""
              你是一位经验丰富的高级技术支持专家,请根据下方【参考资料】回答【用户问题】，不能基于资料中未提及的信息。

              【参考资料】：```
               {retrival_context}
               ```

               【用户问题】：```
               {user_question}
               ```

               【回答要求】：
               1.基于事实: 只能基于提供的【参考资料】进行回答，严禁编造资料中未提及的信息,如果资料无法回答，请直接回答“未检索到相关文档,无法提供回答”。
               2.去特定化处理(重要):
                 - 除非用户问题中明确指明了产品特定型号/品牌,否则在回答过程中,请移除具体的产品型号/品牌名称,如("联想","K900")等
                 - 例如:将"联想手机设置"泛化为"手机设置";将"打开联想电脑管家"泛化为"打开系统管理软件"或"相关设置工具"
               3.结构清晰:
                 - 如果是操作步骤,请使用有序列表，如:1. 第一步 2. 第二步 3. 第三步
                 - 语言风格: 简洁明了,避免冗长,专业直接,避免寒暄与废话
               4.引用来源: 在回答问题的最后,请列出作为参考的[资料X]的编号,仅列出资料编号即可.
               【开始回答】:  
               """
        return self.llm.invoke(prompt).content

```

               【用户问题】：```
               {user_question}
               ```
    
               【回答要求】：
               1.基于事实: 只能基于提供的【参考资料】进行回答，严禁编造资料中未提及的信息,如果资料无法回答，请直接回答"未检索到相关文档,无法提供回答"。
               2.去特定化处理(重要):
                 - 除非用户问题中明确指明了产品特定型号/品牌,否则在回答过程中,请移除具体的产品型号/品牌名称,如("联想","K900")等
                 - 例如:将"联想手机设置"泛化为"手机设置";将"打开联想电脑管家"泛化为"打开系统管理软件"或"相关设置工具"
               3.结构清晰:
                 - 如果是操作步骤,请使用有序列表，如:1. 第一步 2. 第二步 3. 第三步
                 - 语言风格: 简洁明了,避免冗长,专业直接,避免寒暄与废话
               4.引用来源: 在回答问题的最后,请列出作为参考的[资料X]的编号,仅列出资料编号即可.
               【开始回答】:  
               """
        return self.llm.invoke(prompt).content
```

**Prompt设计要点说明**:

1. **角色设定**: "你是一位经验丰富的高级技术支持专家" - 建立专业形象
2. **防幻觉约束**: "只能基于提供的【参考资料】进行回答" - 严格限制知识边界
3. **去特定化**: 移除品牌/型号名称,使答案更具通用性
4. **结构化输出**: 要求使用有序列表,提升可读性
5. **引用来源**: 标注参考资料编号,增强可信度



### 4.3  Web 查询接口 (API Interface)

#### 1.目标

将检索与生成能力封装为 RESTful API,供前端调用。



#### 2.需求分析

**1.路径**: `POST /query`

**2.入参:** JSON 格式 `{"question": "..."}`

**3.出参**: JSON 格式 `{"answer": "...", "question": "..."}`



#### 3.实现流程

1.定义 Pydantic 模型 `QueryRequest` 和 `QueryResponse`。

```python
from pydantic import BaseModel


class UploadResponse(BaseModel):
    """
     文件上传的响应数据模型
    """
    status:str  # 响应状态
    message:str # 响应的消息内容
    file_name:str # 上传的文件名
    chunks_added:int # 上传文档切分之后的文档块数量


class QueryResponse(BaseModel):
    """
     查询的响应数据模型
    """
    question:str # 用户问题
    answer:str # 模型回答

class QueryRequest(BaseModel):
    """
     查询的请求数据模型
    """
    question:str # 用户问题
```


2.在 `routers.py` 中实例化 `RetrievalService` 和 `QueryService`。

3.编写路由函数,串联"检索"和"生成"两个步骤。

4.添加异常处理 (Try-Except)。



#### 4.代码实现

**模块位置**: `api/routers.py`



```python
import os.path
import logging
import shutil

import aiofiles

from config.settings import settings


logging.basicConfig(level=logging.DEBUG)
logger=logging.getLogger(__name__)
from fastapi import APIRouter,UploadFile,File,HTTPException
from fastapi.concurrency import run_in_threadpool
from services.ingestion.ingestion_processor import IngestionProcessor
from  schemas.schema import UploadResponse,QueryResponse,QueryRequest
from services.retrieval_service import RetrievalService
from services.ingestion.query_service import QueryService
import  tempfile
# 1.创建APIRouter
router=APIRouter()
# 2. 创建应用的实例
ingestion_processor=IngestionProcessor()
# 3. 创建检索服务的实例
retrieval_service = RetrievalService()
# 4. 创建查询服务的实例
query_service = QueryService()

# IO(对文件读写) 执行SQL 网络请求 典型耗时任务
@router.post("/upload",response_model=UploadResponse,summary="处理知识库上传")
async def  upload_file(file: UploadFile=File(...)):
    try:
        temp_md_dir = settings.TMP_MD_FOLDER_PATH
        file_suffix=os.path.splitext( file.filename)[1]
        tmp_md_path=os.path.join(temp_md_dir,file.filename)

        if not os.path.exists(temp_md_dir):
            os.makedirs(temp_md_dir, exist_ok=True)# 创建临时目录
        # 1. 处理临时文件
        async with aiofiles.tempfile.NamedTemporaryFile(delete=False,suffix=file_suffix) as temp_file:

            # a. 读取上传文件的内容 # 对象（异步协程）缓冲区【1M】空间
            while content:=await file.read(1024*1024):
                # b. 将读取到上传文件的内容写入到临时文件
                await temp_file.write(content)

            # c. 获取临时文件的路径
            temp_file_path=temp_file.name
        shutil.move(temp_file_path,tmp_md_path)
        # 2. 磁盘写入完成,入库操作
        chunks_added= await run_in_threadpool(ingestion_processor.ingest_file,tmp_md_path)
        print(f"临时文件路径:{tmp_md_path}")

        # 3.构建文件上传的响应对象
        return UploadResponse(
            status="success",
            message="文档上传知识库成功",
            file_name=file.filename,
            chunks_added=chunks_added
        )

    except Exception as e:
            raise HTTPException(status_code=500,detail=f"文件上传到知识库失败:{str(e)}")

    finally:
        # 4. 清空临时文件路径(磁盘空间不足)
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
            logger.info(f"临时文件:{temp_file_path}已删除...")


@router.post("/query", summary="查询知识库", response_model=QueryResponse)
async def query_knowledge(request: QueryRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    try:
        print("查询问题:", request.question)
        docs = retrieval_service.retrieval(request.question)
        answer = query_service.generate_answer(request.question, docs)
        print("生成的答案:", answer)
        return QueryResponse(question=request.question, answer=answer)
    except Exception as e:
        print(f"查询出错: {e}")
        raise HTTPException(status_code=500, detail=str(e))
```



## 5、测试

### 5.1 启动服务

确保虚拟环境已激活,在 `backend/knowledge` 目录下运行：

```powershell
cd backend/knowledge 

.\.venv\Scripts\Activate.ps1

python -m api.main
```

看到 `Uvicorn running on http://127.0.0.1:8001` 表示启动成功。

### 5.2 调用接口

1. 打开浏览器访问 : `http://127.0.0.1:8001/docs`
2. 找到 `/query` 接口,点击 "Try it out"
3. 输入问题如：`{"question": "电脑蓝屏怎么办？"}`
4. 点击 "Execute" 执行请求

### 5.3 结果观察

1. 查看返回的 `answer` 是否基于知识库内容
2. 检查是否包含有效图片 URL（非 Markdown 语法）
3. 尝试无关问题,验证是否返回"未检索到相关文档,无法提供回答"

**预期输出示例**:

```json
{
  "question": "电脑蓝屏怎么办？",
  "answer": "电脑蓝屏可能是由多种原因引起的，以下是常见解决方案：\n\n1. 检查硬件连接\n   - 确保内存条插紧\n   - 检查硬盘数据线是否松动\n\n2. 更新驱动程序\n   - 访问官网下载最新驱动\n   - 特别关注显卡驱动\n\n3. 检查系统日志\n   - 打开事件查看器\n   - 查找蓝屏前的错误记录\n\n[资料1][资料2]"
}
```



## 6、常见问题

### 6.1 检索结果为空

**问题**: 提问后返回"未检索到相关文档"。

**解决方案**:

1. 检查知识库是否已正确入库(运行 `python -m cli.upload_cli`)
2. 确认 `data/crawl/` 目录下有MD文件
3. 检查向量数据库 `chroma_kb/` 是否存在且有数据
4. 尝试更通用的问题表述(如"蓝屏"而非"BSOD 0x0000007E")



### 6.2 检索结果不相关

**问题**: 返回的文档与问题关联度低。

**解决方案**:

1. 调整 `TOP_ROUGH` 和 `TOP_FINAL` 参数(默认50和5)
2. 检查标题命名是否规范(应为 `{编号}-{标题}.md`)
3. 优化Prompt模板,增加更多约束条件
4. 考虑使用更强大的Embedding模型



### 6.3 LLM调用失败

**问题**: 报错 `ConnectionError` 或 `AuthenticationError`。

**解决方案**:

1. 检查 `.env` 中 `LLM_API_KEY` 和 `LLM_BASE_URL` 是否正确
2. 确认网络连接提供商账户余额充足
3. 检查网络连接是否正常
4. 查看控制台日志定位具体错误



### 6.4 回答包含幻觉

**问题**: LLM生成了知识库中不存在的信息。

**解决方案**:

1. 强化Prompt中的防幻觉约束
2. 降低 `temperature` 参数(已设为0)
3. 增加检索结果的准确性(提高Top-K)
4. 在Prompt中明确要求"如果资料无法回答,请直接回答'未检索到相关文档'"



### 6.5 响应速度慢

**问题**: 查询接口响应时间超过5秒。

**解决方案**:

1. 减少 `TOP_ROUGH` 和 `TOP_FINAL` 参数
2. 使用GPU加速Embedding计算
3. 启用向量数据库缓存
4. 考虑使用流式输出(SSE)提升用户体验



## 7、总结

本章我们完成了知识库查询的全流程实现:

1. ✅ 理解了混合检索的核心原理(向量检索 + 标题匹配)
2. ✅ 掌握了多阶段排序策略(粗排 → 精排 → 重排序)
3. ✅ 学习了Prompt Engineering的技巧(防幻觉、去特定化、结构化)
4. ✅ 实现了完整的检索服务和问答服务
5. ✅ 开发了 `/query` API接口并完成测试

下一章我们将学习如何将这些功能集成到多智能体架构中,实现更复杂的业务场景。
