# ITS 智能客服与知识库平台 —— 全栈技术架构

**主题**：技术栈和ITS项目说明

**时长**: 1节课

 **讲师**：张鹏

 **版本**：v1.0 



##  0、环境准备与安装

### 0.1 必需软件清单

| 软件 | 版本要求 | 用途 | 安装方式 |
|------|---------|------|----------|
| **Python** | 3.10+ | 后端开发 | [python.org](https://www.python.org/) |
| **Node.js** | 18.x LTS | 前端构建工具 | [nodejs.org](https://nodejs.org/) |
| **MariaDB** | 10.6+ | 数据库服务 | [mariadb.org](https://mariadb.org/) |

---

### 0.2 Node.js 安装步骤

#### Windows系统

**1. 下载安装包**
- 访问 [Node.js官网](https://nodejs.org/)
- 下载 **LTS版本**（长期支持版，推荐 v18.17.0 或更高）
- 选择 `.msi` 安装包（64位系统选 x64）

**2. 执行安装**
```bash
# 双击安装包，按默认选项安装即可
# ✅ 建议勾选 "Automatically install necessary tools" (自动安装必要工具)
```

**3. 验证安装**
```bash
node --version    # 应输出 v18.x.x 或更高
npm --version     # 应输出 9.x.x 或更高
```

**4. 配置国内镜像（加速npm）**
```bash
# 使用淘宝镜像源（强烈推荐）
npm config set registry https://registry.npmmirror.com

# 验证配置
npm config get registry
# 应输出: https://registry.npmmirror.com/
```

#### macOS/Linux系统

```bash
# macOS (使用Homebrew)
brew install node@18

# Ubuntu/Debian
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt-get install -y nodejs

# 验证
node --version
npm --version

# 配置镜像
npm config set registry https://registry.npmmirror.com
```

---

### 0.3 前端项目初始化

#### 安装依赖

```bash
# 进入知识库平台前端目录
cd F:\its_multi_agent\front\knowlege_platform_ui

# 安装所有依赖（首次运行必做，可能需要2-5分钟）
npm install

# 如果安装慢或报错，检查镜像配置
npm config get registry
# 如果不是 npmmirror.com，重新设置
npm config set registry https://registry.npmmirror.com
npm cache clean --force
npm install
```

**预期输出**:
```
added 150 packages in 30s
20 packages are looking for funding
  run `npm fund` for details
```

#### 启动开发服务器

```bash
# 启动Vite开发服务器
npm run dev

# 预期输出:
# VITE v5.0.0  ready in 500 ms
#
# ➜  Local:   http://localhost:5173/
# ➜  Network: use --host to expose
# ➜  press h + enter to show help
```

**访问地址**: 
- 前端界面: http://localhost:5173
- 如果端口被占用，会自动切换到 5174、5175 等

---

### 0.4 常见问题排查

#### Q1: npm install 报错 `ECONNRESET` 或超时

**原因**: 网络问题，无法访问npm官方源

**解决方案**:
```bash
# 1. 切换为淘宝镜像
npm config set registry https://registry.npmmirror.com

# 2. 清理缓存
npm cache clean --force

# 3. 重新安装
npm install
```

#### Q2: 端口5173被占用

**症状**: 
```
Port 5173 is in use, trying another one...
```

**解决方案A**（推荐）: 让Vite自动切换端口
- Vite会自动尝试 5174、5175 等端口
- 直接使用显示的端口号即可

**解决方案B**: 手动指定端口
```javascript
// vite.config.js
export default defineConfig({
  server: {
    port: 5180  // 改为其他端口
  }
})
```

#### Q3: Node.js版本过低

**症状**:
```
Error: Requires Node.js >= 18.0.0
```

**解决方案**:
```bash
# 检查当前版本
node --version  # 必须 >= 18.0.0

# Windows: 卸载旧版本，从官网下载新版本
# macOS: 使用nvm管理多版本
brew install nvm
nvm install 18
nvm use 18

# Linux: 使用nvm
# 参考: https://github.com/nvm-sh/nvm
```

#### Q4: npm命令找不到

**Windows**:
```bash
# 重启PowerShell/CMD，让环境变量生效
# 或者手动添加到PATH:
# C:\Program Files\nodejs\
```

**macOS/Linux**:
```bash
# 检查node是否在PATH中
which node

# 如果没有，添加到PATH
export PATH=$PATH:/usr/local/bin
```

---

### 0.5 完整项目启动流程

**终端1 - 启动ITS智能客服后端**:
```bash
cd F:\its_multi_agent\backend\app
.\.venv\Scripts\Activate.ps1
python -m uvicorn api.main:app --reload --port 8000

# 访问: http://localhost:8000/docs
```

**终端2 - 启动知识库后端**:
```bash
cd F:\its_multi_agent\backend\knowledge
.\.venv\Scripts\Activate.ps1
python -m uvicorn api.main:app --reload --port 8001

# 访问: http://localhost:8001/docs
```

**终端3 - 启动知识库前端**:
```bash
cd F:\its_multi_agent\front\knowlege_platform_ui
npm run dev

# 访问: http://localhost:5173
```

**最终效果**:
- 🖥️ 前端界面: http://localhost:5173
- 📚 API文档(ITS): http://localhost:8000/docs
- 📚 API文档(Knowledge): http://localhost:8001/docs

---

##  1、概览

本项目主要围绕 **ITS（Intelligent Technical Service）智能客服系统** 与 **ITS 知识库平台** 两大核心项目展开，涵盖 **两个前端 + 两个后端** 的完整技术栈，构建从需求分析 → 架构设计 → 编码实现 → 全链路能力。

| 项目                 | 类型             | 核心价值                                                     |
| -------------------- | ---------------- | ------------------------------------------------------------ |
| **ITS 智能客服系统** | 多智能体对话系统 | 实现“调度-技术-业务”三层智能体协作，支持服务站导航、技术问答等复杂场景 |
| **ITS 知识库平台**   | RAG 文档问答系统 | 支持私域知识上传、向量化存储、语义检索与生成式问答           |



**四大项目联动关系**

![](images/1、四大项目关系.png)



**ITS智能客服效果如下：**

![](images/6、its项目演示效果.png)



**知识库平台效果如下：**

![](images/知识库后台界面.png)





## 2、ITS 智能客服（多智能体架构）

### 1.1 技术栈全景

| 层级             | 技术选型                               | 说明                           |
| ---------------- | -------------------------------------- | ------------------------------ |
| **语言**         | Python 3.10                              | 主力开发语言                   |
| **Web 框架**     | FastAPI >=0.115.0                        | 高性能异步框架                 |
| **服务器**       | Uvicorn >=0.32.0                         | 高性能ASGI服务器               |
| **智能体框架**   | **LangChain Agents (v1.3+)** + **LangGraph** | **基于状态图的多Agent编排框架** |
| **LLM 接入**     | LangChain-OpenAI (兼容DeepSeek、阿里云百炼) | 统一接口，模型可替换           |
| **外部工具协议** | **MCP (Model Context Protocol)**         | 标准化连接地图、搜索等外部服务 |
| **数据库**       | MySQL + `pymysql` + `dbutils.PooledDB`   | 连接池保障高并发稳定性         |
| **数据验证**     | `pydantic`                               | 运行时类型检查与序列化         |
| **HTTP 客户端**  | `httpx`(异步)、`requests`(同步)          | 外部 API 调用                  |
| **日志**         | Python `logging`                         | 结构化日志输出                 |

### 1.2 分层架构设计

系统代码组织在 `backend/app` 下，主要分为以下几层：

**实际项目目录结构**:
```
backend/app/
├── api/                    # Presentation Layer (表现层)
│   ├── routers.py         # API路由定义 (/api/query, /api/user_sessions)
│   └── main.py            # FastAPI应用入口(未使用,直接通过routers.py)
├── services/              # Application Layer (应用层)
│   ├── agent_service.py   # 多智能体服务核心逻辑
│   └── session_service.py # 会话管理服务
├── multi_agent/           # Core Agents Layer (核心智能体层)
│   ├── orchestrator_agent.py    # 协调智能体(LangChain Agent)
│   ├── technical_agent.py       # 技术顾问智能体
│   ├── service_agent.py         # 全能业务智能体
│   └── agent_factory.py         # 智能体工厂(工具注册)
├── infrastructure/        # Infrastructure Layer (基础设施层)
│   ├── ai/
│   │   ├── openai_client.py     # LLM客户端封装
│   │   └── prompt_loader.py     # 提示词加载器
│   ├── mcp/               # MCP协议实现
│   ├── logging/
│   │   └── logger.py      # 日志配置
│   └── database.py        # 数据库连接池
├── prompts/               # 提示词模板目录
│   └── orchestrator_v1.txt # 协调智能体提示词
├── schemas/               # Pydantic数据模型
│   ├── request.py         # 请求模型定义
│   └── response.py        # 响应模型定义
├── config/                # 配置管理
│   └── settings.py        # 环境变量配置
├── repositories/          # 数据访问层
├── user_memories/         # 用户记忆存储
├── logs/                  # 日志文件
├── .env                   # 环境变量配置
└── requirements.txt       # Python依赖列表
```

#### 1. Presentation Layer (表现层)

**位置**: `api/routers.py`

**职责**: 处理 HTTP 请求与响应，定义 API 路由和数据模型 (Schemas)。

**关键组件**:
- `routers.py`: 定义 `/api/query` (对话接口) 和 `/api/user_sessions` (会话查询)
- `schemas/request.py`: Pydantic 模型定义请求结构

**实际代码示例** ([routers.py](file:///F:/its_multi_agent/backend/app/api/routers.py)):

```python
from fastapi.routing import APIRouter
from starlette.responses import StreamingResponse
from schemas.request import ChatMessageRequest
from services.agent_service import MultiAgentService

router = APIRouter()

@router.post("/api/query", summary="智能体对话接口")
async def query(request_context: ChatMessageRequest) -> StreamingResponse:
    """
    SSE返回数据（流式响应）
    响应头中：text/event-stream
    """
    # 1. 获取请求上下文的属性
    user_id = request_context.context.user_id
    user_query = request_context.query
    
    logger.info(f"用户 {user_id} 发送的待处理任务 {user_query}")
    
    # 2. 调用AgentService（智能体的业务服务类）
    async_generator_result = MultiAgentService.process_task(
        request_context, flag=True
    )
    
    # 3. 封装结果到StreamingResponse中
    return StreamingResponse(
        content=async_generator_result,
        status_code=200,
        media_type="text/event-stream"
    )
```

**交互流程**:
1. 接收前端 POST 请求到 `/api/query`
2. 解析 `ChatMessageRequest` 中的用户查询和上下文
3. 调用 `MultiAgentService.process_task()` 启动智能体执行流
4. 通过 SSE (Server-Sent Events) 流式返回结果

#### 2. Application Layer (应用层)

**位置**: `services/`

**职责**: 编排业务流程，管理会话状态，处理智能体执行流。

**关键组件**:
- `agent_service.py`: 核心业务入口，负责初始化对话上下文，启动智能体运行器 (Runner)
- `session_service.py`: 管理用户会话历史和上下文记忆

**实际代码示例** ([agent_service.py](file:///F:/its_multi_agent/backend/app/services/agent_service.py)):

```python
class MultiAgentService:
    """多智能体服务类"""
    
    @staticmethod
    async def process_task(request_context, flag=False) -> AsyncGenerator[str, None]:
        """
        处理用户任务请求
        
        Args:
            request_context: 请求上下文，包含 query 和 context
            flag: 是否启用调试模式
            
        Yields:
            SSE 格式的数据流
        """
        try:
            # 1. 提取用户信息
            user_id = request_context.context.user_id
            session_id = request_context.context.session_id
            user_query = request_context.query
            
            logger.info(f"[AgentService] 用户 {user_id} 发起查询: {user_query}")
            
            # 2. 发送初始思考信号
            thinking_start = {
                "status": "STREAMING",
                "content": {
                    "kind": "THINKING",
                    "text": "🤔 正在分析您的问题...\n"
                }
            }
            yield f"data: {json.dumps(thinking_start, ensure_ascii=False)}\n\n"
            await asyncio.sleep(0.5)
            
            # 3. 创建 Orchestrator Agent (LangChain Agent)
            agent = await create_orchestrator_agent()
            
            # 4. 流式执行 Orchestrator Agent
            answer = ""
            async for event in stream_orchestrator_execution(agent, user_query):
                sse_data = {
                    "status": "STREAMING",
                    "content": event
                }
                yield f"data: {json.dumps(sse_data, ensure_ascii=False)}\n\n"
                
                if event.get("kind") == "ANSWER":
                    answer += event.get("text", "")
            
            # 5. 保存会话到数据库
            session_service.save_session_message(user_id, session_id, {
                'role': 'user',
                'content': user_query
            })
            session_service.save_session_message(user_id, session_id, {
                'role': 'assistant',
                'content': answer
            })
            
        except Exception as e:
            logger.error(f"[AgentService] 处理请求失败: {str(e)}")
            error_data = {
                "status": "ERROR",
                "content": {"kind": "PROCESS", "text": f"处理失败: {str(e)}"}
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
```

**核心流程**:
1. 接收并解析用户请求
2. 创建 LangChain Orchestrator Agent
3. 流式执行智能体，实时推送SSE事件
4. 收集完整回答并保存到会话数据库

#### 3. Core Agents Layer (核心智能体层)

**位置**: `multi_agent/`

**职责**: 定义具体的智能体角色、提示词 (Prompts) 和工具集 (Tools)。

**关键组件**:
- `orchestrator_agent.py`: **协调智能体**，作为总控入口，负责意图识别和任务分发
- `technical_agent.py`: **技术顾问智能体**，专注于解答技术维修类问题
- `service_agent.py`: **全能业务智能体**，专注于服务站查询、导航等业务办理
- `agent_factory.py`: **智能体工厂**，统一管理工具注册和Agent创建

**实际代码示例** ([orchestrator_agent.py](file:///F:/its_multi_agent/backend/app/multi_agent/orchestrator_agent.py)):

```python
"""
协调智能体 (Orchestrator Agent) - LangChain 版本
负责根据用户意图分发任务到不同的专业智能体
"""
from langchain.agents import create_agent
from infrastructure.ai.openai_client import main_llm
from infrastructure.ai import prompt_loader
from multi_agent.agent_factory import AGENT_TOOLS

# ==================== 加载提示词 ====================
_prompt_template = prompt_loader.load_prompt("orchestrator_v1")

# ==================== 创建协调智能体 ====================
async def create_orchestrator_agent():
    """
    创建协调智能体(由 agent_factory 调用)
    
    Returns:
        CompiledStateGraph: LangChain Agent(StateGraph 类型)
    """
    # 定义工具列表(从 AGENT_TOOLS 导入)
    tools = AGENT_TOOLS
    
    # 创建 Agent (新版 API)
    agent = create_agent(
        model=main_llm,
        tools=tools,
        system_prompt=_prompt_template
    )
    
    return agent

# ==================== 流式执行协调智能体 ====================
async def stream_orchestrator_execution(agent, user_query: str):
    """
    流式执行 Orchestrator Agent,实时输出思考过程和工具调用
    
    Yields:
        dict: SSE 格式的数据包 {kind: str, text: str}
    """
    try:
        # 1. 发送开始信号
        yield {
            "kind": "THINKING",
            "text": "🤖 Orchestrator Agent 已启动\n"
        }
        await asyncio.sleep(0.2)
        
        # 2. 使用 astream_events 流式执行 Agent(捕获所有事件)
        from langchain_core.runnables import RunnableConfig
        
        config = RunnableConfig()
        events_stream = agent.astream_events(
            {"messages": [{"role": "user", "content": user_query}]},
            config=config,
            version="v2"
        )
        
        tool_call_count = 0
        answer_chunks = []
        
        async for event in events_stream:
            event_type = event.get("event", "")
            
            # 捕获工具调用开始
            if event_type == "on_tool_start":
                tool_call_count += 1
                tool_name = event.get("name", "unknown")
                tool_input = event.get("data", {}).get("input", {})
                
                yield {
                    "kind": "THINKING",
                    "text": f" [步骤{tool_call_count}] 调用工具: {tool_name}\n   参数: {str(tool_input)[:150]}\n"
                }
                await asyncio.sleep(0.3)
            
            # 捕获工具调用结束
            elif event_type == "on_tool_end":
                tool_name = event.get("name", "unknown")
                tool_output = event.get("data", {}).get("output", "")
                
                yield {
                    "kind": "THINKING",
                    "text": f"✅ [步骤{tool_call_count}] 工具返回: {str(tool_output)[:100]}\n"
                }
                await asyncio.sleep(0.2)
            
            # 捕获 LLM 生成的答案片段
            elif event_type == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk", {})
                content = chunk.content if hasattr(chunk, 'content') else str(chunk)
                if content:
                    answer_chunks.append(content)
        
        # 3. 流式输出完整答案
        full_answer = "".join(answer_chunks)
        if full_answer:
            chunk_size = 50
            for i in range(0, len(full_answer), chunk_size):
                chunk = full_answer[i:i + chunk_size]
                yield {
                    "kind": "ANSWER",
                    "text": chunk
                }
                await asyncio.sleep(0.02)
                
    except Exception as e:
        yield {
            "kind": "PROCESS",
            "text": f"❌ 执行失败: {str(e)}"
        }
```

**设计模式**: 采用 **Agent as Tools (工具化智能体)** 模式。Orchestrator将专业Agent封装为LangChain Tool,通过函数调用获取结果,始终保持控制权。

**核心特性**:
1. ✅ 基于 `langchain.agents.create_agent()` 创建Agent
2. ✅ 子Agent封装为异步Tool函数 (`consult_technical_expert`, `query_service_station_and_navigate`)
3. ✅ Orchestrator通过Tool调用获取结果,不转移控制权
4. ✅ 使用 `astream_events()` 实现细粒度事件流监控
5. ✅ 实时捕获工具调用 (`on_tool_start`, `on_tool_end`)
6. ✅ 流式输出LLM生成内容 (`on_chat_model_stream`)
7. ✅ 支持打字机效果的前端展示

#### 4. Infrastructure Layer (基础设施层)

**位置**: `infrastructure/`

**职责**: 提供底层技术支持，与外部系统交互。

**关键组件**:
- `ai/openai_client.py`: LLM客户端封装(兼容DeepSeek、阿里云百炼)
- `ai/prompt_loader.py`: 提示词加载器，从 `prompts/` 目录读取模板
- `mcp/`: MCP 客户端实现，负责连接和管理 MCP 服务器
- `logging/logger.py`: 统一的日志配置
- `database.py`: 数据库连接池封装

**实际代码示例** ([openai_client.py](file:///F:/its_multi_agent/backend/app/infrastructure/ai/openai_client.py)):

```python
from langchain_openai import ChatOpenAI
from config.settings import settings

# 创建主LLM实例(兼容多种提供商)
main_llm = ChatOpenAI(
    model=settings.LLM_MODEL,
    api_key=settings.LLM_API_KEY,
    base_url=settings.LLM_BASE_URL,
    temperature=0.7,
    streaming=True  # 启用流式输出
)
```

**MCP集成**:
项目通过 MCP (Model Context Protocol) 协议集成外部工具:
- 地图服务: 高德地图 API (路径规划、地理编码)
- 搜索服务: Tavily Web Search
- 知识库服务: 联想官方知识平台 API

### 1.3 关键工作流

#### 1. 请求处理流

```mermaid
graph LR
    A[前端POST /api/query] --> B[routers.py接收]
    B --> C[MultiAgentService.process_task]
    C --> D[create_orchestrator_agent]
    D --> E[stream_orchestrator_execution]
    E --> F[SSE流式响应]
```

**实际流程**:
1. 前端发送 POST 请求到 `/api/query`
2. `routers.py` 的 `query()` 函数接收请求
3. 调用 `MultiAgentService.process_task(request_context)`
4. 创建 LangChain Orchestrator Agent
5. 流式执行并实时推送SSE事件
6. 前端通过 `ReadableStream` 接收并渲染

#### 2. 智能体编排流

```mermaid
graph TD
    A[Orchestrator分析意图] -->|Tool Call| B{判断类型}
    B -->|技术问题| C[TechnicalAgent Tool]
    B -->|服务问题| D[ServiceAgent Tool]
    C -->|内部调用| E[knowledge_tools/query_knowledge]
    C -->|内部调用| F[MCP/bailian_web_search]
    D -->|内部调用| G[service_station_tools]
    D -->|内部调用| H[MCP/map_uri]
    E --> I[返回字符串结果]
    F --> I
    G --> I
    H --> I
    I --> J[Orchestrator汇总]
    J --> K[输出给用户]
```

**说明**: 
- Orchestrator通过**Tool调用**而非Handoff机制调度子Agent
- 子Agent被封装为异步函数,返回字符串结果
- Orchestrator始终持有控制权,决定何时调用哪个Tool
- 这是**Agent as Tools**模式,相比Handoff更简洁、更易维护

**实际代码实现** ([orchestrator_agent.py](file:///F:/its_multi_agent/backend/app/multi_agent/orchestrator_agent.py#L64-L108)):

```python
# 使用 astream_events 捕获所有事件
async for event in events_stream:
    event_type = event.get("event", "")
    
    # 捕获工具调用开始
    if event_type == "on_tool_start":
        tool_name = event.get("name", "unknown")
        yield {
            "kind": "THINKING",
            "text": f" [步骤{tool_call_count}] 调用工具: {tool_name}\n"
        }
    
    # 捕获工具调用结束
    elif event_type == "on_tool_end":
        tool_output = event.get("data", {}).get("output", "")
        yield {
            "kind": "THINKING",
            "text": f"✅ 工具返回: {str(tool_output)[:100]}\n"
        }
    
    # 捕获 LLM 生成的答案片段
    elif event_type == "on_chat_model_stream":
        chunk = event.get("data", {}).get("chunk", {})
        content = chunk.content if hasattr(chunk, 'content') else str(chunk)
        answer_chunks.append(content)
```

#### 3. 流式响应流

**SSE数据格式**:
```json
data: {"status":"STREAMING","content":{"kind":"THINKING","text":"🤔 正在分析..."}}

data: {"status":"STREAMING","content":{"kind":"THINKING","text":" [步飤1] 调用工具: query_knowledge"}}

data: {"status":"STREAMING","content":{"kind":"ANSWER","text":"根据知识库..."}}

data: {"status":"FINISHED","content":{"kind":"ANSWER","text":""}}
```

**前端消费逻辑** (Vue 3):
```javascript
const response = await fetch('/api/query', {
  method: 'POST',
  body: JSON.stringify({ query, context })
})

const reader = response.body.getReader()
const decoder = new TextDecoder()

while (true) {
  const { done, value } = await reader.read()
  if (done) break
  
  const text = decoder.decode(value)
  const lines = text.split('\n')
  
  for (const line of lines) {
    if (line.startsWith('data: ')) {
      const data = JSON.parse(line.slice(6))
      
      if (data.content.kind === 'THINKING') {
        // 显示思考过程
        thinkingText.value += data.content.text
      } else if (data.content.kind === 'ANSWER') {
        // 打字机效果显示答案
        answerText.value += data.content.text
      }
    }
  }
}
```

### 1.4 关键设计

#### 1. 模块化提示词管理

**位置**: `prompts/` 目录

提示词 (Prompts) 从代码中剥离，存储在独立文件中，便于非技术人员维护和迭代。

**实际示例** ([prompts/orchestrator_v1.txt](file:///F:/its_multi_agent/backend/app/prompts/orchestrator_v1.txt)):

```txt
你是一个智能客服协调员(Orchestrator)，负责分析用户意图并分发任务。

## 你的职责
1. 分析用户问题的意图
2. 如果是技术问题，转交给 TechnicalAgent
3. 如果是服务问题，转交给 ServiceAgent
4. 不要直接回答具体的技术或服务问题

## 可用工具
- query_knowledge: 查询知识库
- web_search: 网络搜索
- query_service_stations: 查询服务站
- get_navigation_link: 获取导航链接

## 工作流程
1. 接收用户问题
2. 判断意图类型
3. 调用相应的工具或转交专业Agent
4. 汇总结果并返回给用户
```

**加载机制** ([prompt_loader.py](file:///F:/its_multi_agent/backend/app/infrastructure/ai/prompt_loader.py)):

```python
import os

def load_prompt(prompt_name: str) -> str:
    """从 prompts/ 目录加载提示词模板"""
    prompt_file = os.path.join(
        os.path.dirname(__file__), 
        "..", "..", "prompts", 
        f"{prompt_name}.txt"
    )
    
    with open(prompt_file, 'r', encoding='utf-8') as f:
        return f.read()

# 使用示例
orchestrator_prompt = load_prompt("orchestrator_v1")
```

#### 2. 连接池管理

**位置**: `infrastructure/database.py`

使用 `PooledDB` 管理数据库连接，避免频繁创建/销毁连接带来的开销。

```python
from dbutils.pooled_db import PooledDB
import pymysql

class DatabasePool:
    _pool = None
    
    @classmethod
    def get_pool(cls):
        if cls._pool is None:
            cls._pool = PooledDB(
                creator=pymysql,
                maxconnections=20,      # 最大连接数
                mincached=5,            # 初始化时创建的空闲连接数
                maxcached=10,           # 连接池里最多允许的空闲连接数
                blocking=True,          # 连接池满时是否阻塞
                host=settings.DB_HOST,
                port=settings.DB_PORT,
                user=settings.DB_USER,
                password=settings.DB_PASSWORD,
                database=settings.DB_NAME,
                charset='utf8mb4'
            )
        return cls._pool
```

#### 3. MCP 扩展性

**位置**: `infrastructure/mcp/`

通过 MCP (Model Context Protocol) 协议集成外部工具，使得系统可以轻松扩展新的能力（如接入新的搜索源或 API）而不破坏核心逻辑。

**MCP工具注册** ([agent_factory.py](file:///F:/its_multi_agent/backend/app/multi_agent/agent_factory.py)):

```python
from langchain_core.tools import tool
from infrastructure.mcp.amap_client import AMapClient
from infrastructure.mcp.tavily_client import TavilyClient

# 地图服务工具
@tool
def get_navigation_link(destination: str) -> str:
    """获取到目的地的导航链接"""
    amap = AMapClient()
    return amap.get_navigation_url(destination)

# 搜索服务工具
@tool
def web_search(query: str) -> str:
    """执行网络搜索"""
    tavily = TavilyClient()
    return tavily.search(query)

# 工具列表
AGENT_TOOLS = [
    get_navigation_link,
    web_search,
    # ... 其他工具
]
```

**优势**:
- ✅ 工具与Agent解耦，可独立开发和测试
- ✅ 新增工具只需在 `agent_factory.py` 中注册
- ✅ 支持热插拔，不影响核心业务逻辑



### 1.5 实际运行效果

#### 启动服务

```bash
cd F:\its_multi_agent\backend\app
.\.venv\Scripts\Activate.ps1
python -m api.main
```

**输出示例**:
```
INFO:     Started server process [12345]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

#### API测试

访问 Swagger UI: `http://127.0.0.1:8000/docs`

**请求示例**:
```json
POST /api/query
{
  "query": "帮我找个最近的维修站",
  "context": {
    "user_id": "user_001",
    "session_id": "session_20260907"
  }
}
```

**SSE响应流**:
```
data: {"status":"STREAMING","content":{"kind":"THINKING","text":"🤔 正在分析您的问题..."}}

data: {"status":"STREAMING","content":{"kind":"THINKING","text":"🤖 Orchestrator Agent 已启动"}}

data: {"status":"STREAMING","content":{"kind":"THINKING","text":" [步飤1] 调用工具: query_service_stations\n   参数: {'coords': '118.7969,32.0603'}"}}

data: {"status":"STREAMING","content":{"kind":"THINKING","text":"✅ [步飤1] 工具返回: 找到3个服务站"}}

data: {"status":"STREAMING","content":{"kind":"ANSWER","text":"根据您的位置，我找到了以下维修站："}}

data: {"status":"STREAMING","content":{"kind":"ANSWER","text":"\n\n1. **南京联想服务中心**\n   - 地址：玄武区中山路100号\n   - 距离：2.3公里"}}

data: {"status":"FINISHED","content":{"kind":"ANSWER","text":""}}
```

#### 前端展示效果

![](images/6、its项目演示效果.png)

**关键特性**:
- ✅ 实时显示思考过程（工具调用、API请求）
- ✅ 打字机效果逐字显示答案
- ✅ Markdown渲染（加粗、列表、链接等）
- ✅ 会话历史自动保存



##  3、ITS 智能客服前端（Vue 3 ）

### 3.1 技术栈全景

| 类别              | 技术                             | 作用                                 |
| ----------------- | -------------------------------- | ------------------------------------ |
| **框架**          | Vue 3 (Composition API)          | 组件化开发，逻辑复用                 |
| **构建工具**      | Vite                             | 极速冷启动 + HMR                     |
| **UI 库**         | Element Plus                     | 企业级组件（Input, Button, Loading） |
| **Markdown 渲染** | `marked` + `github-markdown.css` | 实时渲染 AI 返回的富文本             |
| **通信**          | `fetch` + `ReadableStream`       | 处理 SSE 流式响应                    |

------

### 3.2 分层架构设计

系统代码组织在 `front/its_front`，遵循标准的 Vue + Vite 项目结构：

\-  `src/`: 源代码目录

  \-  `assets/`: 静态资源（图片、样式文件）。

  \-  `App.vue`: 应用的根组件，通常包含主要的布局和对话窗口逻辑。

  \-  `main.js`: 入口文件，负责初始化 Vue 应用、引入 Element Plus 和全局样式。

  \-  `style.css`: 全局样式定义。



### 3.3 关键工作流

前端主要负责与后端 `AgentService` 进行实时交互，核心流程如下：



1. 消息发送:

  \-  用户在输入框输入问题。

  \-  前端通过 `fetch` 或 `axios` (或其他 HTTP 客户端) 向后端 `/api/query` 接口发送 POST 请求。

  \-  请求体包含：`query` (用户问题), `context` (包含 sessionId, userId 等上下文信息)。



2. 流式接收 (Server-Sent Events):

  \-  由于智能体生成回答需要时间，且需要打字机效果，后端采用流式响应。

  \-  前端利用 `fetch` API 的 `ReadableStream` 或 `EventSource` 监听响应流。

  \-  增量渲染: 每接收到一个数据块 (Chunk)，立即追加到当前对话气泡的消息内容中，并调用 `marked.parse()` 实时更新 HTML。



3. 状态管理:

  \-  虽然项目规模较小可能未引入 Pinia/Vuex，但组件内部利用 Vue 3 的 `ref` 和 `reactive` 管理以下状态：

​    \-  `messages`: 消息列表数组 (用户提问 + AI 回答)。

​    \-  `isLoading`: 加载状态，用于显示 Loading 动画或禁用输入框。

​    \-  `inputText`: 输入框当前内容。



### 3.4 关键设计

- Chat UI 布局：消息列表 + 输入框
- 实时打字机效果
- Markdown 支持：代码块、列表、加粗等自动高亮
- Loading 状态：禁用输入框 + 动画提示



## 4、ITS 知识库平台（RAG 架构）

### 4.1 技术栈全景

| 类别               | 技术                                        | 说明                           |
| ------------------ | ------------------------------------------- | ------------------------------ |
| **框架**           | FastAPI + Uvicorn                           | 同智能客服后端                 |
| **RAG 编排**       | LangChain                                   | 文档加载 → 切分 → 检索 → 生成  |
| **向量数据库**     | ChromaDB                                    | 本地持久化，轻量级             |
| **Embedding 模型** | **sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2** | **HuggingFace 多语言轻量级句子嵌入模型(约80MB)** |
| **LLM**            | OpenAI GPT / 通义千问（兼容 OpenAI API）    | 生成答案                       |
| **文档处理**       | `unstructured`, `markdownify`, `jieba`      | PDF/HTML → Markdown → 中文分词 |
| **配置管理**       | `pydantic-settings` + `.env`                | 环境变量驱动                   |
| **模型缓存**       | **HuggingFace Hub 离线模式**                | **首次下载后完全离线使用，无需网络** |

**核心依赖清单** (`requirements.txt`):

```txt
-i https://pypi.tuna.tsinghua.edu.cn/simple
fastapi              # 高性能异步 Web 框架
uvicorn              # ASGI 服务器
langchain-core       # LangChain 核心库
langchain-community  # 社区组件包 (文档加载器、工具)
langchain-openai     # OpenAI 集成 (仅用于对话生成)
langchain-chroma     # Chroma 向量数据库集成
langchain-huggingface # HuggingFace 集成 (嵌入模型)
pydantic-settings    # 配置管理
python-dotenv        # 环境变量加载
markdownify          # HTML → Markdown 转换
jieba                # 中文分词
unstructured         # 文档解析 (PDF/Word)
python-multipart     # 文件上传支持
aiofiles             # 异步文件操作
```



### 4.2 分层架构设计

系统代码组织在 `backend/knowledge` 下，主要分为以下几层：

**项目目录结构**:
```
backend/knowledge/
├── api/                    # Presentation Layer (表现层)
│   ├── main.py            # FastAPI应用入口
│   └── routers.py         # API路由定义
├── services/              # Business Logic Layer (业务逻辑层)
│   └── ingestion/         # 文档摄入服务
│       └── ingestion_processor.py  # 文档处理核心逻辑
├── repositories/          # Data Access Layer (数据访问层)
│   └── vector_store_repository.py  # ChromaDB向量数据库封装
├── config/                # Configuration (配置管理)
│   └── settings.py        # Pydantic配置类
├── chroma_kb/             # 向量数据库持久化目录
├── data/                  # 文档数据存储
├── utils/                 # 工具函数
├── .env                   # 环境变量配置
└── requirements.txt       # Python依赖列表
```

1. Presentation Layer (表现层)

  \-  位置: `presentation/api/`

  \-  职责: 暴露 RESTful API 接口，处理 HTTP 请求参数验证和响应格式化。

  \-  关键组件:

​    \-  `routes.py`: 定义 `/upload` (文件上传) 和 `/query` (问答) 接口。

​    \-  `schemas.py`: 定义请求和响应的数据模型 (Pydantic Models)。



2. Business Logic Layer (业务逻辑层)

  \-  位置: `business_logic`

  \-  职责: 核心 RAG 流程的编排与实现。

  \-  关键组件:

​    \-  `file_processor.py`: 文档处理服务。负责接收上传的文件，进行清洗、HTML 转 Markdown、文本切分 (Splitting)。

​    \-  `retrieval_service.py`: 检索服务。负责将用户问题转化为向量，在 ChromaDB 中检索最相关的文档片段 (Chunks)。

​    \-  `query_service.py`: 生成服务。负责构建 Prompt（包含检索到的上下文），调用 LLM 生成最终答案。

​    \-  `document_service.py`: 文档管理逻辑。



3. Data Access Layer (数据访问层)

  \-  位置: `data_access/`

  \-  职责: 封装与向量数据库 ChromaDB 的交互细节。

  \- 功能: 文档向量化存储 (Upsert)、相似度搜索 (Similarity Search)。



4. Infrastructure & Utils (基础设施与工具)

  \-  位置: `chroma_kb/`, `utils/`, `config/`

  \-  职责:

​    \-  `chroma_kb/`: 持久化存储 ChromaDB 的 SQLite 数据文件和索引。

​    \-  `utils/text_utils.py`: 提供文本清洗、正则替换等通用工具函数。

​    \-  `config/`: 管理应用配置和环境变量加载。



### 4.3 关键工作流

**知识入库流程 (Upload )**

1. 上传: 用户通过 `/upload` 接口上传文件 (如 HTML, PDF)。

2. 预处理: `FileProcessor` 调用 `TextUtils` 清洗文本，将 HTML 转换为 Markdown。

3. 切分: 使用 LangChain 的 Splitter 将长文档切分为较小的 Chunks。

4. 向量化与存储: 调用 Embedding 模型将 Chunks 转换为向量，并存入 `ChromaDB` (`data_access` 层)。

**知识问答流程 (Retrieval )**

1. 提问: 用户通过 `/query` 接口发送问题。

2. 检索: `RetrievalService` 将问题向量化，在 `ChromaDB` 中查找 Top-K 相关文档片段。

3. 生成: `QueryService` 将“系统指令 + 检索到的上下文 + 用户问题”组装成 Prompt。

4. 回答: 调用 LLM 生成回答，并返回给用户。



### 4.4 关键设计

\-	本地化向量存储:	使用 ChromaDB 本地持久化，无需依赖外部复杂的向量数据库服务，部署轻量。

\-	格式标准化:	 统一将多源文档转换为 Markdown 格式处理，保留了文档的结构信息（标题、列表），有助于提升 LLM 的理解能力。

 \-	模块化:	 RAG将检索 (Retrieval) 和生成 (Generation) 解耦，便于独立优化（例如更换检索算法或更换 LLM 模型）。



### 4.5 HuggingFace 模型加载机制

**重要更新**: 本项目采用 **HuggingFace 离线模式**，首次下载后完全本地运行，无需网络连接。

#### 1. 环境变量配置

项目根目录 `.env` 文件中配置:

```bash
# .env 文件
# 启用离线模式，完全使用本地缓存
HF_HUB_OFFLINE=1
```

#### 2. 模型自动加载

在 `repositories/vector_store_repository.py` 中:

```python
from langchain_huggingface import HuggingFaceEmbeddings

class VectorStoreRepository:
    def __init__(self):
        # 使用 HuggingFace 嵌入模型
        # 首次运行会自动从镜像下载并缓存到系统目录
        # 后续运行直接使用缓存,无需重复下载
        self.embedding = HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
            model_kwargs={'device': 'cpu'}
        )
```

**关键点**:
- ✅ 代码中只写模型名称，不指定路径
- ✅ HuggingFace 库自动在缓存目录查找
- ✅ 缓存位置: `C:\Users\<用户名>\.cache\huggingface\hub`

#### 3. 离线模式工作原理

```mermaid
graph LR
    A[启动服务] --> B{检查本地缓存}
    B -->|存在| C[直接加载]
    B -->|不存在| D[需要下载]
    C --> E[正常运行]
    D --> F[执行下载脚本]
    F --> G[存入缓存]
    G --> C
```

**优势**:
1. **教学友好**: 可将模型缓存打包分发给学生，避免重复下载
2. **完全离线**: 启用 `HF_HUB_OFFLINE=1` 后无任何网络请求
3. **自动管理**: HuggingFace 库自动处理版本管理和缓存更新

#### 4. 教学场景下的模型分发

**方案A: 拷贝缓存目录(推荐)**

```bash
# 教师端: 打包模型缓存
zip -r hf_models.zip C:\Users\<教师>\.cache\huggingface\hub\models--sentence-transformers--paraphrase-multilingual-MiniLM-L12-v2

# 学生端: 解压到自己的缓存目录
unzip hf_models.zip -d C:\Users\<学生>\.cache\huggingface\hub\
```

**方案B: 使用本地绝对路径**

```python
import os

# 获取项目根目录下的模型路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
local_model_path = os.path.join(project_root, "models", "paraphrase-multilingual-MiniLM-L12-v2")

self.embedding = HuggingFaceEmbeddings(
    model_name=local_model_path,  # 直接使用本地路径
    model_kwargs={'device': 'cpu'}
)
```

#### 5. 下载模型脚本

项目提供 `download_model.py` 脚本，带进度条显示:

```python
"""手动下载 HuggingFace 模型(带进度显示)"""
import os
from huggingface_hub import snapshot_download

# 设置镜像源(可选)
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

print("开始下载模型...")
model_path = snapshot_download(
    repo_id="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    resume_download=True,  # 支持断点续传
)

print(f"✅ 模型下载成功! 路径: {model_path}")
```

**运行方式**:
```bash
cd F:\its_multi_agent\backend\knowledge
.\.venv\Scripts\python.exe download_model.py
```

**下载特点**:
- ✅ 实时进度条显示
- ✅ 支持断点续传
- ✅ 并行下载多个文件
- ✅ 预计耗时: 6-10分钟(取决于网速)



##  5、知识库平台前端（Vue 3）

### 4.1 技术栈全景

| 技术                     | 作用                           |
| ------------------------ | ------------------------------ |
| Vue 3 + `<script setup>` | 组合式 API 开发                |
| Vite                     | 构建工具                       |
| Vue Router 4             | 路由管理（/knowledge ↔ /chat） |
| Element Plus             | Upload、Table、Card 等组件     |
| Axios                    | HTTP 请求封装（带拦截器）      |
| marked                   | Markdown 渲染                  |



### 4.2 分层架构设计

项目遵循标准的 Vue 3 + Vite 工程结构，位于 `front/its_knowlege_platform`：

\-  `src/api/`: API 接口封装。

  \-  `request.js`: Axios 实例配置，包含 baseURL (`/api`) 和响应拦截器。

  \-  `knowledge.js`: 定义具体业务接口（如 `uploadFile`）。

\-  `src/assets/`: 静态资源（图片、SVG）。

\-  `src/components/`: 公共组件。

\-  `src/layout/`: 布局组件。

  \-  `index.vue`: 应用的主布局框架（通常包含侧边栏/导航栏和 `RouterView`）。

\-  `src/router/`: 路由配置。

  \-  `index.js`: 定义路由表，包括 `/knowledge` (知识库管理) 和 `/chat` (智能问答) 两个主要页面。

\-  `src/views/`: 页面级组件。

  \-  `Knowledge.vue`: 知识库管理页，提供文件上传和上传记录展示功能。

  \-  `Chat.vue`: 智能问答页，提供对话交互界面。

\-  `src/App.vue`: 根组件。

\-  `src/main.js`: 入口文件，负责初始化 Vue 应用、注册 Element Plus 和 Router。



### 4.3 关键工作流

1. 知识库管理 (****`Knowledge.vue`****)

   文件上传: 使用 Element Plus 的 `el-upload` 组件，支持拖拽上传。

   交互逻辑:

     \-  前端通过 `FormData` 封装文件。

     \-  调用后端 `/api/upload` 接口。

     \-  实时维护 `uploadHistory` 列表，展示文件名、新增切片数 (Chunks) 和上传状态。

2. 智能问答 (****`Chat.vue`****)

   \-  **(根据路由推断)** 提供对话界面，用户输入问题后，调用后端 `/api/query` 接口。

   \-  使用 `marked` 将后端返回的 Markdown 答案渲染为 HTML，并应用 `github-markdown.css` 样式以保证良好的阅读体验。

3. 网络请求封装

   \-  `src/api/request.js` 统一封装了 Axios 实例。

   \-  BaseURL: 设置为 `/api`，配合 Vite 的代理配置 (Proxy) 解决开发环境跨域问题。

   \- 拦截器: 统一处理响应数据（直接返回 `response.data`）和错误捕获。



