"""
测试 LangChain 配置 - DeepSeek 和阿里云百炼
"""
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()


def test_langchain_deepseek():
    """测试 LangChain + DeepSeek 配置"""
    print("=" * 60)
    print("🧪 测试 LangChain + DeepSeek")
    print("=" * 60)
    
    try:
        from langchain_openai import ChatOpenAI
        
        # 创建 DeepSeek 模型实例
        llm = ChatOpenAI(
            model=os.getenv("MAIN_MODEL_NAME"),
            api_key=os.getenv("DEEPSEEK_API_KEY"),
            base_url=os.getenv("DEEPSEEK_BASE_URL"),
            temperature=0.7,
            max_tokens=100
        )
        
        print(f"✓ 模型: {os.getenv('MAIN_MODEL_NAME')}")
        print(f"✓ Base URL: {os.getenv('DEEPSEEK_BASE_URL')}")
        
        # 测试对话
        print("\n 发送测试请求...")
        response = llm.invoke("你好，请用一句话介绍一下自己")
        
        print(f"✅ LangChain + DeepSeek 配置成功！")
        print(f"   回复: {response.content}")
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_langchain_aliyun():
    """测试 LangChain + 阿里云百炼配置"""
    print("\n" + "=" * 60)
    print("🧪 测试 LangChain + 阿里云百炼")
    print("=" * 60)
    
    try:
        from langchain_openai import ChatOpenAI
        
        # 创建阿里云百炼模型实例
        llm = ChatOpenAI(
            model=os.getenv("SUB_MODEL_NAME"),
            api_key=os.getenv("AL_BAILIAN_API_KEY"),
            base_url=os.getenv("AL_BAILIAN_BASE_URL"),
            temperature=0.5,
            max_tokens=50
        )
        
        print(f"✓ 模型: {os.getenv('SUB_MODEL_NAME')}")
        print(f"✓ Base URL: {os.getenv('AL_BAILIAN_BASE_URL')}")
        
        # 测试对话
        print("\n📝 发送测试请求...")
        response = llm.invoke("你好")
        
        print(f"✅ LangChain + 阿里云百炼配置成功！")
        print(f"   回复: {response.content}")
        return True
        
    except Exception as e:
        print(f"❌ 测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    print("\n🚀 开始测试 LangChain 配置...\n")
    
    # 运行测试
    deepseek_ok = test_langchain_deepseek()
    aliyun_ok = test_langchain_aliyun()
    
    # 总结
    print("\n" + "=" * 60)
    print("📊 测试结果总结")
    print("=" * 60)
    print(f"LangChain + DeepSeek: {'✅ 通过' if deepseek_ok else '❌ 失败'}")
    print(f"LangChain + 阿里云百炼: {'✅ 通过' if aliyun_ok else '❌ 失败'}")
    print("=" * 60)
    
    if deepseek_ok and aliyun_ok:
        print("\n 所有 LangChain 配置测试通过！可以开始构建多智能体系统了。")
    else:
        print("\n⚠️ 部分配置测试失败，请检查 .env 文件和依赖安装。")
