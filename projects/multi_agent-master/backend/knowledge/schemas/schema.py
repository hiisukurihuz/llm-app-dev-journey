from pydantic import BaseModel

class UploadResponse(BaseModel):
    """
    文件上传请求的响应实体类
    """
    status:str  #状态
    message:str #消息
    file_name:str #文件名
    chunks_added:int  #分块数量


class QueryResponse(BaseModel):
    """
    查询的响应实体类
    """
    question:str  #用户问题
    answer:str  #回答

class QueryRequest(BaseModel):
    """
    查询的请求实体类
    """
    question:str  #用户问题


