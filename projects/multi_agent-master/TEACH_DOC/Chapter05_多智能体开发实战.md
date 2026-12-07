# ITS 智能客服系统 —— 多智能体开发实战

**主题**: 基于 LangChain Agents 构建企业级多智能体基础设施层搭建

**时长**: 1 天

**讲师**：张鹏

**版本**：v2.0 



## 1、任务目标



**1.1 理论知识**

**1.理解 Multi-Agent (多智能体) 架构**:

**Orchestrator (调度员)**: 系统的核心大脑,负责意图识别和任务分发。

 **Sub-Agents (子智能体)**: 专注于特定领域的专家(如技术顾问、业务办理员)。

 **Tool-based Routing (工具路由)**: 通过将Agent封装为Tool实现任务移交机制。

**2.掌握 LangChain Agents SDK 核心组件**:

​    `create_agent`: 智能体的定义(指令、工具、模型)。

​    `astream_events`: Agent的执行引擎,负责管理对话循环和事件流。

   `@tool`: 让智能体具备执行代码的能力。

**3.理解 MCP (Model Context Protocol)**:

   一种标准化的协议,让大模型能像插拔 USB 设备一样连接外部数据源(如百度地图、阿里百炼通用搜索)。



**1.2 动手实战**

1. **搭建基础设施**: 配置模型客户端、编写自定义工具函数(知识库、服务站)、接入 MCP 服务器(地图、搜索)。
2. **编写核心智能体**: 实现调度智能体、技术顾问智能体、综合服务智能体。
3. **搭建 FastAPI 后端**: 集成 SDK,实现流式接口。



##  2、项目环境与结构

### 2.1 准备项目环境

1.在项目根目录创建 `backend/app` 作为后端代码主目录

2.创建虚拟环境并激活：

```shell
python -m venv .venv
.\.venv\Scripts\activate     # Windows PowerShell
```

3.安装依赖：

```shell
pip install -r requirements.txt
pip install langchain langgraph langchain-openai langchain-community
```



### 2.2 项目结构搭建

项目采用分层架构,核心模块划分如下：

```sql
backend/app/
├── multi_agent/                    # 核心智能体定义
│   ├── __init__.py
│   ├── agent_factory.py            # 智能体工厂(工具封装层)
│   ├── orchestrator_agent.py       # 调度智能体
│   ├── technical_agent.py          # 技术顾问智能体
│   └── service_agent.py            # 全能业务智能体
├── infrastructure/                 # 基础设施层
│   ├── ai/                         # AI客户端与提示词
│   │   ├── openai_client.py        # LLM客户端封装
│   │   └── prompt_loader.py        # 提示词加载器
│   ├── tools/                      # 工具集
│   │   ├── local/                  # 本地工具
│   │   │   ├── knowledge_base.py   # 知识库查询工具
│   │   │   └── service_station.py  # 服务站查询工具
│   │   └── mcp/                    # MCP远程工具
│   │       └── mcp_service.py      # MCP服务集成
│   └── logging/                    # 日志系统
│       └── logger.py
├── api/                            # 表现层
│   ├── routers.py                  # API 路由
│   └── main.py                     # FastAPI 应用入口
├── config/                         # 配置管理
│   └── settings.py
└── prompts/                        # 提示词库（Markdown 文件）
    ├── orchestrator_v1.md
    ├── technical_agent.md
    └── comprehensive_service_agent.md
```

**说明**：该结构清晰分离了智能体定义、工具集成、会话管理与 API 层,便于扩展和维护。



## 3、关键技术栈

- **LangChain Agents v1.3+**：官方智能体框架,支持 Agent、Tool、StateGraph、Streaming
- **FastAPI**：现代异步 Web 框架,支持 SSE 流式响应
- **HuggingFace Embeddings**：本地向量嵌入模型,支持离线运行
- **MCP (Model Context Protocol)**：连接外部工具与数据源(搜索、地图等)
- **多模型支持**：通过 `openai_client.py` 可灵活切换不同模型服务商



## 3.1本地工具的调用测试

##### **模块位置**: `infrastructure/tools/local/knowledge_base.py`

- ###### 用于调用 backend/knowledge 服务


```python
"""
知识库查询工具
用于在多智能体系统中调用 backend/knowledge 服务
"""
import httpx
from langchain_core.tools import Tool
from infrastructure.logging.logger import logger
from config.settings import settings


def query_knowledge(question: str) -> str:
    """
    查询电脑问题知识库
    
    Args:
        question: 用户的具体问题
        
    Returns:
        str: 格式化的答案字符串
    """
    try:
        # 发送 HTTP 请求到 backend/knowledge 服务
        response = httpx.post(
            url=f"{settings.KNOWLEDGE_BASE_URL}/query",
            json={"question": question},
            timeout=10
        )
        
        # 检查响应状态
        response.raise_for_status()
        
        # 提取答案
        result = response.json()
        answer = result.get("answer", "未找到相关答案")
        
        return f"问题: {question}\n答案: {answer}"
        
    except httpx.HTTPError as e:
        logger.error(f"查询知识库失败: {e}")
        return f"查询失败: 无法连接到知识库服务"
    except Exception as e:
        logger.error(f"未知错误: {e}")
        return f"查询失败: {str(e)}"


# 创建 LangChain Tool
knowledge_base_tool = Tool(
    name="knowledge_base_query",
    func=query_knowledge,
    description="查询电脑问题知识库。当用户询问电脑故障、系统问题、软件使用等技术问题时使用此工具。输入用户问题，返回答案。",
    return_direct=False
)


# 测试代码
if __name__ == '__main__':
    print("=" * 60)
    print("测试知识库查询工具")
    print("=" * 60)
    
    # # 测试 1: 直接调用函数
    # print("\n[测试 1] 直接调用函数:")
    # result = query_knowledge("电脑开机没有反应?")
    # print(result)
    
    # 测试 2: 使用 LangChain Tool
    print("\n[测试 2] 使用 LangChain Tool:")
    tool_result = knowledge_base_tool.run("电脑蓝屏怎么办?")
    print(tool_result)
    
    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)

```





## 4、构建多智能体协作流水线

#### 三个智能体之间的关系

智能体协作流程可类比 **医院分诊与专家会诊**：

1. **分诊台（调度智能体）**：初步判断用户意图,决定转交哪个科室
2. **专科医生（子智能体）**：深度处理某一类问题(技术/业务)
3. **返回分诊台**：子智能体完成处理后,将结果与控制权交回分诊台
4. **最终总结**：分诊台整合各科室结果,向用户做简洁确认



### 4.1 创建核心智能体

#### 4.1.4创建调度智能体

##### 1. 目标

创建系统的"大脑"——调度智能体,负责分析用户请求、拆解复杂任务,并协调各子智能体协同工作,确保多步骤任务有序执行。

**模块位置**: `backend/app/multi_agent/orchestrator_agent.py`



##### 2. 需求分析

1. **智能体的核心职责是什么？**
   - **任务调度**：分析用户请求,判断问题类型(技术问题/业务问题)
   - **智能分发**：将任务转交给合适的子智能体处理
   - **流程控制**：管理任务执行顺序,确保多步骤任务按序完成
   - **结果整合**：在各子智能体完成任务后,进行最终总结
2. **如何实现智能的调度决策？**
   - **意图识别**：分析用户输入,判断问题类型
   - **历史感知**：检查对话历史,避免重复执行已完成的步骤
   - **流程编排**：对于多步骤任务,按顺序调用不同子智能体
   - **异常处理**：处理无法识别或超出范围的问题类型
3. **与其他智能体的关系如何管理？**
   - **工具封装**：通过`agent_factory`将子Agent封装为Tool
   - **控制权流转**：子智能体完成任务后自动返回控制权
   - **工具标准化**：为每个Tool设置清晰的docstring描述
   - **边界清晰**：确保调度智能体不越界处理专业问题

##### 3. 实现流程

1. **智能体初始化**
   - 加载调度智能体专属提示词（`orchestrator_v1.md`）
   - 配置主力模型（main_llm）确保调度准确性
   - 设置合适的温度参数(0)确保调度稳定性
2. **定义工具列表**
   - 从`agent_factory`导入`AGENT_TOOLS`
   - 包含两个核心工具:`consult_technical_expert`和`query_service_station_and_navigate`
   - 每个工具的docstring明确说明何时调用
3. **创建Agent实例**
   - 使用`create_agent(model, tools, system_prompt)`
   - 返回CompiledStateGraph对象
4. **流式执行逻辑**
   - 用户提问 → Orchestrator判断意图 → 调用相应Tool
   - Tool内部创建子Agent并执行
   - 子Agent返回结果 → Orchestrator生成最终回答

##### 4. 代码实现

```python
"""
协调智能体 (Orchestrator Agent) - LangChain 版本
负责根据用户意图分发任务到不同的专业智能体
"""

import asyncio
from typing import AsyncGenerator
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

async def stream_orchestrator_execution(agent, user_query: str) -> AsyncGenerator[dict, None]:
    """
    流式执行 Orchestrator Agent,实时输出思考过程和工具调用
    
    Args:
        agent: Orchestrator Agent 实例
        user_query: 用户查询
        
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
        
        # 3. 发送思考完成信号
        if tool_call_count > 0:
            yield {
                "kind": "THINKING",
                "text": f"✅ 推理完成(共调用{tool_call_count}个工具)，生成回答...\n\n"
            }
        else:
            yield {
                "kind": "THINKING",
                "text": "✅ 推理完成，生成回答...\n\n"
            }
        await asyncio.sleep(0.2)
        
        # 4. 流式输出完整答案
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
        else:
            yield {
                "kind": "PROCESS",
                "text": "️ 未获取到有效回答"
            }
            
    except Exception as e:
        yield {
            "kind": "PROCESS",
            "text": f"❌ 执行失败: {str(e)}"
        }


# ==================== 测试代码 ====================

if __name__ == '__main__':
    """
    协调智能体测试入口
    测试意图识别和任务分发功能
    """
    
    async def run_test(question: str):
        """运行单个测试"""
        print(f"\n{'=' * 80}")
        print(f"问题: {question}")
        print("=" * 80)
        
        try:
            # 创建 Agent
            print("\n[INFO] 正在创建 Orchestrator Agent...")
            agent = await create_orchestrator_agent()
            print("[OK] Agent 创建成功")
            
            # 执行查询(异步)
            print("\n[INFO] 正在处理,请稍候...\n")
            result = await agent.ainvoke({
                "messages": [{"role": "user", "content": question}]
            })
            
            # 提取并显示回答
            if 'messages' in result and len(result['messages']) > 0:
                answer = result['messages'][-1].content
                
                print("-" * 80)
                print("Agent 回答:")
                print("-" * 80)
                print(answer)
                print("-" * 80)
                print(f"\n[OK] 查询完成 (回答长度: {len(answer)} 字符)")
            else:
                print(f"[WARN] 返回结果格式异常: {result}")
                
        except Exception as e:
            print(f"\n[ERROR] 查询失败: {e}")
            import traceback
            traceback.print_exc()
    
    async def main():
        """主函数"""
        print("=" * 80)
        print("协调智能体 (Orchestrator) - 功能测试")
        print("=" * 80)
        
        # 测试用例列表
        test_questions = [
            # A:咨询技术智能体
            # "今天AI圈发生了些什么事儿",
            # "为什么 Windows 7 中删除文件之后，在回收站找不到呢？",
            
            # B:服务站与导航智能体
            "帮我找个最近的维修站",
            "我想去附近的联想售后维修站怎么走，需要导航链接",
            "从我的位置到南京南站怎么走"
            
            # C:组合任务
            # "帮我导航到最近的小米之家？，顺便准备看一下它附近都有哪些商场",
        ]
        
        for question in test_questions:
            await run_test(question)
            print("\n")
    
    # 运行异步测试
    asyncio.run(main())

```



#### 4.1.1创建技术顾问智能体

##### 1.目标

创建"技术专家"——技术顾问智能体,专门处理技术维修类和实时资讯类问题,确保技术问题的准确性和时效性。

**模块位置**: `backend/app/multi_agent/technical_agent.py`

##### 2.需求分析

1. **技术顾问智能体的核心职责是什么？**

   - **技术问题解答**：解决设备故障、操作步骤、原理说明、维修建议等私域和公域技术问题
   - **实时资讯查询**：提供股票价格、天气、新闻、版本号等实时信息
   - **智能分流**：自动判断问题类型并采用相应处理流程
   - **来源声明**：明确区分知识库答案和网络搜索结果

2. **如何处理不同类型的问题？**

   - **技术维修类**：优先查询私域知识库,无结果时再联网搜索
   - **实时资讯类**：直接使用联网搜索,跳过知识库查询
   - **流程隔离**：两类问题采用完全不同的处理流程,防止混淆

3. **如何保证回答的准确性和权威性？**

   - **知识库优先**：技术问题优先从权威知识库获取答案
   - **来源标注**：网络搜索结果必须标注信息来源
   - **边界明确**：严格限制处理范围,拒绝非技术/非实时问题

   

##### 3.实现流程

1. **智能体初始化**

   - 加载技术顾问智能体专属提示词（`technical_agent.md`）
   - 配置主力模型（main_llm）确保回答质量
   - 设置适中温度参数（0）平衡准确性和创造性

2. **工具集成**

   - 集成私域知识库查询工具：`knowledge_base_tool`
   - 接入MCP服务器：`get_mcp_tools()`（提供Web Search等工具）

3. **执行流程设计**

   - **第一步：问题类型判断**

     - 实时资讯类：涉及当前时间点之后的数据
     - 技术维修类：涉及设备故障、操作步骤等通用技术知识

   - **第二步：按类型执行**

     - 实时资讯 → 直接调用MCP Web Search
     - 技术问题 → 先调用`knowledge_base_tool` → 无结果再调用Web Search

   - **第三步：返回结果**

     - 完成回答后自动返回给Orchestrator

     

##### 4.代码实现**模块位置**: ` infrastructure/multi_agent/technical_agent.py`



```python
"""
技术专家 Agent - LangChain 版本
用于处理技术问题查询,集成知识库和 MCP 搜索工具

该模块由 agent_factory 统一管理,提供以下功能:
- 创建技术专家 Agent(带知识库和搜索工具)
- 支持本地知识库查询
- 支持联网搜索(MCP 工具)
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


# ==================== 测试代码 ====================

if __name__ == '__main__':
    """
    技术专家 Agent 测试入口
    测试真实搜索功能,例如查询天气
    """
    import asyncio
    
    async def run_test(question: str):
        """运行单个测试"""
        print(f"\n{'=' * 80}")
        print(f"问题: {question}")
        print("=" * 80)
        
        try:
            # 创建 Agent
            print("\n[INFO] 正在创建 Agent...")
            agent = await create_technical_agent()
            print("[OK] Agent 创建成功")
            
            # 执行查询(异步)
            print("\n[INFO] 正在查询,请稍候...\n")
            result = await agent.ainvoke({
                "messages": [{"role": "user", "content": question}]
            })
            
            # 提取并显示回答
            if 'messages' in result and len(result['messages']) > 0:
                answer = result['messages'][-1].content
                
                print("-" * 80)
                print("Agent 回答:")
                print("-" * 80)
                print(answer)
                print("-" * 80)
                print(f"\n[OK] 查询完成 (回答长度: {len(answer)} 字符)")
            else:
                print(f"[WARN] 返回结果格式异常: {result}")
                
        except Exception as e:
            print(f"\n[ERROR] 查询失败: {e}")
            import traceback
            traceback.print_exc()
    
    async def main():
        """主函数"""
        print("=" * 80)
        print("技术专家 Agent - 真实搜索测试")
        print("=" * 80)
        
        # 测试问题
        test_questions = [
            # "北京顺义天气如何？",
            "电脑蓝屏怎么办？"
            # "导航去南京夫子庙"
        ]
        
        for question in test_questions:
            await run_test(question)
            print("\n")
    
    # 运行异步测试
    asyncio.run(main())
```

##### **4.1****模块位置**: ` infrastructure/tools/mcp/mcp_service.py`

```python
"""
MCP (Model Context Protocol) 服务客户端
用于集成阿里云百炼等 MCP 服务到 LangChain Agent
"""
import json

from config.settings import settings
from langchain_mcp_adapters.client import MultiServerMCPClient


# ==================== 定义百炼搜索相关的MCP 服务器配置 ====================

# 尝试使用 streamable-http 传输方式(替代 sse)
DASHSCOPE_MCP_CONNECTION = {
    "dashscope_web_search": {
        "transport": "streamable-http",  # 改为 streamable-http
        "url": settings.DASHSCOPE_BASE_URL,
        "headers": {
            "Authorization": f"Bearer {settings.AL_BAILIAN_API_KEY}",
            "Content-Type": "application/json"
        },
        "timeout": 60,
    }
}


# ==================== 全局工具缓存 ====================

_mcp_tools_cache = None


async def get_mcp_tools():
    """
    异步获取 MCP 工具列表(带缓存)
    
    Returns:
        list: LangChain Tool 对象列表
    """
    global _mcp_tools_cache
    
    if _mcp_tools_cache is not None:
        return _mcp_tools_cache
    
    try:
        # 合并所有 MCP 服务配置
        all_connections = {}
        all_connections.update(DASHSCOPE_MCP_CONNECTION)
        
        
        # 创建 MCP 客户端并加载工具
        client = MultiServerMCPClient(
            connections=all_connections
        )
        
        # 异步加载工具
        tools = await client.get_tools()
        
        _mcp_tools_cache = tools
        print(f"[OK] 成功加载 {len(tools)} 个 MCP 工具")
        return tools
        
    except Exception as e:
        print(f"[WARN] MCP 工具加载失败: {e}")
        _mcp_tools_cache = []
        return []


def reset_mcp_tools_cache():
    """
    清除 MCP 工具缓存(用于重新加载)
    """
    global _mcp_tools_cache
    _mcp_tools_cache = None


async def run_web_search_test(tools):
    """测试百炼搜索功能"""
    print("\n" + "=" * 60)
    print("[测试 3] 真实搜索测试 - 北京顺义天气")
    print("=" * 60)
    
    search_tool = next((t for t in tools if 'search' in t.name.lower() or 'web' in t.name.lower()), None)
    
    if not search_tool:
        print("\n[WARN] 未找到搜索工具")
        return
    
    print(f"\n使用工具: {search_tool.name}")
    print(f"查询问题: 今天北京顺义的天气如何？")
    print("-" * 60)
    
    try:
        result = await search_tool.ainvoke({"query": "今天北京顺义的天气如何？"})
        print(f"\n[OK] 搜索结果:")
        
        import json
        if isinstance(result, list) and len(result) > 0:
            result_item = result[0]
            if isinstance(result_item, dict) and 'text' in result_item:
                try:
                    search_data = json.loads(result_item['text'])
                    if 'tools' in search_data and len(search_data['tools']) > 0:
                        weather_info = search_data['tools'][0]
                        if weather_info.get('type') == 'weather':
                            print("\n[WEATHER] 天气信息:")
                            print(weather_info.get('result', ''))
                except json.JSONDecodeError as e:
                    print(f"\n[ERROR] JSON 解析失败: {e}")
            else:
                print(json.dumps(result, ensure_ascii=False, indent=2)[:500])
        else:
            print(json.dumps(result, ensure_ascii=False, indent=2)[:500])
    except Exception as e:
        print(f"\n[ERROR] 搜索失败: {e}")









# ==================== 测试代码 ====================

if __name__ == '__main__':
    import asyncio
    
    print("=" * 60)
    print("MCP 工具加载与真实搜索测试")
    print("=" * 60)
    
    async def run_tests():
        # 测试 1: 加载 MCP 工具
        print("\n[测试 1] 加载 MCP 工具...")
        tools = await get_mcp_tools()
        
        if tools:
            print(f"\n[OK] 成功加载 {len(tools)} 个 MCP 工具:")
            for i, tool in enumerate(tools, 1):
                print(f"\n{i}. 工具名称: {tool.name}")
                print(f"   描述: {tool.description[:200]}...")
                # 检查参数架构
                if hasattr(tool, 'args_schema'):
                    schema = tool.args_schema
                    print(type(schema))
                    if isinstance(schema, dict):
                        print(f"   参数: {list(schema.keys())}")
                    elif hasattr(schema, 'model_fields'):
                        print(f"   参数: {list(schema.model_fields.keys())}")
        else:
            print("\n[WARN] 未加载到任何 MCP 工具")
            print("\n请检查:")
            print("  1. DASHSCOPE_BASE_URL 是否正确")
            print("  2. AL_BAILIAN_API_KEY 是否有效")
            print("  3. 网络连接是否正常")
        
        # 测试 3: 百炼搜索
        await run_web_search_test(tools)
        
    
    # 运行异步测试
    asyncio.run(run_tests())

```



#### 4.1.2创建全能业务智能体 

##### 1. 目标

创建"业务专员"——全能业务智能体,专门处理服务站查询与普通地点导航,确保地理位置信息的准确性和业务逻辑的正确性。

**模块位置**: `backend/app/multi_agent/service_agent.py`

##### 2. 需求分析

1. **智能体的核心职责是什么？**
   - **服务站查询**：查找官方授权服务站、维修点、售后中心
   - **普通地点导航**：为景点、学校、商场等非服务类POI提供导航
   - **位置解析**：智能识别用户当前位置或指定起点
   - **导航生成**：为推荐的地点生成可点击的导航链接
2. **如何处理服务站查询与普通导航的区别？**
   - **服务站查询**：必须使用数据库坐标,确保数据一致性
   - **普通导航**：可以使用地理编码工具解析地址
   - **流程隔离**：两类场景使用不同的工具链,防止数据污染
   - **坐标标准**：所有坐标必须统一为GCJ-02(高德系)
3. **如何保证业务逻辑的正确性？**
   - **意图判断**：通过关键词识别用户真实意图
   - **数据验证**：确保服务站坐标来自权威数据库
   - **结果呈现**：提供完整的服务站信息(名称、地址、电话、距离)

##### 3. 实现流程

1. **智能体初始化**
   - 加载全能业务智能体专属提示词（`comprehensive_service_agent.md`）
   - 配置主力模型（main_llm）确保业务处理能力
   - 设置适中温度参数（0）平衡准确性和用户体验
2. **工具集成**
   - **位置相关工具**：
     - `location_resolver_tool`：解析用户当前位置
   - **服务站相关工具**：
     - `repair_shops_query_tool`：查询最近的服务站
3. **执行流程设计**
   - **第一步：意图判断**
     - 服务站意图：包含维修、售后、品牌+服务相关词
     - 普通POI意图：非服务类地点名称
   - **第二步：按类型执行**
     - 服务站流程：位置解析 → 数据库查询  → 导航生成
     - 普通POI流程：位置解析 → 地址编码 → 导航生成
   - **第三步：返回控制权**
     - 完成业务后自动返回给Orchestrator

##### 4.代码实现

##### 4.1提前将准备好的 [database_init_repair_shops.sql](..\backend\app\database_init_repair_shops.sql) 文件执行,确保数据库连接正常.

##### 4.2登陆高德API开发平台，注册账号,创建Key开通web权限

##### **4.3****模块位置**: ` infrastructure/tools/local/service_station.py`

##### **4.4****模块位置**: ` infrastructure/tools/mcp/mcp_service.py`

```python
"""
MCP (Model Context Protocol) 服务客户端
用于集成阿里云百炼等 MCP 服务到 LangChain Agent
"""
import json

from config.settings import settings
from langchain_mcp_adapters.client import MultiServerMCPClient



# ==================== 定义高德地图相关的MCP 服务器配置 ====================

AMAP_MCP_CONNECTION = {
    "amap_maps": {
        "transport": "streamable-http",
        "url": f"https://mcp.amap.com/mcp?key={settings.AMAP_KEY}",
        "timeout": 60,
    }
}

# ==================== 全局工具缓存 ====================

_mcp_tools_cache = None


async def get_mcp_tools():
    """
    异步获取 MCP 工具列表(带缓存)
    
    Returns:
        list: LangChain Tool 对象列表
    """
    global _mcp_tools_cache
    
    if _mcp_tools_cache is not None:
        return _mcp_tools_cache
    
    try:
        # 合并所有 MCP 服务配置
        all_connections = {}
        all_connections.update(DASHSCOPE_MCP_CONNECTION)
        
        # 如果配置了高德地图 API Key,则添加高德地图服务
        if settings.AMAP_KEY:
            all_connections.update(AMAP_MCP_CONNECTION)
            print("[OK] 已启用高德地图 MCP 服务")
        else:
            print("[WARN] 未配置 AMAP_KEY,跳过高德地图服务")
        
        # 创建 MCP 客户端并加载工具
        client = MultiServerMCPClient(
            connections=all_connections
        )
        
        # 异步加载工具
        tools = await client.get_tools()
        
        _mcp_tools_cache = tools
        print(f"[OK] 成功加载 {len(tools)} 个 MCP 工具")
        return tools
        
    except Exception as e:
        print(f"[WARN] MCP 工具加载失败: {e}")
        _mcp_tools_cache = []
        return []


def reset_mcp_tools_cache():
    """
    清除 MCP 工具缓存(用于重新加载)
    """
    global _mcp_tools_cache
    _mcp_tools_cache = None


async def run_web_search_test(tools):
    """测试百炼搜索功能"""
    print("\n" + "=" * 60)
    print("[测试 3] 真实搜索测试 - 北京顺义天气")
    print("=" * 60)
    
    search_tool = next((t for t in tools if 'search' in t.name.lower() or 'web' in t.name.lower()), None)
    
    if not search_tool:
        print("\n[WARN] 未找到搜索工具")
        return
    
    print(f"\n使用工具: {search_tool.name}")
    print(f"查询问题: 今天北京顺义的天气如何？")
    print("-" * 60)
    
    try:
        result = await search_tool.ainvoke({"query": "今天北京顺义的天气如何？"})
        print(f"\n[OK] 搜索结果:")
        print(result)
        import json

async def run_geo_location_test(tools):
    """测试高德地图地理编码功能"""
    print("\n" + "=" * 60)
    print("[测试 4] 高德地图测试 - 获取南京夫子庙坐标")
    print("=" * 60)
    
    geo_tool = next((t for t in tools if t.name == 'maps_geo'), None)
    
    if not geo_tool:
        print("\n[WARN] 未找到 maps_geo 工具")
        return
    
    print(f"\n使用工具: {geo_tool.name}")
    print(f"查询: 南京夫子庙")
    print("-" * 60)
    
    try:
        result = await geo_tool.ainvoke({
            "address": "南京夫子庙",
            "city": "南京"
        })
        
        print(f"\n[OK] 原始结果:")
        print(json.dumps(result, ensure_ascii=False, indent=2)[:1500])
        
        # 提取经纬度
        print("\n" + "=" * 60)
        print("[坐标提取]")
        print("=" * 60)
        
        try:
            data = json.loads(result[0]['text'])
            results = data.get('geocodes') or data.get('results') or []
            
            if results:
                loc = results[0].get('location', '')
                if ',' in loc:
                    lng, lat = loc.split(',')
                    addr = results[0].get('formatted_address') or \
                           f"{results[0].get('province','')}{results[0].get('city','')}{results[0].get('district','')}"
                    print(f"\n地点: {addr}")
                    print(f"坐标: {loc}")
                    print(f"  - 经度: {lng}")
                    print(f"  - 纬度: {lat}")
                else:
                    print(f"\n[WARN] 坐标格式错误: {loc}")
            else:
                print(f"\n[WARN] 无地理编码结果")
        except Exception as e:
            print(f"\n[ERROR] 解析失败: {e}")
    except Exception as e:
        print(f"\n[ERROR] 搜索失败: {e}")


async def run_ip_location_test(tools):
    """测试IP定位功能"""
    print("\n" + "=" * 60)
    print("[测试 5] 高德地图测试 - IP定位")
    print("=" * 60)
    
    ip_tool = next((t for t in tools if t.name == 'maps_ip_location'), None)
    
    if not ip_tool:
        print("\n[WARN] 未找到 maps_ip_location 工具")
        return
    
    test_ip = "114.249.132.199"
    print(f"\n使用工具: {ip_tool.name}")
    print(f"测试IP: {test_ip}")
    print("-" * 60)
    
    try:
        result = await ip_tool.ainvoke({"ip": test_ip})
        
        print(f"\n[OK] 原始结果:")
        print(json.dumps(result, ensure_ascii=False, indent=2)[:1500])
        
        # 提取地址信息
        print("\n" + "=" * 60)
        print("[位置信息提取]")
        print("=" * 60)
        
        try:
            data = json.loads(result[0]['text'])
            
            if 'rectangle' in data or 'province' in data:
                province = data.get('province', '')
                city = data.get('city', '')
                adcode = data.get('adcode', '')
                rect = data.get('rectangle', '')
                
                print(f"\n省份: {province}")
                print(f"城市: {city}")
                print(f"区域代码: {adcode}")
                print(f"坐标范围: {rect}")
            else:
                print(f"\n[WARN] 数据格式异常")
                print(json.dumps(data, ensure_ascii=False, indent=2))
        except Exception as e:
            print(f"\n[ERROR] 解析失败: {e}")
    except Exception as e:
        print(f"\n[ERROR] 查询失败: {e}")


async def run_schema_navi_test(tools):
    """测试高德地图URI唤起功能"""
    print("\n" + "=" * 60)
    print("[测试 6] 高德地图测试 - URI唤起导航")
    print("=" * 60)
    
    navi_tool = next((t for t in tools if t.name == 'maps_schema_navi'), None)
    
    if not navi_tool:
        print("\n[WARN] 未找到 maps_schema_navi 工具")
        return
    
    # 使用南京夫子庙的坐标作为测试终点
    test_lon = "118.790958"
    test_lat = "32.020935"
    
    print(f"\n使用工具: {navi_tool.name}")
    print(f"终点坐标: {test_lon}, {test_lat}")
    print(f"地点: 南京夫子庙")
    print("-" * 60)
    
    try:
        result = await navi_tool.ainvoke({
            "lon": test_lon,
            "lat": test_lat
        })
        
        print(f"\n[OK] 原始结果:")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
        # 生成网页版地图链接
        print("\n" + "=" * 60)
        print("[网页版地图链接]")
        print("=" * 60)
        
        web_url = f"https://www.amap.com/place/{test_lon},{test_lat}"
        print(f"\n浏览器打开链接:")
        print(web_url)
    except Exception as e:
        print(f"\n[ERROR] 生成失败: {e}")


# ==================== 测试代码 ====================

if __name__ == '__main__':
    import asyncio
    
    print("=" * 60)
    print("MCP 工具加载与真实搜索测试")
    print("=" * 60)
    
    async def run_tests():
        # 测试 1: 加载 MCP 工具
        print("\n[测试 1] 加载 MCP 工具...")
        tools = await get_mcp_tools()
        
        if tools:
            print(f"\n[OK] 成功加载 {len(tools)} 个 MCP 工具:")
            for i, tool in enumerate(tools, 1):
                print(f"\n{i}. 工具名称: {tool.name}")
                print(f"   描述: {tool.description[:200]}...")
                # 检查参数架构
                if hasattr(tool, 'args_schema'):
                    schema = tool.args_schema
                    print(type(schema))
                    if isinstance(schema, dict):
                        print(f"   参数: {list(schema.keys())}")
                    elif hasattr(schema, 'model_fields'):
                        print(f"   参数: {list(schema.model_fields.keys())}")
        else:
            print("\n[WARN] 未加载到任何 MCP 工具")
            print("\n请检查:")
            print("  1. DASHSCOPE_BASE_URL 是否正确")
            print("  2. AL_BAILIAN_API_KEY 是否有效")
            print("  3. 网络连接是否正常")
        
        # 测试 3: 百炼搜索
        # await run_web_search_test(tools)
        #
        # # 测试 4: 高德地图地理编码
        await run_geo_location_test(tools)
        #
        # # 测试 5: IP定位
        await run_ip_location_test(tools)
        #
        # # 测试 6: URI唤起导航
        await run_schema_navi_test(tools)
        
        # 测试 7: 清除缓存并重新加载
        print("\n" + "=" * 60)
        print("[测试 7] 清除缓存并重新加载...")
        reset_mcp_tools_cache()
        tools3 = await get_mcp_tools()
        print(f"清除缓存后重新加载: {len(tools3)} 个工具")
        
        print("\n" + "=" * 60)
        print("测试完成!")
        print("=" * 60)
    
    # 运行异步测试
    asyncio.run(run_tests())

```



### 4.3 智能体工厂 (Agent Factory)

#### 1. 目标

将专业Agent封装为**可被Orchestrator调用的工具**,实现解耦和复用。



#### 2. 需求分析

**1. 为什么要用Agent Factory?**

- **解耦**: Orchestrator不需要知道Agent内部实现
- **复用**: 同一Agent可被多次调用
- **标准化**: 统一返回格式(string)

**2. 如何实现?**

- 定义异步函数作为Tool
- 内部创建Agent实例并执行
- 提取最终回答返回



#### 3. 代码实现

**模块位置**: `multi_agent/agent_factory.py`

```python
"""
智能体工厂 (Agent Factory) - LangChain 版本
负责创建和管理所有专业智能体的工具封装
"""
from multi_agent.technical_agent import create_technical_agent
from multi_agent.service_agent import create_comprehensive_service_agent
from infrastructure.logging.logger import logger


# ==================== 工具定义 ====================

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
    
    Args:
        query: 用户的原始问题（包含隐含的位置信息）。
    
    Returns:
        str: 服务站专家的回答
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
            logger.info(f"[Service Expert Answer Length] {len(answer)} chars")
            logger.info(f"[Service Expert Answer Full]\n{answer}")
            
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
        import traceback
        logger.error(traceback.format_exc())
        return f"业务专家暂时无法回答: {str(e)}"


# ==================== 导出工具列表 ====================

AGENT_TOOLS = [
    consult_technical_expert,
    query_service_station_and_navigate
]


# ==================== 测试代码 ====================

if __name__ == '__main__':
    """
    智能体工厂测试入口
    测试工具封装和 Agent 调用
    """
    import asyncio
    
    async def run_technical_tool():
        """测试技术专家工具"""
        print("\n" + "=" * 80)
        print("测试技术专家Agent Tool")
        print("=" * 80)
        
        test_cases = [
                      # "今天小米股价多少",
                      "如何用U盘安装Windows"]
        
        for query in test_cases:
            print(f"\n查询: {query}")
            print("-" * 80)
            result = await consult_technical_expert(query=query)
            print(f"回答: {result}\n")
    
    async def run_service_tool():
        """测试业务服务工具"""
        print("\n" + "=" * 80)
        print("测试业务服务Agent Tool")
        print("=" * 80)
        
        test_cases = [
            # "我想去附近的联想店修电脑",
            "怎么去颐和园",
        ]
        
        for query in test_cases:
            print(f"\n查询: {query}")
            print("-" * 80)
            result = await query_service_station_and_navigate(query=query)
            print(f"回答: {result}\n")
    
    async def main():
        """主函数"""
        print("=" * 80)
        print("智能体工厂 (Agent Factory) - 功能测试")
        print("=" * 80)
        
        # 1. 测试技术智能体工具
        # await run_technical_tool()
        
        # 2. 测试全能业务智能体工具
        await run_service_tool()
        
        print("\n所有测试完成！\n")
    
    # 运行异步测试
    asyncio.run(main())

```

**关键点说明**:

1. **Tool签名**: 必须是`async def func(query: str) -> str`
2. **Docstring很重要**: LLM通过docstring理解何时调用该工具
3. **异常处理**: 确保单个Agent失败不影响整体系统
4. **日志记录**: 便于调试和监控



## 5、测试与验证

### 5.1 单元测试

**测试用例1: 技术咨询**

```python
# 测试问题
question = "电脑蓝屏怎么办？"

# 预期流程
1. Orchestrator识别为技术问题
2. 调用 consult_technical_expert 工具
3. Technical Agent查询知识库
4. 返回维修建议
```

**测试用例2: 服务站查询**

```python
# 测试问题
question = "我想去附近的联想售后维修站"

# 预期流程
1. Orchestrator识别为服务站需求
2. 调用 query_service_station_and_navigate 工具
3. Service Agent查询高德地图API
4. 返回最近维修站+导航链接
```

**测试用例3: 导航规划**

```python
# 测试问题
question = "从我的位置到南京南站怎么走"

# 预期流程
1. Orchestrator识别为导航需求
2. 调用 query_service_station_and_navigate 工具
3. Service Agent解析起点(IP定位)和终点(地理编码)
4. 生成高德地图URI Scheme链接
```



### 5.2 集成测试

**启动服务**:

```bash
cd backend/app
.\.venv\Scripts\Activate.ps1
python -m api.main
```

**访问Swagger UI**:

```
http://127.0.0.1:8000/docs
```

**测试SSE接口**:

1. 找到 `/chat/sse` 接口
2. 点击 "Try it out"
3. 输入问题: `{"question": "电脑蓝屏怎么办？"}`
4. 点击 "Execute"
5. 观察流式输出



## 6、常见问题

### 6.1 Agent不调用工具

**问题**: Orchestrator直接回答,不调用专业Agent。

**解决方案**:

1. 检查`AGENT_TOOLS`是否正确导入
2. 确认Tool的docstring清晰明确
3. 调整System Prompt,强调"必须调用工具"
4. 降低LLM的temperature(设为0)



### 6.2 SSE连接中断

**问题**: 前端接收几秒后断开。

**解决方案**:

1. 检查Nginx配置,禁用buffering
2. 设置合理的timeout(至少60秒)
3. 前端添加重连机制
4. 查看后端日志定位错误



### 6.3 MCP工具加载失败

**问题**: 报错 `ConnectionError` 或 `Timeout`。

**解决方案**:

1. 检查MCP Server是否正常运行
2. 确认网络连接URL正确
3. 增加timeout参数
4. 添加重试机制



### 6.4 导航链接无效

**问题**: 生成的URI Scheme无法打开高德地图。

**解决方案**:

1. 检查坐标格式(经度,纬度)
2. 确认使用GCJ-02坐标系
3. 验证URI语法: `uri.amap.com/navigation?from=lng,lat&to=lng,lat`
4. 在浏览器中手动测试链接



## 7、总结

本章我们完成了多智能体系统的完整实现:

1. ✅ 理解了LangChain Agents的核心概念
2. ✅ 实现了Orchestrator Agent(协调者)
3. ✅ 创建了2个专业Agent(技术专家、业务专家)
4. ✅ 实现了Agent Factory工具封装
5. ✅ 完成了端到端测试

**核心技术栈**:
- LangChain Agents v1.3+
- LangGraph StateGraph
- FastAPI + SSE
- MCP(Model Context Protocol)

下一章我们将学习如何优化多智能体性能,包括缓存策略、并行执行、错误恢复等高级主题。



## MCP 理论基础

### 一、为什么需要 MCP？—— LLM 的根本局限

LLM 本身是一个**封闭的文本生成系统**，存在三个固有局限：

```
局限 1：知识截止
  LLM 的训练数据有截止日期，无法获取实时信息
  → 需要「外部数据源」补充

局限 2：无法行动
  LLM 只能生成文本，不能执行操作（查数据库、调 API、读文件）
  → 需要「外部工具」扩展能力

局限 3：上下文有限
  LLM 的上下文窗口有限，不能把所有信息都塞进去
  → 需要「按需检索」，只取相关内容
```

这三个局限的共同解法是：**让 LLM 能与外部世界交互**。MCP 就是解决这个交互的标准化方案。

---

### 二、理论模型：Agent-Environment 交互范式

MCP 的理论根基来自 **Agent-Environment 交互范式**（强化学习/认知科学的核心框架）：

```
                    ┌───────────────────────────┐
                    │        Environment        │
                    │   （外部世界/工具/数据）     │
                    │                           │
                    │  ┌─────┐  ┌─────┐        │
                    │  │数据库│  │文件系统│       │
                    │  └─────┘  └─────┘        │
                    │  ┌─────┐  ┌─────┐        │
                    │  │ Web  │  │ 邮件  │       │
                    │  └─────┘  └─────┘        │
                    └─────────┬─────────────────┘
                              │
                         感知 / 行动
                              │
                    ┌─────────▼─────────────────┐
                    │          Agent             │
                    │    （LLM + 推理引擎）       │
                    │                           │
                    │  感知 → 推理 → 决策 → 行动   │
                    └───────────────────────────┘
```

| 概念                   | 在 MCP 中的对应                             |
| ---------------------- | ------------------------------------------- |
| **Agent**              | LLM（大语言模型）                           |
| **Environment**        | 外部工具、数据库、文件系统、API             |
| **感知（Perception）** | MCP Server 返回的 Resources / Tool 执行结果 |
| **行动（Action）**     | LLM 决定调用某个 Tool                       |
| **奖励（Reward）**     | 工具返回的有用信息，帮助 LLM 生成更好的回答 |

---

### 三、核心理论：ReAct 框架

MCP 的设计哲学基于 **ReAct**（Reasoning + Acting）理论，由 Yao et al. 2022 提出：

```
传统 LLM：  输入 → 思考 → 输出（一次性，不可纠错）

ReAct LLM： 输入 → 思考 → 行动 → 观察 → 思考 → 行动 → 观察 → ... → 输出
                ↑         ↑        ↑
              推理(Reason) 行动(Act)  观察(Observe)
```

**ReAct 的关键洞察**：推理和行动应该**交替进行**，而不是先想完再做。

MCP 正是为这个「行动」环节提供标准化接口：

```
Thought:  "用户问的是开机故障，我需要查知识库"
    ↓
Action:   调用 MCP Tool: search_knowledge_base("开机故障")
    ↓
Observation: MCP Server 返回 3 篇相关文档
    ↓
Thought:  "文档 1 最相关，我来基于它回答"
    ↓
Answer:   "第一步检查电源连接..."
```

---

### 四、工具使用（Tool Use）的理论基础

LLM 使用工具的能力基于一个核心理论前提：**LLM 可以作为「策略网络」**

```
传统程序：
  输入 → 硬编码规则 → 输出
  （规则是人写的，固定的）

LLM as Policy：
  输入 + 上下文 → LLM 推理 → 选择哪个工具 + 什么参数
  （策略是 LLM 学出来的，动态的）
```

这意味着 LLM 能根据**当前上下文**动态决定：
- **是否需要工具**（还是直接回答）
- **选哪个工具**（搜索？计算？查数据库？）
- **传什么参数**（搜索关键词是什么？）

MCP 的角色是定义**工具的描述格式**，让 LLM 能「看懂」有哪些工具可用：

```json
{
  "name": "search_knowledge_base",
  "description": "搜索知识库，返回与查询最相关的文档",
  "inputSchema": {
    "type": "object",
    "properties": {
      "query": { "type": "string", "description": "搜索关键词" }
    },
    "required": ["query"]
  }
}
```

LLM 读取这个描述后，就能理解「什么时候该用这个工具」以及「怎么传参数」。

---

### 五、协议设计的理论原则

MCP 协议的设计遵循了几个关键的软件工程理论原则：

**1. 关注点分离（Separation of Concerns）**

```
AI 推理层：  负责理解用户意图、选择工具、组织回答
协议通信层：  负责消息的序列化、传输、错误处理
工具执行层：  负责具体的业务逻辑（查数据库、读文件）
```

三层各自独立，互不耦合。

**2. 开放-封闭原则（Open-Closed Principle）**

```
对扩展开放：任何人都可以写一个新的 MCP Server
对修改封闭：不需要修改 AI 应用本身的代码

例：新增一个「邮件 MCP Server」
  → AI 应用无需任何修改
  → 自动获得发送邮件的能力
```

**3. 最小权限原则（Least Privilege）**

```
每个 MCP Server 只暴露必要的工具和资源
Client 可以按需连接/断开 Server
用户可以在 UI 上控制 AI 能访问哪些工具
```

---

### 六、MCP 在技术演进中的定位

```
2023 之前    LLM 只能聊天（纯文本输入 → 纯文本输出）
    │
    ▼
2023        Function Calling（LLM 能调用函数，但每个厂商自定义）
    │         OpenAI 定义自己的格式
    │         Google 定义自己的格式
    │         工具代码由开发者手写适配
    ▼
2024        MCP 协议（标准化工具连接协议）
    │         统一接口，一次编写到处使用
    │         工具由 Server 自动暴露
    │         AI 应用只需实现 MCP Client
    ▼
2025+       MCP 生态（工具市场）
              类似 App Store，但给 AI 用的
              社区贡献各种 MCP Server
              AI 按需组合多个 Server 完成复杂任务
```

---

### 七、教学总结

| 理论维度       | 核心观点                                                     |
| -------------- | ------------------------------------------------------------ |
| **为什么需要** | LLM 是封闭系统，需要与外部世界交互来弥补知识截止和行动能力的不足 |
| **理论根基**   | Agent-Environment 交互范式 + ReAct（推理与行动交替）         |
| **核心机制**   | LLM 作为策略网络，动态选择工具和参数                         |
| **协议价值**   | 将 N×M 的私有适配转化为 N+M 的标准化对接                     |
| **设计原则**   | 关注点分离、开放-封闭、最小权限                              |
