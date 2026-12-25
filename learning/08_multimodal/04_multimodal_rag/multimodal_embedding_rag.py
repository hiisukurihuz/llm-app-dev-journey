"""04 · 多模态 RAG：图文联合向量化与跨模态「以文搜图」检索

★ 重点：多模态向量模型（如 doubao-embedding-vision）将文本与图片映射到同一高维语义空间：
- 素材入库时可传纯文本、纯图片或图文联合输入生成统一 Embedding；
- 检索时用户仅输入文本查询向量，即可直接通过余弦相似度召回相关的图片/图文条目。

用法：
    python learning/08_multimodal/04_multimodal_rag/multimodal_embedding_rag.py --mock
    python learning/08_multimodal/04_multimodal_rag/multimodal_embedding_rag.py
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))


def _load_vision_helper():
    helper = Path(__file__).resolve().parents[1] / "01_vision_qa" / "image_content_audit.py"
    spec = importlib.util.spec_from_file_location("mm_vision_helper", helper)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_vision = _load_vision_helper()


@dataclass
class MultimodalItem:
    item_id: str
    caption: str
    image_url: str | None = None
    image_path: Path | None = None


DEMO_ITEMS = [
    MultimodalItem(
        item_id="img_01",
        caption="蔚蓝深海与海面风光摄影",
        image_url="https://ark-project.tos-cn-beijing.volces.com/images/view.jpeg",
    ),
    MultimodalItem(
        item_id="img_02",
        caption="科技产品接口检测与错误码排查示意图",
        image_url="https://ark-project.tos-cn-beijing.volces.com/doc_image/ark_demo_img_1.png",
    ),
    MultimodalItem(
        item_id="img_03",
        caption="企业服务器机房与微服务监控大屏架构图",
        image_url=None,
    ),
]


def _extract_embedding(resp: object) -> list[float]:
    data = getattr(resp, "data", resp)
    if isinstance(data, dict) and "embedding" in data:
        return list(data["embedding"])
    if hasattr(data, "embedding"):
        return list(data.embedding)
    raise TypeError(f"无法提取多模态 embedding: {type(resp)}")


def _mock_embedding(text: str, dim: int = 128) -> list[float]:
    """确定性字符 n-gram 哈希向量（仅用于 --mock 离线演示余弦排序）。"""
    vec = np.zeros(dim, dtype=np.float32)
    cleaned = text.strip().lower()
    tokens = list(cleaned) + [cleaned[i : i + 2] for i in range(max(0, len(cleaned) - 1))]
    for tok in tokens:
        idx = int(hashlib.md5(tok.encode("utf-8")).hexdigest(), 16) % dim
        vec[idx] += 1.0
    norm = float(np.linalg.norm(vec))
    return (vec / norm).tolist() if norm > 0 else vec.tolist()


def embed_multimodal(
    client: object | None,
    *,
    text: str | None = None,
    image_url: str | None = None,
    image_path: Path | None = None,
    model: str = "",
    use_mock: bool = False,
) -> list[float]:
    """调用多模态 Embedding 接口编码文本、图片或图文联合输入。"""
    if use_mock:
        hint = " ".join(part for part in (text, image_url, str(image_path) if image_path else None) if part)
        return _mock_embedding(hint)

    inputs: list[dict] = []
    if text:
        inputs.append({"type": "text", "text": text})
    if image_path is not None:
        inputs.append({"type": "image_url", "image_url": {"url": _vision.encode_image_to_data_uri(image_path)}})
    elif image_url:
        inputs.append({"type": "image_url", "image_url": {"url": image_url}})

    if not inputs:
        raise ValueError("text、image_url、image_path 至少需提供一项")

    resp = client.multimodal_embeddings.create(model=model, input=inputs)  # type: ignore[attr-defined]
    return _extract_embedding(resp)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    va, vb = np.asarray(a, dtype=np.float64), np.asarray(b, dtype=np.float64)
    denom = float(np.linalg.norm(va) * np.linalg.norm(vb))
    return float(np.dot(va, vb) / denom) if denom > 0 else 0.0


def search_multimodal_kb(
    query_text: str,
    items: list[MultimodalItem],
    *,
    top_k: int = 2,
    use_mock: bool = False,
) -> list[tuple[float, MultimodalItem]]:
    client = None
    model = ""
    if not use_mock:
        from common.config import ARK_EMBEDDING_MODEL
        from common.llm import ark_client

        client = ark_client()
        model = ARK_EMBEDDING_MODEL

    query_vec = embed_multimodal(client, text=query_text, model=model, use_mock=use_mock)
    scored: list[tuple[float, MultimodalItem]] = []
    for item in items:
        item_vec = embed_multimodal(
            client,
            text=item.caption,
            image_url=item.image_url,
            image_path=item.image_path,
            model=model,
            use_mock=use_mock,
        )
        scored.append((cosine_similarity(query_vec, item_vec), item))

    scored.sort(key=lambda pair: pair[0], reverse=True)
    return scored[:top_k]


def main() -> None:
    parser = argparse.ArgumentParser(description="多模态图文联合向量检索示例")
    parser.add_argument("--mock", action="store_true", help="使用离线哈希向量验证跨模态检索排序")
    parser.add_argument("--query", default="蓝色大海海景图片")
    parser.add_argument("--top-k", type=int, default=2)
    args = parser.parse_args()

    hits = search_multimodal_kb(args.query, DEMO_ITEMS, top_k=args.top_k, use_mock=args.mock)
    print(f"检索提问: {args.query!r}\n")
    for rank, (score, item) in enumerate(hits, start=1):
        media = item.image_url or (str(item.image_path) if item.image_path else "纯文本")
        print(f"Top {rank} [{item.item_id}] cosine={score:.4f} | {item.caption} ({media})")


if __name__ == "__main__":
    main()
