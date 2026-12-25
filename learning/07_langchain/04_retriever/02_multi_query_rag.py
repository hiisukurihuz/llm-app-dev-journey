"""04 · MultiQueryRetriever 多视角改写召回与来源追踪 LCEL 问答链

用法：
    python learning/07_langchain/04_retriever/02_multi_query_rag.py
    python learning/07_langchain/04_retriever/02_multi_query_rag.py --file path/to/doc.pdf
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from langchain.retrievers.multi_query import MultiQueryRetriever
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableParallel, RunnablePassthrough
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

from common.llm import chat_model  # noqa: E402

DEMO_TEXTS = [
    "Llama 2 包含 7B、13B 与 70B 三种主流参数规模，预训练语料达到 2 万亿 Token。",
    "Llama 2-Chat 在有监督微调（SFT）之后引入基于人类反馈的强化学习（RLHF）以对齐安全性与实用性。",
    "相比初代 Llama，Llama 2 将上下文长度从 2048 翻倍提升到 4096，并在大模型上采用分组查询注意力（GQA）。",
]


def format_docs(docs) -> str:
    return "\n\n".join(doc.page_content for doc in docs)


def main() -> None:
    parser = argparse.ArgumentParser(description="MultiQueryRetriever 多查询改写 RAG")
    parser.add_argument("--file", type=Path, default=None, help="可选 PDF 文件路径；不传则使用内置演示语料")
    parser.add_argument("--query", default="Llama 2 有哪些参数规格，上下文有多长？")
    args = parser.parse_args()

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=400,
        chunk_overlap=80,
        length_function=len,
        add_start_index=True,
    )
    if args.file is not None:
        docs = splitter.split_documents(PyPDFLoader(str(args.file)).load()[:5])
    else:
        docs = splitter.create_documents(DEMO_TEXTS)

    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )
    vectorstore = FAISS.from_documents(docs, embeddings)
    base_retriever = vectorstore.as_retriever(search_type="similarity", search_kwargs={"k": 3})

    llm = chat_model(temperature=0)
    # ★ 重点：MultiQueryRetriever 每次检索会先额外调用 1 次 LLM 把单条提问改写为多个同义视角查询并去重合并，
    # 优点是缓解单次提问表述偏差导致的漏召回；代价是每次检索增加一次 LLM 延迟与 Token 成本
    multi_retriever = MultiQueryRetriever.from_llm(
        retriever=base_retriever,
        llm=llm,
        include_original=True,
    )

    prompt = ChatPromptTemplate.from_template(
        "请严格依据以下上下文回答问题；若无法确定请直接说明不知道。\n\n上下文：\n{context}\n\n问题：{question}"
    )

    rag_chain = RunnableParallel(
        {"source_documents": multi_retriever, "question": RunnablePassthrough()}
    ).assign(
        answer=(lambda x: {"context": format_docs(x["source_documents"]), "question": x["question"]})
        | prompt
        | llm
        | StrOutputParser()
    )

    result = rag_chain.invoke(args.query)
    print("回答:\n", result["answer"])
    print("\n命中来源片段:")
    for idx, doc in enumerate(result["source_documents"][:3], start=1):
        print(f"  [{idx}] metadata={doc.metadata} | {doc.page_content}")


if __name__ == "__main__":
    main()
