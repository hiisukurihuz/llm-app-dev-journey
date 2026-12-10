#会话服务层
#职责： 管理用户的聊天会话
# 1.读取用户的历史会话列表  2.可以往会话列表中添加新消息 用户问题/AI回复
# 3.在内存缓存会话数据,加速会话的读取和写入

from typing import Dict,List
from infrastructure.logging.logger import logger
from app.repositories.session_repositories import session_repository

class SessionService:
    """
    会话管理服务类
    """
    def __init__(self):
        #Dict[str,List[Dict]]
        #str  ->  session_id 用户id
        #List[Dict] ->  session_data 会话列表
        self._session_cache:Dict[str,List[Dict]] = {}
        logger.info("SessionService 初始化")

    def get_all_sessions_memory(self, user_id: str) -> List[Dict]:
        """
        获取用户所有会话列表,从内存缓存中获取
        作用： 1. 主要用于前端页面加载时，快速获取用户的历史会话列表
        缓存流程：
                1.先查内存缓存，如果存在则返回    速度快
                2.如果内存缓存中不存在，则从JSON中加载
                     加载完成后，写入内存缓存
        Args:
            user_id (str): 用户ID
        Returns:
            List[Dict]: 会话列表,每个字典包含 ：session_id 唯一标识    memory 消息列表
                                            create_time 创建时间    total_messages 消息总数
        """
        try:
            logger.debug(f"从内存缓存中获取用户{user_id}的会话列表")
            if user_id in self._session_cache:
                return self._session_cache[user_id]
            metadata_list=session_repository.get_all_sessions_metadata(user_id)
            sessions=[] #用于收集成功加载的会话
            for session_id,create_time,data_or_error in metadata_list:
                if isinstance(data_or_error, dict):   # 判断数据是否为字典类型
                    sessions.append(data_or_error)    # 字典类型代表成功加载,将成功加载的会话添加到列表中
                else:
                    logger.error(f"会话{session_id}加载失败,{str(data_or_error)}")  #只记录错误日志，不return
            self._session_cache[user_id] = sessions
            logger.info(f"用户{user_id}的会话列表加载完成,共{len(sessions)}个会话")
            return sessions
        except Exception as e:
            logger.error(f"获取用户{user_id}会话列表失败",e)
            raise



    def save_session_memory(self,user_id:str,session_id:str,message:Dict)->None:
        """
        保存会话消息
        当agent完成了一次问答后，agent_service会调用这个方法
        把用户的提问和AI的回复 分别保存在会话中
        流程：1.确保缓存中有用户的条目,如果没有则创建
            2.如果有，则直接更新到memory列表中
                没有则创建新的会话信息
            3.把更新的会话数据写入内存缓存
        Args:
            user_id (str): 用户ID
            session_id (str): 会话ID
            message (Dict): 消息内容
        """
        try:
            if user_id not in self._session_cache:
                self._session_cache[user_id] = []
            #next + 生成器表达式  --> 在列表中查找第一个满足条件的元素
            #遍历会话，找到session_id匹配的会话，找到就返回
            session=next((item for item in self._session_cache[user_id] if item.get("session_id") == session_id), None)
            if session:  #会话存在
                if "memory" not in session:
                    session["memory"] = []
                session["memory"].append(message)
            else:
                new_session = {
                    "session_id": session_id,
                    "create_time": message.get("timestamp",""),
                    "memory": [message],
                    "total_messages": 1
                }
                self._session_cache[user_id].append(new_session)
            #持久化存储，存到json文件中
            session_data=session or self._session_cache[user_id][-1]
            session_repository.save_session(user_id, session_id, session_data)
            logger.debug(f"保存会话消息成功:{user_id}的{session_id}会话")

        except Exception as e:
            logger.error(f"保存会话消息失败{str(e)}")
            raise



    # ==================== 测试代码 ====================
    def create_session(self, user_id: str, session_id: str) -> Dict:
        """
        创建新会话（仅用于单元测试）

        这个方法在业务代码中没有被调用
        这个方法存在的目的是为了方便单元测试：
        测试时可以先创建一个空会话，再逐步添加消息来验证功能。

        Args:
            user_id: 用户ID
            session_id: 会话ID

        Returns:
            创建的会话对象（字典）
        """
        try:
            # 确保缓存中有该用户的条目
            if user_id not in self._session_cache:
                self._session_cache[user_id] = []

            # 构造一个空的会话对象（没有任何消息）
            new_session = {
                'session_id': session_id,
                'create_time': '',  # 创建时间为空，因为还没有消息
                'memory': [],  # 空的消息列表
                'total_messages': 0  # 消息计数为 0
            }

            # 把新会话加入缓存
            self._session_cache[user_id].append(new_session)

            # 同步写入 JSON 文件（持久化）
            session_repository.save_session(user_id, session_id, new_session)

            logger.info(f"为用户 {user_id} 创建新会话 {session_id}")

            return new_session

        except Exception as e:
            logger.error(f"创建会话失败: {str(e)}")
            raise


session_service=SessionService()



if __name__ == '__main__':
    """会话服务测试"""
    from datetime import datetime

    uid = "test_user_001"
    sid = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    now = datetime.now().isoformat()

    # 1. 创建会话
    s = session_service.create_session(uid, sid)
    print(f"[OK] 创建会话: {s['session_id']}")

    # 2. 保存 3 条消息（用户提问 + 助手回复 + 思考过程）
    session_service.save_session_memory(uid, sid, {'role': 'user', 'content': '南京天气', 'timestamp': now})
    session_service.save_session_memory(uid, sid, {'role': 'assistant', 'content': '晴，15-22度', 'timestamp': now})
    session_service.save_session_memory(uid, sid, {'role': 'process', 'content': '调用天气工具...', 'timestamp': now})
    print(f"[OK] 已保存 3 条消息")

    # 3. 读取并验证
    sessions = session_service.get_all_sessions_memory(uid)
    msgs = sessions[0].get('memory', [])
    print(f"[OK] 读取到 {len(sessions)} 个会话, {len(msgs)} 条消息")
    for i, m in enumerate(msgs, 1):
        print(f"     {i}. [{m['role']}] {m['content']}")

    # 4. 多用户隔离: 另一个用户的会话互不影响
    uid2 = "test_user_002"
    sid2 = f"session_new_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    session_service.save_session_memory(uid2, sid2, {'role': 'user', 'content': '新用户消息', 'timestamp': now})
    print(f"[OK] 用户1: {len(session_service.get_all_sessions_memory(uid)[0].get('memory', []))} 条 | 用户2: {len(session_service.get_all_sessions_memory(uid2)[0].get('memory', []))} 条 — 数据已隔离")

