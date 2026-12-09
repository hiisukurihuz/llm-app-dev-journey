#技术专家智能体模块
#由智能体工厂进行统一管理
#本模块内需提供功能：
#1.支持本地知识库查询  2.支持联网MCP工具查询

from infrastructure.ai.prompt_loader import load_prompt
from langchain.agents import create_agent  #创建智能体
from infrastructure.tools.local.knowledge_base import knowledge_base_tool
from infrastructure.tools.mcp.mcp_service import get_mcp_tools
from infrastructure.ai.openai_client import main_llm

_prompt_template=load_prompt("technical_agent") #加载提示词模板

async def create_technical_agent():
    """
    创建技术专家智能体
    :return: 技术专家智能体对象
    """
    #1.工具加载
    tools=[knowledge_base_tool] #本地知识库工具
    try:
        mcp_tools =await get_mcp_tools()
        if mcp_tools:
            tools.extend(mcp_tools)

    except Exception as e:
        print("MCP工具加载失败",e)

    #2.创建智能体
    technical_agent=create_agent(
        model=main_llm,
        tools=tools,
        system_prompt=_prompt_template
    )

    #3.返回智能体
    return technical_agent


# ==================== 测试代码 ====================

if __name__ == '__main__':
    """
    技术专家 Agent 测试入口
    测试真实搜索功能,例如查询天气
    """
    import asyncio


    async def run_test(question: str):
        """运行单个测试"""
        print(f"\n{'=' * 80}")
        print(f"问题: {question}")
        print("=" * 80)

        try:
            # 创建 Agent
            print("\n[INFO] 正在创建 Agent...")
            agent = await create_technical_agent()
            print("[OK] Agent 创建成功")

            # 执行查询(异步)
            print("\n[INFO] 正在查询,请稍候...\n")
            result = await agent.ainvoke({
                "messages": [{"role": "user", "content": question}]
            })

            # 提取并显示回答
            if 'messages' in result and len(result['messages']) > 0:
                answer = result['messages'][-1].content

                print("-" * 80)
                print("Agent 回答:")
                print("-" * 80)
                print(answer)
                print("-" * 80)
                print(f"\n[OK] 查询完成 (回答长度: {len(answer)} 字符)")
            else:
                print(f"[WARN] 返回结果格式异常: {result}")

        except Exception as e:
            print(f"\n[ERROR] 查询失败: {e}")
            import traceback
            traceback.print_exc()


    async def main():
        """主函数"""
        print("=" * 80)
        print("技术专家 Agent - 真实搜索测试")
        print("=" * 80)

        # 测试问题
        test_questions = [
            "北京顺义天气如何？",
            "电脑蓝屏怎么办？",
            "导航去南京夫子庙"
        ]

        for question in test_questions:
            await run_test(question)
            print("\n")


    # 运行异步测试
    asyncio.run(main())





