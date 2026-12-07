# ITS 智能客服系统 —— 多智能体功能（上）基础设施层搭建

**主题**: 基于 LangChain Agents 构建企业级多智能体基础设施层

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
pip install langchain langgraph langchain-openai langchain-community fastapi uvicorn python-dotenv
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



## 4、构建多智能体协作流水线

智能体协作流程可类比 **医院分诊与专家会诊**：

1. **分诊台（调度智能体）**：初步判断用户意图,决定转交哪个科室
2. **专科医生（子智能体）**：深度处理某一类问题(技术/业务)
3. **返回分诊台**：子智能体完成处理后,将结果与控制权交回分诊台
4. **最终总结**：分诊台整合各科室结果,向用户做简洁确认

这种三层智能体架构实现了**职责分离、专业分工、流程可控**的设计目标,既能处理单一专业问题,也能协作完成复杂多步骤任务。



## 5、构建基础设施

有了Agent作为躯体,接下来我们需准备好"大脑"(Model)、"双手"(Tools)和"感官"(MCP)。这些基础设施是智能体系统能够正常运转的关键支撑。

#### 5.1 配置管理与环境隔离

良好的配置管理是系统可维护性的关键,我们通过分层配置和环境变量实现灵活的配置管理。

##### 1. 目标

创建统一的配置管理系统,支持多环境部署,确保敏感信息的安全性。

**模块位置**:

- `backend/app/config/settings.py`

##### 2. 需求分析

1. **配置来源**
   - 环境变量：存储敏感信息和环境相关配置
   - 配置文件：存储应用级别的默认配置
   - 代码常量：存储不常更改的业务常量
2. **配置分类**
   - **模型配置**：API密钥、Base URL、模型名称
   - **数据库配置**：连接参数、连接池设置
   - **外部服务**：知识库URL、地图API密钥等
   - **应用配置**：日志级别、超时时间等
3. **环境隔离**
   - 开发环境：使用开发专用的API端点
   - 测试环境：隔离的测试数据
   - 生产环境：生产级别的安全和性能配置

##### 3. 实现流程

1. **环境变量加载**
   - 使用`python-dotenv`加载`.env`文件
   - 提供明确的加载路径,避免环境变量丢失
2. **配置类定义**
   - 创建`Settings`类,封装所有配置项
   - 为每个配置项提供适当的默认值
3. **配置验证**
   - 在应用启动时验证关键配置是否存在
   - 记录配置加载状态,便于排查问题

##### 4. 代码实现

**.env 文件示例**:

```bash
# DeepSeek 官方配置（主模型）
DEEPSEEK_API_KEY=sk-xxx
DEEPSEEK_BASE_URL=https://api.deepseek.com/v1
MAIN_MODEL_NAME=deepseek-chat

# 阿里云百炼配置（子模型）
AL_BAILIAN_API_KEY=sk-xxx
AL_BAILIAN_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
SUB_MODEL_NAME=qwen-plus

# 知识库配置
KNOWLEDGE_BASE_URL=http://localhost:8001/api/knowledge

# MCP 服务配置
DASHSCOPE_API_KEY=sk-xxx
DASHSCOPE_BASE_URL=https://dashscope.aliyuncs.com/mcp
BAIDUMAP_AK=xxx
```

**settings.py 配置类**:

```python
import os
from dotenv import load_dotenv

# 加载 .env 文件
load_dotenv()

class Settings:
    """应用配置管理类"""
    
    # ==================== 模型配置 ====================
    
    # DeepSeek 官方配置（主模型）
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
    DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
    MAIN_MODEL_NAME = os.getenv("MAIN_MODEL_NAME", "deepseek-chat")
    
    # 阿里云百炼配置（子模型）
    AL_BAILIAN_API_KEY = os.getenv("AL_BAILIAN_API_KEY")
    AL_BAILIAN_BASE_URL = os.getenv("AL_BAILIAN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    SUB_MODEL_NAME = os.getenv("SUB_MODEL_NAME", "qwen-plus")
    
    # ==================== 知识库配置 ====================
    
    KNOWLEDGE_BASE_URL = os.getenv("KNOWLEDGE_BASE_URL", "http://localhost:8001/api/knowledge")
    
    # ==================== MCP 服务配置 ====================
    
    DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY")
    DASHSCOPE_BASE_URL = os.getenv("DASHSCOPE_BASE_URL", "https://dashscope.aliyuncs.com/mcp")
    BAIDUMAP_AK = os.getenv("BAIDUMAP_AK")

# 创建全局配置实例
settings = Settings()
```



#### 5.2 构建模型大脑

Model Client模型客户端是智能体躯干的"大脑",负责提供思维和推理能力。我们设计为支持多模型服务商,以便根据需求灵活切换。

**模块位置**: `backend/app/infrastructure/ai/openai_client.py`

##### 1.目标

创建可配置、可扩展的模型客户端,支持多个模型服务商（如DeepSeek、阿里云百炼等）,并为不同智能体分配适合的模型。

##### 2.需求分析

1. **为什么要支持多模型？**

   - **成本控制**：调度智能体使用轻量模型,降低推理成本
   - **性能优化**：技术/业务智能体使用主力模型,保证回答质量
   - **灵活切换**：可根据场景选择不同服务商的模型,避免单点故障
   - **功能适配**：不同模型在推理、代码生成、中文理解等方面各有所长

2. **如何管理多个模型的配置？**

   - **环境变量管理**：通过.env文件集中管理API密钥和Base URL
   - **统一客户端**：使用标准化的ChatOpenAI客户端,兼容OpenAI API标准
   - **配置集中化**：将模型配置统一到`settings.py`,便于维护和更新

3. **模型分配策略**

   - **主力模型（main_llm）**：处理复杂的技术问题和业务逻辑,需要较强的推理能力
   - **轻量模型（sub_llm）**：用于调度智能体的意图判断和任务分发,响应快且成本低

   

##### 3.实现流程

当系统启动时,模型客户端的构建流程如下：

1. **环境配置加载**

   - 调用`load_dotenv()`函数从.env文件加载环境变量
   - 通过`Settings`类读取所有模型相关配置
   - 验证关键配置项是否存在（如API密钥、Base URL）

2. **客户端实例化**

   - 为主力模型创建`ChatOpenAI`客户端,连接到DeepSeek或其他主力模型服务
   - 为轻量模型创建`ChatOpenAI`客户端,连接到阿里云百炼或其他轻量模型服务
   - 配置超时、重试等连接参数

3. **模型注册与使用**

   - 在智能体定义时,通过`model`参数指定使用的模型实例
   - 调度智能体使用`sub_llm`,子智能体使用`main_llm`
   - 支持动态切换模型（通过配置不同的模型名称）

   

##### 4.代码实现

```python
from langchain_openai import ChatOpenAI
from config.settings import settings

# DeepSeek 官方配置（主模型）
DEEPSEEK_API_KEY = settings.DEEPSEEK_API_KEY
DEEPSEEK_BASE_URL = settings.DEEPSEEK_BASE_URL
MAIN_MODEL_NAME = settings.MAIN_MODEL_NAME

# 阿里云百炼配置（子模型，用于搜索等辅助任务）
AL_BAILIAN_API_KEY = settings.AL_BAILIAN_API_KEY
AL_BAILIAN_BASE_URL = settings.AL_BAILIAN_BASE_URL
SUB_MODEL_NAME = settings.SUB_MODEL_NAME

# 创建 LangChain 模型实例
# 主模型 - DeepSeek 官方
main_llm = ChatOpenAI(
    model=MAIN_MODEL_NAME,
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL or "https://api.deepseek.com/v1",
    temperature=0.7,
    max_tokens=2000
)

# 子模型 - 阿里云百炼
sub_llm = ChatOpenAI(
    model=SUB_MODEL_NAME,
    api_key=AL_BAILIAN_API_KEY,
    base_url=AL_BAILIAN_BASE_URL or "https://dashscope.aliyuncs.com/compatible-mode/v1",
    temperature=0.5,
    max_tokens=1000
)
```

**关键点说明**:

1. **temperature参数**: 控制输出的随机性,技术问题设为0保证准确性
2. **max_tokens参数**: 限制最大输出长度,避免过度消耗
3. **base_url灵活性**: 支持自定义API端点,便于切换服务商



#### 5.3 构建模型双手

智能体本身无法直接查询数据库或调用外部API,我们需要编写Python函数并用装饰器封装,使其成为Agent可调用的工具。这些工具就像智能体的"双手",能够执行具体的操作。

##### 1. 目标

创建一系列功能工具,使智能体能够与外部系统交互,包括知识库查询、地理位置解析、服务站查询等,扩展智能体的实际能力边界。

**模块位置**:

- `backend/app/infrastructure/tools/local/knowledge_base.py`
- `backend/app/infrastructure/tools/local/service_station.py`



##### 2.需求分析

1. **工具的分类与职责**

   - **知识库工具**：查询私域知识库,获取技术问题的标准答案
   - **地图工具**：地理编码、坐标转换等基础地图功能
   - **服务站工具**：查询附近的维修服务站、解析用户位置等业务功能
   - **工具分层**：基础工具提供原子操作,业务工具组合基础工具完成复杂任务

2. **工具设计原则**

   - **单一职责原则**：每个工具只完成一个明确的功能
   - **友好错误处理**：捕获异常并返回结构化的错误信息,避免智能体困惑
   - **类型安全**：使用Python类型注解明确参数和返回类型,提供清晰的接口
   - **异步支持**：所有工具函数都是异步的,避免阻塞主线程
   - **文档完整**：每个工具都有详细的docstring,说明功能、参数和返回值

3. **工具调用规范**

   - **参数验证**：在函数内部验证输入参数的合法性,提供友好的错误提示
   - **结果标准化**：返回统一格式的JSON数据,便于智能体解析和后续处理
   - **日志记录**：记录工具调用的关键信息,便于调试和监控
   - **超时控制**：为外部API调用设置合理的超时时间,避免长时间等待

   

##### 3.实现流程

工具的开发和使用遵循以下流程：

1. **工具函数定义**
   - 编写普通Python异步函数,实现具体的功能逻辑
   - 添加详细的文档字符串,说明工具的功能、参数、返回值和使用示例
2. **工具集成到智能体**
   - 在智能体定义时通过`tools`参数注册工具列表
   - 确保工具的函数签名与智能体的调用方式匹配
   - 工具按照使用频率和关联性进行合理分组
3. **工具测试与验证**
   - 编写独立的测试用例验证工具功能
   - 模拟异常情况（网络超时、参数错误、服务不可用等）
   - 确保错误处理机制正常工作,返回结构化的错误信息

##### 4.代码实现

**知识库查询工具**:

```python
"""
知识库查询工具 - 用于检索技术问题的标准答案
"""
import httpx
from typing import Optional
from config.settings import settings
from infrastructure.logging.logger import logger


async def query_knowledge(question: str) -> dict:
    """
    查询电脑问题知识库服务,用于检索与用户问题相关的技术文档或解决方案。

    Args:
        question (str): 需要查询的具体问题文本。

    Returns:
        dict: 包含查询结果的字典。格式: {'question': '用户问题', 'answer': '答案'}
    """
    async with httpx.AsyncClient(trust_env=False) as client:
        try:
            logger.info(f"[Knowledge Tool] 发送请求: {question[:50]}...")
            
            # 发送异步 POST 请求到知识库服务
            response = await client.post(
                f"{settings.KNOWLEDGE_BASE_URL}/query",
                json={"question": question},
                timeout=120.0  # 知识库检索可能较慢,设置120秒超时
            )
            
            # 检查HTTP状态码
            response.raise_for_status()
            
            # 返回JSON格式的结果
            result = response.json()
            logger.info(f"[Knowledge Tool] 查询成功")
            return result
            
        except httpx.HTTPError as e:
            logger.error(f"[Knowledge Tool] HTTP error: {str(e)}")
            return {"error": f"HTTP error occurred: {str(e)}"}
        
        except Exception as e:
            logger.error(f"[Knowledge Tool] Unknown error: {str(e)}")
            return {"error": f"An error occurred: {str(e)}"}


# 将函数包装为 LangChain Tool
from langchain.tools import tool

knowledge_base_tool = tool(query_knowledge)


# ==================== 测试代码 ====================

if __name__ == "__main__":
    import asyncio
    
    async def main():
        print("=" * 60)
        print("测试知识库查询工具")
        print("=" * 60)
        
        result = await query_knowledge(question="如何使用U盘安装Windows 7操作系统")
        
        print("\n[调用结果]:")
        print(result)
    
    asyncio.run(main())
```

**服务站查询工具**:

```python
"""
服务站查询工具 - 查询附近维修站
"""
import json
from typing import Dict, Any
from infrastructure.database import pool
from pymysql.cursors import DictCursor
from infrastructure.logging.logger import logger


def query_nearest_repair_shops_by_coords(lat: float, lng: float, limit: int = 3) -> str:
    """
    根据给定的经纬度坐标,查询数据库中最近的维修站/服务站。
    
    Args:
        lat (float): 纬度 (GCJ-02坐标系)
        lng (float): 经度 (GCJ-02坐标系)
        limit (int): 返回结果数量限制,默认为 3
        
    Returns:
        str: JSON 格式的查询结果,包含最近的维修站列表。
    """
    connection = None
    cursor = None
    try:
        # 从连接池获取数据库连接
        connection = pool.connection()
        cursor = connection.cursor(DictCursor)

        # Haversine 距离计算公式
        # 6371 是地球平均半径 (km)
        sql = """
        SELECT
            id,
            service_station_name,
            province,
            city,
            district,
            address,
            phone,
            latitude,
            longitude,
            (
                6371 * acos(
                    cos(radians(%s)) *
                    cos(radians(latitude)) *
                    cos(radians(longitude) - radians(%s)) +
                    sin(radians(%s)) *
                    sin(radians(latitude))
                )
            ) AS distance_km
        FROM repair_shops
        WHERE 
            latitude IS NOT NULL 
            AND longitude IS NOT NULL
        ORDER BY distance_km ASC
        LIMIT %s
        """

        # 执行SQL查询
        cursor.execute(sql, (lat, lng, lat, limit))
        rows = cursor.fetchall()

        logger.info(f"[NearestShops] Found {len(rows)} shops near ({lat}, {lng})")

        # 返回JSON格式结果
        return json.dumps({
            "ok": True,
            "count": len(rows),
            "data": rows,
            "query": {
                "lat": lat,
                "lng": lng,
                "limit": limit
            }
        }, ensure_ascii=False, default=str)

    except Exception as e:
        logger.error(f"[NearestShops] DB query failed: {e}", exc_info=True)
        return json.dumps({
            "ok": False,
            "error": f"数据库查询失败: {str(e)}",
            "query": {"lat": lat, "lng": lng, "limit": limit}
        }, ensure_ascii=False)
    finally:
        # 必须确保归还连接到连接池
        if cursor:
            cursor.close()
        if connection:
            connection.close()


# 位置解析工具
async def resolve_user_location_from_text(user_input: str) -> str:
    """
    智能解析用户当前位置（起点），用于导航或服务站查询。
    
    Args:
        user_input (str): 用户提到的明确地名。如果用户只说了"附近"、"这里"等相对方位词,请留空此参数。
    
    Returns:
        str: JSON 字符串,包含解析后的经纬度坐标。
    """
    from infrastructure.tools.mcp.mcp_service import get_mcp_tools
    
    # 相对位置词黑名单
    RELATIVE_LOCATIONS = {
        "附近", "这", "这里", "这儿", "周围", "周边",
        "我的位置", "当前位置", "所在位置", "nearby", "here"
    }
    
    original_input = user_input
    user_input = user_input.strip() if user_input else ""
    
    # 如果输入的是相对词,视为无效输入
    if user_input in RELATIVE_LOCATIONS:
        logger.info(f"[Location] Detected relative term '{user_input}', forcing IP location fallback.")
        user_input = ""
    
    # TODO: 尝试 Geocode（明确地名解）
    # TODO: 尝试 IP 定位
    # TODO: 兜底返回默认坐标
    
    return json.dumps({
        "ok": False,
        "error": "位置解析功能待实现",
        "lat": 39.9042,
        "lng": 116.4074,
        "source": "fallback",
        "original_input": original_input
    }, ensure_ascii=False)


# 将函数包装为 LangChain Tool
from langchain.tools import tool

repair_shops_query_tool = tool(query_nearest_repair_shops_by_coords)
location_resolver_tool = tool(resolve_user_location_from_text)
```



#### 5.4 连接模型感官

MCP（Model Context Protocol）允许智能体连接外部数据源和工具,扩展其感知能力。我们通过MCP服务器集成搜索和地图服务,就像为智能体添加了"眼睛"和"耳朵"。



##### 1.目标

通过MCP协议为智能体提供外部能力,包括联网搜索和百度地图服务,使其能够获取实时信息和地理位置数据,突破大语言模型的知识和时间限制。

**模块位置**:

- `backend/app/infrastructure/tools/mcp/mcp_service.py`



##### 2.需求分析

1. **MCP服务器的选择与设计**

   - **搜索MCP**：提供联网搜索能力,获取实时信息（新闻、股价、天气等）以及公域技术问题
   - **地图MCP**：提供地图相关功能,如地点搜索、路径规划、周边查询等
   - **协议兼容**：选择支持SSE（Server-Sent Events）的MCP服务器,实现实时数据流
   - **服务稳定**：选择可靠的第三方服务商,确保服务的高可用性

2. **MCP连接管理与优化**

   - **连接池管理**：管理MCP服务器的连接,避免频繁建立连接的开销
   - **错误处理与重试**：处理连接失败、超时等异常情况,可以选择优雅降级
   - **资源生命周期管理**：在应用启动和关闭时正确初始化和清理连接
   - **超时控制**：为不同操作设置合理的超时时间,避免长时间阻塞

3. **MCP工具发现与使用**

   - **工具自动发现**：MCP服务器启动时自动发现可用的工具列表
   - **工具缓存机制**：缓存MCP服务器的工具列表,提高系统性能
   - **工具映射与别名**：将MCP工具名映射为中文或更友好的名称,便于前端展示

   

##### 3.实现流程

MCP服务器的集成和使用遵循以下流程：

1. **MCP服务器配置**

   - 从环境变量读取MCP服务器的URL和认证信息
   - 根据服务商要求配置请求头、超时时间等参数
   - 创建MCP客户端实例,配置连接参数和缓存策略

2. **MCP连接管理**

   - 在应用启动时建立MCP连接
   - 在智能体运行期间保持连接活跃
   - 在应用关闭时正确清理连接,释放资源

3. **MCP工具集成与使用**

   - 将MCP工具转换为LangChain Tool格式
   - 智能体运行时自动发现和调用MCP提供的工具
   - 在流式处理器中处理MCP工具调用事件,提供用户友好的展示

   

##### 4.代码实现

```python
"""
MCP 服务集成 - 提供联网搜索和地图服务
"""
from typing import List
from langchain_core.tools import BaseTool
from infrastructure.logging.logger import logger


async def get_mcp_tools() -> List[BaseTool]:
    """
    获取 MCP 工具列表
    
    Returns:
        List[BaseTool]: LangChain Tool 列表
    """
    try:
        # TODO: 初始化 MCP 客户端
        # TODO: 连接 MCP 服务器
        # TODO: 获取工具列表并转换为 LangChain Tool 格式
        
        logger.info("[MCP] 工具加载成功")
        return []  # 临时返回空列表
        
    except Exception as e:
        logger.error(f"[MCP] 工具加载失败: {e}")
        return []


# ==================== 测试代码 ====================

if __name__ == "__main__":
    import asyncio
    
    async def main():
        print("=" * 60)
        print("测试 MCP 工具加载")
        print("=" * 60)
        
        tools = await get_mcp_tools()
        print(f"\n加载了 {len(tools)} 个 MCP 工具")
        
        for tool in tools:
            print(f"  - {tool.name}: {tool.description}")
    
    asyncio.run(main())
```



#### 5.5 提示词加载器

提示词是智能体的"灵魂",决定了智能体的行为模式和回答风格。我们将提示词外部化为Markdown文件,便于管理和迭代。

**模块位置**: `backend/app/infrastructure/ai/prompt_loader.py`

##### 1.目标

创建统一的提示词加载器,支持从文件系统加载提示词模板,实现提示词与代码的解耦。

##### 2.需求分析

1. **提示词管理痛点**
   - 硬编码在代码中难以维护
   - 修改提示词需要重新部署应用
   - 无法快速实验不同的提示词版本
2. **解决方案**
   - 将提示词存储为独立的Markdown文件
   - 提供统一的加载接口
   - 支持热重载（可选）

##### 3.代码实现

```python
from pathlib import Path
from infrastructure.logging.logger import logger

def load_prompt(prompt_name: str) -> str:
    """
        从 prompts 目录加载提示词文件。

        Args:
            prompt_name: 提示词文件名（不需要加后缀名）

        Returns:
            提示词文件的具体内容
    """
    try:

        current_dir = Path(__file__).parent  # infrastructure/ai/
        prompts_dir = current_dir.parent.parent / "prompts"  # app/prompts/
        
        file_path = prompts_dir / f"{prompt_name}.md"
        
        if not file_path.exists():
            file_path = prompts_dir / f"{prompt_name}.txt"
            
        if not file_path.exists():
            error_msg = f"在 {prompts_dir} 目录下未找到名为 '{prompt_name}' 的提示词文件"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)
            
        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read().strip()
            logger.debug(f"成功加载提示词: {prompt_name}")
            return content
            
    except Exception as e:
        logger.error(f"加载提示词 '{prompt_name}' 时发生错误: {str(e)}")
        raise
```



#### 5.6 构建基础设施总结

通过基础设施构建,我们为智能体系统搭建了完整的支持体系：

1. **模型大脑**：多模型客户端支持,灵活分配推理能力
2. **工具双手**：丰富的功能工具集,扩展智能体能力边界
3. **MCP感官**：连接外部数据源,获取实时信息和地理位置
4. **配置管理**：统一的环境配置,支持多环境部署
5. **提示词管理**：外部化提示词文件,便于迭代和维护

这些基础设施共同构成了智能体系统的坚实基座,使得上层的智能体能够专注于任务处理,而不必关心底层的技术细节。在后续章节中,我们将基于这些基础设施实现智能体的协同工作和流式响应。



## 6、常见问题

### 6.1 模型API连接失败

**问题**: 报错 `ConnectionError` 或 `AuthenticationError`。

**解决方案**:

1. 检查`.env`文件中API Key是否正确
2. 确认base_url地址是否可达
3. 检查网络连接和代理设置
4. 查看服务商控制台是否有额度限制



### 6.2 工具调用失败

**问题**: Agent不调用工具或调用后报错。

**解决方案**:

1. 检查Tool的docstring是否清晰明确
2. 确认工具函数签名与Agent调用方式匹配
3. 查看日志定位具体错误原因
4. 单独测试工具函数是否正常



### 6.3 MCP服务连接超时

**问题**: MCP工具加载时超时。

**解决方案**:

1. 增加timeout参数值
2. 检查MCP Server是否正常运行
3. 确认网络连接URL和认证信息正确
4. 添加重试机制



### 6.4 提示词文件找不到

**问题**: `FileNotFoundError: 未找到提示词文件`。

**解决方案**:

1. 确认prompts目录结构正确
2. 检查文件名是否与load_prompt参数一致
3. 确认文件编码为UTF-8
4. 查看logger输出的具体路径



## 7、总结

本章我们完成了多智能体系统的基础设施搭建:

1. ✅ 理解了Multi-Agent架构设计
2. ✅ 配置了多模型客户端(main_llm/sub_llm)
3. ✅ 创建了核心工具(知识库、服务站、位置解析)
4. ✅ 集成了MCP服务(搜索、地图)
5. ✅ 实现了提示词加载器

**核心技术栈**:
- LangChain Agents v1.3+
- ChatOpenAI 多模型支持
- LangChain Tools
- MCP(Model Context Protocol)
- FastAPI + Uvicorn

下一章我们将学习如何实现智能体之间的协同工作,包括任务编排、状态管理、错误恢复等高级主题。
