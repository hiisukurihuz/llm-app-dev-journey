from langchain_openai import ChatOpenAI
from config.settings import settings

# DeepSeek 官方配置（主模型）
DEEPSEEK_API_KEY = settings.DEEPSEEK_API_KEY
DEEPSEEK_BASE_URL = settings.DEEPSEEK_BASE_URL
MAIN_MODEL_NAME = settings.MAIN_MODEL_NAME

# 阿里云百炼配置（子模型，用于搜索等辅助任务）
AL_BAILIAN_API_KEY = settings.AL_BAILIAN_API_KEY
AL_BAILIAN_BASE_URL = settings.AL_BAILIAN_BASE_URL
SUB_MODEL_NAME = settings.SUB_MODEL_NAME

# 创建 LangChain 模型实例
# 主模型 - DeepSeek 官方
main_llm = ChatOpenAI(
    model=MAIN_MODEL_NAME,
    api_key=DEEPSEEK_API_KEY,
    base_url=DEEPSEEK_BASE_URL or "https://api.deepseek.com/v1",
    temperature=0.7,
    max_tokens=2000,
    stream_usage=True  #新增用量回传:流式响应里返回usage, on_chat_model_end内才有usage_metadata(内含token消耗信息)
)

# 子模型 - 阿里云百炼
sub_llm = ChatOpenAI(
    model=SUB_MODEL_NAME,
    api_key=AL_BAILIAN_API_KEY,
    base_url=AL_BAILIAN_BASE_URL or "https://dashscope.aliyuncs.com/compatible-mode/v1",
    temperature=0.5,
    max_tokens=1000
)
