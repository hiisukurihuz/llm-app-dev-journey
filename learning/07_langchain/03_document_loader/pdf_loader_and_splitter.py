"""03 · 文档加载（PyPDFLoader）与递归字符切分（RecursiveCharacterTextSplitter）

用法：
    python learning/07_langchain/03_document_loader/pdf_loader_and_splitter.py
    python learning/07_langchain/03_document_loader/pdf_loader_and_splitter.py --file path/to/doc.pdf
"""

from __future__ import annotations

import argparse
from pathlib import Path

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

DEMO_TEXTS = [
    (
        "LangChain 将大模型应用拆解为 Model I/O、Retriever、Memory 与 Runnable（LCEL）四层抽象。\n\n"
        "在构建 RAG 管道时，RecursiveCharacterTextSplitter 会优先按段落（\\n\\n）、换行（\\n）、句号与空格逐级递归切分，"
        "只有在单句超过 chunk_size 时才退化为按字符硬切，从而尽可能保持语义完整。"
    ),
    (
        "开启 add_start_index=True 后，切分产出的每个 Document.metadata 都会保留原文本起始字符偏移量 start_index，"
        "方便在前端高亮定位原文出处或排查切分边界问题。"
    ),
]


def main() -> None:
    parser = argparse.ArgumentParser(description="PDF 加载与 RecursiveCharacterTextSplitter 演示")
    parser.add_argument("--file", type=Path, default=None, help="PDF 文件路径；不传则使用内置演示文本")
    parser.add_argument("--chunk-size", type=int, default=120)
    parser.add_argument("--chunk-overlap", type=int, default=30)
    args = parser.parse_args()

    # ★ 重点：RecursiveCharacterTextSplitter 优于固定长度硬切，通过分隔符优先级尽量不破坏段落与句子结构
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=args.chunk_size,
        chunk_overlap=args.chunk_overlap,
        length_function=len,
        add_start_index=True,
    )

    if args.file is not None:
        # 对比：loader.load() 按页返回原始 Document，再交由 split_documents() 统一按自定义参数切分；
        # loader.load_and_split() 使用默认切分器，生产环境通常先 load() 再显式配置 splitter
        pages = PyPDFLoader(str(args.file)).load()
        chunks = splitter.split_documents(pages[:3])
        print(f"已加载 PDF 共 {len(pages)} 页（展示前 3 页切分结果），生成 {len(chunks)} 个分块：\n")
    else:
        # 从纯文本字符串列表创建 Document 并切分，metadata 同样自动记录 start_index
        chunks = splitter.create_documents(DEMO_TEXTS)
        print(f"使用内置演示语料生成 {len(chunks)} 个分块 (chunk_size={args.chunk_size}, overlap={args.chunk_overlap})：\n")

    for idx, doc in enumerate(chunks, start=1):
        print(f"[Chunk {idx}] metadata={doc.metadata} | len={len(doc.page_content)}")
        print(f"  {doc.page_content}\n")


if __name__ == "__main__":
    main()
