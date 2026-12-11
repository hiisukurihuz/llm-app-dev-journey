#问答缓存服务层
#职责：复用 user_memories 中的历史问答对，重复/相似问题直接返回历史答案
#     减少大模型调用次数与 token 消耗
#策略（两级匹配）：
#   1.精确匹配：NFKC 归一化（全半角统一/小写/压空白）后完全一致
#   2.相似匹配：difflib.SequenceMatcher 相似度 >= 阈值
#设计取舍：不用向量/embedding 做语义相似——embedding 需要额外模型调用，
#         与"省 tokens"的目标矛盾；SequenceMatcher 纯本地计算零消耗
#容错：本层任何异常都降级为"未命中"，绝不影响主流程

import re
import unicodedata
from difflib import SequenceMatcher  #python自带
from typing import Optional, Dict, Any

from infrastructure.logging.logger import logger
from app.services.session_service import session_service

SIMILARITY_THRESHOLD = 0.85  # 相似判定阈值 0~1，越高越严格：误命中越少、命中率越低
MIN_CONTAIN_LEN = 6  # 包含匹配时短问题的最短长度，防止"怎么办"这类短词误匹配一切
_ERROR_MARKS = ("[Error]", "处理失败", "没有提取到有效答案")  # 这类"坏答案"不复用


def _normalize(text: str) -> str:
    """归一化：全半角统一 + 转小写 + 去标点 + 压缩空白"""
    text = unicodedata.normalize("NFKC", text or "").strip().lower()
    text = re.sub(r"[^\w\s]", "", text)  # 去掉标点（\w 保留中文/字母/数字/下划线）
    return re.sub(r"\s+", " ", text)


def _is_bad_answer(answer: str) -> bool:
    """错误/空回答不适合复用
    answer可能是None,为None时,后半句不执行
    """
    return not answer or any(mark in answer for mark in _ERROR_MARKS)


def find_cached_answer(user_id:str,query:str,threshold:float=SIMILARITY_THRESHOLD) -> Optional[Dict[str,Any]]: #threshold触发相似匹配临界值
    """查找缓存中的相似问题
    Args:
        user_id: 用户唯一标识符
        query: 用户输入的查询文本
        threshold: 相似匹配阈值
    Returns:
        Optional[Dict[str,Any]]: 匹配到的历史问答对，或 None 表示未命中
                命中 = {"answer", "similarity", "session_id", "usage"}
               usage 为上次该回答消耗的 token 用量（可能为 None),用于提示节省了多少
    """
    try:
        query_norm=_normalize(query)
        if not query_norm:
            return None  # 空查询，直接返回未命中

        best = None  # (similarity, hit_dict)
        for session in session_service.get_all_sessions_memory(user_id):
            memory=session.get("memory",[])
            for i ,msg in enumerate(memory):
                if msg.get("role") !="user":
                    continue   #只对user信息进行审查
                answer,usage=None,None
                for follow in memory[i+1:]:  #i是当前user消息的下标,i+1才是后续的assistant回答等消息
                    if follow.get("role") == "user":
                        break  #用户连续提问，跳过改问题
                    if follow.get("role") == "assistant":
                        answer=follow.get("content")
                        usage=follow.get("usage")
                        break
                if _is_bad_answer(answer):
                    continue

                q_norm=_normalize(msg.get("content",""))
                if not q_norm:  #用户问题非空判断
                    continue

                # 包含匹配：短问题完整出现在长问题里（"怎么重装系统" ⊂ "我电脑坏了怎么重装系统"）
                # 视为直接命中；短问题太短则不适用，防止"怎么办"匹配所有带"怎么办"的问题
                if len(q_norm) >= MIN_CONTAIN_LEN and len(query_norm) >= MIN_CONTAIN_LEN \
                        and (q_norm in query_norm or query_norm in q_norm):
                    similarity = 1.0
                else:
                    similarity = SequenceMatcher(None, q_norm, query_norm).ratio()
                if similarity < threshold:
                    continue

                hit={
                    "answer": answer,
                    "similarity": similarity,
                    "session_id": session.get("session_id"),
                    "usage": usage if isinstance(usage, dict) and usage.get("total_tokens") else None, #产生token消耗时获取
                }
                if best is None or similarity > best[0]: #best是元组,best[0]就是目前为止命中的最高相似度
                    #best[1]就是hit字典,包含answer/similarity/session_id/usage
                    best = (similarity, hit)

        if best:
            logger.info(f"[QaCache]命中历史答案,相似度{best[0]:.2f},问题:{query[:30]}")
            return best[1]
        return None            

    except Exception as e:
        logger.error(f"[QaCache]缓存查询失败,降级为正常流程:{str(e)}")
        return None








