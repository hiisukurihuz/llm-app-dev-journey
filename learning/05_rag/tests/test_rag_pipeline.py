"""05 · RAG 离线单元测试（分块边界、ChromaDB 检索命中、引用出处校验）

运行方式：
    python -m unittest discover -s learning/05_rag/tests -v
    pytest learning/05_rag/tests -q
"""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

RAG_ROOT = Path(__file__).resolve().parents[1]


def _load(rel_path: str, name: str):
    spec = importlib.util.spec_from_file_location(name, RAG_ROOT / rel_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


chunker = _load("02_pdf_parse_chunk/pdf_chunker.py", "test_rag_chunker")
vectordb = _load("03_vectordb/02_chromadb_crud.py", "test_rag_vectordb")
rerank_mod = _load("04_rerank/rag_with_rerank.py", "test_rag_rerank")


class TestRagPipeline(unittest.TestCase):
    def test_chunking_boundaries_and_overlap(self) -> None:
        """分块应按完整句子切分、保留前向重叠，且超长单句严格满足 chunk_size 上限。"""
        paragraphs = [
            "第一句介绍公司制度。第二句说明考勤要求。第三句阐述年假规则。第四句补充报销流程。"
        ]
        chunks = chunker.split_text_into_chunks(paragraphs, chunk_size=30, overlap_size=12)
        self.assertGreaterEqual(len(chunks), 2)
        for chk in chunks:
            self.assertLessEqual(len(chk), 30)
        # 第二块应包含上一块末尾的句子作为重叠上下文
        self.assertTrue(
            any(sent in chunks[1] for sent in ("第一句介绍公司制度。", "第二句说明考勤要求。")),
            f"相邻分块未保留重叠句子: {chunks}",
        )

        # 超长无标点单句兜底切分
        long_chunks = chunker.split_text_into_chunks(["A" * 55], chunk_size=20, overlap_size=5)
        self.assertTrue(all(len(c) <= 20 for c in long_chunks))
        self.assertGreaterEqual(len(long_chunks), 3)

    def test_chromadb_crud_and_retrieval_hit(self) -> None:
        """使用离线向量写入真实 ChromaDB 集合，验证增删改查与目标片段召回。"""
        store = vectordb.VectorStore(
            collection_name="test_rag_unit_collection",
            embedding_fn=vectordb.HashEmbeddingFunction(),
            reset=True,
        )
        docs = [
            "机器学习通过统计方法从历史数据中拟合规律。",
            "员工入职满一年后每年享有 10 天带薪年假，年假需提前三天申请。",
            "差旅报销应在返程后 7 个工作日内提交电子发票。",
        ]
        store.add_documents(docs, ids=["d0", "d1", "d2"])
        self.assertEqual(store.count(), 3)

        hits = store.query("年假多少天", top_k=2)
        self.assertTrue(any("10 天带薪年假" in h["document"] for h in hits), hits)

        # 更新与删除
        self.assertTrue(store.update_document("d1", "员工入职满一年后每年享有 15 天带薪年假。"))
        updated_hits = store.query("带薪年假", top_k=1)
        self.assertIn("15 天带薪年假", updated_hits[0]["document"])

        store.delete_documents(["d2"])
        self.assertEqual(store.count(), 2)

    def test_citation_verification(self) -> None:
        """引用编号校验应放行合法出处并拦截越界编造编号。"""
        ok, invalid = rerank_mod.verify_citations("请先检查电源适配器 [1]，必要时强制重启 [2]。", num_contexts=3)
        self.assertTrue(ok)
        self.assertEqual(invalid, [])

        bad_ok, bad_ids = rerank_mod.verify_citations("根据公司内部规定 [5] 执行。", num_contexts=3)
        self.assertFalse(bad_ok)
        self.assertEqual(bad_ids, [5])

        refusal_ok, refusal_ids = rerank_mod.verify_citations("我无法根据现有资料回答该问题。", num_contexts=3)
        self.assertTrue(refusal_ok)
        self.assertEqual(refusal_ids, [])


if __name__ == "__main__":
    unittest.main()
