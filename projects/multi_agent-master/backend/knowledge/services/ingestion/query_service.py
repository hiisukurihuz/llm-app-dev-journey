from typing import List
from langchain_core.documents import  Document
from knowledge.config.settings import settings
from langchain_openai import ChatOpenAI


class QueryService:
    def __init__(self):
        self.llm = ChatOpenAI(model_name=settings.LLM_MODEL, openai_api_key=settings.LLM_API_KEY, openai_api_base=settings.LLM_BASE_URL,temperature=0)


    def generate_answer(self,user_question: str,retrival_context:List[Document]) -> str:
        if not retrival_context:
            return ("未检索到相关文档,无法提供回答")
        prompt = f"""
              你是一位经验丰富的高级技术支持专家,请根据下方【参考资料】回答【用户问题】，不能基于资料中未提及的信息。

              【参考资料】：```
               {retrival_context}
               ```

               【用户问题】：```
               {user_question}
               ```

               【回答要求】：
               1.基于事实: 只能基于提供的【参考资料】进行回答，严禁编造资料中未提及的信息,如果资料无法回答，请直接回答“未检索到相关文档,无法提供回答”。
               2.去特定化处理(重要):
                 - 除非用户问题中明确指明了产品特定型号/品牌,否则在回答过程中,请移除具体的产品型号/品牌名称,如("联想","K900")等
                 - 例如:将"联想手机设置"泛化为"手机设置";将"打开联想电脑管家"泛化为"打开系统管理软件"或"相关设置工具"
               3.结构清晰:
                 - 如果是操作步骤,请使用有序列表，如:1. 第一步 2. 第二步 3. 第三步
                 - 语言风格: 简洁明了,避免冗长,专业直接,避免寒暄与废话
               4.引用来源: 在回答问题的最后,请列出作为参考的[资料X]的编号,仅列出资料编号即可.
               【开始回答】:  
               """
        return self.llm.invoke(prompt).content
