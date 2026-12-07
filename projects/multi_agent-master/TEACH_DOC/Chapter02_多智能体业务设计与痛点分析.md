

# ITS 智能客服系统 —— 业务架构设计

**主题**: ITS业务架构设计与Agent开发痛点分析

**时长**: 1 节课  

**讲师**：张鹏

**版本**：v1.0 

## 1、导言：为什么需要 "业务架构"？

在 AI 应用开发中，**技术架构决定系统能否跑起来，而业务架构决定系统能否用得好**。

ITS（Intelligent Technical Service）不是简单的问答机器人，而是一个面向真实 IT 服务场景下一个具备**自主决策、工具调用、多角色协作**能力的智能体集群。它必须回答两类核心问题：

- <strong style='color:red'>怎么修?</strong> → 技术诊断（接入知识库与通用搜索）
- <strong style='color:red'>去哪修?</strong> → 服务引导（接入地图与数据库）



若无清晰的**业务边界**与**协作规则**，系统极易陷入：

- 路由混乱（“踢皮球”）
- 回答幻觉（编造地址或维修步骤）
- 工具误用（参数错乱、权限越界）

以下将从几个维度，深度解析 ITS 的业务架构设计







## 2、系统全景架构：双引擎驱动架构

ITS App 采用了 **Hub-and-Spoke (中心辐射型)** 多智能体架构也即**中枢 + 记忆**双引擎架构，通过明确的分工和高效的 **Agent as Tools (工具化智能体)** 机制，实现能力解耦与专业聚焦，从而保证复杂业务的闭环处理。

| 引擎             | 模块                | 定位     | 核心职责                                                     |
| ---------------- | ------------------- | -------- | ------------------------------------------------------------ |
| **多智能体中枢** | `backend/app`       | “大脑”   | 负责意图识别、任务拆解、智能体调度、外部工具调用（地图、搜索、数据库） |
| **垂类知识平台** | `backend/knowledge` | “海马体” | 私域知识向量化、语义检索、RAG 生成                           |

**设计哲学**：

- **中枢不存知识，只做决策**
- **知识平台不碰业务，只管问答**

**实际架构图**:

```mermaid
graph TB
    A[用户请求] --> B[Orchestrator Agent]
    B --> C{意图识别}
    C -->|技术问题| D[consult_technical_expert Tool]
    C -->|服务问题| E[query_service_station_and_navigate Tool]
    D --> F[Technical Agent]
    E --> G[Service Agent]
    F --> H[knowledge_base_tool]
    F --> I[MCP web_search]
    G --> J[location_resolver_tool]
    G --> K[repair_shops_query_tool]
    H --> L[Knowledge Platform]
    I --> M[Tavily Search API]
    J --> N[IP/Text定位]
    K --> O[MySQL服务站DB]
    L --> P[返回答案]
    M --> P
    N --> P
    O --> P
```



## 3、多智能体协作架构 (ITS App)

### 3.1  架构设计理念



**中心化调度**: 所有的用户请求首先由一个“全知全能”的调度器接收，由它决定分发给哪个专家。

**专才专用**: 每个业务智能体只关注自己领域的 Prompt 和工具，避免 Prompt 污染，提升任务成功率。

**流式响应**: 全链路支持 Server-Sent Events (SSE)，让用户感知到智能体的思考过程 (Thinking Process)。



### 3.2、三大智能体的角色与业务边界

#### 1. 调度智能体（Orchestrator）

**代码位置**: [`multi_agent/orchestrator_agent.py`](file:///F:/its_multi_agent/backend/app/multi_agent/orchestrator_agent.py)

**角色**: 门房、总指挥。

**核心职责**:

1. **意图识别**: 分析用户输入是 "电脑坏了" (技术问题) 还是 "哪有维修店" (服务问题)。**要做什么**

2. **智能路由**: 绝不直接回答技术细节（如“蓝屏怎么修”）将会话控制权 `transfer` 给对应的下游智能体。**不做什么**

3. **流式响应**: 实时将智能体的结果推送给用户。

**实际实现** ([agent_factory.py](file:///F:/its_multi_agent/backend/app/multi_agent/agent_factory.py)):

```python
# ==================== 工具定义 ====================

async def consult_technical_expert(query: str) -> str:
    """
    【咨询与技术专家】处理技术咨询、设备故障、维修建议以及实时资讯（如股价、新闻、天气）。
    当用户询问：
    1. "怎么修"、"为什么坏了"、"如何操作"等技术问题。
    2. "今天股价"、"现在天气"等实时信息。
    请调用此工具。
    """
    try:
        logger.info(f"[Route] 转交技术专家: {query[:30]}...")
        
        # 创建技术专家 Agent
        agent = await create_technical_agent()
        
        # 执行查询
        result = await agent.ainvoke({
            "messages": [{"role": "user", "content": query}]
        })
        
        # 提取回答
        if 'messages' in result and len(result['messages']) > 0:
            return result['messages'][-1].content
        else:
            return "技术专家暂时无法回答"
            
    except Exception as e:
        logger.error(f"[Technical Expert Error] {e}")
        return f"技术专家暂时无法回答: {str(e)}"


async def query_service_station_and_navigate(query: str) -> str:
    """
    【服务站专家】处理线下服务站查询、位置查找和地图导航需求。
    当用户询问：
    1. "附近的维修点"、"找小米之家"（服务站查询）。
    2. "怎么去XX"、"导航到XX"（路径规划）。
    3. 任何涉及地理位置和线下门店的请求。
    请调用此工具。
    """
    try:
        logger.info(f"[Route] 转交业务专家: {query[:30]}...")
        
        # 创建业务专家 Agent
        agent = await create_comprehensive_service_agent()
        
        # 执行查询
        result = await agent.ainvoke({
            "messages": [{"role": "user", "content": query}]
        })
        
        # 提取回答
        if 'messages' in result and len(result['messages']) > 0:
            answer = result['messages'][-1].content
            
            # 检查是否包含导航链接
            if 'uri.amap.com' in answer or 'amap.com' in answer:
                logger.info("[Service Expert] ✅ 检测到导航链接")
            else:
                logger.warning("[Service Expert] ❌ 未检测到导航链接!")
            
            return answer
        else:
            return "业务专家暂时无法回答"
            
    except Exception as e:
        logger.error(f"[Service Expert Error] {e}")
        return f"业务专家暂时无法回答: {str(e)}"


# ==================== 导出工具列表 ====================
AGENT_TOOLS = [
    consult_technical_expert,
    query_service_station_and_navigate
]
```

**实现细节**:

- 使用 `AGENT_TOOLS` 列表统一管理所有专业Agent的封装工具
- Orchestrator通过LangChain的`create_agent()`自动选择调用哪个工具
- 每个工具内部创建独立的Agent实例，实现逻辑隔离

>  **边界守则**：**只决策，不执行**



#### 2. 技术顾问智能体 

**代码位置**: [`multi_agent/technical_agent.py`](file:///F:/its_multi_agent/backend/app/multi_agent/technical_agent.py)

**角色**: IT 维修专家。

**核心职责**: 

1. 基于知识库提供故障诊断与操作指南和以及实时资讯类问题。**要做什么**
2. 不处理地理位置相关问题、如访问 MySQL 或地图服务。**不做什么**

**实际实现**:

```python
"""
技术专家 Agent - LangChain 版本
用于处理技术问题查询,集成知识库和 MCP 搜索工具
"""
from langchain.agents import create_agent
from infrastructure.ai.openai_client import main_llm
from infrastructure.ai import prompt_loader
from infrastructure.tools.local.knowledge_base import knowledge_base_tool
from infrastructure.tools.mcp.mcp_service import get_mcp_tools

# ==================== 加载提示词 ====================
_prompt_template = prompt_loader.load_prompt("technical_agent")

async def create_technical_agent():
    """
    创建技术专家 Agent(由 agent_factory 调用)
    
    Returns:
        CompiledStateGraph: LangChain Agent(StateGraph 类型)
    """
    # 加载所有工具
    tools = [knowledge_base_tool]  # 本地知识库工具
    
    # 加载 MCP 工具(联网搜索等)
    try:
        mcp_tools = await get_mcp_tools()
        if mcp_tools:
            tools.extend(mcp_tools)
    except Exception as e:
        # MCP 工具加载失败不影响 Agent 运行
        print(f"⚠️  MCP 工具加载失败: {e}")
    
    # 创建 Agent (新版 API)
    agent = create_agent(
        model=main_llm,
        tools=tools,
        system_prompt=_prompt_template
    )
    
    return agent
```

**工具链**:

- `knowledge_base_tool`: 调用知识库平台的 API 获取私域专业维修方案
- `MCP web_search`: 通过 Tavily Search API 获取公域实时信息(天气、新闻、股价等)

**核心业务流程**:

1. 接收用户描述 (e.g., "蓝屏代码 0x000001")
2. 调用 `knowledge_base_tool` 查询本地知识库
3. 如需实时信息，调用 `web_search` MCP工具
4. 结合返回的 Markdown 内容，生成易懂的指导步骤

**核心业务流程图**:

![](images/2、技术问题完整链路图.png)

> **边界守则**：**只问知识，不碰位置**



#### 3. 全能业务智能体

**代码位置**: [`multi_agent/service_agent.py`](file:///F:/its_multi_agent/backend/app/multi_agent/service_agent.py)

**角色**: 生活服务助手。

**核心职责**:     

- 提供服务站查询、导航、位置解析。**要做什么**
- 不提供具体维修方法，不调用知识库 API 。**不做什么**

**实际实现**:

```python
"""
全能业务智能体 (LangChain 版本)
支持维修站查询、路线规划等功能
"""
from langchain.agents import create_agent
from infrastructure.ai.openai_client import main_llm
from infrastructure.ai import prompt_loader
from infrastructure.tools.local.service_station import (
    location_resolver_tool,
    repair_shops_query_tool
)

# ==================== 加载提示词 ====================
_prompt_template = prompt_loader.load_prompt("comprehensive_service_agent")

async def create_comprehensive_service_agent():
    """
    创建全能业务智能体(由 agent_factory 调用)
    
    Returns:
        CompiledStateGraph: LangChain Agent(StateGraph 类型)
    """
    # 定义工具列表
    tools = [
        location_resolver_tool,      # 位置解析工具
        repair_shops_query_tool,     # 维修站查询工具
    ]
    
    # 创建 Agent (新版 API)
    agent = create_agent(
        model=main_llm,
        tools=tools,
        system_prompt=_prompt_template
    )
    
    return agent
```

**工具链**:

- `location_resolver_tool`: 从自然语言或IP地址解析用户经纬度
- `repair_shops_query_tool`: 查询本地MySQL服务站数据库，基于Haversine公式计算最近距离

**核心业务流程**:

1. 接收用户描述 (e.g., "导航去最近的维修站")
2. 调用 `location_resolver_tool` 解析用户当前位置
3. 调用 `repair_shops_query_tool` 查询最近的服务站
4. 生成高德地图导航链接 (GCJ-02坐标系)
5. 返回包含导航链接的Markdown格式回答

**亮点**:

- ✅ 实现了 `resolve_user_location_from_text`，支持从自然语言或 IP 地址解析用户经纬度
- ✅ 实现了 `query_nearest_repair_shops_by_coords`支持基于 Haversine 公式的经纬度距离计算，推荐最近的服务站
- ✅ 生成的导航链接使用高德地图 URI Scheme (`uri.amap.com`)
- ✅ 坐标系统一使用 GCJ-02 (火星坐标系)

**核心业务流程图**:

![](images/3、服务站问题完整链路图.png)

> **安全边界**：
>
> - 服务站坐标**仅来自数据库**，**禁止**使用外部地图API调用（防止坐标准确性失控）
>
>  **边界守则**：**只查位置，不教维修**

#### 4.关键协作规则：

1. **单步执行**：Orchestrator 只处理第一步（路由），不试图一次性解决
2. **信任回调**：子Agent 完成任务后必须通过工具返回值交还给 Orchestrator
3. **结果整合**：Orchestrator 仅做简短收尾（如“已为您找到解决方案”），**不复述详情**

**实际协作流程** ([orchestrator_agent.py](file:///F:/its_multi_agent/backend/app/multi_agent/orchestrator_agent.py#L64-L108)):

```python
# Orchestrator 使用 astream_events 捕获所有事件
async for event in events_stream:
    event_type = event.get("event", "")
    
    # 捕获工具调用开始 (即转交给专业Agent)
    if event_type == "on_tool_start":
        tool_name = event.get("name", "unknown")  # consult_technical_expert 或 query_service_station_and_navigate
        yield {
            "kind": "THINKING",
            "text": f" [步骤{tool_call_count}] 调用工具: {tool_name}\n"
        }
    
    # 捕获工具调用结束 (即专业Agent返回结果)
    elif event_type == "on_tool_end":
        tool_output = event.get("data", {}).get("output", "")
        yield {
            "kind": "THINKING",
            "text": f"✅ 工具返回: {str(tool_output)[:100]}\n"
        }
    
    # 捕获 LLM 生成的最终答案
    elif event_type == "on_chat_model_stream":
        chunk = event.get("data", {}).get("chunk", {})
        content = chunk.content if hasattr(chunk, 'content') else str(chunk)
        answer_chunks.append(content)
```

**关键点**:
- ✅ Orchestrator 不直接调用 Agent，而是通过 `AGENT_TOOLS` 中的封装函数
- ✅ 每个工具内部创建独立的 Agent 实例，执行完毕后返回字符串结果
- ✅ Orchestrator 收集所有工具返回的结果，生成最终回答

## 4、多 Agent 开发痛点与解决方案

在构建 ITS 系统的过程中，遇到了多智能体系统开发中常见的典型问题。以下是我的实战经验总结。



#### 1. 痛点一：路由死循环与踢皮球

**问题描述**: 智能体 A 觉得问题该由 B 处理，B 接手后发现处理不了又扔回给 A，或者调度智能体不断地将同一个问题重复分发。

**解决方案**:

1. **明确的 Tool 注册协议**: 我们定义了 `AGENT_TOOLS` 列表，强制要求路由必须有明确的目标工具。

**实际实现** ([agent_factory.py](file:///F:/its_multi_agent/backend/app/multi_agent/agent_factory.py#L99-L102)):

```python
# ==================== 导出工具列表 ====================
AGENT_TOOLS = [
    consult_technical_expert,              # 技术专家工具
    query_service_station_and_navigate     # 服务站专家工具
]
```

2. **Prompt 约束**: 在 Orchestrator 的 Prompt 中明确列出哪些问题属于哪个领域，特别是边缘案例（Corner Cases）。

3. **状态感知**: Orchestrator 维护全局历史，如果发现最近一次操作已经是转接，则倾向于强制兜底或请求用户澄清，而不是无限重试。



#### 2. 痛点二：Prompt 污染与上下文混乱

**问题描述**: 如果所有功能都塞在一个大 Prompt 里，模型很容易混淆指令（例如把地图查询的参数用到了知识库搜索上）。

**解决方案**:

1. **独立 Prompt 文件**: 将各个智能体提示词分开管理。每个 Agent 运行时只加载属于自己的“世界观”。

**实际目录结构**:
```
prompts/
├── orchestrator_v1.txt          # 协调智能体提示词
├── technical_agent.txt          # 技术顾问提示词
└── comprehensive_service_agent.txt  # 全能业务提示词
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
technical_prompt = load_prompt("technical_agent")
```

2. **Agent 隔离**: 代码层面，每个 Agent 是一个独立的类实例。切换 Agent 时，实际上是切换了底层的 Prompt 上下文，但保留了 Conversation History（对话历史），实现了“记忆共享，逻辑隔离”。



#### 3. 痛点三：工具调用的不确定性

**问题描述**: 模型经常忘记传递必填参数或者工具一旦有多个可能出现工具调用顺序问题。

**解决方案**:

1. **Pydantic 强类型定义**: LangChain 的 `@tool` 装饰器自动从函数签名和 docstring 中提取参数结构。

**实际示例** ([agent_factory.py](file:///F:/its_multi_agent/backend/app/multi_agent/agent_factory.py#L12-L25)):

```python
async def consult_technical_expert(query: str) -> str:
    """
    【咨询与技术专家】处理技术咨询、设备故障、维修建议以及实时资讯（如股价、新闻、天气）。
    当用户询问：
    1. "怎么修"、"为什么坏了"、"如何操作"等技术问题。
    2. "今天股价"、"现在天气"等实时信息。
    请调用此工具。

    Args:
        query: 用户的原始问题或完整指令。
    
    Returns:
        str: 技术专家的回答
    """
    # ... 实现代码
```

LangChain 会自动解析:
- 工具名称: `consult_technical_expert`
- 参数: `query: str`
- 描述: docstring 中的详细说明

2. **工具描述和Prompt 约束**: 在 Prompt 中使用了 Few-Shot Learning (少样本学习)，明确列出哪些问题该调用哪个工具，以及如何编排这些工具调用。



#### 4. 痛点四：异构服务集成复杂性 

**问题描述**: 地图服务是 HTTP API，数据库是 SQL，知识库是向量检索。每增加一个外部能力，都要写大量的胶水代码。

**解决方案**:

1. **引入 MCP (Model Context Protocol)**: 对于 Tavily 搜索这种外部通用服务，我们遵循 MCP 思路进行封装。

2. **统一接口**: 无论底层是 SQL 还是 API，对 Agent 来说都是统一的 `function_tool`。Agent 只需要关心 `tool_name` 和 `arguments`，不需要关心底层实现协议。

**实际示例** - 知识库工具封装 ([knowledge_base.py](file:///F:/its_multi_agent/backend/app/infrastructure/tools/local/knowledge_base.py)):

```python
from langchain_core.tools import tool
import requests

@tool
def knowledge_base_tool(question: str) -> str:
    """
    查询本地知识库，获取专业技术支持方案。
    
    Args:
        question: 用户的技术问题
    
    Returns:
        str: 知识库返回的Markdown格式答案
    """
    response = requests.post(
        "http://localhost:8001/api/query",
        json={"query": question}
    )
    return response.json().get("answer", "")
```

**实际示例** - 服务站查询工具封装 ([service_station.py](file:///F:/its_multi_agent/backend/app/infrastructure/tools/local/service_station.py)):

```python
from langchain_core.tools import tool
import pymysql

@tool
def repair_shops_query_tool(user_coords: str) -> str:
    """
    查询最近的联想官方维修站。
    
    Args:
        user_coords: 用户坐标，格式为 "经度,纬度" (GCJ-02)
    
    Returns:
        str: 包含服务站信息和导航链接的Markdown文本
    """
    # 连接MySQL查询最近的服务站
    conn = pymysql.connect(...)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM service_stations ORDER BY distance LIMIT 1")
    result = cursor.fetchone()
    
    # 生成高德地图导航链接
    nav_url = f"https://uri.amap.com/navigation?from={user_coords}&to={result['coords']}"
    
    return f"**{result['name']}**\n地址: {result['address']}\n[点击导航]({nav_url})"
```



#### 5. 痛点五：调试与可观测性差 

**问题描述**: 用户问了一个问题，系统没反应，或者回答得很奇怪。不知道是路由错了，还是工具挂了，还是 LLM 抽风了。

**解决方案**:

1. **结构化日志**: 通过时间监听机制在日志中实现了调用模型详细的日志记录。每一次 `Thinking`，每一次 `Tool Call`，每一次 `Agent 调用` 都有迹可循。

**实际日志输出**:
```
INFO: [Route] 转交技术专家: 电脑蓝屏怎么办...
INFO: [Technical Agent] 调用工具: knowledge_base_tool
INFO: [Knowledge Base] 查询问题: 电脑蓝屏怎么办
INFO: [Knowledge Base] 返回结果长度: 1234 chars
INFO: [Technical Agent] 生成回答完成，长度: 567 chars
```

2. **SSE 流式透传**: 将后端的“思考过程”通过 SSE 实时推送到前端。用户不仅看到结果，还能看到“正在查询数据库...”、“正在切换专家...”，这极大地提升了用户体验，也方便了开发者调试。

**实际SSE数据流**:
```json
data: {"status":"STREAMING","content":{"kind":"THINKING","text":"🤖 Orchestrator Agent 已启动"}}

data: {"status":"STREAMING","content":{"kind":"THINKING","text":" [步飤1] 调用工具: consult_technical_expert"}}

data: {"status":"STREAMING","content":{"kind":"THINKING","text":"✅ 工具返回: 根据知识库..."}}

data: {"status":"STREAMING","content":{"kind":"ANSWER","text":"蓝屏可能是由以下原因导致..."}}

data: {"status":"FINISHED","content":{"kind":"ANSWER","text":""}}
```



## 5、架构优势总结与扩展

### 5.1 架构优势总结

#### 1. 解耦性

- **业务逻辑**（App）与**知识数据**（Knowledge）完全分离
- 可独立迭代

#### 2. 可扩展性

- 新增能力只需：
  1. 实现新工具（如高德地图 MCP）
- 无需修改调度器核心逻辑

#### 3. 可观测性

- 日志覆盖：意图识别 → 智能体切换 → 工具调用 → 结果返回
- 用户可见“系统正在为您查询...”，提升信任感

#### 4. 安全性

- 服务站数据源锁定（MySQL 只读）
- 外部 API 调用标准化（MCP 封装）
- 权限最小化（Agent 仅访问必要工具）



> 业务架构的本质是“划清责任”**好的 AI 系统，不是让模型无所不能，而是让每个组件各司其职、各安其位。**ITS 的多智能体架构不仅仅是技术的堆砌，更是对**业务边界**的深刻理解。
>
> - **Orchestrator** 负责“分对人”守住了入口，保证了系统的有序性。
> - **Technical Agent** 负责“答对事”守住了专业度，保证了回答的准确性
> - **Comprehensive Agent** 负责“指对路”守住了执行力，连接了外部物理世界。
>
> 通过清晰的边界、严格的协议与透明的协作，我们构建了一个**既智能又可信**的服务系统。

