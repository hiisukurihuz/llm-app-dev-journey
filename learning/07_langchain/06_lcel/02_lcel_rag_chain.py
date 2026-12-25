"""06 · LCEL 版最小 RAG 链（对比 05_rag 手写版与框架版取舍）

手写 RAG（learning/05_rag）vs LangChain LCEL 版工程对比：
- 代码量：LCEL 借助 retriever + | 管道 + StrOutputParser 约 30 行即可串联检索与生成，手写版需自行维护相似度排序与模板拼接；
- 可读性：数据流向清晰（dict 并行分支 -> Prompt -> LLM -> Parser），易于插入 RunnableLambda 日志探针；
- 可调试性：手写版每步中间变量显式可见；LCEL 黑盒链路出错时需借助调试回调或拆分中间 Runnable 排查。

用法：
    python learning/07_langchain/06_lcel/02_lcel_rag_chain.py --mock
    python learning/07_langchain/06_lcel/02_lcel_rag_chain.py
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

from langchain_community.vectorstores import FAISS
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))


def _load_build_embeddings():
    helper = Path(__file__).resolve().parents[1] / "04_retriever" / "01_hybrid_ensemble_retriever.py"
    spec = importlib.util.spec_from_file_location("lc_hybrid_helper", helper)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.build_embeddings


DEMO_DOCS = [
    "LangChain 的 LCEL（表达式语言）通过 | 管道符串联 Runnable 组件，原生支持异步与流式调用。",
    "FAISS 是高效的本地向量索引库，适合中小规模知识库在内存中进行毫秒级相似度检索。",
    "RAG 通过在生成前先检索私有文档片段，能有效降低大模型的事实幻觉问题。",
]


def format_docs(docs) -> str:
    # 踩坑：retriever 返回 list[Document]，直接拼进模板会包含冗余 metadata/repr；应显式提取 page_content
    return "\n".join(f"- {doc.page_content}" for doc in docs)


def main() -> None:
    parser = argparse.ArgumentParser(description="LCEL 极简 RAG 管道示例")
    parser.add_argument("--mock", action="store_true", help="离线使用 HashEmbeddings 与模拟生成")
    parser.add_argument("--query", default="LCEL 管道符有什么作用？")
    args = parser.parse_args()

    build_embeddings = _load_build_embeddings()
    embeddings = build_embeddings(use_mock=args.mock)
    vectorstore = FAISS.from_texts(DEMO_DOCS, embedding=embeddings)
    retriever = vectorstore.as_retriever(search_kwargs={"k": 2})

    prompt = ChatPromptTemplate.from_template(
        "请严格依据以下上下文用中文回答问题；若没有相关信息，请回复不知道。\n\n"
        "上下文：\n{context}\n\n问题：{question}"
    )

    if args.mock:
        llm = RunnableLambda(lambda pv: f"[Mock 生成] 基于检索上下文回答：\n{pv.to_string()}")
    else:
        from common.llm import chat_model

        llm = chat_model(temperature=0)

    rag_chain = (
        {
            "context": retriever | RunnableLambda(format_docs),
            "question": RunnablePassthrough(),
        }
        | prompt
        | llm
        | StrOutputParser()
    )

    print(rag_chain.invoke(args.query))


if __name__ == "__main__":
    main()
