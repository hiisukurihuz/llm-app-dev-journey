"""01 · FastAPI 中间件洋葱模型、CORS、全局异常处理、后台任务与异步并发要点

启动（进到目录后运行，或使用模块导入测试）：
    cd learning/12_fastapi_service/01_basic
    uvicorn 02_middleware_cors_bg:app --reload
"""

import asyncio
import time
import uuid

from fastapi import BackgroundTasks, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

app = FastAPI(title="FastAPI 工程治理示例")

# 内存通知日志（避免示例运行向仓库目录写本地文件）
NOTIFICATION_LOG: list[str] = []


# ============================================================
# 1. 全局异常处理（统一错误信封，关联 request_id 方便排查）
# ============================================================
@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "N/A")
    return JSONResponse(
        status_code=400,
        content={"code": "INVALID_ARGUMENT", "message": str(exc), "request_id": request_id},
    )


# ============================================================
# 2. 中间件洋葱模型（★ 重点：FastAPI/Starlette 中「后注册的中间件包裹在最外层，最先接收请求」）
#    执行顺序：add_request_id -> add_process_time -> access_log -> 路由函数 -> 逐层返回
# ============================================================
@app.middleware("http")
async def access_log_middleware(request: Request, call_next):
    request_id = getattr(request.state, "request_id", "N/A")
    response = await call_next(request)
    print(f"[Access] id={request_id} {request.method} {request.url.path} -> {response.status_code}")
    return response


@app.middleware("http")
async def add_process_time_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{elapsed:.4f}"
    return response


@app.middleware("http")
async def add_request_id_middleware(request: Request, call_next):
    request_id = uuid.uuid4().hex[:8]
    request.state.request_id = request_id
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


# ============================================================
# 3. CORS 跨域配置（必须显式 expose_headers，前端 JS 才能读取自定义响应头）
# ============================================================
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-Process-Time"],
    max_age=600,
)


class OrderCreate(BaseModel):
    product_id: int
    quantity: int = 1


def record_order_notification(order_id: int, email: str) -> None:
    NOTIFICATION_LOG.append(f"订单 {order_id} 通知已发送至 {email}")


# ============================================================
# 4. 异步 vs 同步路由、后台任务与异常触发演示
# ============================================================
@app.get("/async-demo")
async def async_route(request: Request) -> dict:
    # 踩坑：async def 路由运行在单线程事件循环中，绝不可调用同步阻塞 time.sleep() / requests.get() 否则会卡死全局并发
    await asyncio.sleep(0.05)
    return {"mode": "async", "request_id": getattr(request.state, "request_id", "N/A")}


@app.get("/sync-demo")
def sync_route(request: Request) -> dict:
    # FastAPI 会自动把普通 def 同步路由丢入 AnyIO 工作线程池执行，避免阻塞事件循环
    time.sleep(0.05)
    return {"mode": "threadpool", "request_id": getattr(request.state, "request_id", "N/A")}


@app.post("/orders")
async def create_order(body: OrderCreate) -> dict:
    if body.quantity <= 0:
        raise ValueError("购买数量必须大于 0")
    return {"order_id": "ORD001", "product_id": body.product_id, "quantity": body.quantity}


@app.post("/orders/{order_id}/notify")
async def notify_order(order_id: int, email: str, background_tasks: BackgroundTasks) -> dict:
    # BackgroundTasks 在响应发送给客户端之后执行，适合非强一致性的发信、日志归档
    background_tasks.add_task(record_order_notification, order_id, email)
    return {"message": f"订单 {order_id} 的通知任务已加入后台队列"}
