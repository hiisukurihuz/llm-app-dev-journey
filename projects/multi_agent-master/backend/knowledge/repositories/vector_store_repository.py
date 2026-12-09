# 对于向量数据库的操作封装

# 注意：settings 必须在 langchain_huggingface 之前导入。
# settings 会把 HF_HUB_OFFLINE 写入 os.environ，但 huggingface_hub 的常数只在首次导入时读取；
# 顺序反过来会让离线开关失效，启动期真的去联网，并撞上 NO_PROXY 解析等网络层问题。
from config.settings import settings

from langchain_huggingface import HuggingFaceEmbeddings  #使用HuggingFace嵌入模型
from langchain_chroma import Chroma

import logging #日志模块
from langchain_core.documents import Document
from typing import List

import threading
_write_lock = threading.Lock()
# add_documents 里包住写操作


class VectorStoreRepository:
    """对向量数据库的读写操作"""
    def __init__(self):
        self.embedding=HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", #轻量级句子模型
            # local_files_only=True：只用本地缓存，不去联网校验/下载。
            # 离线环境下 huggingface_hub 仍会先建一个 trust_env 的 httpx 客户端，
            # NO_PROXY 写得不规范（如含 [::1]）会直接抛 InvalidURL 导致整个服务起不来。
            model_kwargs={'device': 'cpu', 'local_files_only': True} #使用cpu
        ) #创建嵌入模型对象

        self.vector_database=Chroma(
            persist_directory= settings.VECTOR_STORE_PATH, #向量数据库的保存路径
            collection_name="its-knowledge",
            embedding_function=self.embedding #嵌入模型
        ) #创建数据库

    def add_documents(self,documents:list,batch_size:int=16)->int:
        """
        向向量数据库添加文档

        documents:文档列表
        batch_size:批处理大小
        return:添加的文档数量
        """
        #1.获取文档块总数量
        total_documents_chunks=len(documents) #文档总数量
        #2.分批次保存
        documents_chunks_added=0 #当前添加的文档块数量
        try:
            for i in range(0,total_documents_chunks,batch_size):
                batch = documents[i:i+batch_size] #获取当前批次文档块（原写法 documents[i:batch_size] 在 i=16 时得到空列表）
                if not batch: #空批次不要传给 Chroma，否则会触发一次没有内容的写入
                    break
                logging.info(f"正在保存文档块列表到向量数据库，当前批次：{i // batch_size+1}，包含{len(batch)}个文档块")
                for idx,doc in enumerate(batch):
                    if not isinstance(doc.page_content, str): #如果文档内容不是字符串
                        logging.error(f"文档内容不是字符串类型，文档内容：{doc.page_content}")
                        raise ValueError("文档内容不是字符串")
                    if not doc.page_content.strip(): #如果文档内容为空
                        logging.warning(f"文档块{idx}为空内容")
                        continue
                with _write_lock:
                    self.vector_database.add_documents(batch)
                documents_chunks_added += len(batch)
                logging.info(f"成功将文档块{documents_chunks_added} / {total_documents_chunks} 保存到向量数据库")
            return documents_chunks_added
        except Exception as e:
            logging.error(f"文档块列表保存到向量数据库失败，错误信息：{e}")
            raise Exception(f"文档块列表保存到向量数据库失败，错误信息：{e}")


    def search_similarity(self,user_query:str,top_k:int=5)-> list[tuple[Document, float]]:
        """
        相似性文档带分数
        分数的距离得分，分值越小越相似
        """
        return self.vector_database.similarity_search_with_score(user_query,top_k)

    def embedding_query(self,query:str)->list[float]:
        return self.embedding.embed_query(query) #对单个字符串进行向量化处理，返回向量

    def embedding_documents(self,text:List[str])->list[list[float]]:
        return self.embedding.embed_documents(text) #对字符串列表进行向量化处理，返回向量列表


