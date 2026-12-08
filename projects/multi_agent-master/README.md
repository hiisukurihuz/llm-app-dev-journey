# ITS 多智能体智能客服系统（教学骨架）

> 整包纳入的课程项目，保留下载包原目录名 `multi_agent-master/`。技术总览与面试问答见 [PROJECT_TECHNICAL_DOCUMENTATION.md](PROJECT_TECHNICAL_DOCUMENTATION.md)，分章实现教程见 [TEACH_DOC/](TEACH_DOC/)。

**解决谁的什么问题**：企业技术支持场景，用户问「设备故障 / 服务站位置 / 实时资讯」时，由 Orchestrator 调度 Technical Agent 与 Service Agent 协同，结合知识库 RAG、MCP 工具与高德地图 API 作答，并用 SSE 流式推送思考过程。

**技术栈**：LangChain Agents / LangGraph · FastAPI + Uvicorn · ChromaDB + 本地 Embedding · MCP · SSE · MySQL/MariaDB · Vue + Vite（两个前端）· jieba / scikit-learn。

## 目录

| 路径 | 内容 |
|---|---|
| `backend/app/` | 主服务骨架：多智能体（`multi_agent/`）、配置、数据库连接池、工具、日志、schemas、维修站建表与 19 条示例数据 SQL |
| `backend/knowledge/` | 知识库服务：FastAPI 入口与上传 / 查询路由、文档解析、向量化入库、检索与重排、上传 CLI |
| `front/agent_web_ui/` | 客服对话前端（`its-vue`） |
| `front/knowlege_platform_ui/` | 知识库管理前端 |
| `TEACH_DOC/` | 7 章分章教程 + 架构图 / 效果图 |
| `PROJECT_TECHNICAL_DOCUMENTATION.md` | 技术文档、难点与面试问答 |

## 当前状态：知识库入口已补，主服务仍缺

按包内实物核对（不照抄教程）：

| 服务 | 入口 | 状态 |
|---|---|---|
| 主服务 `backend/app/` | `api/main.py` 未提供 | 仍需按教程补齐，不能启动 |
| 知识库 `backend/knowledge/` | `api/main.py` 已补，提供 `create_fast_api()` | 入口已具备，未端到端实测 |

知识库服务从 `backend/knowledge/` 目录直接运行 `python api/main.py`（代码中绑定 `8001`）。教程里的 `python -m uvicorn api.main:app --reload --port 8001` **当前不能直接使用**：`main.py` 只在 `__main__` 块内创建 `app`，模块级没有导出 `app`；若要用 uvicorn 子命令，需先补模块级应用实例（如 `app = create_fast_api()`）。

主服务仍缺 `api/main.py`；两个前端仍是 `npm run dev`。运行效果、性能指标一律「待测」，不填估算值。

## 配置

两个后端各有 `.env`（真实密钥，**不进库**），同目录已备好脱敏模板：

```powershell
Copy-Item backend/app/.env.example backend/app/.env
Copy-Item backend/knowledge/.env.example backend/knowledge/.env
# 填入 DeepSeek / 阿里云百炼 / 高德地图 / 火山引擎 / MySQL 的真实值
```

依赖清单：`backend/app/requirements.txt`、`backend/knowledge/requirements.txt`；前端用各自的 `package-lock.json` 复现。

## 不进版本库的内容与理由

按仓库根 `.gitignore` 排除：两处 `.env`（真实密钥）、`backend/knowledge/.venv/`（整包约 2 GB，含 torch / onnxruntime 等）、两个 `node_modules/` 与 `.vite/`、`chroma_kb/`（向量库持久化 `chroma.sqlite3`）、`data/tmp/`（临时教程与上传暂存）、`*.log` / `*.cache` / `*.exe` / `*.egg-info`、`.idea` / `.vscode`。这些都能由 `pip install` / `npm install` / 入库脚本重建，提交只会让仓库膨胀并泄露密钥。

## 已知限制

- 主服务 `backend/app/api/main.py` 仍未提供；知识库入口未在本机端到端实测。
- 依赖多个外部付费 API 与本地 MySQL，clone 后不能直接运行。
- `database_init_repair_shops.sql` 含 19 条示例网点数据（地址 / 电话 / 经理电话），会随仓库公开；如不希望公开，执行前先脱敏。
- 目录名带 `-master` 是下载包原样保留，与 `projects/` 下编号占位项目不是一套命名；后续若单独拆仓库再统一。
- 同一 Chroma 库仍不宜多进程同时写；目前靠 `main.py` 的端口预检拦住"起第二个服务"。

## 已修复（2026-12-08）

| 问题 | 原来的表现 | 修法 | 位置 |
|---|---|---|---|
| 上传失败时报错失真 | `finally` 里引用尚未赋值的 `temp_file_path`，抛 `UnboundLocalError`，把真实原因（磁盘满 / 目录不可写）盖掉 | 进入 `try` 前先 `temp_file_path = None` | `api/routers.py` |
| import 即加载模型 | 模块顶层创建三个服务，`uvicorn --reload` 每次热重载都重新打开 Chroma，起第二个进程直接抢锁 | 改成 `_get_service()` 惰性单例（加锁 + 双重检查），首个请求才初始化 | `api/routers.py` |
| 上传文件名未过滤 | 客户端传 `../../x.md` 可把文件写到临时目录之外 | `os.path.basename()` 只取文件名，空名返回 400 | `api/routers.py` |
| 主动抛的 4xx 被吞成 500 | `except Exception` 把 `HTTPException(400)` 也包成 500 | 先 `except HTTPException: raise` 再兜底 500 | `api/routers.py` |
| 同步调用阻塞事件循环 | 检索与调模型直接在 `async` 函数里跑，单次请求期间整个服务不响应 | 一并放进 `run_in_threadpool`（含首次加载模型） | `api/routers.py` |

所有改动处在代码里用 `[2026-12-08 修改]` 注释标出，可直接对照。
