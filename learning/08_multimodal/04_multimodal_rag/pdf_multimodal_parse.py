"""04 · 多模态原生文档理解（直接解析含版面/图表的 PDF）

★ 重点：传统 pdfminer 纯文本抽取（05_rag）vs 多模态原生 PDF 解析取舍：
- 传统抽取：成本极低、速度快，但易丢失跨栏阅读顺序、复杂表格合并单元格与图片/公式信息；
- 多模态解析：直接理解扫描件、图表与层级排版，但推理延迟与视觉 Token 成本显著更高，适合高价值复杂文档。

用法：
    python learning/08_multimodal/04_multimodal_rag/pdf_multimodal_parse.py --file path/to/doc.pdf
"""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

DEFAULT_MODEL = "doubao-seed-evolving"


def _load_video_helpers():
    helper = Path(__file__).resolve().parents[1] / "02_audio_video" / "video_action_analysis.py"
    spec = importlib.util.spec_from_file_location("mm_file_helpers", helper)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


_helpers = _load_video_helpers()


def parse_pdf_with_multimodal(pdf_path: Path, *, model: str = DEFAULT_MODEL) -> None:
    client = _helpers.create_ark_responses_client(timeout=90.0)
    file_id = _helpers.upload_and_wait_file(client, pdf_path)
    print(f"PDF 预处理完成: file_id={file_id}")

    prompt = (
        "按章节和段落抽取文档中的全部文本结构，以 JSON 输出，"
        "包含 type（heading/paragraph/table）与 content 字段，并将正文嵌套到对应章节标题下。"
    )
    try:
        stream = client.responses.create(
            model=model,
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_file", "file_id": file_id},
                        {"type": "input_text", "text": prompt},
                    ],
                }
            ],
            stream=True,
        )
        _helpers.stream_response_events(stream)
    finally:
        try:
            client.files.delete(file_id)
        except Exception:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(description="多模态原生 PDF 文档解析示例")
    parser.add_argument("--file", type=Path, required=True, help="待解析的本地 PDF 路径")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args()
    parse_pdf_with_multimodal(args.file, model=args.model)


if __name__ == "__main__":
    main()
