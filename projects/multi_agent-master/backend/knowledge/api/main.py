#创建FastAPI实例，管理路由

import socket
import os
import logging

HOST = "0.0.0.0"
PORT = 8001

def is_port_in_use(host: str, port: int) -> bool:
    """端口已被监听则返回 True。用 connect 探测，避免 Windows 上 SO_REUSEADDR 抢绑定的坑"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(1)
        return s.connect_ex((host, port)) == 0

# [2026-12-08 修改] 这段注释以前写的是"必须在 import routers 之前，因为 routers 顶层就会打开向量库"。
# 现在 routers.py 已改成惰性初始化（见那边的 2026-12-08 标记），import 不再有任何副作用；
# 端口预检仍然有价值：同一台机器上起第二个服务时，两个进程会抢同一个 Chroma 库，直接把话说明白。
if __name__ == "__main__" and is_port_in_use("127.0.0.1", PORT):
    print(f"[拒绝启动] 端口 {PORT} 已被占用：已有服务在跑，请勿重复启动。")
    print("          若要重启，先结束旧的 python 进程（任务管理器 / Stop-Process）。")
    raise SystemExit(1)

from fastapi import FastAPI
from api.routers import router
import uvicorn

#1.创建FastAPI实例
def create_fast_api():

    app = FastAPI(title="Knowledge API")
    #2.注册路由
    app.include_router(router=router)
    #3.返回创建的FastAPI对象
    return app

if __name__ == "__main__":
    print("1.准备启动web容器")
    try:
        app = create_fast_api()
        from config.settings import settings
        store_path = settings.VECTOR_STORE_PATH
        print(f"2.向量库目录：{store_path}（存在={os.path.isdir(store_path)}）")
        uvicorn.run(app=app, host=HOST, port=PORT)
        logging.info("3.启动web容器成功")
    except Exception as e :
        logging.error(f"3.启动web容器失败：{e}")
