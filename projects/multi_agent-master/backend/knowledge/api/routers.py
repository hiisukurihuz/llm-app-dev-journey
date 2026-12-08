#创建FastAPI 路由实例 处理HTTP请求

import os
import threading  # [2026-12-08 修改] 惰性初始化的双重检查锁要用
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
# ==================== [2026-12-08 修改] 三个服务改为「第一次用到时才创建」 ====================
# 修改前是模块顶层的三行：
#     ingestion_processor = IngestionProcessor()
#     retrieval_service   = RetrievalService()
#     query_service       = QueryService()
# 问题：只要 import 本模块（uvicorn --reload 每次热重载、或起第二个进程）就会立刻
#       连 Chroma、加载本地 Embedding 模型，多进程时还会互抢 sqlite 写锁。
# 现在：import 本模块没有任何副作用，真正处理第一个请求时才初始化，且只初始化一次。
_init_lock = threading.Lock()
_services: dict = {}


def _get_service(name, factory):
    """按名字取单例；没有就创建。加锁 + 双重检查，保证并发首请求也只初始化一次。"""
    if name not in _services:
        with _init_lock:
            if name not in _services:
                _services[name] = factory()
    return _services[name]


def get_ingestion_processor():
    return _get_service("ingestion", IngestionProcessor)


def get_retrieval_service():
    return _get_service("retrieval", RetrievalService)


def get_query_service():
    return _get_service("query", QueryService)
# ==================== [2026-12-08 修改] 结束 ====================


@router.post("/upload",response_model=UploadResponse,summary="处理知识库上传")
async def upload_file(file: UploadFile = File(...)):
    # [2026-12-08 修改] 先给默认值：否则 try 里提前抛异常（比如磁盘满、目录建不出来）时，
    # finally 里的 temp_file_path 还没被赋值，会抛 UnboundLocalError 把真实报错盖掉。
    temp_file_path = None
    try:
        #1.获取上传的文件保存的路径 拼接完整
        temp_md_dir=settings.TMP_MD_FOLDER_PATH
        # [2026-12-08 修改] 只取文件名部分，防止客户端传 "../../xx" 这类路径穿越，把文件写到目录外
        file_name=os.path.basename(file.filename or "")
        if not file_name:
            raise HTTPException(status_code=400,detail="文件名不能为空")
        temp_md_path=os.path.join(temp_md_dir,file_name)
        if not os.path.exists(temp_md_dir):
            os.makedirs(temp_md_dir,exist_ok=True)  #若不存在临时目录，则先创建临时目录
        file_suffix=os.path.splitext(file_name)[1]    #取出文件名后缀

        #2.处理上传的文件，上传的文件默认保存临时目录   需要先读取写入后，再移动到指定目录
        #在磁盘上创建临时文件，保存上传的文件内容
        async with aiofiles.tempfile.NamedTemporaryFile(delete=False,suffix=file_suffix) as temp_file:  #delete=False处理完临时文件不删除
            while content:=await file.read(1024*1024): #每次读1M数据， 读到内容content就是TRUE
                await temp_file.write(content)  #内容写入临时文件
            temp_file_path=temp_file.name  #获取临时文件路径
        shutil.move(temp_file_path,temp_md_path) #移动文件到指定目录

        #3.将移动后的文件导入向量数据库
        #run_in_threadpool将同步函数转换为异步的   参数1 函数的地址  参数2 传参
        # [2026-12-08 修改] 把"取服务（可能加载模型）"也放进线程池执行，
        # 否则首次请求会在事件循环里同步加载 Embedding 模型，整个服务卡住几秒到几十秒。
        def _ingest(path: str) -> int:
            return get_ingestion_processor().ingest_file(path)

        chunks_added=await run_in_threadpool(_ingest,temp_md_path)
        return UploadResponse(
            status="success",
            message="文档上传成功",
            file_name=file_name,
            chunks_added=chunks_added,
        )


    except HTTPException:
        # [2026-12-08 修改] 上面主动抛的 4xx（文件名不合法等）原样返回，别被下面的 500 吞掉
        raise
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
        # [2026-12-08 修改] 改用惰性取服务；同时放进线程池，
        # 检索 + 调大模型都是同步阻塞调用，直接在这里跑会卡住整个事件循环。
        def _answer(question: str):
            docs = get_retrieval_service().retrieval(question)
            return get_query_service().generate_answer(question, docs)

        answer=await run_in_threadpool(_answer,request.question)
        print("查询答案:",answer)
        return QueryResponse(
            question=request.question,
            answer=answer,
        )

    except Exception as e:
        print(f"查询出错:{str(e)}")
        raise HTTPException(status_code=500,detail=f"查询出错:{str(e)}")





