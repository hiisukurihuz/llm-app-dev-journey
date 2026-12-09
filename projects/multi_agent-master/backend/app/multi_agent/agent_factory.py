#智能体工厂模块
#负责创建和管理所有的专业智能体，如业务、技术顾问等

from multi_agent.technical_agent import create_technical_agent
from multi_agent.service_agent import create_service_agent
from infrastructure.logging.logger import logger

#====================工具定义======================

async def consult_technical_expert(query:str)->str:
    """
    [咨询技术专家工具] 处理技术咨询,设备故障,维修建议以及实时咨询类问题
    当用户询问：
    1."怎么修"，"为什么坏了","如何操作"等技术问题
    2."今天股价"，"今天天气如何","新闻"等实时问题
    可以调用此工具
    Args:

    :param query: 用户问题
    :return: 技术专家回复
    """
    try:
        logger.info(f"[Route 转交技术专家工具]: {query[:30]}...")
        #创建技术专家智能体
        agent=await create_technical_agent()
        #执行查询
        result=await agent.ainvoke(
            {"messages":[{"role": "user","content": query}]}
        )
        #提取回答
        if "messages" in result and len(result["messages"])>0:
            return result["messages"][-1].content
        else:
            return "技术专家暂时无法回复"

    except Exception as e:
        logger.error(f"咨询技术专家工具调用异常:{e}")
        return f"技术专家暂时无法回复:{str(e)}"


async def query_service_station_and_navigate(query:str)->str:
    """
    [查询服务站并导航工具] 查询最近的服务站并导航
    当用户询问：
    1."最近的服务站"，"最近的维修站"，"最近的保养站"等
    2."如何导航","怎么去","导航"等导航类问题
    3.任何涉及地理位置的问题和线下门店的请求
    可以调用此工具
    Args:

    :param query: 用户问题
    :return: 导航结果
    """
    try:
        logger.info(f"[Route 转交业务专家工具]: {query[:30]}...")
        #创建业务专家智能体
        agent=await create_service_agent()
        #执行查询
        result=await agent.ainvoke(
            {"messages":[{"role": "user","content": query}]}
        )
        #提取回答
        if "messages" in result and len(result["messages"])>0:
            answer=result["messages"][-1].content
            if "uri.amap.com" in answer or "amap.com" in answer:
                logger.info(f"检测到导航链接√")
            else:
                logger.info(f"未检测到导航链接×")
            return answer
        else:
            return "无法查询到服务站"
    except Exception as e:
        logger.error(f"业务专家工具调用异常:{e}")
        return f"业务专家工具调用异常:{str(e)}"


#========================= 工具定义 =======================
AGENT_TOOLS=[
    consult_technical_expert,   #专家工具地址，非函数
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
            "今天小米股价多少",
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
            "我想去附近的联想店修电脑",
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
        await run_technical_tool()

        # 2. 测试全能业务智能体工具
        await run_service_tool()

        print("\n所有测试完成！\n")


    # 运行异步测试
    asyncio.run(main())




