#加载文档并进行向量化处理的主流程类

from knowledge.services.ingestion.ingestion_processor import IngestionProcessor
from knowledge.repositories.file_repository import FileRepository
from knowledge.config.settings import settings
from tqdm import tqdm #进度条 自动显示进度和耗时
import time

if __name__ == '__main__':
    print("1.批量将文档存储到向量数据库中")
    file_repository = FileRepository()
    files_path=file_repository.list_files(settings.MD_FOLDER_PATH,extension=".md")
    print("2.扫描到指定目录下的文件数量为：",len(files_path))
    unique_files=file_repository.remove_duplicate_files(files_path)
    print("3.去除重复文件后，文件数量为：",len(unique_files))
    print("4.开始处理文件...")
    ingestion_processor = IngestionProcessor()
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
            finally:
                pbar.set_postfix({"success":success,"fail":fail})

    end_time = time.time()
    total_time = end_time - start_time
    print("5.处理完成，成功处理：",success," 失败处理：",fail," 总耗时：",total_time,"秒")