# 08 · 多模态

> 状态：🚧 进行中（已完成图像审核、视频动作分析与原生 PDF 解析） ｜ 前置：07_langchain

## 这个模块解决什么问题

让大模型具备"看图、看视频、读复杂版面文档"的能力：覆盖 Base64 Data URI 图像审核、Files API 视频理解、以及面向复杂排版/图表的原生 PDF 解析，并与传统纯文本 RAG 抽取方案形成对比。

**★ 重点、踩坑与工程取舍主要写在对应脚本注释里**，本文档只做导航与验收总结。

## 知识点

- [x] 多模态大模型输入输出形态：URL / Base64 Data URI / `file_id`（Responses API）
- [x] 图像内容审核与视觉问答（VQA）：动态 MIME 识别、结构化 JSON 审核输出
- [x] 视频理解：Files API 上传轮询、流式事件解析（`reasoning_summary_text.delta` / `output_text.delta`）与云端文件清理
- [x] 原生多模态 PDF 解析：与 `pdfminer` 纯文本抽取方案在表格/图表还原和 Token 成本上的取舍
- [x] 多模态 RAG：图文联合向量化与跨模态「以文搜图」余弦相似度检索
- [ ] 语音识别（ASR）与语音合成（TTS）
- [ ] 文生图与提示词控制

## 目录

| 子目录 | 文件 | 覆盖 |
|---|---|---|
| `01_vision_qa/` | `image_content_audit.py` | 图像内容审核、MIME 自动推断与响应解析（支持 `--mock`） |
| `02_audio_video/` | `video_action_analysis.py` | 视频上传轮询超时控制与流式动作事件抽取 |
| `03_image_gen/` | — | 待补充：文生图 |
| `04_multimodal_rag/` | `pdf_multimodal_parse.py` | 原生 PDF 章节/表格层级 JSON 抽取 |
| `04_multimodal_rag/` | `multimodal_embedding_rag.py` | 图文联合向量化与跨模态以文搜图检索（支持 `--mock`） |

## 怎么跑

```powershell
cd D:\PythonProject\llm-app-dev-journey

# 1) 离线校验视觉编码、解析与跨模态检索排序逻辑（无需 API 密钥）
python learning\08_multimodal\01_vision_qa\image_content_audit.py --mock
python learning\08_multimodal\04_multimodal_rag\multimodal_embedding_rag.py --mock

# 2) 在线多模态调用（需在仓库根 .env 配好 VOLC_API_KEY）
python learning\08_multimodal\01_vision_qa\image_content_audit.py
python learning\08_multimodal\01_vision_qa\image_content_audit.py --image path\to\image.jpg
python learning\08_multimodal\02_audio_video\video_action_analysis.py --file path\to\video.mp4
python learning\08_multimodal\04_multimodal_rag\pdf_multimodal_parse.py --file path\to\doc.pdf
python learning\08_multimodal\04_multimodal_rag\multimodal_embedding_rag.py
```

## 验收标准（能脱稿讲清）

1. 多模态模型直接读文档和"OCR + 文本模型"的差别在哪？什么场景必须用多模态模型？
2. 图片和视频送进多模态模型为什么会显著推高 Token 成本？工程上如何做分辨率压缩或关键帧抽帧？
3. 图像转 Base64 Data URI 时为什么必须匹配真实 MIME 类型？大文件为什么要走 Files API 先传后引用？
4. 多模态 RAG 里图片与跨模态内容如何变成可检索向量？

## 我的改造 / 踩坑

- **密钥隔离与代理隔离**：统一从 `common.config` 读取 `VOLC_API_KEY` 与 `ARK_BASE_URL`；初始化 `httpx.Client(trust_env=False, timeout=...)` 避免本地代理环境变量干扰与长时间阻塞。
- **文件与流式生命周期管理**：`upload_and_wait_file` 使用 `with open` 保证句柄释放，为 `processing` 状态增加最大等待超时与 `failed` 分支拦截，并在 `finally` 中清理远端 `file_id`。
- **大媒体文件不入库**：测试图片、视频与 PDF 均通过 `--image` / `--file` / `--url` 传入，不向 Git 仓库提交大体积二进制媒体素材。
