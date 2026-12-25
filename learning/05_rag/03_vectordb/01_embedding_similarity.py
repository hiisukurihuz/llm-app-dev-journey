"""03 · 文本 Embedding 向量化与余弦相似度排序

用法：
    python learning/05_rag/03_vectordb/01_embedding_similarity.py --mock
    python learning/05_rag/03_vectordb/01_embedding_similarity.py
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

import numpy as np

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

DEMO_KB = [
    "机器学习是人工智能的一部分",
    "自然语言处理处理文本数据",
    "计算机视觉识别图像内容",
    "数据仓库用来存储海量数据",
    "数据透视表用来分析数据",
    "计算机网络用来连接计算机设备",
    "员工每年享有 10 天带薪年假",
]


def extract_embedding_vector(resp: object) -> list[float]:
    """兼容不同版本 SDK 返回结构（属性 .embedding 或字典 ['embedding']）。"""
    data = getattr(resp, "data", resp)
    if isinstance(data, dict) and "embedding" in data:
        return list(data["embedding"])
    if hasattr(data, "embedding"):
        return list(data.embedding)
    raise TypeError(f"无法从响应中提取 embedding 向量: {type(resp)}")


def mock_text_embedding(text: str, dim: int = 128) -> list[float]:
    """确定性字符 n-gram 哈希向量化（仅用于 --mock 离线演示与单元测试）。"""
    vec = np.zeros(dim, dtype=np.float32)
    cleaned = text.strip().lower()
    if not cleaned:
        return vec.tolist()
    tokens = list(cleaned) + [cleaned[i : i + 2] for i in range(max(0, len(cleaned) - 1))]
    for tok in tokens:
        idx = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16) % dim
        vec[idx] += 1.0
    norm = float(np.linalg.norm(vec))
    return (vec / norm).tolist() if norm > 0 else vec.tolist()


def get_text_embedding(client: object, text: str, model: str) -> list[float]:
    resp = client.multimodal_embeddings.create(  # type: ignore[attr-defined]
        model=model,
        input=[{"type": "text", "text": text}],
    )
    return extract_embedding_vector(resp)


def cosine_similarity(a: list[float] | np.ndarray, b: list[float] | np.ndarray) -> float:
    """★ 重点：余弦相似度只度量向量方向夹角（不受文本长度/模长干扰），取值 [-1, 1]。"""
    va, vb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    if denom == 0.0:
        return 0.0
    return float(np.dot(va, vb) / denom)


def rank_by_similarity(
    query_vec: list[float],
    kb_vecs: list[list[float]],
    kb_texts: list[str],
    top_k: int = 3,
) -> list[tuple[int, float, str]]:
    scored = [
        (idx, cosine_similarity(query_vec, vec), text)
        for idx, (text, vec) in enumerate(zip(kb_texts, kb_vecs))
    ]
    scored.sort(key=lambda item: item[1], reverse=True)
    return scored[:top_k]


def main() -> None:
    parser = argparse.ArgumentParser(description="文本 Embedding 与余弦相似度排序演示")
    parser.add_argument("--mock", action="store_true", help="使用离线确定性哈希向量，无需 API 密钥")
    parser.add_argument("--query", default="人工智能技术的作用", help="检索提问")
    parser.add_argument("--top-k", type=int, default=3)
    args = parser.parse_args()

    if args.mock:
        print("[Mock 模式] 使用本地字符 n-gram 向量进行余弦相似度计算：")
        query_vec = mock_text_embedding(args.query)
        kb_vecs = [mock_text_embedding(t) for t in DEMO_KB]
    else:
        from common.config import ARK_EMBEDDING_MODEL
        from common.llm import ark_client

        client = ark_client()
        query_vec = get_text_embedding(client, args.query, ARK_EMBEDDING_MODEL)
        kb_vecs = [get_text_embedding(client, t, ARK_EMBEDDING_MODEL) for t in DEMO_KB]

    print(f"查询: {args.query!r} (向量维度={len(query_vec)})\n")
    for rank, (idx, score, text) in enumerate(
        rank_by_similarity(query_vec, kb_vecs, DEMO_KB, top_k=args.top_k), start=1
    ):
        print(f"Top {rank} [idx={idx}] cosine={score:.4f} | {text}")


if __name__ == "__main__":
    main()
