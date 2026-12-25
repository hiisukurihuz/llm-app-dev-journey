"""03 · ChromaDB 向量库全生命周期管理（增删改查 + 离线/火山 Embedding 切换）

用法：
    python learning/05_rag/03_vectordb/02_chromadb_crud.py --mock
    python learning/05_rag/03_vectordb/02_chromadb_crud.py
    python learning/05_rag/03_vectordb/02_chromadb_crud.py --mock --interactive
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path
from typing import Any

import chromadb

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))


def _load_emb_helpers():
    """加载同目录下的 Embedding 工具，避免跨脚本重复实现向量函数。"""
    helper_path = Path(__file__).resolve().with_name("01_embedding_similarity.py")
    spec = importlib.util.spec_from_file_location("rag_emb_helpers", helper_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_emb = _load_emb_helpers()

DEMO_DOCS = [
    "机器学习是人工智能的一部分，核心在于从数据中学习规律。",
    "自然语言处理专注文本理解、翻译与信息抽取。",
    "计算机视觉用于图像识别、目标检测与场景分割。",
    "公司员工入职满一年后每年享有 10 天带薪年假。",
    "报销流程需在每月 25 日前提交发票至财务系统。",
]


_ChromaEmbeddingBase = getattr(chromadb, "EmbeddingFunction", object)


class VolcEngineEmbeddingFunction(_ChromaEmbeddingBase):
    """火山方舟文本 Embedding 适配器。

    ★ 重点：向量库入库与检索必须使用完全一致的 Embedding 模型与距离度量，
    更换模型后必须全量重建索引，否则向量空间不对齐导致召回失效。
    """

    def __init__(self, model: str | None = None) -> None:
        from common.config import ARK_EMBEDDING_MODEL
        from common.llm import ark_client

        self.client = ark_client()
        self.model = model or ARK_EMBEDDING_MODEL

    @staticmethod
    def name() -> str:
        return "volc-multimodal-embedding"

    def get_config(self) -> dict[str, Any]:
        return {"model": self.model}

    @classmethod
    def build_from_config(cls, config: dict[str, Any]) -> "VolcEngineEmbeddingFunction":
        return cls(model=config.get("model"))

    def is_legacy(self) -> bool:
        return False

    # 踩坑：chromadb 0.5+/1.x 校验 __call__ 参数名必须为 input，且 query() 阶段调用 embed_query()
    def __call__(self, input: list[str]) -> list[list[float]]:
        return [_emb.get_text_embedding(self.client, text, self.model) for text in input]

    def embed_query(self, input: list[str]) -> list[list[float]]:
        return self.__call__(input)


class HashEmbeddingFunction(_ChromaEmbeddingBase):
    """确定性本地哈希向量适配器（仅用于 --mock 离线演示与单元测试）。"""

    def __init__(self, dim: int = 128) -> None:
        self.dim = dim

    @staticmethod
    def name() -> str:
        return "local-hash-embedding"

    def get_config(self) -> dict[str, Any]:
        return {"dim": self.dim}

    @classmethod
    def build_from_config(cls, config: dict[str, Any]) -> "HashEmbeddingFunction":
        return cls(dim=int(config.get("dim", 128)))

    def is_legacy(self) -> bool:
        return False

    def __call__(self, input: list[str]) -> list[list[float]]:
        return [_emb.mock_text_embedding(text, dim=self.dim) for text in input]

    def embed_query(self, input: list[str]) -> list[list[float]]:
        return self.__call__(input)


def create_chroma_client(persist_dir: Path | None = None) -> Any:
    """兼容 chromadb 0.4+/1.x 与 0.3.x 的客户端工厂。"""
    if persist_dir is not None:
        persist_dir.mkdir(parents=True, exist_ok=True)
        if hasattr(chromadb, "PersistentClient"):
            return chromadb.PersistentClient(path=str(persist_dir))
        from chromadb.config import Settings

        return chromadb.Client(Settings(persist_directory=str(persist_dir), chroma_db_impl="duckdb+parquet"))

    if hasattr(chromadb, "EphemeralClient"):
        return chromadb.EphemeralClient()
    return chromadb.Client()


class VectorStore:
    """ChromaDB 集合增删改查封装。"""

    def __init__(
        self,
        collection_name: str = "rag_knowledge_base",
        embedding_fn: Any = None,
        persist_dir: Path | None = None,
        reset: bool = False,
    ) -> None:
        self.client = create_chroma_client(persist_dir=persist_dir)
        if reset:
            try:
                self.client.delete_collection(collection_name)
            except Exception:
                pass
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            embedding_function=embedding_fn,
            # 指定余弦距离空间，使返回距离与文本长度解耦
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        return int(self.collection.count())

    def add_documents(
        self,
        documents: list[str],
        ids: list[str] | None = None,
        metadatas: list[dict[str, Any]] | None = None,
    ) -> None:
        doc_ids = ids or [f"doc_{i}" for i in range(len(documents))]
        metas = metadatas or [{"index": i} for i in range(len(documents))]
        self.collection.add(documents=documents, ids=doc_ids, metadatas=metas)

    def query(self, query_text: str, top_k: int = 3) -> list[dict[str, Any]]:
        total = self.count()
        if total == 0:
            return []
        raw = self.collection.query(
            query_texts=[query_text],
            n_results=min(top_k, total),
            include=["documents", "metadatas", "distances"],
        )
        docs = raw.get("documents", [[]])[0]
        metas = raw.get("metadatas", [[]])[0]
        dists = raw.get("distances", [[]])[0]
        ids = raw.get("ids", [[]])[0]
        return [
            {
                "id": doc_id,
                "document": doc,
                "metadata": meta or {},
                "distance": float(dist),
                # 余弦距离 = 1 - cosine_similarity，因此相似度为 1 - distance
                "similarity": 1.0 - float(dist),
            }
            for doc_id, doc, meta, dist in zip(ids, docs, metas, dists)
        ]

    def update_document(self, doc_id: str, new_text: str, metadata: dict[str, Any] | None = None) -> bool:
        existing = self.collection.get(ids=[doc_id])
        if not existing.get("ids"):
            return False
        current_meta = (existing.get("metadatas") or [{}])[0] or {}
        merged_meta = metadata if metadata is not None else current_meta
        self.collection.update(ids=[doc_id], documents=[new_text], metadatas=[merged_meta])
        return True

    def delete_documents(self, ids: list[str]) -> None:
        self.collection.delete(ids=ids)

    def list_documents(self) -> list[dict[str, Any]]:
        raw = self.collection.get(include=["documents", "metadatas"])
        return [
            {"id": doc_id, "document": doc, "metadata": meta or {}}
            for doc_id, doc, meta in zip(
                raw.get("ids", []), raw.get("documents", []), raw.get("metadatas", [])
            )
        ]


def run_crud_demo(store: VectorStore) -> None:
    print(f"1) 写入 {len(DEMO_DOCS)} 条演示文档...")
    store.add_documents(DEMO_DOCS)
    print(f"   当前文档数: {store.count()}")

    print("\n2) 语义检索: '员工一年有几天年假？'")
    for idx, hit in enumerate(store.query("员工一年有几天年假？", top_k=2), start=1):
        print(f"   Hit {idx} [{hit['id']}] sim={hit['similarity']:.4f} | {hit['document']}")

    print("\n3) 更新文档 doc_3 内容（会触发重新向量化）...")
    updated = store.update_document("doc_3", "正式员工入职满一年后每年享有 15 天带薪年假。")
    print(f"   更新结果: {updated}")
    for hit in store.query("年假天数", top_k=1):
        print(f"   更新后检索 Top1: [{hit['id']}] {hit['document']}")

    print("\n4) 删除文档 doc_4...")
    store.delete_documents(["doc_4"])
    print(f"   删除后剩余文档数: {store.count()}")


def run_interactive(store: VectorStore) -> None:
    if store.count() == 0:
        store.add_documents(DEMO_DOCS)
    while True:
        print(f"\n=== ChromaDB 集合管理 (共 {store.count()} 条) ===")
        print("1. 查看全部  2. 检索  3. 更新  4. 删除  5. 退出")
        choice = input("请选择 (1-5): ").strip()
        if choice == "1":
            for item in store.list_documents():
                print(f"  [{item['id']}] {item['document']}")
        elif choice == "2":
            q = input("检索关键词: ").strip()
            for hit in store.query(q, top_k=3):
                print(f"  [{hit['id']}] sim={hit['similarity']:.4f} | {hit['document']}")
        elif choice == "3":
            doc_id = input("文档 ID: ").strip()
            new_text = input("新内容: ").strip()
            print("更新成功" if store.update_document(doc_id, new_text) else "文档 ID 不存在")
        elif choice == "4":
            doc_id = input("待删除文档 ID: ").strip()
            store.delete_documents([doc_id])
            print("已删除")
        elif choice == "5":
            break


def main() -> None:
    parser = argparse.ArgumentParser(description="ChromaDB 增删改查示例")
    parser.add_argument("--mock", action="store_true", help="使用离线哈希向量，无需 API 密钥")
    parser.add_argument("--interactive", action="store_true", help="进入交互管理菜单")
    args = parser.parse_args()

    emb_fn = HashEmbeddingFunction() if args.mock else VolcEngineEmbeddingFunction()
    store = VectorStore(collection_name="rag_crud_demo", embedding_fn=emb_fn, reset=True)

    if args.interactive:
        run_interactive(store)
    else:
        run_crud_demo(store)


if __name__ == "__main__":
    main()
