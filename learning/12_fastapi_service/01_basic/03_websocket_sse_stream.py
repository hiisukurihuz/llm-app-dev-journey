"""01 · 流式传输对照：WebSocket 全双工通信 vs SSE（Server-Sent Events）单向流

★ 重点：大模型推理流式输出首选 SSE 而非 WebSocket：
- SSE：基于标准 HTTP，天然兼容反向代理/CDN、断线自动重连，适合「客户端发一次请求 -> 服务端持续吐 Token」；
- WebSocket：全双工长连接、协议开销极低，适合实时语音对话、多人协同白板等高频双向交互。

启动：
    cd learning/12_fastapi_service/01_basic
    uvicorn 03_websocket_sse_stream:app --reload
"""

import asyncio
from typing import AsyncIterator

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, StreamingResponse

app = FastAPI(title="WebSocket 与 SSE 流式传输示例")

DEMO_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>SSE & WebSocket Demo</title></head>
<body>
  <h3>SSE / WebSocket 流式演示</h3>
  <button onclick="startSSE()">测试 SSE 流</button>
  <button onclick="sendWS()">发送 WebSocket 消息</button>
  <pre id="out"></pre>
  <script>
    const out = document.getElementById('out');
    function startSSE() {
      const es = new EventSource('/sse/chat?prompt=你好');
      es.onmessage = (e) => {
        if (e.data === '[DONE]') { es.close(); out.textContent += '\\n[SSE 结束]\\n'; return; }
        out.textContent += e.data;
      };
    }
    const ws = new WebSocket(`ws://${location.host}/ws`);
    ws.onmessage = (e) => { out.textContent += '\\n[WS] ' + e.data; };
    function sendWS() { ws.send('ping from browser'); }
  </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    return DEMO_HTML


async def _token_generator(prompt: str) -> AsyncIterator[str]:
    tokens = ["收到：", prompt, "。", "这是 ", "SSE ", "流式 ", "分块响应。"]
    for tok in tokens:
        await asyncio.sleep(0.02)
        yield f"data: {tok}\n\n"
    yield "data: [DONE]\n\n"


@app.get("/sse/chat")
async def sse_chat(prompt: str = "测试提问") -> StreamingResponse:
    # 踩坑：Nginx 等反向代理默认缓存响应，生产需配合 X-Accel-Buffering: no 禁用缓冲才能实时吐字
    headers = {"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    return StreamingResponse(_token_generator(prompt), media_type="text/event-stream", headers=headers)


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    await websocket.accept()

    async def heartbeat_push() -> None:
        count = 0
        try:
            while True:
                await asyncio.sleep(5)
                count += 1
                await websocket.send_text(f"服务端第 {count} 次心跳推送")
        except (WebSocketDisconnect, asyncio.CancelledError):
            pass

    push_task = asyncio.create_task(heartbeat_push())
    try:
        while True:
            msg = await websocket.receive_text()
            await websocket.send_text(f"已收到消息：{msg}")
    except WebSocketDisconnect:
        pass
    finally:
        # ★ 重点：连接断开后必须取消后台推送协程，防止僵尸任务堆积泄漏内存
        push_task.cancel()
        await asyncio.gather(push_task, return_exceptions=True)
