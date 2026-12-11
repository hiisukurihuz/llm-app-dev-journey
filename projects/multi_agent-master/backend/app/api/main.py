# 本项目的入口文件
# 本模块负责:
# 1.FastAPI的应用实例
# 2.配置跨域(CORS)中间件
# 3.注册路由 把URL路径映射到对应的处理函数
# 4.启动web服务
# 5.管理应用生命周期  启动链接MCP  关闭时清理断开

# 跨域的原因：
# 端口不同无法直接访问，以及调用其他工具/子agent MCP服务
#     前端和后端运行在不同的域名或端口上时，浏览器会阻止前端页面访问后端API，这是由于浏览器的同源策略（Same-Origin Policy）导致的。
#     同源策略要求前端页面和后端API必须同源，即协议、域名和端口都相同。(同源:协议+域名+端口    本项目 前端后端运行在不同端口上，所以会跨域)
#     为了解决这个问题，后端需要配置CORS中间件，允许前端域名访问。
#       CORS中间件会检查请求的Origin头，如果Origin头在允许的域名列表中，则返回允许跨域的响应头。
#       请求 --> 响应处理 ：前端发起请求，浏览器自动添加Origin头 Origin:http://localhost:5173
#       后端接收到请求CORSMiddleware 中间件拦截并检查Origin是否在白名单中
#       后端返回响应 --> 前端接收到响应，浏览器根据跨域请求头决定是否运行响应数据
#  如果运行 后端在响应头上 贴上通行证
#  通行证：Access-Control-Allow-Origin:*  表示允许所有域名访问
#        Access_Control_Allow_Methods:*  标识允许所有方法
#        Access-Control-Allow-Headers:*  标识允许所有请求头
#        Access-Control-Allow-Credentials: true  标识允许发送Cookie
#  浏览器收到响应 -> 检查这些头 -> 匹配通过 ->前端代码才能拿到数据

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager # 异步上下文管理器 实现fastapi的生命周期管理
from app.api.routers import router
from  infrastructure.logging.logger import logger
from infrastructure.tools.mcp.mcp_manager import mcp_connect,mcp_cleanup

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    FastAPI应用的生命周期管理
    应用启动 执行MCP连接
    应用运行 正常处理请求
    应用关闭 执行MCP清理
    """
    #应用启动时
    logger.info("应用启动..开始建立MCP连接")
    try:
        await mcp_connect()
        logger.info("MCP连接建立成功")
    except Exception as e:
        logger.error(f"MCP连接建立失败:{str(e)}")

    yield  #分界点  之前是启动阶段 之后是关闭阶段   yield期间正常运行 处理所有HTTP请求

    logger.info("应用关闭..开始清理MCP连接")
    try:
        await mcp_cleanup()
        logger.info("MCP连接清理成功")
    except Exception as e:
        logger.error(f"MCP连接清理失败:{str(e)}")



def create_fast_api():
    """
    创建FastAPI应用实例并进行配置
    1.创建FastAPI应用实例
    2.配置跨域CORS中间件
    3.注册路由
    4.返回创建的FastAPI对象
    """
    #1.创建FastAPI应用实例
    app = FastAPI(title="ITS API",lifespan=lifespan)
    #2.配置跨域CORS中间件
    #CORSMiddleware的工作流程
    #1.每个请求进来时，中间件都会检查Origin字段(浏览器自带 标识请求来源)
    #2.如果Origin在allow_origins白名单中,则允许请求,否则拒绝请求
    #3.每个响应出去时，中间件会添加一些跨域请求头(通行证)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 允许所有域名访问
        allow_methods=["*"],  # 允许所有方法(GET,POST,PUT,DELETE)..
        allow_headers=["*"],  # 允许所有请求头(例如自定义请求头,也可以是Content-type:application/json)
        allow_credentials=True,  # 允许发送Cookie
    )
    app.include_router(router=router)
    return app

if __name__ == "__main__":
    print("1.准备启动web容器")
    try:
        uvicorn.run(app=create_fast_api(), host="0.0.0.0", port=8000)
        logger.info(f"2.启动web容器成功")
    except Exception as e:
        logger.error(f"2.启动web容器失败:{str(e)}")






