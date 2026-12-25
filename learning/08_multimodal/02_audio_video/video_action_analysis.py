"""02 · 多模态视频动作分析（Files API 上传轮询 + 流式推理输出 + 远端文件清理）

用法：
    python learning/08_multimodal/02_audio_video/video_action_analysis.py --file path/to/video.mp4
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import httpx
from openai import OpenAI

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

DEFAULT_MODEL = "doubao-seed-evolving"


def create_ark_responses_client(timeout: float = 60.0) -> OpenAI:
    from common.config import ARK_BASE_URL, volc_key

    return OpenAI(
        base_url=ARK_BASE_URL,
        api_key=volc_key,
        http_client=httpx.Client(trust_env=False, timeout=timeout),
    )


def upload_and_wait_file(client: OpenAI, file_path: Path, max_wait_seconds: int = 120) -> str:
    """上传大体积媒体/文档并轮询等待服务端预处理完成，返回 file_id。"""
    if not file_path.is_file():
        raise FileNotFoundError(f"输入文件不存在: {file_path}")

    with file_path.open("rb") as fp:
        uploaded = client.files.create(file=fp, purpose="user_data")

    deadline = time.monotonic() + max_wait_seconds
    while uploaded.status == "processing":
        if time.monotonic() >= deadline:
            raise TimeoutError(f"文件 {uploaded.id} 预处理超时（>{max_wait_seconds}s）")
        time.sleep(2)
        uploaded = client.files.retrieve(uploaded.id)

    if uploaded.status == "failed":
        raise RuntimeError(f"文件预处理失败: {uploaded}")
    return uploaded.id


def stream_response_events(stream: object) -> None:
    """消费 Responses API 流式事件并打印思考摘要、正文与 Token 用量。"""
    for event in stream:  # type: ignore[attr-defined]
        etype = getattr(event, "type", "")
        if etype == "response.reasoning_summary_text.delta":
            print(event.delta, end="", flush=True)
        elif etype == "response.output_item.added":
            print(f"\n[Item Start] {etype}")
        elif etype == "response.output_text.delta":
            print(event.delta, end="", flush=True)
        elif etype == "response.output_item.done":
            print("\n[Item Done]")
        elif etype == "response.completed":
            print("\n[Completed] Usage:", event.response.usage.model_dump_json())


def analyze_video(video_path: Path, *, model: str = DEFAULT_MODEL) -> None:
    client = create_ark_responses_client()
    file_id = upload_and_wait_file(client, video_path)
    print(f"视频预处理完成: file_id={file_id}")

    prompt = (
        "请描述视频中人物的关键动作序列，并以 JSON 数组输出每个动作的 "
        "start_time (HH:mm:ss)、end_time (HH:mm:ss)、event、danger (bool)。"
    )
    try:
        stream = client.responses.create(
            model=model,
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_video", "file_id": file_id},
                        {"type": "input_text", "text": prompt},
                    ],
                }
            ],
            stream=True,
        )
        stream_response_events(stream)
    finally:
        # 踩坑：媒体文件上传后会占用云端存储配额，推理结束应尝试清理临时 file_id
        try:
            client.files.delete(file_id)
        except Exception:
            pass


def main() -> None:
    parser = argparse.ArgumentParser(description="多模态视频动作识别示例")
    parser.add_argument("--file", type=Path, required=True, help="待分析的本地视频路径（如 .mp4）")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args()
    analyze_video(args.file, model=args.model)


if __name__ == "__main__":
    main()
