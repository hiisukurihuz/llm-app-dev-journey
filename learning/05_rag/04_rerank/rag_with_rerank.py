"""04 · 完整 RAG 链路：PDF 解析分块 -> 向量粗排召回 -> CrossEncoder 精排 -> 带出处生成

用法：
    python learning/05_rag/04_rerank/rag_with_rerank.py
    python learning/05_rag/04_rerank/rag_with_rerank.py --file learning/05_rag/data/handbook.pdf
    python learning/05_rag/04_rerank/rag_with_rerank.py --mock --skip-rerank
"""

from __future__ import annotations

import argparse
import importlib.util
import re
import sys
from pathlib import Path

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))


def _load_module(rel_from_rag: str, mod_name: str):
    rag_root = Path(__file__).resolve().parents[1]
    spec = importlib.util.spec_from_file_location(mod_name, rag_root / rel_from_rag)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_chunker = _load_module("02_pdf_parse_chunk/pdf_chunker.py", "rag_pdf_chunker")
_vectordb = _load_module("03_vectordb/02_chromadb_crud.py", "rag_vectordb")

DEFAULT_RERANK_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

DEMO_CORPUS = [
    "设备无法充电排查步骤：首先检查电源适配器与数据线接口是否松动或存在异物，建议更换原装充电器静置充电 15 分钟后再尝试开机。",
    "设备无法开机处理建议：长按电源键与音量减键 10 秒执行强制重启；若仍无反应，请连接电脑确认指示灯是否亮起。",
    "系统字体大小调整：进入「设置 -> 显示与亮度 -> 字体大小」，拖动滑块即可实时预览并调整界面文字尺寸。",
    "蓝牙配对异常排查：关闭设备蓝牙开关后等待 5 秒重新开启，并在已配对列表取消旧记录后重新扫码或手动连接。",
    "保修与售后政策：非人为损坏的主机享有 1 年官方质保，充电线与保护壳等易耗配件质保期为 6 个月。",
]


def rerank_documents(
    query: str,
    candidates: list[dict],
    model_name: str = DEFAULT_RERANK_MODEL,
    top_k: int = 3,
) -> list[dict]:
    """使用 CrossEncoder 对向量粗排候选集做交叉精排。

    ★ 重点：为什么需要两阶段检索（Bi-Encoder 粗排 + Cross-Encoder 精排）：
      - Bi-Encoder 分别编码 query 和 doc，可离线建索引、毫秒级从百万文档召回 Top-N，但丢失词级交互细节；
      - Cross-Encoder 将 (query, doc) 拼接输入 Transformer 做全交叉注意力打分，语义匹配更精准但计算开销大，因此只对粗排 Top-N 精排。
    """
    if not candidates:
        return []
    from sentence_transformers import CrossEncoder

    model = CrossEncoder(model_name, max_length=512)
    pairs = [(query, item["document"]) for item in candidates]
    scores = model.predict(pairs)

    reranked = []
    for item, score in zip(candidates, scores):
        enriched = dict(item)
        enriched["rerank_score"] = float(score)
        reranked.append(enriched)

    reranked.sort(key=lambda x: x["rerank_score"], reverse=True)
    return reranked[:top_k]


def build_grounded_prompt(query: str, contexts: list[str]) -> tuple[str, str]:
    """构造强制依据编号资料回答且必须标注出处的 Prompt。"""
    system_prompt = (
        "你是一位严谨的技术支持助手。请严格遵循以下规则：\n"
        "1. 只能依据给定的编号参考资料回答，严禁编造资料中不存在的步骤或数字；\n"
        "2. 在引用信息的句末使用 [1]、[2] 等编号标注来源出处；\n"
        "3. 若参考资料不足以回答该问题，请直接回复：「我无法根据现有资料回答该问题。」"
    )
    numbered = "\n\n".join(f"[{idx}] {text}" for idx, text in enumerate(contexts, start=1))
    user_prompt = f"参考资料：\n{numbered}\n\n用户问题：{query}"
    return system_prompt, user_prompt


def verify_citations(answer: str, num_contexts: int) -> tuple[bool, list[int]]:
    """校验模型回答中出现的 [n] 引用编号是否均在合法上下文索引范围内。"""
    cited = [int(m) for m in re.findall(r"\[(\d+)\]", answer)]
    invalid = [n for n in cited if n < 1 or n > num_contexts]
    return len(invalid) == 0, invalid


def generate_answer(query: str, contexts: list[str], *, model: str = "deepseek-chat") -> str:
    from common.llm import deepseek_client

    system_prompt, user_prompt = build_grounded_prompt(query, contexts)
    client = deepseek_client()
    resp = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.1,
    )
    return resp.choices[0].message.content or ""


def main() -> None:
    parser = argparse.ArgumentParser(description="RAG 粗排 + CrossEncoder 精排 + 引用校验示例")
    parser.add_argument("--file", type=Path, default=None, help="输入 PDF 路径；不传则使用内置客服演示语料")
    parser.add_argument("--query", default="手机充不上电怎么办？")
    parser.add_argument("--recall-k", type=int, default=5, help="向量粗排召回条数")
    parser.add_argument("--final-k", type=int, default=3, help="精排后送入生成模型的条数")
    parser.add_argument("--rerank-model", default=DEFAULT_RERANK_MODEL)
    parser.add_argument("--mock", action="store_true", help="使用离线哈希向量，不调用外部 Embedding/LLM API")
    parser.add_argument("--skip-rerank", action="store_true", help="跳过 CrossEncoder 模型加载，直接取粗排 Top-K")
    args = parser.parse_args()

    if args.file is not None:
        paragraphs = _chunker.extract_text_from_pdf(args.file, min_line_length=4)
        chunks = _chunker.split_text_into_chunks(paragraphs, chunk_size=200, overlap_size=40)
    else:
        chunks = _chunker.split_text_into_chunks(DEMO_CORPUS, chunk_size=200, overlap_size=40)

    print(f"知识库分块数: {len(chunks)}")
    emb_fn = _vectordb.HashEmbeddingFunction() if args.mock else _vectordb.VolcEngineEmbeddingFunction()
    store = _vectordb.VectorStore(collection_name="rag_rerank_demo", embedding_fn=emb_fn, reset=True)
    store.add_documents(chunks)

    candidates = store.query(args.query, top_k=args.recall_k)
    print(f"\n[阶段 1 · 向量粗排 Top-{len(candidates)}]")
    for i, item in enumerate(candidates, start=1):
        print(f"  {i}. sim={item['similarity']:.4f} | {item['document']}")

    if args.skip_rerank:
        final_hits = candidates[: args.final_k]
    else:
        final_hits = rerank_documents(args.query, candidates, model_name=args.rerank_model, top_k=args.final_k)
        print(f"\n[阶段 2 · CrossEncoder 精排 Top-{len(final_hits)}]")
        for i, item in enumerate(final_hits, start=1):
            print(f"  {i}. rerank={item['rerank_score']:.4f} | {item['document']}")

    contexts = [item["document"] for item in final_hits]
    if args.mock:
        answer = f"根据检索结果，建议优先排查充电接口与适配器接触情况 [1]。"
    else:
        answer = generate_answer(args.query, contexts)

    valid, invalid_ids = verify_citations(answer, len(contexts))
    print(f"\n[阶段 3 · 生成结果]\n{answer}")
    print(f"\n[引用校验] valid={valid}, invalid_ids={invalid_ids}")


if __name__ == "__main__":
    main()
