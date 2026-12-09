#调度智能体模块
#智能体调度员,负责将用户请求分发给相应的智能体进行处理

import asyncio  #异步IO
from typing import AsyncGenerator #异步生成器
from langchain.agents import create_agent  #智能体创建
from infrastructure.ai.openai_client import main_llm  #主语言模型
from infrastructure.ai.prompt_loader import load_prompt  #提示加载
from multi_agent.agent_factory import AGENT_TOOLS  #智能体工具


_prompt_template=load_prompt("orchestrator_v1")  #加载提示模板

async def create_orchestrator_agent() :
    """
    创建智能体调度员
    1.取出工具列表
    2.LLM+工具列表+提示词创建完整调度智能体
    3.返回调度智能体对象

    :return: 智能体调度员对象
    """
    #1.
    tools=AGENT_TOOLS
    #2.
    agent=create_agent(model=main_llm, tools=tools, system_prompt=_prompt_template)
    #3.
    return agent



#实现流式输出
async def stream_orchestrator_execution(agent, user_input) -> AsyncGenerator[dict, None]:
    """
    负责流式执行智能体调度智能体  实时输出思考过程以及工具调用的过程
    流式执行： 当智能体完成一小步就返回一小步结果 --> 用户可以实时看到结果

    AsyncGenerator 异步生成器
    提供yield 关键字 逐步产生数据包 并返回给前端
    等前端处理完一个数据包时,再产生并返回下一个数据包
    
    Args:
        :param agent: 智能体对象
        :param user_input: 用户输入
    yield：
        返回的数据格式  按照SSE(Server-Sent Events)协议返回给前端
        结构:
        {kind:str,text:str}
        kind 可以是ANSWER(答案)  THINKING(推理)  PROCESS(系统处理消息)
        text代表是要显示的内容
    """
    try:
        #1.发送开始信号
        yield{
            "kind":"THINKING",
            "text":"🤖 协调智能体开始处理消息...\n\n"
        }
        await asyncio.sleep(0.2)  #等待0.2s 前端渲染数据信息,避免消息堆积


        #2.启动agent的事件流
        from langchain_core.runnables import RunnableConfig
        config=RunnableConfig() #创建运行配置对象

        #agent.astream_events 可以把agent运行过程中的每一个事件 都作为一个数据项返回

        events_stream=agent.astream_events(
            {"messages":[{"role":"user","content":user_input}]},#消息格式
            config=config,  #运行配置
            version="v2"  #事件协议版本V2 更丰富的事件信息
        )

        """
        astream_events v2协议版本事件类型总览:
        on_tool_start       ->当工具开始执行Agent,以及调用哪个工具
        on_tool_end         ->当调用工具执行完毕时
        on_chat_model_stream -> LLM正在逐token生成文本 ,流式输出
        on_chain_start/end   -> 整个agent链的开始或结束
        on_llm_start/end     -> LLM调用开始或结束
        """

        #3.逐个处理事件流中的事件
        tool_call_count=0  #工具调用次数计数器
        answer_chunks=[]  #流式输出 用列表收集回答片段 来最终返回给用户
        async for event in events_stream:  #逐个处理事件流中的事件
            event_type=event.get("event","")  #获取事件类型

            if event_type == "on_tool_call":
                tool_call_count+=1
                tool_name=event.get("name","unknown") #获取工具名称
                tool_input=event.get("data",{}).get("input",{}) #获取工具输入参数
                yield{
                    "kind":"THINKING",
                    "text":f"🤖 步骤 {tool_call_count} 调用工具 '{tool_name}'...\n开始执行,输入参数\n{str(tool_input)[:150]}\n\n"
                }
                await asyncio.sleep(0.3) #等待前端0.3s处理

            elif event_type == "on_tool_end":  #调用工具执行完毕
                tool_name=event.get("name","unknown") #获取工具名称
                tool_input=event.get("data",{}).get("output",{}) #获取工具输出参数
                yield {
                    "kind":"THINKING",
                    "text":f"🤖 步骤 {tool_call_count} \n输出结果\n{str(tool_input)[:100]}\n\n"
                }
                await asyncio.sleep(0.2)  # 等待前端0.2s处理

            elif event_type == "on_chat_model_stream":   #当LLM生成文本时 ->每输出一个token就会触发一次事件,从该事件中收集回答片段
                chunk=event.get("data",{}).get("chunk",{})  #获取回答片段
                content=chunk.content if hasattr(chunk,"content") else str(chunk)
                if content:
                    answer_chunks.append(content)  #将回答片段收集到列表中

        #4.发送思考完成的信号
        if tool_call_count>0:
            yield{
                "kind":"THINKING",
                "text":f"🤖 思考完成,本轮对话共调用 {tool_call_count} 个工具,正在生成整理答案中...\n\n"
            }
        else:
            yield{
                "kind":"THINKING",
                "text":"🤖 思考完成,本轮对话没有调用工具,正在生成答案中...\n\n"
            }
        await asyncio.sleep(0.2)  #等待0.2s

        #5.把收集到的回答片段拼接并整理返回给用户
        full_answer="".join(answer_chunks)  #将回答片段拼接成完整答案
        if full_answer:
            #将答案按固定大小分块，模拟打字机效果
            chunk_size=50
            for i in range(0,len(full_answer),chunk_size):
                chunk=full_answer[i:i+chunk_size]
                yield{
                    "kind":"ANSWER",
                    "text":chunk
                }
                await asyncio.sleep(0.02)  #等待0.02s
        else:
            yield{
                "kind":"PROCESS",
                "text":"🤖 没有提取到有效答案..."
            }

    except Exception as e:
        yield{
            "kind":"PROCESS",
            "text":f"[Error] 执行失败:{str(e)}"
        }


# ==================== 测试代码 ====================

if __name__ == '__main__':
    """
    协调智能体测试入口
    测试意图识别和任务分发功能
    """


    async def run_test(question: str):
        """运行单个测试"""
        print(f"\n{'=' * 80}")
        print(f"问题: {question}")
        print("=" * 80)

        try:
            # 创建 Agent
            print("\n[INFO] 正在创建 Orchestrator Agent...")
            agent = await create_orchestrator_agent()
            print("[OK] Agent 创建成功")

            # 执行查询(异步)
            print("\n[INFO] 正在处理,请稍候...\n")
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
        print("协调智能体 (Orchestrator) - 功能测试")
        print("=" * 80)

        # 测试用例列表
        test_questions = [
            # A:咨询技术智能体
            # "今天AI圈发生了些什么事儿",
            # "为什么 Windows 7 中删除文件之后，在回收站找不到呢？",

            # B:服务站与导航智能体
            "帮我找个最近的维修站",
            "我想去附近的联想售后维修站怎么走，需要导航链接",
            "从我的位置到南京南站怎么走"

            # C:组合任务
            # "帮我导航到最近的小米之家？，顺便准备看一下它附近都有哪些商场",
        ]

        for question in test_questions:
            await run_test(question)
            print("\n")


    # 运行异步测试
    asyncio.run(main())








