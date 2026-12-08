#创建FastAPI 路由实例 处理HTTP请求

import os
import aiofiles #帮助在磁盘上创建临时容器
import shutil #文件移动
import logging
from fastapi import APIRouter,File,UploadFile,HTTPException
from services.retrieval_service import RetrievalService
from services.ingestion.ingestion_processor import IngestionProcessor #文件摄入
from services.ingestion.query_service import QueryService
from schemas.schema import UploadResponse,QueryResponse,QueryRequest
from config.settings import settings
from fastapi.concurrency import run_in_threadpool #运行线程池，可将同步函数转换为异步的

#1.创建APIRouter
router = APIRouter()

#2.创建应用实例
ingestion_processor = IngestionProcessor()
retrieval_service = RetrievalService()
query_service = QueryService()
@router.post("/upload",response_model=UploadResponse,summary="处理知识库上传")
async def upload_file(file: UploadFile = File(...)):
    try:
        #1.获取上传的文件保存的路径 拼接完整
        temp_md_dir=settings.TMP_MD_FOLDER_PATH
        temp_md_path=os.path.join(temp_md_dir,file.filename)
        if not os.path.exists(temp_md_dir):
            os.makedirs(temp_md_dir,exist_ok=True)  #若不存在临时目录，则先创建临时目录
        file_suffix=os.path.splitext(file.filename)[1]    #取出文件名后缀

        #2.处理上传的文件，上传的文件默认保存临时目录   需要先读取写入后，再移动到指定目录
        #在磁盘上创建临时文件，保存上传的文件内容
        async with aiofiles.tempfile.NamedTemporaryFile(delete=False,suffix=file_suffix) as temp_file:  #delete=False处理完临时文件不删除
            while content:=await file.read(1024*1024): #每次读1M数据， 读到内容content就是TRUE
                await temp_file.write(content)  #内容写入临时文件
            temp_file_path=temp_file.name  #获取临时文件路径
        shutil.move(temp_file_path,temp_md_path) #移动文件到指定目录

        #3.将移动后的文件导入向量数据库
        #run_in_threadpool将同步函数转换为异步的   参数1 函数的地址  参数2 传参
        chunks_added=await run_in_threadpool(ingestion_processor.ingest_file,temp_md_path)
        return UploadResponse(
            status="success",
            message="文档上传成功",
            file_name=file.filename,
            chunks_added=chunks_added,
        )


    except Exception as e:
        raise HTTPException(status_code=500,detail=f"文件上传到知识库失败:{str(e)}")


    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
            logging.info(f"临时文件已删除:{temp_file_path}")


@router.post("/query",response_model=QueryResponse,summary="处理知识库查询")
async def query_knowledge(request: QueryRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400,detail="问题不能为空")
    try:
        print("查询问题:",request.question)
        docs=retrieval_service.retrieval(request.question)
        answer=query_service.generate_answer(request.question,docs)
        print("查询答案:",answer)
        return QueryResponse(
            question=request.question,
            answer=answer,
        )

    except Exception as e:
        print(f"查询出错:{str(e)}")
        raise HTTPException(status_code=500,detail=f"查询出错:{str(e)}")





