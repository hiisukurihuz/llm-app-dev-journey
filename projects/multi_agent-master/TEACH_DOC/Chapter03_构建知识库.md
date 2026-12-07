# ITS 智能客服系统 —— 知识库构建实战



**主题**: 从零构建企业级 RAG 知识库 - 核心原理与入库实战  

**时长**: 1-2 天  

**讲师**：张鹏

**版本**：v2.0 



## 1、任务目标

**1.1 理论知识：**

1. 理解 **RAG (检索增强生成)** 的核心概念
2. 掌握 **向量数据库 (Vector Database)** 的工作原理
3. 了解 **HuggingFace Embedding 模型**的离线部署方案



**1.2 动手实战**: 基于 Python + LangChain + ChromaDB + HuggingFace 搭建一套完整的知识库入库系统。

1. 导入知识库平台前端项目
2. 搭建本地知识库问答系统的整体基础架构
3. 接入FastAPI Web 框架和Python中的异步编程
4. 开发批量入库脚本,完成私域知识到知识库的编码




## 2、核心概念扫盲 

### 2.1 RAG相关概念

#### 1. 什么是 RAG？

大模型 (LLM) 就像一个"博学的博士",但他有两个缺点：

1. **知识时效性问题**: 他的知识只更新到训练结束的那一天（比如 2023 年）。

2. **幻觉问题**: 不知道的事他可能会一本正经的胡说八道。

**RAG (Retrieval-Augmented Generation)** 就是给这位博士配了一个"图书馆" (知识库)。当你有问题时：

1. 先去图书馆查阅相关资料 (Retrieval)。

2. 把资料和问题一起交给博士。

3. 博士结合资料回答问题 (Generation)。



#### 2. 机器如何理解文字？

电脑不认识中文"苹果",它只认识数字。

**Embedding (向量化)** 就是把一段文字变成一组数字（向量）。

*  `"苹果"` -> `[0.1, 0.8, -0.5, ...]`

*  `"香蕉"` -> `[0.2, 0.7, -0.4, ...]` (离苹果很近)

*  `"卡车"` -> `[0.9, -0.1, 0.8, ...]` (离苹果很远)



####  3. 什么是向量数据库？

顾名思义就是存储文本的向量值，和传统的数据库比如MySQL有什么区别？传统的 MySQL 数据库通过关键词匹配 (如 `WHERE content LIKE '%苹果%'`)。

**向量数据库 (ChromaDB)** 通过**相似度计算** (计算向量之间的距离) 来找答案。即使你搜"红富士",也能找到"苹果",因为它们在向量空间里靠得很近。



### 2.2 FastAPI概念

#### 1. 什么是 FastAPI？

想象你要开一家"智能客服接待站",用户通过网页或 App 发送问题（比如上传文件、提问）,你的程序需要**快速响应**并返回结果。

**FastAPI** 就是一个帮你搭建这个"接待站"的工具。它是一个用 Python 写的现代 Web 框架,专门用来**创建 API 接口**（也就是程序对外服务的"窗口"）。

它的两大优点特别适合 AI 项目：

1. **快**：性能接近底层 C 语言写的框架,能扛住大量请求。
2. **自动文档**：写完接口,自动生成可视化测试页面（Swagger UI）,不用额外写文档。

简单说：**FastAPI = 你程序的"前台接待员"**,负责接收请求、调用内部逻辑、返回答案。



#### 2. 为什么要用 FastAPI？

在我们的知识库项目中,有两个关键操作需要对外提供服务：

- **上传文件** → 供用户把私域知识手册发给系统
- **提问查询** → 供用户找到相关问题比如"蓝屏怎么办？"



#### 3. FastAPI如何使用？

FastAPI 让我们用几行代码就能定义这些"服务窗口"：

```python
@app.post("/upload")          # 定义一个"上传"窗口
async def upload_file(...):   # 当有人访问 /upload,就执行这个函数
    ...                       # 处理文件并存入知识库
```

不过一般要结合uvicorn web服务器使用伪代码如下：

```python
import  os
import uvicorn
from fastapi import FastAPI

app = FastAPI(
    title="Fast API",
    version="1.0.0",
    description="Fast API",
)

@app.post("/upload")          # 定义一个"上传"窗口
async def upload_file(...):   # 当有人访问 /upload,就执行这个函数
    ...                       # 处理文件并存入知识库

def start_server():
    """启动服务器"""
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8001"))

    uvicorn.run(
        "api.main:app",
        host=host,
        port=port
    )

if __name__ == "__main__":
    start_server()

```



这样启动服务后就可以在前端直接访问,而且,启动服务后,打开浏览器访问 `http://localhost:8001/docs`,就能看到一个**自带测试功能的网页**,直接上传文件、查看结果——这对开发和调试都很友好！**FastAPI 就是帮你把 Python 函数变成一个别人能调用的网址接口**。



### 2.3 异步编程概念

#### 1. 什么是异步编程？

想象你在一家咖啡店点单：

- **同步方式（传统）**：你点一杯咖啡,店员必须等这杯做完、递给你之后,才能接待下一位顾客。如果做咖啡要 5 分钟,后面的人都得干等着。
- **异步方式（现代）**：你点完单,店员立刻接下一位的订单,同时咖啡机在后台自动煮你的咖啡。谁都不用干等,效率翻倍！

**Python 的异步编程（async/await）** 就是这种"不干等"的工作模式。它允许程序在**等待慢操作**（比如读文件、调用网络 API）时,先去处理其他任务,等结果 ready 了再回来继续。简单说：**异步 = 让程序"边等边干别的事",避免卡住**。



#### 2. 为什么要用异步？

在我们的知识库项目中,以下操作都很"慢"

- **上传大文件** → 要从网络读取数据
- **调用 Embedding 模型** → 要发 HTTP 请求到远程服务器（可能几百毫秒）
- **写入向量数据库** → 要把数据持久化到硬盘

而 FastAPI 默认支持异步,配合 `async` / `await`,就能让服务**同时处理多个请求**,用户体验更流畅。



#### 3. 异步如何使用？



普通接口中,我们这样写异步函数：

- 使用 `async def` 定义异步函数
- 使用 `await` 等待异步操作
- 使用 `asyncio.run()` 运行主异步函数

```python
import asyncio

# 定义一个异步函数
async def say_hello():
    print("Hello")
    await asyncio.sleep(1)  # 模拟异步操作
    print("World")

# 运行异步函数
async def main():
    await say_hello()  # 等待异步函数完成

# 启动事件循环
if __name__ == "__main__":
    asyncio.run(main())   # ← 这里是同步世界的入口点 是同步世界通往异步世界的桥梁


```

异步的核心在于`await`时的"让出控制权",让CPU在等待I/O时可以去处理其他任务,从而实现并发。



**注意**：

- 要使 `await` 工作,它必须位于支持这种异步机制的函数内。因此,只需使用 `async def` 声明它,而不是 `def`
- **`await` 只能在 `async def` 定义的函数内部使用,而 `async def` 函数返回的是协程对象,需要被"驱动"执行。这就产生了一个启动问题：第一个异步函数由谁来调用？**



如果使用异步运行时环境 **FastAPI**,就不需要担心这一点,框架自动处理事件循环,你只需写 `async def` 路径函数

```python
from fastapi import FastAPI
app = FastAPI()
@app.get("/")
async def hello():  # ← FastAPI 负责驱动这个异步函数
    return {"Hello": "World"}
```

- `async def`：表示这是一个"可以暂停"的函数
- `await`：表示"这里要等一下",但**不是整个程序卡住**,而是让出控制权给其他任务



### 2.4 LangChain的概念

#### 1. 什么是 LangChain？

想象你要组装一台"AI问答机器人",需要完成一连串复杂操作：
 读取用户上传的 PDF → 把内容切成小段 → 转成向量 → 存进数据库 → 用户提问时再找回来 → 交给大模型生成答案……

如果每一步都自己写代码,就像**徒手造汽车**：要懂轮胎、引擎、电路、座椅……太难了！

**LangChain** 就是这个领域的"乐高积木套装"。它是一个专为大模型应用开发设计的 Python 工具包,把常见任务（读文件、切文本、调模型、连数据库等）都封装成了**简单易用的模块**,你只需要像拼积木一样组合它们。简单说：**LangChain = 开发 AI 应用的"瑞士军刀"**,让你专注业务逻辑,不用重复造轮子。



#### 2. 为什么要用 LangChain？

在我们的知识库项目中,LangChain 帮我们轻松实现了三大核心能力：

- **加载文档**：用 `TextLoader`  一行代码读取 TXT。
- **智能切分**：用 `RecursiveCharacterTextSplitter` 自动按段落、句子切块,保留上下文。
- **对接向量库**：用 `Chroma.from_documents()` 一键把文本存入 ChromaDB,并自动完成向量化。
- **调用大模型** 用llm.invoke(query) 一行代码直接调用大模型,并获取模型返回结果。

如果没有 LangChain,光是处理不同格式的文件、调用 Embedding 接口、管理数据库连接,调用大模型就要写上百行底层代码。





#### 3. LangChain 怎么用？

```python
! pip install  load_dotenv
! pip install  langchain_chroma
! pip install langchain_openai
! pip install langchain
```



```python
#  1.加载环境配置信息
from dotenv import load_dotenv
import os
# 2.加载配置文件
load_dotenv()

# sk-3fNNVrOHy9YbLm87IQZdCe9VZDI9rA5CcCRfe9Nw2w9yyEAT
# https://api.openai-proxy.org/v1
os.environ["OPENAI_API_KEY"] = os.getenv("OPENAI_API_KEY")
os.environ["OPENAI_API_BASE"] = os.getenv("OPENAI_API_BASE")


# ==============================
# 第一步：构建知识库（入库）
# ==============================
from langchain_classic.text_splitter import RecursiveCharacterTextSplitter
from langchain_classic.document_loaders import TextLoader
from langchain_chroma import Chroma
from langchain_openai import OpenAIEmbeddings

# 1. 加载本地知识文件（例如 IT 故障处理指南）
loader = TextLoader("./asset/repair_guide.md", encoding="utf-8")
docs = loader.load()

# 2. 将长文本切分为小块（便于精准检索）
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=500,
    chunk_overlap=0
)
chunks = text_splitter.split_documents(docs)

# 3. 向量化并存入 Chroma 向量数据库（自动持久化到磁盘）
vector_store = Chroma.from_documents(
    documents=chunks,
    embedding=OpenAIEmbeddings(),
    persist_directory="./chroma"
)
print("✅ 知识库构建完成,已保存到 ./chroma")


# ==============================
# 第二步：基于知识库进行问答（RAG）
# ==============================
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

# 4. 重新加载已保存的向量库（模拟服务重启后仍可使用）
reloaded_vector_store = Chroma(
    persist_directory="./chroma",
    embedding_function=OpenAIEmbeddings()
)

# 5. 用户提问
question = "如何使用U盘安装Windows 7操作系统？"

# 6. 检索与问题最相关的 2 个知识片段
retriever = reloaded_vector_store.as_retriever(search_kwargs={"k": 2})
relevant_docs = retriever.invoke(question)

# 7. 将检索结果拼接为上下文
context_text = "\n\n".join([doc.page_content for doc in relevant_docs])

# 8. 构造带上下文的提示词（Prompt）
prompt_template = ChatPromptTemplate.from_messages([
    ("system", "你是一个IT技术支持专家,请严格根据以下资料回答问题。如果资料中没有相关信息,请回答"我不知道"。"),
    ("user", "资料：{context}\n\n问题：{question}")
])
prompt = prompt_template.format(context=context_text, question=question)

# 9. 调用大模型生成答案（核心：使用 invoke）
llm = ChatOpenAI(model_name="gpt-4")
answer = llm.invoke(prompt)

# 10. 输出最终回答
print("\n❓ 问题：", question)
print("📚 检索到的相关资料：\n", context_text)
print("\n🤖 回答：", answer.content)
```



## 3、项目环境与结构 

### 3.1准备项目环境

3.1 创建一个新的文件项目目录名为its_project/backend/knowledge,这是 ITS 系统的"大脑皮层"。

3.2 创建一个新的文件项目目录名为its_project/front,这是 ITS 系统的"知识库平台前端"。

3.3 将前端项目knowlege_platform_ui复制到its_project/front下。

3.4 在knowledge目录下创建.venv虚拟环境（名字任意）,并激活。该步骤用命令或者pycharm开发工具都可以。

3.5 在knowlege_platform_ui项目的终端中安装并启动前端项目

```shell
npm  install 
npm run dev 
```

3.6 访问http://localhost:3000/knowledge,页面效果如下图

![](images/4、知识库平台前端效果.png)



### 3.2 知识库项目结构搭建

打开 Pycharm工具,找到 `backend/knowledge`：

实际项目目录结构如下：

```python
knowledge/   这是 ITS 系统的"大脑皮层"。
├── api/              # 表现层 （对外交互窗口）
│   ├── __init__.py   
│   └── main.py       #	FastAPI 应用入口,启动 Web 服务

├── cli/              # 命令行工具
│   ├── __init__.py   
│   └── upload_cli.py #   批量上传 Markdown 文件到向量库

├── services/         #	业务逻辑层 （真正干活的）
│   ├── __init__.py   
│   └── ingestion/    
│       ├── __init__.py  
│       └── ingestion_processor.py  #  文档摄入处理器：加载→切片→向量化→存储

├── repositories/     #	数据访问层 (对数据管理)
│   ├── __init__.py   
│   ├── file_repository.py 		#	封装本地文件读写操作,统一处理文件 I/O
│   └── vector_store_repository.py #	封装 ChromaDB 向量数据库操作,提供向量存储等接口

├── utils/            # 工具相关
│   ├── __init__.py				
│   ├── markdown_utils.py           #	MD元数据提取工具
│   └── text_utils.py			    #	提供文本清洗工具函数

├── config/           # 配置相关
│   ├── __init__.py 			
│   └── settings.py 	#	集中管理运行时配置（如模型名称、API 密钥等）

├── data/             # 数据存储
│   ├── crawl/        # MD文件存放目录(教学时直接提供1000条MD文件)
│   └── tmp/          # 临时文件目录

├── chroma_kb/        # 向量数据库持久化目录

├── .env  						# 存储环境变量
├── requirements.txt			# 列出所有 Python 依赖,确保环境一致性
└── README.md					# 项目简介、快速启动指南与开发规范。
```

**说明：**整体采用分层架构设计,便于开发、测试与维护。

####  [config](..\backend\knowledge\config) .settings文件

```python
from pydantic_settings import BaseSettings
import os

class Settings(BaseSettings):
    API_KEY: str = os.environ.get("API_KEY")
    BASE_URL: str = os.environ.get("BASE_URL")
    LLM_MODEL: str = os.environ.get("LLM_MODEL")
    LLM_API_KEY: str = os.environ.get("LLM_API_KEY")
    LLM_BASE_URL: str = os.environ.get("LLM_BASE_URL")
    _current_dir = os.path.dirname(os.path.abspath(__file__))
    # knowledge
    _project_root = os.path.dirname(_current_dir)
    
    VECTOR_STORE_PATH: str = os.path.join(_project_root, "chroma_kb")
    
    # 文档存储目录(直接提供MD文件)
    CRAWL_OUTPUT_DIR: str = os.path.join(_project_root, "data", "crawl")
    MD_FOLDER_PATH: str = CRAWL_OUTPUT_DIR  # 默认从crawl目录读取
    TMP_MD_FOLDER_PATH: str = os.path.join(_project_root, "data", "tmp")
    
    # Text splitting configuration
    CHUNK_SIZE: int = 3000
    CHUNK_OVERLAP: int = 200
    
    # Retrieval configuration
    TOP_ROUGH: int = 50
    TOP_FINAL: int = 5

    # Pydantic 会自动:
    # 1. 读取 F:\its_multi_agent\backend\knowledge\.env 文件
    # 2. 将 .env 中的变量映射到 Settings 类的属性
    # 3. 忽略 .env 中未定义的变量(extra="ignore")
    class Config:
        env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
        extra = "ignore"

settings = Settings()

```

####  [utils](..\backend\knowledge\utils) . [text_utils.py](..\backend\knowledge\utils\text_utils.py) 

```python
import re


class TextUtils:
    @staticmethod
    def clean_filename(filename: str) -> str:
        """清洗文件名中的非法字符"""
        if not filename:
            return "untitled"
        illegal_chars = r'[\\/:*?"<>|]'
        return re.sub(illegal_chars, '-', filename)
```



### 环境准备

```shell
# 1. 进入 knowledge 目录
cd F:\its_multi_agent\backend\knowledge

# 2. 创建虚拟环境（如果 .venv 还不存在的话）
python -m venv .venv

# 3. 激活虚拟环境
.\.venv\Scripts\Activate.ps1

# 4. 安装依赖
pip install -r requirements.txt
# 4. 检查依赖是否成功
pip list
```



### 3.3 关键技术栈

**LangChain**: 开发大模型应用的瑞士军刀。

**ChromaDB**: 轻量级、开源的向量数据库 (无需安装服务器,本地运行)。

**FastAPI**: 现代、快速的 Python Web 框架。

**HuggingFace sentence-transformers**: 本地嵌入模型,支持离线运行 (paraphrase-multilingual-MiniLM-L12-v2)。

**jieba**: 中文分词库,RAG 中处理中文切词和关键词提取。



## 4、构建知识库流水线 

构建知识库的过程,就像**做一道好菜**,需要经过五个关键步骤：

1. **采购（Upload）**：获取原始数据源,如同挑选新鲜食材。
2. **清洗（Clean）**：对数据进行结构化整理,转换为标准 Markdown 格式,去除杂质、保留精华。
3. **备菜（Loading & Splitting）**：将 Markdown 文件加载为文档对象,并按语义合理切分为小块（Chunks）,便于后续处理。
4. **烹饪（Embedding）**：通过大模型将文本"烹制"为高维向量,赋予其语义理解能力。
5. **装盘（Indexing）**：将向量存入向量数据库（如 ChromaDB）,完成知识的高效组织与就绪,随时上桌服务。



### 4.1 获取原始数据源以及清洗

#### 1. 目标

**教学说明**: 本章节不涉及爬虫和数据清洗。会直接提供1000条预处理好的MD文件,存放在 `data/crawl/` 目录。学生只需关注RAG核心流程:加载→切片→向量化→检索。

**模块位置**: `cli/upload_cli.py`、`services/ingestion/ingestion_processor.py`、`repositories/file_repository.py`



#### 2. 需求分析

1.知识来自哪里？

- 来源：**教师预准备的1000条MD文件**
  存放位置：`backend/knowledge/data/crawl/`
- 内容类型：电脑故障解答、系统安装指南、软件使用说明等
- 特点：每条知识都是标准化的Markdown格式,包含标题、问题、解决方案等
-  这些内容是**真实、权威、可直接使用**的,适合作为我们的知识来源



2.我们怎么"抓"数据？

**不需要抓取!** 教学时直接将1000条MD文件放入 `data/crawl/` 目录即可。



3.要不要持久化到本地文件？

**已经是本地文件了!**

- **为什么？**

  避免重复请求（节省时间、减少服务器压力）

  即使原网站关闭,我们仍有备份

  后续步骤（切分、向量化）都需要读取这些文件

- **保存在哪？**

  默认保存在本地文件夹：

  ```reStructuredText
  ./data/crawl/
  ├── 0001-如何安装Win7.md
  ├── 0002-电脑蓝屏怎么办.md
  └── ... (共1000条)
  ```

- **文件命名规则**：
   `{编号}-{标题}.md`,方便查找和管理。

  这里拼接标题作为文件名很重要,后面可以在检索的时候,优化检索结果的质量,提高文档的召回率。

###  向量嵌入类编写: [repositories](..\backend\knowledge\repositories). [vector_store_repository.py](..\backend\knowledge\repositories\vector_store_repository.py) 类编写 ：

#### 

```shell
（保证稳定性,采用离线嵌入大模型 paraphrase-multilingual-MiniLM-L12-v2）
# 学生端: 解压到自己的缓存目录
C:\Users\<学生>\.cache\huggingface\hub\
```



```python
from typing import List
import os
import logging

from langchain_chroma import Chroma
from config.settings import settings
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

logging.basicConfig(level=logging.INFO)
# 屏蔽 httpx 的 HTTP 请求日志（首次下载模型时仍会正常下载，只是不打印请求详情）
logging.getLogger('httpx').setLevel(logging.WARNING)
logger=logging.getLogger(__name__)

class VectorStoreRepository:
    """
     作用：对向量数据库做场景读写

    """

    def __init__(self):
        """
        创建向量数据库实例
        创建嵌入模型的实例
        向量数据库能力: 1.存储向量数据 2.搜索能力(向量数据库检索器)
        """
        # 使用 HuggingFace 嵌入模型
        # 首次运行会自动从镜像下载并缓存到系统目录
        # 后续运行直接使用缓存,无需重复下载
        self.embedding = HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",  # 轻量级句子嵌入模型(约80MB)
            model_kwargs={'device': 'cpu'}  # 使用 CPU 运行(如有 GPU 可改为 'cuda')
        )

        self.vector_database = Chroma(
            persist_directory=settings.VECTOR_STORE_PATH,
            collection_name="its-knowledge",
            embedding_function=self.embedding
        )


    def  add_documents(self,documents:list,batch_size:int=16)->int:
        """
        将切分之后的文档块保存到向量数据库中

        Args:
            documents: 切分之后的文档  块
            batch_size: 分批保存文档块的批次大小

        Returns:
            int:成功添加到向量数据库中文档块的数量(服务前端展示)

        """

        # 1. 获取到文档块的总数量
        total_documents_chunks=len(documents)

        # 2. 分批次保存
        # 场景：documents:[1,2,3,4,5] batch_size:2 遍历3次 第一次取到[1,2]  第二次取到[3,4]    第三次取到[5]
        documents_chunks_added=0
        try:
            for i in range(0,total_documents_chunks,batch_size):
                bath=documents[i:batch_size+i]
                
                # 调试：打印批次信息
                logger.info(f"正在处理第 {i//batch_size + 1} 批次，包含 {len(bath)} 个文档块")
                
                # 验证每个文档块的内容
                for idx, doc in enumerate(bath):
                    if not isinstance(doc.page_content, str):
                        logger.error(f"文档块 {idx} 的内容类型错误: {type(doc.page_content)}")
                        raise ValueError(f"文档块内容必须是字符串，当前类型: {type(doc.page_content)}")
                    if not doc.page_content.strip():
                        logger.warning(f"文档块 {idx} 的内容为空，跳过")
                        continue
                    # 检查是否包含特殊字符
                    if '<' in doc.page_content or '>' in doc.page_content or '[' in doc.page_content or ']' in doc.page_content:
                        logger.warning(f"文档块 {idx} 仍包含特殊字符，内容预览: {doc.page_content[:100]}")
                
                self.vector_database.add_documents(bath)
                documents_chunks_added=documents_chunks_added+len(bath)
                logger.info(f"成功将文档块:{documents_chunks_added}/{total_documents_chunks}保存到向量数据库...")
            return documents_chunks_added
        except Exception as e:
            logger.error(f"文档块列表保存到向量数据库失败: {str(e)}")
            raise e



    def embedding_query(self,text:str)->List[float]:
        """
        对单个字符串进行向量化
         text 输入文本字符串
        """
        return self.embedding.embed_query(text)

    def embedding_documents(self,text:List[str])->List[List[float]]:
        """
        对字符串列表进行向量化
         text 输入文本字符串列表知识库
        """
        return self.embedding.embed_documents(text)

    def search_similarity_search(self,user_question:str,top_k:int=5)->List[tuple[Document,float]]:
        """
        相似性检索带文档分数
        分数 chroma向量数据库返回的是L2距离得分,分值越小越相似
        所以可以拿1-距离得分
        """
        return self.vector_database.similarity_search_with_score(user_question,top_k)







```

### 文档摄入类编写( [services](..\backend\knowledge\services) . [ingestion](..\backend\knowledge\services\ingestion). [ingestion_processor.py](..\backend\knowledge\services\ingestion\ingestion_processor.py) )：

```python
import os.path
import re
from wsgiref.validate import validator

from config.settings import settings

from repositories.vector_store_repository import VectorStoreRepository
from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import  RecursiveCharacterTextSplitter
from langchain_community.vectorstores.utils import filter_complex_metadata
from utils.markdown_utils import MarkdownUtils
import  logging
logging.basicConfig(level=logging.INFO)
logger=logging.getLogger(__name__)

class IngestionProcessor:
    """
    文档摄入类：（摄入：加载、切分、存储）
    """

    def __init__(self):

        self.vector_store = VectorStoreRepository()
        self.document_spliter=RecursiveCharacterTextSplitter(
            chunk_size=1500,  # 长文档内容分块的阈值（略大一些。永远考虑语义优先）
            chunk_overlap=200,# 给一定重合度
            separators=[
                "\n##",
                "\n**",
                "\n\n",
                "\n",
                " ",
                ""
            ]
        )

    def ingest_file(self, md_path: str) -> int:
        """
        文档完整操作
        包含阶段：文件的加载->文档的切割->文档的存储
        Args:
            md_path:文件的路径

        Returns:
          int: 保存成功的文档数
        """

        # 1. 根据文件的路径加载得到文档列表
        # a. 定义文档加载器（1.非结构化的文档加载器【MarkDownLoader】 2.文本加载器TextLoader:通用 保留md的语法标记）
        try:
            text_loader = TextLoader(file_path=md_path,encoding="utf-8")
            # b. 加载文件返回文档列表(TextLoader返回的文档列表中有且只有一个文档对象)
            documents = text_loader.load()
        except Exception as e:
            logger.error(f"文件：{md_path}没有加载到,原因:{str(e)}")
            raise Exception(f"文件：{md_path}没有加载到,原因:{str(e)}")

        for doc in documents:
            doc.metadata['title'] = MarkdownUtils.extract_title(md_path)
        final_document_chunks=[]
        for doc in documents:
            if len(doc.page_content)<3000:  # 评估一下小文件的内容长度（获取一个平均值）
                # a.不用切分
                final_document_chunks.append(doc)
            else:
                documents_chunks_list = self.document_spliter.split_documents([doc])
                # b:没每个文档块的page_content注入标题（作为块的背景）
                # page_content:来源:联想手机K900常见问题汇总 问题1：如何插拔SIM卡 K900采用Micro-Sim卡
                for  document_chunk in documents_chunks_list:

                    # 1.获取每一个文档块的标题
                    md_path=document_chunk.metadata['source']

                    title=os.path.basename(md_path)

                    # 2.拼接到每一个文档块的page_content上
                    document_chunk.page_content=f"文档来源:{title}\n{document_chunk.page_content}"
                    
                    # 简单的空白字符规范化
                    document_chunk.page_content = re.sub(r'\s+', ' ', document_chunk.page_content)
                    document_chunk.page_content = document_chunk.page_content.strip()
                    
                    # 跳过空内容
                    if not document_chunk.page_content:
                        logger.warning(f"跳过空内容的文档块: {document_chunk.metadata}")
                        continue
                    
                final_document_chunks.extend(documents_chunks_list)


        #  3.切分后文档块的元数据校验(过滤不被向量数据库支持的元数据清除掉)
        clean_documents_chunks=filter_complex_metadata(final_document_chunks)

        #  4. 无效性检查（校验page_content的是否合法（不能为空））
        valid_documents_chunks=[document for document in  clean_documents_chunks if document.page_content.strip()]

        if not valid_documents_chunks:
            logger.error("切分后的文档块没有任何的内容")
            return 0

        # 5 .存储文档块到向量数据库
        total_documents_chunks=self.vector_store.add_documents(valid_documents_chunks)


        # 6 .返回保存成功的文档块数
        return total_documents_chunks


if __name__ == '__main__':
    # text_loader = TextLoader(file_path="C:\\Users\\Administrator\\Desktop\\0004-开机之后无任何反应怎么办？.md",encoding="utf-8")
    # # b. 加载文件返回文档列表(TextLoader返回的文档列表中有且只有一个文档对象)
    # documents = text_loader.load()
    # for doc  in documents:
    #     print(doc.page_content)

    # from langchain_community.document_loaders import UnstructuredMarkdownLoader

    # loader = UnstructuredMarkdownLoader(
    #     "C:\\Users\\Administrator\\Desktop\\0004-开机之后无任何反应怎么办？.md",
    #     mode="single",
    #     strategy="fast",
    # )
    # docs = loader.load()
    # print(docs[0].metadata)
    # print(docs[0].page_content)

    # ingest_processor=IngestionProcessor()

    # ingest_processor.ingest_file("F:\\its_multi_agent\\backend\\knowledge\\data\\crawl\\0430-联想手机K900常见问题汇总.md")
    # ingest_processor.ingest_file("C:\\Users\\Administrator\\Desktop\\0188-手机、平板上的画面能无线传输到电视上播放吗？.md")
    ingest_processor = IngestionProcessor()
    crawl_dir = settings.CRAWL_OUTPUT_DIR
    md_files = [f for f in os.listdir(crawl_dir) if f.endswith('.md')]
    total = len(md_files)
    for idx, filename in enumerate(md_files, 1):
        md_path = os.path.join(crawl_dir, filename)
        logger.info(f"[{idx}/{total}] 正在摄入: {filename}")
        try:
            ingest_processor.ingest_file(md_path)
        except Exception as e:
            logger.error(f"摄入失败: {filename}, 原因: {e}")
    logger.info(f"全部完成，共处理 {total} 个文件")







```



### 4.2 加载md数据并切分

#### 1. 目标

把已保存的本地 Markdown 文件读入内存,并按语义合理切分成小块（chunks）,为后续向量化和检索做准备。

**模块位置**: `cli/upload_cli.py`、`services/ingestion/ingestion_processor.py`



#### 2. 需求分析

1.**如何获取到 Markdown 文件**？

- 通常有两种方式获取待处理的 `.md` 文件：

1.1 批量本地加载（离线模式）

- 教师预先准备好1000条 `.md` 文件
- 存储于 `./data/crawl/` 目录下,如 `0001-如何安装Win7.md`
- 适用于初始化知识库或定期全量更新

1.2 用户上传（在线模式)

- 通过管理平台前端调用 `/upload` 接口上传任意 `.md` 文件
- 后端临时保存后交由 `IngestionProcessor` 处理
- 适用于私有知识补充（如内部运维手册、项目 FAQ）

无论来源如何,所有文件最终都经过**统一的加载 → 切分 → 向量化**流程,保证处理逻辑一致性。



**2.为什么需要"切分"？**

- 大模型有**上下文长度限制**（例如最多处理 4096 个 token）。
- 如果一篇知识文档很长（如上万字的安装指南）,直接作为整体：
  - 可能超出模型输入上限 → 报错或强制截断
  - 在检索时,整篇内容与问题的相关性被稀释 → 降低召回准确率

但**我们的知识库文档普遍较短**（多为 1000~3000 字的故障解答）,若强行按小 chunk（如 500 字）切分,反而会导致：

- 单个知识点被割裂
- 向量表示碎片化,影响语义完整性

因此,**切分策略需适配数据特点**,因为获取到的知识库文档内容比较短,中字符数都不会很多,直接将一个文档作为一个 chunk单位,这样就可以避免碎片化导致的语义丢失,进行向量检索时,整篇 embedding 也更准确。



**3.我们怎么切分？**

使用 LangChain 提供的智能文本切分器 `RecursiveCharacterTextSplitter`,**调整参数以适应短文档场景**

- **`chunk_size = 3000`**（约 1500 中文字符）
   覆盖绝大多数知识条目（实测平均长度 < 1000 字）,**让整篇文档作为一个 chunk**
- **`chunk_overlap = 200`**
   仅在极少数超长文档中启用重叠,避免关键信息断裂
- **按 `\n\n`、标题、列表等语义边界优先切分**
   确保即使分割,也保持段落完整

>  **策略总结**：
>  **能不切就不切,必须切时按语义切**。
>  这样既避免碎片化,又保留扩展性——未来若引入长手册,无需修改架构即可兼容。



#### 3. 实现流程

当执行批量入库命令（如 `python -m cli.upload_cli`）时,系统按以下步骤完成文档加载、切分与入库：

1. **扫描指定目录**

   - 调用 `FileRepository.list_files(settings.MD_FOLDER_PATH, extension='.md')`
   - 从 `data/crawl/` 目录读取所有 `.md` 文件路径
   - 返回文件列表,如 `['data/crawl/0001-如何安装Win7.md', ...]`

2. **去重处理**

   - 调用 `FileRepository.remove_duplicate_files(file_paths)`
   - 基于MD5哈希值检测重复文件
   - 返回唯一文件列表,避免重复入库

3. **逐个文件处理**

   - 遍历文件列表,对每个文件调用 `IngestionProcessor.ingest_file(md_path)`
   - 显示进度条(tqdm),实时统计成功/失败数量

4. **加载文档内容**

   - 调用 `TextLoader(file_path, encoding="utf-8")` 读取文件
   - 即使内容含 HTML 标签或 Markdown 语法,也能以纯文本形式正确加载
   - 若加载失败（如编码错误、文件损坏）,抛出异常并记录日志

5. **智能切分文档**

   - 使用`RecursiveCharacterTextSplitter`对文档进行语义分割
     - `chunk_size = CHUNK_SIZE`（建议设为 3000,适配短知识条目）
     - `chunk_overlap = CHUNK_OVERLAP`（如 200,防止关键信息被切断）
   - 目标：**短文档整篇保留,超长文档可以按段落边界合理切分**

6. **过滤无效块**

   - 调用 `filter_complex_metadata()` 移除嵌套过深或非 JSON 序列化的元数据
   - 剔除 `page_content` 为空或仅含空白字符的 chunk,确保入库质量

7. **持久化到向量数据库**

   - 调用 `VectorStoreRepository.add_documents()`
   - 使用 `HuggingFaceEmbeddings` 对每个 chunk 向量化
   - 通过 `Chroma` 批量写入（默认 batch_size=16）至持久化目录（如 `./chroma_kb`）
   - 返回成功入库的 chunk 数量

   

#### 4. 代码实现

##### `cli/upload_cli.py`模块代码如下：

```python
from repositories.file_repository import FileRepository
from services.ingestion.ingestion_processor import IngestionProcessor
from config.settings import settings

from tqdm import tqdm
import  time


def  main():

    print("1.批量将文档存储到向量数据库...")

    file_repository=FileRepository()

    # 从 data/crawl 目录读取MD文件
    files_path=file_repository.list_files(settings.MD_FOLDER_PATH, extension='.md')
    print(f"2.扫描到指定目录下的文件数:{len(files_path)}")

    unique_files_path=file_repository.remove_duplicate_files(files_path)
    print(f"3.扫描到指定目录下的唯一的文件数:{len(unique_files_path)}")

    ingestion_processor=IngestionProcessor()
    success=0
    fail=0


    start_time=time.time()
    with tqdm(unique_files_path,desc="知识库上传进度统计") as pbar:  # 包装器思想
        for unique_file_path in pbar:
            try:
                ingestion_processor.ingest_file(unique_file_path)
                success += 1
            except Exception as e:
                fail += 1
            finally:
                pbar.set_postfix({"success": success, "fail": fail})

    end_time = time.time()

    total_time=end_time-start_time

    print(f"4.最终入库成功的结果:成功:{success}--->失败:{fail}")
    print(f"5. 最终入库成功的耗时:{total_time:.2f}s")



if __name__ == '__main__':
    main()
```

##### `services/ingestion/ingestion_processor.py`模块代码如下：

```python
import os
import logging
from typing import List

from langchain_community.document_loaders import TextLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_community.vectorstores.utils import filter_complex_metadata
from langchain_core.documents import Document

from repositories.vector_store_repository import VectorStoreRepository
from config.settings import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class IngestionProcessor:
    """
    文档摄入处理器
    职责：加载文档 → 智能切片 → 过滤 → 向量化 → 存储
    """

    def __init__(self):
        self.vector_store = VectorStoreRepository()
        
        # 配置文本切分器
        self.document_spliter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,      # 3000
            chunk_overlap=settings.CHUNK_OVERLAP, # 200
            separators=["\n##", "\n**", "\n\n", "\n", " ", ""]
        )

    def ingest_file(self, md_path: str) -> int:
        """
        处理单个MD文件并入库
        
        Args:
            md_path: Markdown文件路径
            
        Returns:
            int: 成功入库的文档块数量
        """
        try:
            logger.info(f"[Ingest] 开始处理文件: {os.path.basename(md_path)}")
            
            # 1. 加载文档
            text_loader = TextLoader(file_path=md_path, encoding="utf-8")
            documents = text_loader.load()
            
            if not documents:
                logger.warning(f"[Ingest] 文件内容为空: {md_path}")
                return 0
            
            # 2. 动态切片策略
            final_document_chunks = []
            for doc in documents:
                if len(doc.page_content) < 3000:
                    # 短文档直接保留
                    final_document_chunks.append(doc)
                else:
                    # 长文档进行切片
                    documents_chunks_list = self.document_spliter.split_documents([doc])
                    
                    # 为每个切片注入标题上下文
                    for document_chunk in documents_chunks_list:
                        title = os.path.basename(document_chunk.metadata['source'])
                        document_chunk.page_content = f"文档来源:{title}\n{document_chunk.page_content}"
                    
                    final_document_chunks.extend(documents_chunks_list)
            
            # 3. 过滤无效数据
            clean_documents_chunks = filter_complex_metadata(final_document_chunks)
            valid_documents_chunks = [doc for doc in clean_documents_chunks if doc.page_content.strip()]
            
            if not valid_documents_chunks:
                logger.warning(f"[Ingest] 过滤后无有效内容: {md_path}")
                return 0
            
            # 4. 向量化并存储
            total_documents_chunks = self.vector_store.add_documents(valid_documents_chunks)
            
            logger.info(f"[Ingest] 文件入库成功: {os.path.basename(md_path)}, 切片数: {total_documents_chunks}")
            return total_documents_chunks
            
        except Exception as e:
            logger.error(f"[Ingest Error] 文件处理失败: {md_path}, 错误: {str(e)}")
            raise e
```

##### `repositories/vector_store_repository.py`模块代码如下：

```python
from typing import List
import os
import logging

from langchain_chroma import Chroma
from config.settings import settings
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

logging.basicConfig(level=logging.INFO)
# 屏蔽 httpx 的 HTTP 请求日志（首次下载模型时仍会正常下载，只是不打印请求详情）
logging.getLogger('httpx').setLevel(logging.WARNING)
logger=logging.getLogger(__name__)

class VectorStoreRepository:
    """
     作用：对向量数据库做场景读写

    """

    def __init__(self):
        """
        创建向量数据库实例
        创建嵌入模型的实例
        向量数据库能力: 1.存储向量数据 2.搜索能力(向量数据库检索器)
        """
        # 使用 HuggingFace 嵌入模型
        # 首次运行会自动从镜像下载并缓存到系统目录
        # 后续运行直接使用缓存,无需重复下载
        self.embedding = HuggingFaceEmbeddings(
            model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",  # 轻量级句子嵌入模型(约80MB)
            model_kwargs={'device': 'cpu'}  # 使用 CPU 运行(如有 GPU 可改为 'cuda')
        )

        self.vector_database = Chroma(
            persist_directory=settings.VECTOR_STORE_PATH,
            collection_name="its-knowledge",
            embedding_function=self.embedding
        )


    def  add_documents(self,documents:list,batch_size:int=16)->int:
        """
        将切分之后的文档块保存到向量数据库中

        Args:
            documents: 切分之后的文档块
            batch_size: 分批保存文档块的批次大小

        Returns:
            int:成功添加到向量数据库中文档块的数量(服务前端展示)

        """

        # 1. 获取到文档块的总数量
        total_documents_chunks=len(documents)

        # 2. 分批次保存
        # 场景：documents:[1,2,3,4,5] batch_size:2 遍历3次 第一次取到[1,2]  第二次取到[3,4]    第三次取到[5]
        documents_chunks_added=0
        try:
            for i in range(0,total_documents_chunks,batch_size):
                bath=documents[i:batch_size+i]
                
                # 调试：打印批次信息
                logger.info(f"正在处理第 {i//batch_size + 1} 批次，包含 {len(bath)} 个文档块")
                
                # 验证每个文档块的内容
                for idx, doc in enumerate(bath):
                    if not isinstance(doc.page_content, str):
                        logger.error(f"文档块 {idx} 的内容类型错误: {type(doc.page_content)}")
                        raise ValueError(f"文档块内容必须是字符串，当前类型: {type(doc.page_content)}")
                    if not doc.page_content.strip():
                        logger.warning(f"文档块 {idx} 的内容为空，跳过")
                        continue
                    # 检查是否包含特殊字符
                    if '<' in doc.page_content or '>' in doc.page_content or '[' in doc.page_content or ']' in doc.page_content:
                        logger.warning(f"文档块 {idx} 仍包含特殊字符，内容预览: {doc.page_content[:100]}")
                
                self.vector_database.add_documents(bath)
                documents_chunks_added=documents_chunks_added+len(bath)
                logger.info(f"成功将文档块:{documents_chunks_added}/{total_documents_chunks}保存到向量数据库...")
            return documents_chunks_added
        except Exception as e:
            logger.error(f"文档块列表保存到向量数据库失败: {str(e)}")
            raise e



    def embedding_query(self,text:str)->List[float]:
        """
        对单个字符串进行向量化
         text 输入文本字符串
        """
        return self.embedding.embed_query(text)

    def embedding_documents(self,text:List[str])->List[List[float]]:
        """
        对字符串列表进行向量化
         text 输入文本字符串列表知识库
        """
        return self.embedding.embed_documents(text)

    def search_similarity_search(self,user_question:str,top_k:int=5)->List[tuple[Document,float]]:
        """
        相似性检索带文档分数
        分数 chroma向量数据库返回的是L2距离得分,分值越小越相似
        所以可以拿1-距离得分
        """
        return self.vector_database.similarity_search_with_score(user_question,top_k)
```



### 4.3 向量化存储与向量库管理

#### 1. 目标

将切分后的知识文本块（chunks）转换为高维向量,并持久化存储到本地向量数据库（ChromaDB）,为后续语义检索提供高效、准确的底层支持。



**模块位置**: `repositories/vector_store_repository.py`



#### 2. 需求分析

1. **为什么需要向量化？**
   - 传统关键词检索（如 Elasticsearch）无法理解语义,例如"电脑开不了机"和"设备无法启动"会被视为不相关。
   - 向量嵌入（Embedding）能将文本映射到语义空间,使**语义相近的问题和知识自动靠近**,大幅提升召回质量。
2. **为什么选择 ChromaDB？**
   - 轻量级、纯 Python 实现,无需独立服务
   - 支持本地持久化（`persist_directory`）,适合单机部署
   - 与 LangChain 深度集成,API 简洁易用
   - 支持元数据过滤、批量插入等生产级功能
3. **如何保证向量一致性与可维护性？**
   - 使用统一的 Embedding 模型（`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`）
   - 所有 chunk 使用**相同模型、相同参数**生成向量
   - 向量库存储路径固定（如 `./chroma_kb`）,便于备份与迁移
   - 支持增量添加,不影响已有数据
4. **是否支持更换 Embedding 服务商？**
   - 是。通过 `.env` 配置 `HF_HUB_OFFLINE=1` 启用离线模式
   - 当前使用 HuggingFace 本地模型,无需联网
   - 未来切换仅需修改 `model_name`,无需改动业务代码



#### 3. 实现流程

当 `IngestionProcessor` 完成文档切分后,调用 `VectorStoreRepository` 将 chunks 存入向量库,具体步骤如下：

1. **初始化向量库实例**
   - 在 `VectorStoreRepository.__init__()` 中创建 `Chroma` 实例
   - 指定持久化目录（`settings.VECTOR_STORE_PATH`）和集合名（`its-knowledge`）
   - 加载或新建本地向量数据库,支持断电恢复
2. **加载 Embedding 模型**
   - 使用 `HuggingFaceEmbeddings` 初始化嵌入器
   - 模型名称：`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
   - 首次运行会自动下载模型(约80MB),后续直接使用本地缓存
3. **批量向量化与入库**
   - 调用 `add_documents(documents)` 方法
   - 内部自动对每个 chunk 的 `page_content` 调用 embedding 模型
   - 按 `batch_size=16` 分批插入,避免内存溢出
4. **自动持久化**
   - Chroma 在每次写入后自动保存到磁盘（无需手动 `persist()`）
   - 下次启动时直接加载已有向量,实现"一次入库,长期可用"
5. **返回入库统计**
   - 返回成功写入的 chunk 数量,用于前端反馈或日志监控

该设计实现了 **"文本 → 向量 → 持久化检索库"** 的闭环,是 RAG 系统中连接"知识"与"查询"的核心桥梁。



#### 4. 代码实现

已在上一节展示,详见 `repositories/vector_store_repository.py`。

## 5. 使用FASTAPI来管理路由.

#### 5.1编写api.main类

```python
"""

创建FastAPI实例 并且管理所有的路由

"""
from dotenv import load_dotenv

# 🔧 加载 .env 文件(启用离线模式)
load_dotenv()

import logging
logging.basicConfig(level=logging.INFO)
logger=logging.getLogger(__name__)
# 屏蔽 HuggingFace 相关库的详细日志
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
logging.getLogger("huggingface_hub").setLevel(logging.WARNING)

import  uvicorn
from fastapi import FastAPI
from api.routers import router
def  create_fast_api()->FastAPI:


    # 1. 创建FastApi实例
    app=FastAPI(title="Knowledge API")


    # 2. 注册各种路由
    app.include_router(router=router)

    # 3.返回创建的FastAPI
    return app



if __name__ == '__main__':
    print("1.准备启动Web服务器")
    try:
        uvicorn.run(app=create_fast_api(),host="127.0.0.1",port=8001)
        logger.info("2.启动Web服务器成功...")
    except KeyboardInterrupt as e:
        logger.error(f"2.启动Web服务器失败: {str(e)}")



```

#### 5.2编写api.router代码

```python
import os.path
import logging
import shutil

import aiofiles

from config.settings import settings


logging.basicConfig(level=logging.DEBUG)
logger=logging.getLogger(__name__)
from fastapi import APIRouter,UploadFile,File,HTTPException
from fastapi.concurrency import run_in_threadpool
from services.ingestion.ingestion_processor import IngestionProcessor
from  schemas.schema import UploadResponse,QueryResponse,QueryRequest
from services.retrieval_service import RetrievalService
from services.ingestion.query_service import QueryService
import  tempfile
# 1.创建APIRouter
router=APIRouter()
# 2. 创建应用的实例
ingestion_processor=IngestionProcessor()
# 3. 创建检索服务的实例
retrieval_service = RetrievalService()
# 4. 创建查询服务的实例
query_service = QueryService()

# IO(对文件读写) 执行SQL 网络请求 典型耗时任务
@router.post("/upload",response_model=UploadResponse,summary="处理知识库上传")
async def  upload_file(file: UploadFile=File(...)):
    # "0430-联想手机K900常见问题汇总.md"

    try:
        temp_md_dir = settings.TMP_MD_FOLDER_PATH
        file_suffix=os.path.splitext( file.filename)[1]
        tmp_md_path=os.path.join(temp_md_dir,file.filename)

        if not os.path.exists(temp_md_dir):
            os.makedirs(temp_md_dir, exist_ok=True)# 创建临时目录
        # 1. 处理临时文件
        async with aiofiles.tempfile.NamedTemporaryFile(delete=False,suffix=file_suffix) as temp_file:

            # a. 读取上传文件的内容 # 对象（异步协程）缓冲区【1M】空间
            while content:=await file.read(1024*1024):
                # b. 将读取到上传文件的内容写入到临时文件
                await temp_file.write(content)

            # c. 获取临时文件的路径 # C:\Users\Administrator\AppData\Local\Temp\tmpe1puxhk7
            temp_file_path=temp_file.name
        shutil.move(temp_file_path,tmp_md_path)
        # 2. 磁盘写入完成,入库操作  # TODO(去重)
        chunks_added= await run_in_threadpool(ingestion_processor.ingest_file,tmp_md_path)
        print(f"临时文件路径:{tmp_md_path}")

        # 3.构建文件上传的响应对象类
        return UploadResponse(
            status="success",
            message="文档上传知识库成功",
            file_name=file.filename,
            chunks_added=chunks_added
        )

    except Exception as e:
            raise HTTPException(status_code=500,detail=f"文件上传到知识库失败:{str(e)}")

    finally:
        # 4. 清空临时文件路径(磁盘空间不足)
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)
            logger.info(f"临时文件:{temp_file_path}已删除...")


@router.post("/query", summary="查询知识库", response_model=QueryResponse)
async def query_knowledge(request: QueryRequest):
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")

    try:
        print("查询问题:", request.question)
        docs = retrieval_service.retrieval(request.question)
        answer = query_service.generate_answer(request.question, docs)
        print("生成的答案:", answer)
        return QueryResponse(question=request.question, answer=answer)
    except Exception as e:
        print(f"查询出错: {e}")
        raise HTTPException(status_code=500, detail=str(e))

```

#### 5.3编写 [schemas](..\backend\knowledge\schemas). [schema.py](..\backend\knowledge\schemas\schema.py) 

```python
from pydantic import BaseModel


class UploadResponse(BaseModel):
    """
     文件上传的响应数据模型
    """
    status:str  # 响应状态
    message:str # 响应的消息内容
    file_name:str # 上传的文件名
    chunks_added:int # 上传文档切分之后的文档块数量


class QueryResponse(BaseModel):
    """
     查询的响应数据模型
    """
    question:str # 用户问题
    answer:str # 模型回答

class QueryRequest(BaseModel):
    """
     查询的请求数据模型
    """
    question:str # 用户问题



```



## 6、测试

### 1. 启动服务

确保虚拟环境已激活,在 `backend/knowledge` 目录下运行：

```powershell
cd backend/knowledge

.\.venv\Scripts\Activate.ps1

python -m api.main
```

看到 `Uvicorn running on http://127.0.0.1:8001` 表示启动成功。



### 2. 批量入库

在 `backend/knowledge` 目录下运行：

```powershell
cd backend/knowledge

.\.venv\Scripts\Activate.ps1

python -m cli.upload_cli
```

你会看到类似如下的输出：

```
1.批量将文档存储到向量数据库...
2.扫描到指定目录下的文件数:1000
3.扫描到指定目录下的唯一的文件数:1000
知识库上传进度统计: 100%|██████████| 1000/1000 [05:23<00:00, 3.09it/s, success=998, fail=2]
4.最终入库成功的结果:成功:998--->失败:2
5. 最终入库成功的耗时:323.45s
```



### 3. 结果观察

1. 查看接口返回结果,应显示 `status: success` 和 `新增切片` 数量。

2. 观察项目目录 `backend/knowledge/chroma_kb`,你会发现多了一个 `chroma.sqlite3` 文件和 `collections` 文件夹。这就是我们的向量数据库！

3. 检查向量数据库大小,正常情况下应该在 500MB-1GB 之间(取决于文档数量和长度)。



## 7、常见问题

### 7.1 HuggingFace模型下载失败

**问题**: 首次运行时无法下载模型,报错 `ConnectionError` 或 `Timeout`。

**解决方案**:

1. 检查 `.env` 文件中是否设置了 `HF_HUB_OFFLINE=1`
2. 如果在国内,可以临时设置镜像源:
   ```bash
   export HF_ENDPOINT=https://hf-mirror.com
   ```
3. 手动下载模型到缓存目录:
   ```bash
   huggingface-cli download sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2
   ```



### 7.2 入库速度慢

**问题**: 处理1000条文档需要很长时间。

**解决方案**:

1. 检查是否启用了GPU加速(如果有GPU):
   ```python
   self.embedding = HuggingFaceEmbeddings(
       model_name="...",
       model_kwargs={'device': 'cuda'}  # 改为GPU
   )
   ```
2. 增加 `batch_size` 参数(默认16,可以尝试32或64)
3. 减少 `CHUNK_SIZE`(如果文档很长,可以考虑减小切片)



### 7.3 向量数据库占用空间过大

**问题**: `chroma_kb` 目录占用超过2GB空间。

**解决方案**:

1. 检查是否有重复入库,运行前清空 `chroma_kb` 目录
2. 减少 `TOP_ROUGH` 和 `TOP_FINAL` 参数(检索时使用的候选数量)
3. 考虑使用更轻量的Embedding模型



### 7.4 中文检索效果不佳

**问题**: 搜索中文问题时,召回结果不准确。

**解决方案**:

1. 确认使用的是 `paraphrase-multilingual-MiniLM-L12-v2`(支持多语言)
2. 在切片时注入标题上下文(已在代码中实现)
3. 调整 `CHUNK_SIZE` 和 `CHUNK_OVERLAP` 参数
4. 考虑使用专门的中文Embedding模型(如 `text2vec-base-chinese`)



## 8、总结

本章我们完成了知识库的构建全流程:

1. ✅ 理解了RAG的核心概念和工作原理
2. ✅ 掌握了向量数据库的基本原理
3. ✅ 学习了如何使用LangChain + ChromaDB + HuggingFace构建知识库
4. ✅ 实现了批量文档入库脚本
5. ✅ 完成了向量化存储和检索测试

下一章我们将学习如何基于构建好的知识库,实现智能问答功能。
