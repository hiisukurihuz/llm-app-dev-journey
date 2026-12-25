"""04 · 混合检索（BM25 稀疏检索 + FAISS 稠密向量 + EnsembleRetriever RRF 融合）

用法：
    python learning/07_langchain/04_retriever/01_hybrid_ensemble_retriever.py --mock
    python learning/07_langchain/04_retriever/01_hybrid_ensemble_retriever.py
"""

from __future__ import annotations

import argparse
import hashlib
from typing import List

import numpy as np
from langchain.retrievers import EnsembleRetriever
from langchain_community.retrievers import BM25Retriever
from langchain_community.vectorstores import FAISS
from langchain_core.embeddings import Embeddings

DEMO_CORPUS = [
    ("RAG 系统中 BM25 擅长精准匹配型号、错误码（如 ERR_4012）与专有名词。", {"source": "rag_bm25"}),
    ("FAISS 向量检索擅长同义改写与语义泛化，例如把'怎么报修'匹配到'售后故障申请流程'。", {"source": "rag_vector"}),
    ("EnsembleRetriever 通过 RRF（倒数排名融合）合并多路召回结果并按 weights 加权排序。", {"source": "rag_ensemble"}),
    ("苹果和橙子都是常见水果，富含维生素 C。", {"source": "fruit_wiki"}),
]


class HashEmbeddings(Embeddings):
    """确定性本地哈希嵌入器（仅用于 --mock 离线演示，无需下载 HuggingFace 权重）。"""

    def __init__(self, dim: int = 128) -> None:
        self.dim = dim

    def _embed(self, text: str) -> List[float]:
        vec = np.zeros(self.dim, dtype=np.float32)
        cleaned = text.strip().lower()
        tokens = list(cleaned) + [cleaned[i : i + 2] for i in range(max(0, len(cleaned) - 1))]
        for tok in tokens:
            idx = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16) % self.dim
            vec[idx] += 1.0
        norm = float(np.linalg.norm(vec))
        return (vec / norm).tolist() if norm > 0 else vec.tolist()

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        return [self._embed(t) for t in texts]

    def embed_query(self, text: str) -> List[float]:
        return self._embed(text)


def build_embeddings(use_mock: bool) -> Embeddings:
    if use_mock:
        return HashEmbeddings()
    from langchain_huggingface import HuggingFaceEmbeddings

    return HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="BM25 + FAISS 混合检索演示")
    parser.add_argument("--mock", action="store_true", help="使用离线 HashEmbeddings，无需下载本地大模型权重")
    parser.add_argument("--query", default="ERR_4012 错误码和同义词检索怎么结合？")
    args = parser.parse_args()

    texts = [t for t, _ in DEMO_CORPUS]
    metas = [m for _, m in DEMO_CORPUS]

    # ★ 重点：稀疏检索（BM25 字面匹配）与稠密检索（向量语义匹配）天然互补
    bm25_retriever = BM25Retriever.from_texts(texts, metadatas=metas)
    bm25_retriever.k = 2

    embeddings = build_embeddings(args.mock)
    faiss_store = FAISS.from_texts(texts, embeddings, metadatas=metas)
    faiss_retriever = faiss_store.as_retriever(search_kwargs={"k": 2})

    ensemble_retriever = EnsembleRetriever(
        retrievers=[bm25_retriever, faiss_retriever],
        weights=[0.4, 0.6],
    )

    print(f"查询: {args.query!r}\n")
    docs = ensemble_retriever.invoke(args.query)
    for rank, doc in enumerate(docs, start=1):
        print(f"Top {rank} [source={doc.metadata.get('source')}] {doc.page_content}")


if __name__ == "__main__":
    main()
