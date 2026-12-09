#业务智能体
#支持维修站查询，路线规划等功能

from langchain.agents import create_agent
from infrastructure.ai.openai_client import main_llm
from infrastructure.ai import prompt_loader
from infrastructure.tools.local.service_station import (location_resolver_tool, #位置解析工具
                                                        repair_shops_query_tool) #维修站查询工具

_prompt_template=prompt_loader.load_prompt("comprehensive_service_agent")

async def create_service_agent():
    """
    创建业务智能体
    :return: 业务智能体对象
    """
    #1.定义工具列表
    tools=[location_resolver_tool, repair_shops_query_tool]

    #2.创建agent
    agent=create_agent(model=main_llm, tools=tools, system_prompt=_prompt_template)

    #3.返回业务智能体对象
    return agent


# ==================== 测试代码 ====================

if __name__ == '__main__':
    """
    全能业务智能体测试入口
    测试三个典型场景:维修站查询、路线规划、附近查询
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
            agent = await create_service_agent()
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

                # 检查是否包含导航链接
                if 'uri.amap.com' in answer or 'amap.com' in answer:
                    import re
                    # 先尝试匹配 Markdown 链接格式 [text](url)
                    markdown_urls = re.findall(r'\]\((https?://[^)]+)\)', answer)
                    if markdown_urls:
                        urls = markdown_urls
                    else:
                        # 普通 URL 格式
                        urls = re.findall(r'https?://[^\s]+', answer)

                    if urls:
                        print(f"\n[INFO] 检测到 {len(urls)} 个URL:")
                        for i, url in enumerate(urls, 1):
                            # 清理URL末尾可能多余的括号、标点
                            url = url.rstrip(')')
                            url = url.rstrip(']')
                            print(f"  URL {i}: {url}")
                            # 检查经纬度顺序
                            if 'from=' in url:
                                from_match = re.search(r'from=([\d.]+),([\d.]+)', url)
                                if from_match:
                                    lng, lat = from_match.groups()
                                    print(f"    起点: 经度={lng}, 纬度={lat}")
                            if 'to=' in url:
                                to_match = re.search(r'to=([\d.]+),([\d.]+)', url)
                                if to_match:
                                    lng, lat = to_match.groups()
                                    print(f"    终点: 经度={lng}, 纬度={lat}")
                else:
                    print("\n[WARN] ❌ 未检测到导航链接!")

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
        print("全能业务智能体 - 功能测试")
        print("=" * 80)

        # 测试用例列表
        test_questions = [
            # "我想去小米之家修电脑",
            # "从玄武湖到南京大屠杀纪念馆怎么走，需要导航链接"
            "我想去到附近的联想官方的维修站？"
        ]

        for question in test_questions:
            await run_test(question)
            print("\n")


    # 运行异步测试
    asyncio.run(main())






















