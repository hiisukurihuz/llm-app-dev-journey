from pydantic_settings import BaseSettings
import os


class Settings(BaseSettings):
    API_KEY: str = os.environ.get("API_KEY")
    BASE_URL: str = os.environ.get("BASE_URL")
    LLM_MODEL: str = os.environ.get("LLM_MODEL")
    LLM_API_KEY: str = os.environ.get("LLM_API_KEY")
    LLM_BASE_URL: str = os.environ.get("LLM_BASE_URL")
    _current_dir = os.path.dirname(os.path.abspath(__file__))
    # knowledge路径
    _project_root = os.path.dirname(_current_dir)

    VECTOR_STORE_PATH: str = os.path.join(_project_root, "chroma_kb")
    # HuggingFace 配置
    # HuggingFace 配置
    HF_ENDPOINT: str = os.environ.get("HF_ENDPOINT", "https://huggingface.co")
    HF_HUB_OFFLINE: str = "1"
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

    class Config:
        env_file = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
        extra = "ignore"


settings = Settings()

# httpx 解析 NO_PROXY 时会把带方括号的 IPv6（如 [::1]）拼成非法 URLPattern "all://*[::1]"，
# 任何 httpx 客户端在构造阶段就抛 InvalidURL: Invalid port: ':1]'，报错完全看不出和代理有关。
# 启动时剔除方括号写法，保留 ::1 这种裸 IPv6 即可。
os.environ.setdefault("NO_PROXY", os.environ.get("no_proxy", ""))
_no_proxy_raw = os.environ.get("NO_PROXY", "")
if _no_proxy_raw:
    _no_proxy_items = [item.strip() for item in _no_proxy_raw.split(",") if item.strip()]
    _no_proxy_cleaned = [
        item for item in _no_proxy_items
        if not (item.startswith("[") and item.endswith("]"))
    ]
    if len(_no_proxy_cleaned) != len(_no_proxy_items):
        os.environ["NO_PROXY"] = ",".join(_no_proxy_cleaned)
        os.environ.pop("no_proxy", None)  # 大小写两份会互相覆盖，统一用大写

# 把 HuggingFace 配置同步到 os.environ，让 huggingface_hub / sentence_transformers /
# transformers 等第三方库（它们从 os.environ 读，不会读 pydantic 的 settings 对象）
# 也能读到。使用 setdefault：若系统 shell 已显式设过，则不覆盖。

os.environ.setdefault("HF_ENDPOINT", settings.HF_ENDPOINT)
os.environ.setdefault("HF_HUB_OFFLINE", settings.HF_HUB_OFFLINE)

# Chroma 底层用 sqlite 落盘：目录不存在、路径被环境变量改成相对路径或带引号时，
# 会直接抛 (code: 14) unable to open database file，且不告诉你实际用的是哪个路径。
# 统一收敛成绝对路径并提前建目录，cli / api / retrieval 三个入口共用这一份。
_vec_path = os.path.expanduser(settings.VECTOR_STORE_PATH.strip().strip('"').strip("'"))
if not os.path.isabs(_vec_path):
    _vec_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), _vec_path)
settings.VECTOR_STORE_PATH = os.path.normpath(_vec_path)
os.makedirs(settings.VECTOR_STORE_PATH, exist_ok=True)