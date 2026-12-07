# ITS 多智能体智能客服系统（教学骨架）

> 整包纳入的课程项目，保留下载包原目录名 `multi_agent-master/`。技术总览与面试问答见 [PROJECT_TECHNICAL_DOCUMENTATION.md](PROJECT_TECHNICAL_DOCUMENTATION.md)，分章实现教程见 [TEACH_DOC/](TEACH_DOC/)。

**解决谁的什么问题**：企业技术支持场景，用户问「设备故障 / 服务站位置 / 实时资讯」时，由 Orchestrator 调度 Technical Agent 与 Service Agent 协同，结合知识库 RAG、MCP 工具与高德地图 API 作答，并用 SSE 流式推送思考过程。

**技术栈**：LangChain Agents / LangGraph · FastAPI + Uvicorn · ChromaDB + 本地 Embedding · MCP · SSE · MySQL/MariaDB · Vue + Vite（两个前端）· jieba / scikit-learn。

## 目录

| 路径 | 内容 |
|---|---|
| `backend/app/` | 主服务骨架：多智能体（`multi_agent/`）、配置、数据库连接池、工具、日志、schemas |
| `backend/knowledge/` | 知识库服务骨架：文档解析、向量化入库、检索、上传 CLI |
| `front/agent_web_ui/` | 客服对话前端（`its-vue`） |
| `front/knowlege_platform_ui/` | 知识库管理前端 |
| `TEACH_DOC/` | 7 章分章教程 + 架构图 / 效果图 |
| `PROJECT_TECHNICAL_DOCUMENTATION.md` | 技术文档、难点与面试问答 |

## 当前状态：源码骨架，不能直接跑

按包内实物核对（不照抄教程）：两个 `api/` 目录只有 `__init__.py`，没有 `api/main.py`，也没有 `app = FastAPI(...)` 应用工厂；`services/`、`repositories/` 多处同样是空壳。教程给出的启动命令

```powershell
python -m uvicorn api.main:app --reload --port 8000   # 主服务
python -m uvicorn api.main:app --reload --port 8001   # 知识库服务
npm run dev                                          # 两个前端
```

**当前执行会失败**，入口代码需按 `TEACH_DOC` 分章补齐。本仓库只做归档：运行效果、性能指标一律写「待测」，不填估算值。

## 配置

两个后端各有 `.env`（真实密钥，**不进库**），同目录已备好脱敏模板：

```powershell
Copy-Item backend/app/.env.example backend/app/.env
Copy-Item backend/knowledge/.env.example backend/knowledge/.env
# 填入 DeepSeek / 阿里云百炼 / 高德地图 / 火山引擎 / MySQL 的真实值
```

依赖清单：`backend/app/requirements.txt`、`backend/knowledge/requirements.txt`；前端用各自的 `package-lock.json` 复现。

## 不进版本库的内容与理由

按仓库根 `.gitignore` 排除：两处 `.env`（真实密钥）、`backend/knowledge/.venv/`（整包约 2 GB，含 torch / onnxruntime 等）、两个 `node_modules/` 与 `.vite/`、`chroma_kb/`（向量库持久化 `chroma.sqlite3`）、`*.log` / `*.cache` / `*.exe` / `*.egg-info`、`.idea` / `.vscode`。这些都能由 `pip install` / `npm install` / 入库脚本重建，提交只会让仓库膨胀并泄露密钥。

## 已知限制

- 入口未随包提供，需按 7 章教程补齐后才能端到端跑通；未在本机实测。
- 依赖多个外部付费 API 与本地 MySQL，clone 后不能直接运行。
- 目录名带 `-master` 是下载包原样保留，与 `projects/` 下编号占位项目不是一套命名；后续若单独拆仓库再统一。
