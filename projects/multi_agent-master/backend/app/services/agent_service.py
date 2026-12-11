#智能体服务层
#模块的工作
#负责API路由层 与 多智能体系统之间的桥梁
# 1.解析前端发来的聊天请求  2.创建并驱动协调智能体 进行流式推理过程
# 3.将agent推理过程中产出的每一个事件(思考/回复/错误)包装成SSE格式的数据包  逐条yield给前端
# 4.推理结束后,把本轮的提问和ai回复 持久化到会话存储中
# 设计思想：先反馈后处理 先yield思考信号，再开始做耗时任务
#         流式优先   容错机制:会话保存失败 也不影响主流程继续执行


import asyncio
import json
from typing import AsyncGenerator
from datetime import datetime
from multi_agent.orchestrator_agent import create_orchestrator_agent,stream_orchestrator_execution
from infrastructure.logging.logger import logger
from app.services.session_service import session_service
from app.schemas.request import ChatMessageRequest


class MutilAgentService:
    """
    多智能体服务类
    只有一个静态函数,不需要创建类对象

    """
    @staticmethod
    async def process_task(request_context:ChatMessageRequest)-> AsyncGenerator[str, None]:
        """
        处理聊天请求
        1.从请求中提取用户信息
        2.发送思考信号给前端
        3.创建并驱动协调智能体进行流式推理过程
        4.发送调度信号给前端
        5.流式执行协调智能体 给前端产出内容
        6.发送结束信号给前端
        7.持久化存储会话数据
        """
        try:
            #1.从请求中提取用户信息
            user_id = request_context.context.user_id if hasattr(request_context,'context') else "anonymous"
            session_id = request_context.context.session_id if hasattr(request_context, 'context') and request_context.context.session_id else f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"   # 会话ID，有则使用，无则自动生成
            user_query=request_context.query
            logger.info(f"[Agent_Service]收到用户{user_id}的查询:{user_query},当前会话:{session_id}")

            #2.发送思考信号给前端
            thinking_start={
                "status":"STREAMING",
                "content":{
                    "kind":"THINKING",
                    "text":"🤔正在思考分析您的问题,请稍等... \n"
                }
            }
            yield f"data: {json.dumps(thinking_start, ensure_ascii=False)} \n\n"  #发送思考信号给前端
            await asyncio.sleep(0.2)


            #新增缓存检查分支，命中直接走完SSE流程并return，不用大模型
            #2.5 重复/相似问题检查 —— 命中则跳过大模型直接服用历史答案
            cached_hit=None
            if request_context.flag:
                from app.services.qa_cache_service import find_cached_answer
                cached_hit=find_cached_answer(user_id,user_query) #创建检查问题函数实例

            if cached_hit:
                #提示命中信息，顺带展示上次消耗多少tokens
                hit_text=f"⚡ 检测到重复/相似问题(相似度{cached_hit['similarity']:.0%}),直接复用历史答案,本次不调用大模型\n"
                if cached_hit.get("usage"):
                    hit_text += f"(上次该回答消耗 {cached_hit['usage'].get('total_tokens', 0)} tokens)\n"
                hit_msg={
                    "status":"STREAMING",
                    "content":{"kind":"THINKING","text":hit_text}
                }
                yield f"data: {json.dumps(hit_msg, ensure_ascii=False)} \n\n"
                await asyncio.sleep(0.3)

                #缓存答案按打字机节奏分块下发
                cached_answer=cached_hit["answer"]
                for i in range(0,len(cached_answer),50):
                    chunk_data={
                        "status": "STREAMING",
                        "content": {"kind": "ANSWER", "text": cached_answer[i:i + 50]}
                    }
                    yield f"data: {json.dumps(chunk_data, ensure_ascii=False)} \n\n"
                    await asyncio.sleep(0.02)

                # FINISHED 包带 cached 标记，usage 全 0 表示本轮 0 消耗
                finish_data = {
                    "status": "FINISHED",
                    "content": {"kind": "ANSWER", "text": ""},
                    "usage": {"input_tokens": 0, "output_tokens": 0,
                              "total_tokens": 0, "llm_calls": 0, "cached": True}
                }      
                yield f"data: {json.dumps(finish_data, ensure_ascii=False)} \n\n"
                logger.info(f"[Agent_Service]缓存命中,跳过大模型")        

                # 缓存命中轮也持久化，保证会话历史完整（usage 仅标记 cached）
                try:
                    timestamp = datetime.now().isoformat()
                    session_service.save_session_memory(user_id, session_id,
                        {"role": "user", "content": user_query, "timestamp": timestamp})
                    session_service.save_session_memory(user_id, session_id,
                        {"role": "assistant", "content": cached_answer, "timestamp": timestamp,
                         "usage": {"cached": True}})
                except Exception as e:
                    logger.error(f"[Agent_Service]缓存命中轮持久化失败:{str(e)}")
                return  # ===== 直接结束，不走下面的正常流程 =====



            #3.创建并驱动协调智能体进行流式推理过程
            agent=await create_orchestrator_agent()

            #4.发送调度信号给前端
            dispatch_msg={
                "status":"STREAMING",
                "content":{
                    "kind":"THINKING",
                    "text":"🚀正在调度智能体进行分析... \n"
                }
            }
            yield f"data: {json.dumps(dispatch_msg, ensure_ascii=False)} \n\n"
            await asyncio.sleep(0.2)

            #5.流式执行协调智能体 给前端产出内容
            answer="" #存储最终回复内容
            usage_summary=None  #新增用户token用量统计
            #stream_orchestrator_execution函数内部会产生事件流
            #THINKING：调度智能体启动
            #THINKING：调用工具
            #THINKING：工具调用完成返回...
            #THINKING：推理完成，生成最终回复
            #ANSWER：最终回复
            async for event in stream_orchestrator_execution(agent, user_query):
                sse_data={
                    "status":"STREAMING",
                    "content":event   #event 本身就是字典格式
                }
                yield f"data: {json.dumps(sse_data, ensure_ascii=False)} \n\n"
                if event.get("kind")=="ANSWER":  #若事件为ANSWER
                    answer+=event.get("text","")  #将ANSWER内容累加到最终回复内容中
                elif event.get("kind")=="USAGE":  #若事件为USAGE
                    usage_summary=event.get("usage",{})  #将USAGE内容赋值给usage_summary

            #6.发送结束信号给前端
            finish_data={
                "status":"FINISHED",
                "content":{
                    "kind":"ANSWER",
                    "text":""  #结束信号无需额外文本
                },
                "usage":usage_summary or {
                    "input_tokens":0,
                    "output_tokens":0,
                    "total_tokens":0,
                    "llm_calls":0
                }
            }
            yield f"data: {json.dumps(finish_data, ensure_ascii=False)} \n\n"
            logger.info(f"[Agent_Service]查询完成,回答长度:{len(answer)}")

            #7.持久化存储会话数据
            try:
                timestamp=datetime.now().isoformat()   #ISO 8601格式：2023-04-07T12:34:56.789000
                #用户消息
                user_message={
                    "role": "user",
                    "content": user_query,
                    "timestamp": timestamp
                }
                session_service.save_session_memory(user_id,session_id, user_message)
                logger.debug(f"[Agent_Service] 用户消息信息保存成功:{user_id}的{session_id}会话")
                #AI回复消息
                assistant_message={
                    "role": "assistant",
                    "content": answer,
                    "timestamp": timestamp,
                    "usage":usage_summary  #新增持久化存储token用量统计
                }
                session_service.save_session_memory(user_id,session_id, assistant_message)
                logger.debug(f"[Agent_Service]AI回复消息信息保存成功:{user_id}的{session_id}会话")
            except Exception as e:
                logger.error(f"[Agent_Service]会话数据持久化存储时出错:{str(e)}")
                #不raise

        except Exception as e:
            logger.error(f"[Agent_Service]处理请求时出错:{str(e)}")
            error_data={
                "status":"ERROR",
                "content":{
                    "kind":"PROCESS",
                    "text":f"处理失败:{str(e)}"
                }
            }
            yield f"data: {json.dumps(error_data, ensure_ascii=False)} \n\n"



