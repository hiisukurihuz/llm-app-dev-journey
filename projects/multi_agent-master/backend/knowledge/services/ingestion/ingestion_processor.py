#文档摄入类的工作： 文档处理 从读取-->向量化存储

from knowledge.repositories.vector_store_repository import VectorStoreRepository
from langchain_community.document_loaders import TextLoader  #文本加载器
import logging
from knowledge.utils.markdown_utils import MarkdownUtils #md工具类
from langchain_text_splitters import RecursiveCharacterTextSplitter #递归切分器
import os
import re
from langchain_community.vectorstores.utils import filter_complex_metadata  #过滤复杂元数据

class IngestionProcessor:   #摄入处理器
    """
    文档摄入类：加载、切分、存储
    """
    def __init__(self):
        self.vector_store=VectorStoreRepository()  #向量存储仓库
        self.document_spliter=RecursiveCharacterTextSplitter(
            chunk_size=1500,   #每个块大小
            chunk_overlap=200,  #块重叠
            separators=[   #分隔符
                "\n##",
                "\n**",
                "\n\n",
                "\n",
                "",
                " "
            ]
        )

    def ingest_file(self,md_path:str)->int:
        """
        文档摄入
        md_path:文档路径
        return:int 保存成功返回的文档数量
        """
        #1.加载
        try:
            text_loader=TextLoader(file_path=md_path,encoding="utf-8")
            documents=text_loader.load()  #返回一个文档列表
        except Exception as e:
            logging.error(f"文档加载失败，错误信息：{e}")
            raise Exception(f"文档加载失败，错误信息：{e}")
        #2.切分
        final_document_chunks=[] #最终文档片段列表
        for doc in documents:
            doc.metadata['title']=MarkdownUtils.extract_title(md_path)

        for doc in documents:
            if len(doc.page_content)<3000: #文档长度小于3000不切分
                final_document_chunks.append(doc)
            else:
                document_chunks_list=self.document_spliter.split_documents([doc]) #文档切分返回列表
                #当前切分的文档列表，添加来源信息 标题
                for document_chunk in document_chunks_list:
                    md_path=document_chunk.metadata['source']
                    title=os.path.basename(md_path)  #获取文件名
                    document_chunk.page_content=f"文档来源：{title}\n{document_chunk.page_content}" #为当前处理文档添加来源
                    #正则处理空格  \s+匹配一个或多个空格  匹配到替换空格
                    document_chunk.page_content=re.sub(r"\s+"," ",document_chunk.page_content) #去除多余空格
                    document_chunk.page_content=document_chunk.page_content.strip()  #去除文档两端空格
                    if not document_chunk.page_content:
                        logging.warning(f"文档块为空内容")
                        continue
                #extend追加整个列表
                final_document_chunks.extend(document_chunks_list)
        clean_documents=filter_complex_metadata(final_document_chunks) #过滤不被向量数据库支持的元数据
        valid_documents_chunks=[doc for doc in clean_documents if doc.page_content.strip()] #过滤空文档
        if not valid_documents_chunks:
            logging.error("切分后文档块为空")
            return 0
        total_documents_added=self.vector_store.add_documents(valid_documents_chunks) #文档块加入向量数据库
        return total_documents_added #返回保存的文档数量








