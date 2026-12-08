#加载文档并进行向量化处理的主流程类

from knowledge.services.ingestion.ingestion_processor import IngestionProcessor
from knowledge.repositories.file_repository import FileRepository
from knowledge.config.settings import settings
from tqdm import tqdm #进度条 自动显示进度和耗时
import os
import time

if __name__ == '__main__':
    # 先报出实际落盘路径：Chroma 的 sqlite 报错不带路径，前置一步便于定位
    store_path = settings.VECTOR_STORE_PATH
    print("0.向量库目录：", store_path, " 可写：", os.access(store_path, os.W_OK))
    print("1.批量将文档存储到向量数据库中")
    file_repository = FileRepository()
    files_path=file_repository.list_files(settings.MD_FOLDER_PATH,extension=".md")
    print("2.扫描到指定目录下的文件数量为：",len(files_path))
    unique_files=file_repository.remove_duplicate_files(files_path)
    print("3.去除重复文件后，文件数量为：",len(unique_files))
    print("4.开始处理文件...")
    try:
        ingestion_processor = IngestionProcessor()
    except Exception as e:
        # 初始化不在循环内，异常不会被吞；把真实路径带出来，避免只看到底层 sqlite 报错
        raise RuntimeError(
            f"向量库初始化失败（路径：{store_path!r}）：{e}\n"
            "若仍是 code 14：多为该目录被其他 Python/app 进程占用，或路径不可写，先关掉占用进程再跑"
        ) from e
    success=0
    fail=0
    #tqdm 是在原有的文档列表中添加一个进度条功能  可以查看完成百分比/已用时/预计剩余时间
    start_time = time.time()
    with tqdm(unique_files,desc="知识库上传统计") as pbar:
        for unique_file in pbar:
            try:
                ingestion_processor.ingest_file(unique_file)
                success += 1  #成功处理
            except Exception as e:
                fail+=1
                print(f"入库失败：{os.path.basename(unique_file)} -> {type(e).__name__}: {e}")  # 失败留痕，别让异常被进度条吞掉
            finally:
                pbar.set_postfix({"success":success,"fail":fail})

    end_time = time.time()
    total_time = end_time - start_time
    print("5.处理完成，成功处理：",success," 失败处理：",fail," 总耗时：",total_time,"秒")