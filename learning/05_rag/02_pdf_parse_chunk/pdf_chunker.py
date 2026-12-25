"""02 · PDF 文本解析、段落合并与句子级重叠分块

用法：
    python learning/05_rag/02_pdf_parse_chunk/pdf_chunker.py
    python learning/05_rag/02_pdf_parse_chunk/pdf_chunker.py --file path/to/doc.pdf --chunk-size 200 --overlap 40
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

DEFAULT_CHUNK_SIZE = 200
DEFAULT_OVERLAP = 40

# 用于无 PDF 输入时的离线分块演示
DEMO_PARAGRAPHS = [
    "企业 RAG 系统核心流程包括文档解析、文本分块、向量化入库、混合检索、重排与忠实度约束生成。",
    "分块大小（chunk_size）过小会导致上下文碎片化，模型难以理解完整条件；过大则会混入无关噪声，稀释 Embedding 语义并抬高 Token 成本。",
    "为了避免语义在块边界被硬生生切断，通常按句子边界切分，并在相邻块之间保留一定长度的前向重叠（overlap）。",
    "When parsing English PDFs, line-ending hyphens like infor-\nmation should be stitched cleanly before sentence splitting.",
]


def extract_text_from_pdf(
    pdf_path: Path | str,
    page_numbers: set[int] | None = None,
    min_line_length: int = 4,
) -> list[str]:
    """从 PDF 提取文本并按空行与行末连字符规则合并段落。"""
    # 延迟导入 pdfminer，使纯文本分块与单测无需强依赖 PDF 解析库
    from pdfminer.high_level import extract_pages
    from pdfminer.layout import LTTextContainer

    full_lines: list[str] = []
    for page_idx, page_layout in enumerate(extract_pages(str(pdf_path))):
        if page_numbers is not None and page_idx not in page_numbers:
            continue
        for element in page_layout:
            if isinstance(element, LTTextContainer):
                full_lines.append(element.get_text())
        full_lines.append("\n")

    paragraphs: list[str] = []
    buffer = ""
    for raw_line in "".join(full_lines).splitlines():
        stripped = raw_line.strip()
        if len(stripped) >= min_line_length:
            # 踩坑：英文排版常在行尾用连字符拆词（如 infor-\nmation），直接拼接时应去掉末尾 '-'
            if stripped.endswith("-"):
                buffer += stripped[:-1]
            else:
                buffer += (" " + stripped) if buffer else stripped
        elif buffer:
            paragraphs.append(buffer)
            buffer = ""

    if buffer:
        paragraphs.append(buffer)
    return paragraphs


def split_sentences(text: str) -> list[str]:
    """中英文双语正则分句，避免 NLTK sent_tokenize 无法切分中文长段落且强依赖 punkt_tab 下载的问题。"""
    normalized = re.sub(r"\s+", " ", text).strip()
    if not normalized:
        return []
    # 在中文句末标点（。！？；）或英文句末标点（.!? 后跟空白）处切分
    parts = re.split(r"(?<=[。！？；])|(?<=[.!?])\s+", normalized)
    return [p.strip() for p in parts if p and p.strip()]


def _split_oversized_sentence(sentence: str, chunk_size: int, overlap_size: int) -> list[str]:
    """对超出 chunk_size 的超长无标点单句做定长滑窗兜底切分。"""
    step = max(1, chunk_size - overlap_size)
    return [sentence[i : i + chunk_size] for i in range(0, len(sentence), step)]


def split_text_into_chunks(
    paragraphs: list[str],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap_size: int = DEFAULT_OVERLAP,
) -> list[str]:
    """按句子边界聚合文本块，并在块前保留不超过 overlap_size 的前向重叠上下文。"""
    if chunk_size <= 0:
        raise ValueError("chunk_size 必须大于 0")
    if overlap_size < 0 or overlap_size >= chunk_size:
        raise ValueError("overlap_size 必须满足 0 <= overlap_size < chunk_size")

    sentences: list[str] = []
    for para in paragraphs:
        for sent in split_sentences(para):
            if len(sent) <= chunk_size:
                sentences.append(sent)
            else:
                sentences.extend(_split_oversized_sentence(sent, chunk_size, overlap_size))

    chunks: list[str] = []
    idx = 0
    while idx < len(sentences):
        # ★ 重点：向前收集完整的历史句子作为前向重叠，兼顾上下文连贯与句子完整性
        overlap_parts: list[str] = []
        overlap_len = 0
        prev = idx - 1
        while prev >= 0:
            candidate = sentences[prev]
            added = len(candidate) + (1 if overlap_parts else 0)
            if overlap_len + added > overlap_size:
                break
            overlap_parts.insert(0, candidate)
            overlap_len += added
            prev -= 1

        # 向后累加句子直到接近 chunk_size 上限
        body_parts = [sentences[idx]]
        body_len = len(sentences[idx])
        next_idx = idx + 1
        prefix_len = overlap_len + (1 if overlap_parts else 0)
        while next_idx < len(sentences):
            candidate = sentences[next_idx]
            if prefix_len + body_len + 1 + len(candidate) > chunk_size:
                break
            body_parts.append(candidate)
            body_len += 1 + len(candidate)
            next_idx += 1

        chunk = " ".join(overlap_parts + body_parts) if overlap_parts else " ".join(body_parts)
        chunks.append(chunk)
        idx = next_idx

    return chunks


def main() -> None:
    parser = argparse.ArgumentParser(description="PDF 解析与句子级重叠分块工具")
    parser.add_argument("--file", type=Path, default=None, help="输入 PDF 路径；不传则使用内置演示文本")
    parser.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE)
    parser.add_argument("--overlap", type=int, default=DEFAULT_OVERLAP)
    args = parser.parse_args()

    if args.file is not None:
        print(f"正在解析 PDF: {args.file}")
        paragraphs = extract_text_from_pdf(args.file)
    else:
        print("未指定 PDF，使用内置中英文演示语料：")
        paragraphs = DEMO_PARAGRAPHS

    chunks = split_text_into_chunks(paragraphs, chunk_size=args.chunk_size, overlap_size=args.overlap)
    print(f"段落数={len(paragraphs)}, 分块数={len(chunks)} (chunk_size={args.chunk_size}, overlap={args.overlap})\n")
    for i, chk in enumerate(chunks, start=1):
        print(f"[Chunk {i} | len={len(chk)}] {chk}")


if __name__ == "__main__":
    main()
