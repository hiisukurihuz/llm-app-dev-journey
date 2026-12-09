# 本地知识库查询工具 和 主应用app 通信的模块
# 发送http post请求 query
import httpx
from config.settings import settings
from infrastructure.logging.logger import logger
from langchain_core.tools import Tool


def query_knowledge(query: str) -> str:
    """
    查询电脑问题知识库
    本函数是知识库查询的统一入口，后续会被封装成 给agent的工具

    :param query: 查询问题
    :return: 知识库答案
    """
    try:
        print(f"{settings.KNOWLEDGE_BASE_URL}/query")
        response = httpx.post(
            url=f"{settings.KNOWLEDGE_BASE_URL}/query",
            json={"question": query},
            timeout=10,
            trust_env=False,
        )
        print("发送请求成功")
        response.raise_for_status()  # 如果响应码不是200，会抛出异常
        print("响应成功")
        result = response.json()  # 解析json
        answer = result.get("answer", "未找到相关答案")
        return f"问题:{query}, 答案:{answer}"

    except httpx.HTTPError as e:
        logger.error(f"查询知识库失败:{e}")
        return f"查询知识库失败，无法连接知识库"
    except Exception as e:
        logger.error(f"未知错误:{e}")
        return f"未知错误，请检查日志"


knowledge_base_tool = Tool(
    name="knowledge_base_query",
    description="查询电脑问题知识库。当用户询问电脑故障、系统问题、软件使用等技术问题时使用此工具。输入用户问题，返回答案。",
    func=query_knowledge,
    return_direct=False  # 是否直接返回结果False
)

if __name__ == "__main__":
    print("======查询知识库工具测试======")
    print("使用Langchain Tool 测试")
    tool_result = knowledge_base_tool.run("电脑蓝屏怎么办？")
    print(f"Tool Result: {tool_result}")
