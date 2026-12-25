# 12 · 服务化（FastAPI）

> 状态：🚧 进行中 ｜ 前置：05_rag、09_agent
> 已落地：`01_basic`（路由校验/中间件追踪/CORS/后台任务/SSE & WebSocket/SQLAlchemy ORM CRUD）与 `05_Comprehensive_demo`（电商商品管理全栈 CRUD）；`02`/`03`/`04` 仍为规划骨架。

## 这个模块解决什么问题

把 `05_rag` 和 `09_agent` 从"命令行脚本"变成"可交付的 HTTP 服务"：路由契约与 Pydantic 校验、洋葱中间件与请求追踪、SSE 流式输出与 WebSocket 通信、异步并发隔离、SQLAlchemy ORM 持久化，以及容器化部署准备。

## 知识点

- [x] FastAPI 基础：路由、路径/查询/请求体参数、依赖注入（`Depends` + `yield`）
- [x] `response_model` 与 `response_class` 分工（数据契约 vs 响应载体）
- [x] 洋葱中间件（`X-Request-ID` / `X-Process-Time`）、CORS 跨域与 `expose_headers`
- [x] 全局异常处理、统一错误结构与 `BackgroundTasks` 后台任务
- [x] 异步并发防阻塞要点（`async def` 严禁阻塞事件循环 vs `def` 自动进线程池）
- [x] 流式输出对照：SSE（`StreamingResponse` + `text/event-stream`）vs `WebSocket`
- [x] SQLAlchemy ORM CRUD：`lifespan` 生命周期、Pydantic v2 `ConfigDict`、环境变量切换数据库
- [ ] 把 RAG 封装成 `/chat` 服务（`02_rag_service/`）
- [ ] 把 Agent 封装成 `/agent` 服务（`03_agent_service/`）
- [ ] Dockerfile、docker-compose 与压测（QPS / P95 延迟，`04_deploy/`）

## 目录

| 子目录 | 内容 | 状态 |
|---|---|---|
| `01_basic/` | `basic.py`（订单 CRUD 基础） | ✅ |
| `01_basic/` | `02_middleware_cors_bg.py`（中间件洋葱模型、CORS、统一异常、后台任务） | ✅ |
| `01_basic/` | `03_websocket_sse_stream.py`（SSE 单向流式 vs WebSocket 全双工通信） | ✅ |
| `01_basic/` | `04_sqlalchemy_orm_crud.py`（`lifespan` + SQLAlchemy ORM 用户 CRUD） | ✅ |
| `05_Comprehensive_demo/` | 电商商品管理：SQLAlchemy + MySQL + Pydantic + 原生前端 CRUD | ✅ 已实跑 |
| `02_rag_service/` | RAG HTTP 服务封装 | 规划 |
| `03_agent_service/` | Agent HTTP 服务封装 | 规划 |
| `04_deploy/` | Dockerfile、docker-compose、启动脚本 | 规划 |

## 怎么跑

```powershell
# 1) 运行 01_basic 进阶服务（以中间件 / SSE / ORM 为例）
cd D:\PythonProject\llm-app-dev-journey\learning\12_fastapi_service\01_basic
uvicorn 02_middleware_cors_bg:app --reload
uvicorn 03_websocket_sse_stream:app --reload
uvicorn 04_sqlalchemy_orm_crud:app --reload   # 默认内存 SQLite 零配置即跑；在 .env 填 DATABASE_URL 可切 MySQL

# 2) 运行综合案例（需要本地 MySQL 导入 sql/01_create_datebase.sql 与 02_insert_data.sql）
cd D:\PythonProject\llm-app-dev-journey\learning\12_fastapi_service\05_Comprehensive_demo
python main.py
# 打开 http://127.0.0.1:8000/        管理页面
# 打开 http://127.0.0.1:8000/docs    接口文档
```

> 数字开头的目录名不是合法 Python 包名，因此需进入具体子目录后再启动 `uvicorn` 或 `python main.py`。

## 验收标准（能脱稿讲清）

1. FastAPI 中间件注册顺序与洋葱执行顺序的关系；如何用 `X-Request-ID` 贯穿全链路日志？
2. `async def` 路由里不小心写了 `time.sleep()` 或同步 `requests.get()` 会发生什么？与普通 `def` 路由的线程模型差异？
3. LLM 对话接口为什么优先选 SSE（`text/event-stream`）而不是 WebSocket？反向代理层需要注意什么缓冲坑？
4. 为什么 ORM 更新入参 Schema 不能暴露主键 `id`，邮箱冲突应返回 `409` 而非 `404`？
5. Docker 部署时如何隔离 `.env` 密钥与大体积本地模型权重（不打进镜像）？

## 我的改造 / 踩坑

- **洋葱中间件注册顺序**：Starlette 中后注册的中间件包裹在最外层，因此将 `add_request_id` 放在最底部注册以保证内层耗时日志与全局异常处理器都能取到 `request.state.request_id`。
- **异步防卡死与协程回收**：`02_middleware_cors_bg.py` 对照 `async def` 与同步线程池；`03_websocket_sse_stream.py` 在断开连接的 `finally` 中显式 `cancel()` 后台推送协程，避免长连接断开后产生僵尸任务。
- **ORM 现代化与零外部依赖兜底**：`04_sqlalchemy_orm_crud.py` 采用 `lifespan` 替代已弃用的 `on_event("startup")`，默认以内存 SQLite + `StaticPool` 保障无 MySQL 环境可直接测试验证，同时保留 `DATABASE_URL` 环境变量切换真实库。
- **综合案例工程化细节**：`05_Comprehensive_demo` 静态资源按 `__file__` 锚定且只挂载 `static/` 子目录最小化暴露面；列表模型与详情模型分层隔离敏感字段；前端用 `textContent` 防 XSS。
