# ITS 智能客服系统 —— 多智能体功能（下）流式响应与会话管理

**主题**: 基于 LangChain Agents 构建企业级多智能体客服系统(记忆会话与流式通信)

**时长**: 1-2 天

**讲师**：张鹏

**版本**：v2.0 



## 1、任务目标

在完成了智能体核心逻辑(大脑)和基础设施(手脚)的构建后,本篇我们将重点关注系统的**记忆能力**与**交互能力**。我们将实现一个能够记住用户历史对话,并能以流式(打字机效果)实时响应用户请求的 Web 服务。



**1.1 理论知识**

**1. 理解会话管理 (Session Management)**:

  \- **持久化**: 如何将用户的对话历史保存到磁盘,确保重启服务后记忆不丢失。

  \- **上下文窗口**: 为什么需要截断过长的历史记录(Token 限制与成本控制)。

**2. 掌握 Server-Sent Events (SSE)**:

  \- 一种轻量级的服务器向客户端推送消息的技术。

  \- 相比 WebSocket 更简单,非常适合大模型流式输出场景。

**3. 理解 Pydantic 数据验证**:

  \- 如何定义请求和响应的数据结构,确保前后端交互的数据类型安全。



**1.2 动手实战**

1. **构建记忆系统**: 实现 `SessionService`,管理用户会话文件的增删改查。

2. **实现流式处理**: 编写 `stream_orchestrator_execution`,将 LangChain events 转换为前端易读的格式。

3. **开发 API 接口**: 使用 FastAPI 暴露 HTTP 接口,联调整个系统。



##  2、关键技术栈

\-  **FastAPI**: 高性能 Web 框架,用于构建 API。

\-  **Pydantic**: 数据验证库,定义 API 的输入输出模型。

\-  **Async Generator (异步生成器)**: Python 的 `yield` 语法,用于实现流式数据传输。

\-  **JSON File Storage**: 使用本地文件系统存储 JSON 格式的会话历史(生产环境可替换为 Redis/MySQL)。



## 3、构建记忆与会话系统

记忆系统是多智能体对话的基础,它使智能体能够理解上下文、记住用户偏好和历史问题,实现真正连贯的多轮对话体验。

### 1. 目标

创建"记忆管家"——智能记忆系统,负责安全、可靠地存储和管理用户对话历史,为智能体提供准确的上下文记忆支持。

**模块位置**: 

- `backend/app/services/session_service.py`
- `backend/app/repositories/session_repository.py`

### 2. 需求分析

1. **记忆系统的核心职责是什么？**
   - **历史对话存储**：完整保存用户与智能体的对话记录,包括用户输入和智能体响应
   - **上下文管理**：为智能体提供准确的对话上下文,确保多轮对话的连贯性
   - **记忆优化**：智能管理历史记忆,平衡上下文长度与系统性能
   - **数据安全**：确保用户数据的安全存储和访问控制
2. **如何设计高效的数据存储结构？**
   - **分层存储**：用户级 → 会话级 → 消息级三级存储结构
   - **文件系统存储**：使用JSON文件格式,便于读写和维护
   - **目录结构**：按用户ID组织,会话文件独立存储
   - **元数据管理**：每条消息包含角色、内容、时间戳、来源等完整信息
3. **如何保证记忆的准确性和智能性？**
   - **内容清理**：自动清理幻觉数据和异常格式
   - **智能截断**：保留关键对话,去除冗余信息
   - **异常恢复**：文件损坏时自动恢复并重建
   - **性能优化**：异步保存,避免阻塞主线程

### 3. 实现流程

1. **初始化会话管理器**：
   - 确定记忆存储的根目录（如`user_memories`）
   - 创建目录结构,按用户ID组织子目录
2. **用户会话文件管理**：
   - 为每个用户创建独立的存储目录
   - 每个会话对应一个独立的JSON文件
   - 提供灵活的文件路径获取方法
3. **记忆加载与初始化**：
   - 根据用户ID和会话ID加载历史记录
   - 如果文件不存在,创建带系统消息的初始化记忆
   - 处理文件损坏等异常情况
4. **记忆保存与持久化**：
   - 将对话历史保存到JSON文件
   - 支持格式化输出,便于阅读和调试
   - 确保中文内容正确编码
5. **智能记忆优化**：
   - 分离系统消息和对话内容
   - 清洗幻觉数据（如`end_conversation`标记）
   - 智能截断,保留最近N轮对话
   - 平衡上下文长度与信息完整性
6. **会话管理与查询**：
   - 获取用户的所有会话列表
   - 按创建时间排序,最新会话优先
   - 提供会话摘要信息（消息数量、创建时间等）



### 4. 代码实现



#### 1. 会话数据仓储类

**模块位置**: `backend/app/repositories/session_repository.py`

```python
import json
import os
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from infrastructure.logging.logger import logger


class SessionRepository:
    """会话数据仓储类。

    负责处理底层的会话文件存储、读取和文件系统操作。
    """

    def __init__(self):
        """初始化 SessionRepository。

        自动设定存储目录。假设当前文件位于 backend/app/repository/。
        """
        # 获取项目根目录 (backend/app)
        self._base_dir = os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
        self._memory_dir = os.path.join(self._base_dir, "user_memories")

        if not os.path.exists(self._memory_dir):
            os.makedirs(self._memory_dir)
            logger.info(f"创建记忆存储目录: {self._memory_dir}")

    def _get_user_directory(self, user_id: str) -> str:
        """获取用户的记忆文件夹路径。

        Args:
            user_id: 用户的唯一标识符。

        Returns:
            用户目录的绝对路径。
        """
        user_dir = os.path.join(self._memory_dir, user_id)
        if not os.path.exists(user_dir):
            os.makedirs(user_dir)
            logger.debug(f"为用户 {user_id} 创建目录")
        return user_dir

    def _get_file_path(self, user_id: str, session_id: str) -> str:
        """获取具体会话文件的路径。"""
        user_dir = self._get_user_directory(user_id)
        return os.path.join(user_dir, f"{session_id}.json")

    def load_session(self, user_id: str, session_id: str) -> Optional[Dict]:
        """从文件加载会话数据。

        Args:
            user_id: 用户ID。
            session_id: 会话ID。

        Returns:
            如果文件存在且解析成功,返回会话字典;如果文件不存在,返回 None。

        Raises:
            json.JSONDecodeError: 如果文件内容损坏无法解析。
        """
        file_path = self._get_file_path(user_id, session_id)

        if not os.path.exists(file_path):
            logger.debug(f"会话文件不存在: {file_path}")
            return None

        try:
            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            logger.debug(f"成功加载会话 {session_id}")
            return data
        except json.JSONDecodeError as e:
            logger.error(f"会话文件损坏: {file_path}, 错误: {e}")
            raise

    def save_session(
            self, user_id: str, session_id: str, data: Dict
    ) -> None:
        """保存会话数据到文件。

        Args:
            user_id: 用户ID。
            session_id: 会话ID。
            data: 要保存的会话字典。
        """
        file_path = self._get_file_path(user_id, session_id)
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        logger.debug(f"保存会话 {session_id} 到 {file_path}")

    def get_all_sessions_metadata(
            self, user_id: str
    ) -> List[Tuple[str, str, any]]:
        """获取用户所有会话的元数据和内容。

        Args:
            user_id: 用户ID。

        Returns:
            一个列表,包含元组 (session_id, create_time_str, raw_data_or_error)。
            raw_data_or_error 可能是解析后的数据 dict,也可能是 Exception 对象。
        """
        user_dir = self._get_user_directory(user_id)
        results = []

        try:
            for filename in os.listdir(user_dir):
                if not filename.endswith(".json"):
                    continue

                session_id = filename[:-5]
                file_path = os.path.join(user_dir, filename)

                # 获取创建时间
                timestamp = os.path.getctime(file_path)
                create_time = datetime.fromtimestamp(timestamp).strftime(
                    "%Y-%m-%d %H:%M:%S"
                )

                # 尝试读取内容
                try:
                    with open(file_path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    results.append((session_id, create_time, data))
                except Exception as e:
                    # 如果读取失败,将错误对象传回,交给 Service 处理
                    results.append((session_id, create_time, e))

        except FileNotFoundError:
            logger.warning(f"用户目录不存在: {user_id}")
            return []
        except Exception as e:
            logger.error(f"遍历用户会话目录出错: {str(e)}")
            return []

        return results


# 全局单例
session_repository = SessionRepository()
```



#### 2. 会话业务服务类

**模块位置**: `backend/app/services/session_service.py`

```python
"""
会话服务层
负责管理用户会话和历史记录
"""
from typing import Dict, List, Optional
from infrastructure.logging.logger import logger
from repositories.session_repository import session_repository


class SessionService:
    """会话管理服务类"""
    
    def __init__(self):
        """初始化会话服务"""
        # 内存缓存(用于快速访问)
        self._sessions_cache: Dict[str, List[Dict]] = {}
        logger.info("SessionService 初始化完成")
    
    def get_all_sessions_memory(self, user_id: str) -> List[Dict]:
        """
        获取用户的所有会话记忆数据
        
        Args:
            user_id: 用户ID
            
        Returns:
            用户的会话列表，每个会话包含 session_id、create_time、memory 等字段
        """
        try:
            logger.debug(f"获取用户 {user_id} 的会话数据")
            
            # 先从缓存获取
            if user_id in self._sessions_cache:
                return self._sessions_cache[user_id]
            
            # 缓存未命中,从Repository层加载
            metadata_list = session_repository.get_all_sessions_metadata(user_id)
            sessions = []
            
            for session_id, create_time, data_or_error in metadata_list:
                if isinstance(data_or_error, dict):
                    # 成功读取的数据
                    sessions.append(data_or_error)
                else:
                    # 读取失败,记录错误但继续处理其他会话
                    logger.error(f"加载会话 {session_id} 失败: {str(data_or_error)}")
            
            # 缓存结果
            self._sessions_cache[user_id] = sessions
            logger.info(f"成功加载用户 {user_id} 的 {len(sessions)} 个会话")
            
            return sessions
                
        except Exception as e:
            logger.error(f"获取用户 {user_id} 会话数据失败: {str(e)}")
            raise
    
    def save_session_message(self, user_id: str, session_id: str, message: Dict) -> None:
        """
        保存会话消息
        
        Args:
            user_id: 用户ID
            session_id: 会话ID
            message: 消息内容（包含 role、content 等字段）
        """
        try:
            # 确保缓存中存在用户数据
            if user_id not in self._sessions_cache:
                self._sessions_cache[user_id] = []
            
            # 查找或创建会话
            session = next((s for s in self._sessions_cache[user_id] if s.get('session_id') == session_id), None)
            
            if session:
                # 添加到现有会话的记忆中
                if 'memory' not in session:
                    session['memory'] = []
                session['memory'].append(message)
            else:
                # 创建新会话
                new_session = {
                    'session_id': session_id,
                    'create_time': message.get('timestamp', ''),
                    'memory': [message],
                    'total_messages': 1
                }
                self._sessions_cache[user_id].append(new_session)
            
            # ⚠️ 关键: 同步保存到JSON文件
            session_data = session or self._sessions_cache[user_id][-1]
            session_repository.save_session(user_id, session_id, session_data)
            
            logger.debug(f"保存消息到用户 {user_id} 的会话 {session_id}")
            
        except Exception as e:
            logger.error(f"保存会话消息失败: {str(e)}")
            raise
    
    def create_session(self, user_id: str, session_id: str) -> Dict:
        """
        创建新会话
        
        Args:
            user_id: 用户ID
            session_id: 会话ID
            
        Returns:
            创建的会话对象
        """
        try:
            if user_id not in self._sessions_cache:
                self._sessions_cache[user_id] = []
            
            new_session = {
                'session_id': session_id,
                'create_time': '',
                'memory': [],
                'total_messages': 0
            }
            
            self._sessions_cache[user_id].append(new_session)
            
            # ⚠️ 关键: 同步保存到JSON文件
            session_repository.save_session(user_id, session_id, new_session)
            
            logger.info(f"为用户 {user_id} 创建新会话 {session_id}")
            
            return new_session
            
        except Exception as e:
            logger.error(f"创建会话失败: {str(e)}")
            raise


# 创建全局单例
session_service = SessionService()


# ==================== 测试代码 ====================

if __name__ == '__main__':
    """
    会话服务测试入口
    测试消息存储、会话创建和查询功能
    """
    from datetime import datetime
    
    print("=" * 80)
    print("会话服务 (Session Service) - 功能测试")
    print("=" * 80)
    
    # 测试数据
    test_user_id = "test_user_001"
    test_session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    
    print(f"\n[测试用户] {test_user_id}")
    print(f"[测试会话] {test_session_id}\n")
    
    try:
        # 测试 1: 创建新会话
        print("-" * 80)
        print("[测试 1] 创建新会话")
        print("-" * 80)
        new_session = session_service.create_session(test_user_id, test_session_id)
        print(f"✅ 会话创建成功:")
        print(f"   会话ID: {new_session['session_id']}")
        print(f"   创建时间: {new_session['create_time']}")
        print(f"   消息数量: {new_session['total_messages']}")
        print()
        
        # 测试 2: 保存用户消息
        print("-" * 80)
        print("[测试 2] 保存用户消息")
        print("-" * 80)
        user_message = {
            'role': 'user',
            'content': '你好，我想查询南京的天气',
            'timestamp': datetime.now().isoformat()
        }
        session_service.save_session_message(test_user_id, test_session_id, user_message)
        print(f"✅ 用户消息保存成功:")
        print(f"   角色: {user_message['role']}")
        print(f"   内容: {user_message['content']}")
        print()
        
        # 测试 3: 保存助手回复
        print("-" * 80)
        print("[测试 3] 保存助手回复")
        print("-" * 80)
        assistant_message = {
            'role': 'assistant',
            'content': '南京今天天气晴朗，气温15-22度，适合外出。',
            'timestamp': datetime.now().isoformat()
        }
        session_service.save_session_message(test_user_id, test_session_id, assistant_message)
        print(f"✅ 助手回复保存成功:")
        print(f"   角色: {assistant_message['role']}")
        print(f"   内容: {assistant_message['content']}")
        print()
        
        # 测试 4: 获取所有会话
        print("-" * 80)
        print("[测试 4] 获取所有会话")
        print("-" * 80)
        all_sessions = session_service.get_all_sessions_memory(test_user_id)
        print(f"✅ 共 {len(all_sessions)} 个会话:")
        for i, session in enumerate(all_sessions, 1):
            print(f"   会话 {i}:")
            print(f"     ID: {session['session_id']}")
            print(f"     消息数: {session['total_messages']}")
            print(f"     记忆条数: {len(session.get('memory', []))}")
        print()
        
        print("\n所有测试通过！✅\n")
        
    except Exception as e:
        print(f"\n❌ 测试失败: {e}\n")
        import traceback
        traceback.print_exc()
```



## 4、构建流式API与前端SSE通信

为了提供更好的用户体验,我们需要将智能体的思考过程和答案以流式（Streaming）的方式返回给前端。本章将构建基于FastAPI的流式API,并通过Server-Sent Events（SSE）协议与前端通信,实现实时、动态的智能体对话展示。

### 1. 目标

创建"流式通信引擎"——实时消息传递系统,负责将智能体的思考过程、工具调用和最终答案以流式方式推送到前端,实现多智能体协同的实时可视化。

**模块位置**:

- `backend/app/services/agent_service.py`
- `backend/app/api/routers.py`
- `backend/app/multi_agent/orchestrator_agent.py`

### 2. 需求分析

1. **流式通信系统的核心职责是什么？**
   - **实时事件推送**：将智能体的思考过程、工具调用、交接事件实时推送到前端
   - **消息分类处理**：区分思考过程、处理事件和最终答案,实现差异化展示
   - **流式传输优化**：确保SSE连接的稳定性和低延迟
   - **错误处理与重试**：处理网络中断、超时等异常情况,提供重试机制
2. **如何设计高效的事件处理管道？**
   - **事件源接入**：连接LangChain Agent的事件流
   - **事件分类器**：识别不同类型的事件（文本生成、推理、工具调用等）
   - **消息转换器**：将原始事件转换为前端友好的SSE消息格式
   - **流控制器**：管理子智能体响应的缓存和释放时机
3. **如何保证流式通信的稳定性和兼容性？**
   - **连接管理**：处理SSE连接的生命周期,包括建立、维持和关闭
   - **缓冲区管理**：智能缓存子智能体响应,避免中断思考过程
   - **兜底机制**：确保所有内容最终都能正确推送到前端



### 3. 实现流程

1. **设计SSE消息格式**：

   我们定义三种消息类型：THINKING（思考过程）、PROCESS（处理过程,如工具调用）、ANSWER（最终答案）。每种消息类型都有对应的前端展示区域。

2. **构建流式响应处理管道**：

   - 使用LangChain的`astream_events`方法获取事件流
   - 编写`stream_orchestrator_execution`函数,将原始事件转换为SSE消息

3. **事件分类处理**：

   - 文本生成事件（on_chat_model_stream）：转换为ANSWER类型
   - 工具调用事件（on_tool_start/on_tool_end）：转换为THINKING类型
   - 智能体状态更新事件：转换为PROCESS类型

4. **构建FastAPI流式端点**：

   - 使用FastAPI的`StreamingResponse`返回SSE流
   - 在端点中调用`MultiAgentService.process_task`方法,并将其返回的异步生成器传递给`StreamingResponse`

5. **前端SSE连接与事件处理**：

   - 前端使用`EventSource`连接SSE端点
   - 根据消息类型将内容渲染到不同的UI组件中



### 4. 代码实现

#### 1. 智能体服务流式处理

**模块位置**: `backend/app/services/agent_service.py`

```python
"""
智能体服务层
负责处理用户查询请求并调用多智能体系统
"""
import asyncio
import json
from typing import AsyncGenerator
from datetime import datetime

from multi_agent.orchestrator_agent import create_orchestrator_agent, stream_orchestrator_execution
from infrastructure.logging.logger import logger
from services.session_service import session_service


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
            user_id = request_context.context.user_id if hasattr(request_context, 'context') else "anonymous"
            session_id = request_context.context.session_id if hasattr(request_context, 'context') and request_context.context.session_id else f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            user_query = request_context.query
            
            logger.info(f"[AgentService] 用户 {user_id} 发起查询: {user_query}, 会话ID: {session_id}")
            
            # 2. 发送初始思考信号（让用户知道系统正在处理）
            thinking_start = {
                "status": "STREAMING",
                "content": {
                    "kind": "THINKING",
                    "text": "🤔 正在分析您的问题...\n"
                }
            }
            yield f"data: {json.dumps(thinking_start, ensure_ascii=False)}\n\n"
            
            # 模拟短暂延迟，让用户看到思考过程
            await asyncio.sleep(0.5)
            
            # 3. 创建 Orchestrator Agent
            agent = await create_orchestrator_agent()
            
            # 4. 发送调度信号
            dispatch_msg = {
                "status": "STREAMING",
                "content": {
                    "kind": "THINKING",
                    "text": " 正在调用智能体进行任务调度...\n"
                }
            }
            yield f"data: {json.dumps(dispatch_msg, ensure_ascii=False)}\n\n"
            
            # 5. 流式执行 Orchestrator Agent(实时输出思考过程和工具调用)
            answer = ""
            async for event in stream_orchestrator_execution(agent, user_query):
                sse_data = {
                    "status": "STREAMING",
                    "content": event
                }
                yield f"data: {json.dumps(sse_data, ensure_ascii=False)}\n\n"
                
                # 收集答案用于保存会话
                if event.get("kind") == "ANSWER":
                    answer += event.get("text", "")
            
            # 6. 发送结束信号
            finish_data = {
                "status": "FINISHED",
                "content": {
                    "kind": "ANSWER",
                    "text": ""
                }
            }
            yield f"data: {json.dumps(finish_data, ensure_ascii=False)}\n\n"
            
            logger.info(f"[AgentService] 查询完成，回答长度: {len(answer)}")
            
            # ⚠️ 关键: 保存会话消息到数据库
            try:
                timestamp = datetime.now().isoformat()
                
                # 保存用户消息
                user_message = {
                    'role': 'user',
                    'content': user_query,
                    'timestamp': timestamp
                }
                session_service.save_session_message(user_id, session_id, user_message)
                logger.debug(f"[AgentService] 已保存用户消息到会话 {session_id}")
                
                # 保存助手回复
                assistant_message = {
                    'role': 'assistant',
                    'content': answer,
                    'timestamp': timestamp
                }
                session_service.save_session_message(user_id, session_id, assistant_message)
                logger.debug(f"[AgentService] 已保存助手回复到会话 {session_id}")
                
            except Exception as save_error:
                logger.error(f"[AgentService] 保存会话失败: {str(save_error)}")
                # 不抛出异常，避免影响主流程
                
        except Exception as e:
            logger.error(f"[AgentService] 处理请求失败: {str(e)}")
            import traceback
            logger.error(traceback.format_exc())
            
            # 返回错误信息
            error_data = {
                "status": "ERROR",
                "content": {
                    "kind": "PROCESS",
                    "text": f"处理失败: {str(e)}"
                }
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)}\n\n"
```



#### 2. Orchestrator流式执行器

**模块位置**: `backend/app/multi_agent/orchestrator_agent.py` (已在Chapter05中详细讲解)

这里只展示关键的流式输出部分:

```python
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
```



#### 3. FastAPI流式端点

**模块位置**: `backend/app/api/routers.py`

```python
from fastapi.routing import APIRouter
from starlette.responses import StreamingResponse

from schemas.request import ChatMessageRequest, UserSessionsRequest
from services.agent_service import MultiAgentService
from infrastructure.logging.logger import logger
from services.session_service import session_service

# 1. 定义请求路由器
router = APIRouter()


# 2. 定义对话请求
@router.post("/api/query", summary="智能体对话接口")
async def query(request_context: ChatMessageRequest) -> StreamingResponse:
    """
    SSE返回数据（流式响应）
    响应头中：text/event-stream
    Args:
        request_context: 请求上下文

    Returns:
        StreamingResponse

    """

    # 1. 获取请求上下文的属性
    user_id = request_context.context.user_id
    user_query = request_context.query
    print(request_context.flag)
    logger.info(f"用户 {user_id} 发送的待处理任务 {user_query}")

    # 2. 调用AgentService（智能体的业务服务类）
    async_generator_result = MultiAgentService.process_task(request_context, flag=True)

    # 3. 封装结果到StreamingResponse中
    return StreamingResponse(
        content=async_generator_result,
        status_code=200,
        media_type="text/event-stream"
    )


@router.post("/api/user_sessions")
def get_user_sessions(request: UserSessionsRequest):
    """
    获取用户的所有会话记忆数据。

    Args:
        request: 包含 user_id 的请求体。

    Returns:
        包含用户所有会话信息和记忆的 JSON 响应。
    """
    # 1. 日志记录：记录请求到达
    logger.info("接收到获取用户会话请求")

    # 2. 参数提取：从请求模型中获取目标用户ID
    user_id = request.user_id
    logger.info(f"获取用户 {user_id} 的所有会话记忆数据")

    try:
        # 3. 服务调用 session_service 从底层存储检索所有历史会话
        all_sessions = session_service.get_all_sessions_memory(user_id)
        logger.debug(f"成功获取用户 {user_id} 的 {len(all_sessions)} 个会话")

        # 4. 响应构建：组装并返回标准化的成功 JSON 数据
        return {
            "success": True,
            "user_id": user_id,
            "total_sessions": len(all_sessions),
            "sessions": all_sessions
        }
    except Exception as e:
        # 5. 异常处理：捕获服务层抛出的未知错误，记录日志并返回错误标识
        logger.error(f"获取用户 {user_id} 的会话数据时出错: {str(e)}")
        return {
            "success": False,
            "user_id": user_id,
            "error": str(e)
        }
```



#### 4. SSE消息格式定义

**模块位置**: `backend/app/schemas/request.py`

```python
from pydantic import BaseModel
from typing import Optional


class RequestContext(BaseModel):
    """请求上下文"""
    user_id: str = "anonymous"
    session_id: Optional[str] = None


class ChatMessageRequest(BaseModel):
    """聊天消息请求"""
    query: str
    context: RequestContext = RequestContext()
    flag: bool = False


class UserSessionsRequest(BaseModel):
    """用户会话查询请求"""
    user_id: str
```



## 5、前端SSE连接示例

### 1. JavaScript EventSource 实现

```javascript
// 创建SSE连接
const eventSource = new EventSource('/api/query');

// 监听消息
eventSource.onmessage = (event) => {
    const data = JSON.parse(event.data);
    
    // 根据消息类型处理
    if (data.status === 'STREAMING') {
        const content = data.content;
        
        if (content.kind === 'THINKING') {
            // 显示思考过程
            console.log('🤔', content.text);
            updateThinkingArea(content.text);
        } else if (content.kind === 'ANSWER') {
            // 流式显示答案
            appendToAnswer(content.text);
        } else if (content.kind === 'PROCESS') {
            // 显示处理过程
            console.log('⚙️', content.text);
        }
    } else if (data.status === 'FINISHED') {
        // 流式传输完成
        console.log('✅ 完成');
        eventSource.close();
    } else if (data.status === 'ERROR') {
        // 错误处理
        console.error('❌', data.content.text);
        eventSource.close();
    }
};

// 错误处理
eventSource.onerror = (error) => {
    console.error('SSE连接错误:', error);
    eventSource.close();
};
```



### 2. Vue.js 集成示例

```vue
<template>
  <div class="chat-container">
    <!-- 思考过程区域 -->
    <div v-if="thinkingText" class="thinking-area">
      {{ thinkingText }}
    </div>
    
    <!-- 答案区域 -->
    <div class="answer-area">
      {{ answerText }}
    </div>
    
    <!-- 发送按钮 -->
    <button @click="sendQuery">发送</button>
  </div>
</template>

<script>
export default {
  data() {
    return {
      thinkingText: '',
      answerText: '',
      eventSource: null
    };
  },
  methods: {
    sendQuery() {
      // 关闭之前的连接
      if (this.eventSource) {
        this.eventSource.close();
      }
      
      // 重置状态
      this.thinkingText = '';
      this.answerText = '';
      
      // 创建新的SSE连接
      this.eventSource = new EventSource('/api/query');
      
      this.eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        
        if (data.status === 'STREAMING') {
          const content = data.content;
          
          if (content.kind === 'THINKING') {
            this.thinkingText += content.text;
          } else if (content.kind === 'ANSWER') {
            this.answerText += content.text;
          }
        } else if (data.status === 'FINISHED') {
          this.eventSource.close();
        }
      };
    }
  }
};
</script>
```



## 6、常见问题

### 6.1 SSE连接中断

**问题**: 前端接收几秒后断开。

**解决方案**:

1. 检查Nginx配置,禁用buffering
2. 设置合理的timeout(至少60秒)
3. 前端添加重连机制
4. 查看后端日志定位错误



### 6.2 会话文件损坏

**问题**: JSON文件无法解析。

**解决方案**:

1. 检查是否有并发写入冲突
2. 确保使用`ensure_ascii=False`保存中文
3. 添加异常处理和自动恢复机制
4. 定期备份会话文件



### 6.3 消息顺序错乱

**问题**: 前端收到的消息顺序不正确。

**解决方案**:

1. 确保`await asyncio.sleep()`时间合理
2. 检查`yield`语句的执行顺序
3. 前端添加消息序号校验
4. 使用WebSocket替代SSE(如果需要严格顺序)



### 6.4 会话数据丢失

**问题**: 重启服务后会话消失。

**解决方案**:

1. 确认`save_session_message`被正确调用
2. 检查`user_memories`目录权限
3. 确保JSON文件写入成功
4. 添加持久化验证日志



## 7、总结

本章我们完成了多智能体系统的流式响应和会话管理:

1. ✅ 实现了SessionService会话管理服务
2. ✅ 创建了SessionRepository数据仓储层
3. ✅ 构建了MultiAgentService流式处理管道
4. ✅ 集成了FastAPI SSE流式端点
5. ✅ 提供了前端EventSource连接示例

**核心技术栈**:
- FastAPI StreamingResponse
- Server-Sent Events (SSE)
- JSON File Storage
- Async Generator
- Pydantic数据验证

至此,我们已经完成了整个多智能体系统的构建,从基础设施到核心智能体,再到流式响应和会话管理。
