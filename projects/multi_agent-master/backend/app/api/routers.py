#API的路由层：
# 1.接收前端发送过来的HTTP请求
# 2.校验请求参数
# 3.把请求给对应的服务处进行处理
# 4.接收服务层返回的结果 包装HTTP响应并返回给前端

from fastapi.routing import APIRouter #路由
from starlette.responses import StreamingResponse #FastAPI提供的流式响应类
from app.schemas.request import ChatMessageRequest,UserSessionsRequest #请求参数实体类
from app.services.agent_service import MutilAgentService #多agent服务类
from infrastructure.logging.logger import logger
from app.services.session_service import session_service #会话服务类

router = APIRouter()
@router.post("/api/query",summary="智能体对话接口")
async def query(request_context: ChatMessageRequest)->StreamingResponse:
    """
    智能体对话接口
    1.提取请求参数
    2.调用日志记录
    3.调用agent服务层进行问题处理
    4.包装成流式响应返回给前端
    """
    #1.
    user_id=request_context.context.user_id
    user_query=request_context.query
    #2.
    logger.info(f"[QueryRouter]收到用户{user_id}的查询:{user_query}")
    #3.
    async_generator_result=MutilAgentService.process_task(request_context)
    #4.
    #StreamingResopnse 会自动处理流式数据的响应
    #1.迭代async_generator_result中的每个元素
    #2.拿到每个元素并返回给前端
    #3.知道async_generator_result迭代结束，响应结束
    #media_type="text/event-stream" 告诉浏览器信息类型为
    return StreamingResponse(content=async_generator_result,
                             status_code=200,
                             media_type="text/event-stream")


@router.post("/api/user_sessions",summary="用户会话接口")
def get_user_session(request: UserSessionsRequest):
    """
    获取用户对话接口
    1.提取请求参数
    2.调用会话服务层获取用户会话
    3.返回用户会话给前端
    """
    user_id = request.user_id
    logger.info(f"[UserSessionRouter]收到用户{user_id}的会话请求")
    try:
        all_sessions=session_service.get_all_sessions_memory(user_id)
        logger.debug(f"成功获取用户{user_id}的会话列表,获取了{len(all_sessions)}个会话")
        return {
            "success":True,
            "user_id":user_id,
            "sessions":all_sessions,
            "total_sessions":len(all_sessions)
        }
    except Exception as e:
        logger.error(f"[UserSessionRouter]获取用户{user_id}会话列表失败:{str(e)}")
        return{
            "success":False,
            "user_id":user_id,
            "error":str(e)
        }



