#检索服务模块
#实现多阶段排序  -> 知识库检索的核心流程
#检索流程：1.从向量数据库中检索出和问题相关的文档
        # 2.将检索到的文档RAG增强，提升检索能力
        # 3.模型输出答案
import logging
from typing import Dict,Any
from typing import List
from langchain_core.documents import Document
from repositories.vector_store_repository import VectorStoreRepository
from services.ingestion.ingestion_processor import IngestionProcessor
from utils.markdown_utils import MarkdownUtils
from config.settings import settings
import jieba
from sklearn.metrics.pairwise import cosine_similarity  #余弦相似度函数
import re


class RetrievalService:  #检索器
    """
    检索服务类，实现多阶段排序，知识库检索的核心流程
    """
    def __init__(self):
        self.chroma_vector=VectorStoreRepository()
        self.spliter=IngestionProcessor()

    def retrieval(self,user_query:str)->List[Document]:
        """
        检索主入口：编排整个检索流程
        1.双路检索召回
        2.合并两路检索结果
        3.去重
        4.重排
        user_query:str 用户查询
        返回 List[Document] 检索结果
        """
        #第一路 向量相似度
        base_vector_candidates=self._search_based_vector(user_query)
        #第二路 根据标题检索
        based_title_candidates=self._search_base_title(user_query)
        #合并两路检索结果
            #为什么采用标题检索结果为主
            #标题检索通过关键字匹配度更高，其次标题检索出来的文档元数据构建更完善，有精排分数等
        #去重时会保留最先看到的标题检索结果
        total_candidates=based_title_candidates + base_vector_candidates
        # print("合并文档内容:",total_candidates)
        #去重
        unique_candidates=self._deduplicate(total_candidates)
        #重排序 (统一评分  取top2返回)
        top_documents=self._reranking(unique_candidates,user_query)
        return top_documents


    def _search_based_vector(self,user_question:str)->List[Document]:
        """
        基于chroma向量数据库进行语义相似度检索，第一路
        """
        documents_with_score=self.chroma_vector.search_similarity(user_question)
        return [doc for doc,score in documents_with_score]  #根据用户问题匹配只输出相似高的文档


    def _search_base_title(self,user_question:str)->List[Document]:
        """
        基于标题进行检索，第二路
        1.拿到所有.md文档标题
        2.粗排 通过jieba关键字匹配  ->top50
        3.精排 通过embedding语义相似度检索 ->top5
        4.获取对应的标题文档
        """
        #每一个具体的文档都包含对应的路径和标题
        #1.扫描目录获取元数据
        mds_metadata=MarkdownUtils.collect_md_metadata(settings.CRAWL_OUTPUT_DIR)
        #2.粗排50个
        rough_mds_metadata=self.rough_ranking(user_question,mds_metadata)
        #3.精排5个
        fine_mds_metadata=self.fine_ranking(rough_mds_metadata,user_question)
        #4.
        candidates=[]  #获取最终候选文档列表
        for fine_md in fine_mds_metadata:
            try:
                with open(fine_md['path'],"r",encoding="utf-8") as f:
                    content=f.read().strip()
                    if len(content)<3000:
                        doc=Document(
                            page_content=content,
                            metadata={
                                "path":fine_md['path'],
                                "title":fine_md['title'],
                                "roughing_score":float(fine_md.get('roughing_score',0)),
                                "sim_score":float(fine_md.get('sim_score',0)),
                                "fine_score":float(fine_md.get('fine_score',0))
                            }
                        )
                        candidates.append(doc)
                    else:
                        long_docs=self._deal_long_title_content(content,fine_md,user_question)
                        candidates.extend(long_docs)
            except Exception as e:
                logging.error(f"打开文件失败：{e}")
                return[]
        return candidates


    def rough_ranking(self,user_query:str,mds_metadata:List[Dict[str,Any]])->List[Dict[str,Any]]:
        """
        粗排  基于jieba分词 进行关键词匹配打分
        公式：
            1.词语 用户的问题 有多少词语 命中标题  word_space*0.7   权重
            2.字符 有多少字符命中标题            char_space*0.3
        Args:
            user_query:str 用户问题
            mds_metadata:List[Dict[str,Any]] 文档元素据列表
        """
        if not user_query:
            return []
        WORD_WEIGHT=0.7 #词语权重
        for md_metadata in mds_metadata:
            title=md_metadata['title']
            if not title or not title.strip(): #不为空
                continue

            #字符级匹配
            query_chars=set(user_query)  #用户问题字符集合
            title_chars=set(title) #标题字符集合
            #用户问题与标题集合取交集 / 用户问题长度  -> 计算得分
            char_score=len(query_chars & title_chars)/len(query_chars)

            #词语级匹配
            query_words=set(jieba.lcut(user_query))
            title_words=set(jieba.lcut(title))    #jieba工具分词
            word_score=len(query_words & title_words)/len(query_words)
            #粗排分数
            roughing_score=word_score*WORD_WEIGHT+char_score*(1-WORD_WEIGHT)
            md_metadata['roughing_score']=float(roughing_score)
        return sorted(mds_metadata,key=lambda x:x['roughing_score'],reverse=True)[:50] #取粗排前50返回


    def fine_ranking(self,rough_mds_metadata:List[Dict[str,Any]],user_question:str) -> List[Dict[str,Any]]:
        """
        精排：在粗排的基础上用embedding进行语义相似度检索
        用余弦相似度进行 标题 和 问题 的语义相似度检索
        公式：
            1.粗排分数占比0.3
            2.精排分数占比0.7
        Args:
            rough_mds_metadata:粗排结果列表
            user_question:用户问题
        return:
            List[Dict[str,Any]]:精排结果列表 top5
        """
        if not rough_mds_metadata:
            return []

        #1.用户问题通过embedding模型向量化
        query_embeddings=self.chroma_vector.embedding_query(user_question)
        #2.粗排标题列表向量化
        titles=[md['title']for md in rough_mds_metadata]
        title_embeddings=self.chroma_vector.embedding_documents(titles)

        #3.余弦相似度计算
        similarity=cosine_similarity([query_embeddings],title_embeddings).flatten() #.flatten()将二维降一维

        #4.分值计算
        ROUGH_WEIGHT=0.3
        SIM_WEIGHT=0.7
        for index,md in enumerate(rough_mds_metadata):
            sim=max(similarity[index],0)  #余弦相似度可能为负，取最大值，保证不为负
            roughing_score=md['roughing_score']
            fine_score=roughing_score*ROUGH_WEIGHT + sim*SIM_WEIGHT
            md['sim_score']=float(sim) #标题语义相似度
            md['fine_score']=float(fine_score) #精排分数

        return sorted(rough_mds_metadata,key=lambda x:x['fine_score'],reverse=True)[:5]


    def _deal_long_title_content(self,content:str,fine_md_meta:Dict[str,Any],user_question:str) -> List[Document] :
        """
        处理精排选中的大文件  文件内容长度大于3000
        """
        chunks=self.spliter.document_spliter.split_text(content)
        title=fine_md_meta['title']
        #给每个chunk注入标题
        injected_chunks=[f"文档来源:{title}\n{chunk}" for chunk in chunks]
        query_embeddings=self.chroma_vector.embedding_query(user_question) #用户问题向量
        chunk_embeddings=self.chroma_vector.embedding_documents(injected_chunks) #chunk向量
        chunk_similarity=cosine_similarity([query_embeddings],chunk_embeddings).flatten()
        #argsort()获取的索引是升序的索引
        #[0.3,0.8,0.1,0.9] argsort() -> [2,0,1,3]
        top_indices=chunk_similarity.argsort()[-3:][::-1] #argsort按照元素下标升序排序

        docs=[]
        for chunk_index in top_indices: #根据排序索引取内容
            doc=Document(
                page_content=injected_chunks[chunk_index],  #chunk内容
                metadata={
                    'path':fine_md_meta['path'],
                    'title':title,
                    'roughing_score':fine_md_meta.get('roughing_score',0),
                    'sim_score':fine_md_meta.get('sim_score',0),
                    'fine_score':fine_md_meta.get('fine_score',0),
                    'chunk_index':int(chunk_index),
                    'chunk_similarity':float(chunk_similarity[chunk_index])
                }
            )
            docs.append(doc)
        return docs


    def _deduplicate(self,total_candidates:List[Document]) -> List[Document]:
        """
        对合并后的文档列表进行去重
        去重策略：
                清理标题后内容前100个字符进行去重 -> 通过前面的字符去重避免内存浪费

        """
        if not total_candidates:
            return []
        seen=set()  #用set进行去重
        unique=[]   #去重后的列表

        for doc in total_candidates:
            #两层re.sub正则清理数据
            clear_content = re.sub(r"\s+", " ", re.sub(r"^文档来源:[^#]*", "", doc.page_content)).strip()
            key=(doc.metadata['title'],clear_content[:100])  #标题和内容前100个字符，两个维度组合精确处理去重
            if key not in seen:
                seen.add(key)
                unique.append(doc)
        # print("去重后：",unique)
        return unique  #返回去重结果


    def _reranking(self,unique_candidates:List[Document],user_question) -> List[Document]:
        """
        重排：对去重后的所有的文档进行统一评分，取top2
        处理方法：
            fine_score来源有两种
            1.标题路径的文档可以直接使用，有精排分数   0.7
            2.向量路径的文档 没有精排分数，需要补算   0.3
        """
        if not unique_candidates:
            return []
        #计算每个文档内容相似度
        query_embeddings=self.chroma_vector.embedding_query(user_question)
        contents=[doc.page_content for doc in unique_candidates]
        content_embeddings=self.chroma_vector.embedding_documents(contents)
        content_sim=cosine_similarity([query_embeddings],content_embeddings).flatten() #内容余弦相似度得分

        #对每个后续文档计算最终分数
        score_doc=[]
        for i ,doc in enumerate(unique_candidates):
            if "fine_score" in doc.metadata:  #有精排分数
                fine_score=doc.metadata['fine_score']
            else:
                #处理方式与标题路径处理一致
                #计算标题语义相似度
                title=doc.metadata.get('title','')
                title_emb=self.chroma_vector.embedding_documents([title])
                title_sim=cosine_similarity([query_embeddings],title_emb).flatten()[0]
                #计算标题关键字匹配
                query_words=set(jieba.lcut(user_question))
                title_words=set(jieba.lcut(title))
                roughing=len(query_words&title_words)/len(query_words) if query_words else 0
                #精排
                fine_score=roughing*0.3 + float(title_sim)*0.7
                doc.metadata['fine_score']=fine_score

            final=fine_score*0.7+float(content_sim[i])*0.3  #最终得分规则与标题路径方式一致，精排0.7，内容余弦0.3
            score_doc.append((doc,final))
        sorted_docs=sorted(score_doc,key=lambda x:x[1],reverse=True)
        return [doc for doc,_ in sorted_docs[:2]]



if __name__=='__main__':
    service=RetrievalService()
    # query="开机没反应怎么办？"
    # query ="电脑蓝屏"
    query="联想手机K900常见问题？"
    print(f"查询的问题：{query}")
    result=service.retrieval(query)
    for i ,doc in enumerate(result,1):
        print('**'*20)
        print(f"------TOP{i}-------")
        print(f"文档标题:{doc.metadata['title']}")
        print(f"精排分数:{doc.metadata['fine_score']}")
        print(f"结果:{doc.page_content}")





