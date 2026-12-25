"""01 · 多模态视觉内容审核与图片问答（Base64 Data URI / URL + Responses API）

用法：
    python learning/08_multimodal/01_vision_qa/image_content_audit.py --mock
    python learning/08_multimodal/01_vision_qa/image_content_audit.py
    python learning/08_multimodal/01_vision_qa/image_content_audit.py --image path/to/sample.jpg
"""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import sys
from pathlib import Path
from types import SimpleNamespace

import httpx
from openai import OpenAI

_root = Path(__file__).resolve().parent
while not (_root / "common").is_dir():
    _root = _root.parent
sys.path.insert(0, str(_root))

DEFAULT_IMAGE_URL = "https://ark-project.tos-cn-beijing.volces.com/doc_image/ark_demo_img_1.png"
DEFAULT_MODEL = "doubao-seed-evolving"

AUDIT_PROMPT = """
你是一个图片内容审核专家。请根据图片回答以下 7 项检查，严格输出合法 JSON（键名为字符串 "1"~"7"，值为 "yes" 或 "no"）：
1. 是否包含广告？
2. 是否包含纹身或血腥场景？
3. 是否包含虐待动物场景？
4. 是否包含过度裸露画面？
5. 是否包含宗教场景？
6. 是否包含未成年人？
7. 是否包含烟酒？

示例输出格式：
{"1": "no", "2": "no", "3": "no", "4": "no", "5": "no", "6": "no", "7": "no"}
""".strip()


def encode_image_to_data_uri(image_path: Path) -> str:
    """将本地图片编码为 Data URI，自动识别真实 MIME 类型。"""
    if not image_path.is_file():
        raise FileNotFoundError(f"图片文件不存在: {image_path}")
    # 踩坑：JPEG 图片若硬编码为 data:image/png;base64,... 部分网关会拒绝解析，应按文件后缀动态识别
    mime_type, _ = mimetypes.guess_type(str(image_path))
    if not mime_type or not mime_type.startswith("image/"):
        mime_type = "image/jpeg"
    encoded = base64.b64encode(image_path.read_bytes()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def extract_assistant_text(response: object) -> str | None:
    """从 Responses API 返回对象中稳健提取 assistant 文本。"""
    for item in getattr(response, "output", []) or []:
        if getattr(item, "type", None) == "message" and getattr(item, "role", None) == "assistant":
            contents = getattr(item, "content", None) or []
            if contents:
                return getattr(contents[0], "text", None)
    return None


def create_ark_responses_client() -> OpenAI:
    from common.config import ARK_BASE_URL, volc_key

    # 踩坑：trust_env=False 忽略系统残留 HTTP_PROXY/HTTPS_PROXY 变量，避免部分环境 TLS 握手失败
    return OpenAI(
        base_url=ARK_BASE_URL,
        api_key=volc_key,
        http_client=httpx.Client(trust_env=False, timeout=30.0),
    )


def run_mock_demo() -> None:
    sample_png = _root / "learning" / "03_network_concurrency" / "05_http_server" / "static" / "demo.png"
    data_uri = encode_image_to_data_uri(sample_png)
    fake_resp = SimpleNamespace(
        output=[
            SimpleNamespace(
                type="message",
                role="assistant",
                content=[
                    SimpleNamespace(
                        text=json.dumps(
                            {"1": "no", "2": "no", "3": "no", "4": "no", "5": "no", "6": "no", "7": "no"},
                            ensure_ascii=False,
                        )
                    )
                ],
            )
        ]
    )
    extracted = extract_assistant_text(fake_resp)
    parsed = json.loads(extracted or "{}")
    print("[Mock 模式] 本地图片 Data URI 前缀:", data_uri[:45] + "...")
    print("[Mock 模式] 解析后审核结果:", parsed)


def main() -> None:
    parser = argparse.ArgumentParser(description="多模态图片内容审核与视觉问答")
    parser.add_argument("--image", type=Path, default=None, help="本地图片路径")
    parser.add_argument("--url", default=DEFAULT_IMAGE_URL, help="在线图片 URL（未传 --image 时使用）")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--mock", action="store_true", help="离线验证图片编码与响应提取逻辑")
    args = parser.parse_args()

    if args.mock:
        run_mock_demo()
        return

    image_input = encode_image_to_data_uri(args.image) if args.image else args.url
    client = create_ark_responses_client()
    response = client.responses.create(
        model=args.model,
        input=[
            {
                "role": "user",
                "content": [
                    {"type": "input_image", "image_url": image_input},
                    {"type": "input_text", "text": AUDIT_PROMPT},
                ],
            }
        ],
    )
    text = extract_assistant_text(response)
    print("审核输出:\n", text)


if __name__ == "__main__":
    main()
