#会话数据的存储和读取模块

import json
from datetime import datetime
from pathlib import Path
from typing import Any,List,Dict,Optional,Tuple,Union
from infrastructure.logging.logger import logger

class SessionRepository:
    """
    会话数据仓储类
    负责处理底层会话文件 存储 读取操作
    """
    STORAGE_DIR_NAME= "user_memories"

    def __init__(self):
        current_file = Path(__file__).resolve()
        self._base_dir=current_file.parent.parent  #获取当前文件的父目录的父目录
        self._storage_root=self._base_dir / self.STORAGE_DIR_NAME
        self._storage_root.mkdir(parents=True,exist_ok=True) #创建存储目录

    def load_session(self,user_id:str,session_id:str)->Optional[List[Dict[str,Any]]]:
        """
        从文件中加载会话
        Args:
            user_id (str): 用户ID
            session_id (str): 会话ID
        Returns:
            Optional[List[Dict[str,Any]]]: 会话数据列表
                Optional[...]可以为空，表示没有会话数据 多一个校验不报错
        """
        file_path = self._get_file_path(user_id, session_id)
        if not file_path.exists(): # 如果文件不存在
            return None # 返回None表示没有会话数据
        with file_path.open("r",encoding="utf-8") as f:
            return json.load(f)


    def save_session(self, user_id: str, session_id: str, session_data: List[Dict[str, Any]]) -> None:
        """
        保存会话数据到文件中
        Args:
            user_id (str): 用户ID
            session_id (str): 会话ID
            session_data (List[Dict[str, Any]]): 会话数据列表
        Returns:
            None
        """
        file_path = self._get_file_path(user_id, session_id)
        if not file_path.parent.exists(): # 如果用户目录不存在
            file_path.parent.mkdir(parents=True, exist_ok=True) # 创建用户目录
        with file_path.open("w",encoding="utf-8") as f:
            json.dump(session_data, f, ensure_ascii=False, indent=2)  #indent=2保持json格式有两个缩进


    def get_all_sessions_metadata(self,user_id:str)-> List[Tuple[str,str,Union[List,Exception]]]: #Union返回列表中的一个类型就行：List或Exception
        """
        获取所有会话的元数据
        List[Tuple[str,str,Union[List,Exception]]] ----> List[(文件名,文件创建时间,要么会话数据列表,要么异常)]
        """
        user_id=self._get_user_dir(user_id)
        if not user_id.exists():
            logger.warning(f"用户目录不存在{user_id}")
            return []
        result=[]
        try:
            for file_path in user_id.glob("*.json"):
                session_id=file_path.stem
                stat=file_path.stat()   #获取文件状态
                create_time=datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")
                try:
                    with file_path.open("r",encoding="utf-8") as f:
                        session_data=json.load(f)
                        result.append((session_id,create_time,session_data))
                except Exception as e:
                    logger.error(f"读取会话文件{file_path.name}失败",e)
                    result.append((session_id,create_time,e))
        except Exception as e:
            logger.error(f"获取用户目录元数据时出错{user_id}",e)
            return []
        return result


    def _get_user_dir(self,user_id:str)->Path:
        """
        获取用户目录的具体路径
        """
        return self._storage_root / user_id

    def _get_file_path(self,user_id:str,session_id:str)->Path:
        """
        获取会话文件的具体路径对象
        """
        return self._get_user_dir(user_id) / f"{session_id}.json"


session_repository=SessionRepository() #创建会话仓库实例




# ==================== 测试代码 ====================

if __name__ == '__main__':
    """会话仓储层测试"""
    repo = SessionRepository()
    uid, sid = "test_user_001", "session_20260907_001"

    # 1. 保存
    data = {"session_id": sid, "create_time": "2026-09-07 10:00:00",
            "memory": [{"role": "user", "content": "你好"},
                       {"role": "assistant", "content": "您好！"}]}
    repo.save_session(uid, sid, data)
    print(f"[OK] 已保存: {uid}/{sid}")

    # 2. 读取
    loaded = repo.load_session(uid, sid)
    print(f"[OK] 读取到 {len(loaded.get('memory', []))} 条消息" if loaded else "[FAIL] 读取失败")

    # 3. 列出所有会话
    metas = repo.get_all_sessions_metadata(uid)
    for s_id, c_time, d in metas:
        print(f"     - {s_id} ({c_time}, {len(d.get('memory', [])) if isinstance(d, dict) else '读取失败'} 条)")


