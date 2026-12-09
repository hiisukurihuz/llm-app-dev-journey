#MCP连接管理器
#提供MCP连接初始化 和 清理功能

from infrastructure.tools.mcp.mcp_service import get_mcp_tools,reset_mcp_tools_cache
from infrastructure.logging.logger import logger


async def mcp_connect():
    """
    建立MCP连接并加载工具
    :return:工具列表
    """
    try:
        logger.info("MCP连接初始化开始")
        tools= await get_mcp_tools()
        if tools:
            logger.info(f"MCP连接初始化成功，获取到{len(tools)}工具")
            return tools
        else:
            logger.warning("MCP连接初始化成功，但未获取到工具")
            return []
    except Exception as e:
        logger.error(f"MCP连接初始化失败: {e}")
        raise


async def mcp_cleanup():
    """
    MCP连接清理功能
    """
    try:
        logger.info("MCP连接清理开始")
        reset_mcp_tools_cache()
        logger.info("MCP连接清理成功")
    except Exception as e:
        logger.error(f"MCP连接清理失败: {e}")
        raise



