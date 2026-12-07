"""检查 openai_agents 模块是否正确安装"""
import sys

print("Python 版本:", sys.version)
print("Python 路径:", sys.executable)

try:
    import openai_agents
    print("✅ openai_agents 已安装")
    print(f"   版本: {openai_agents.__version__}")
    
    from openai_agents import OpenAIChatCompletionsModel
    print("✅ OpenAIChatCompletionsModel 导入成功")
    
except ImportError as e:
    print(f"❌ 导入失败: {e}")
    print("\n请运行以下命令安装依赖:")
    print("pip install -r requirements.txt")
