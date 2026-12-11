# 多智能体问答系统：Token 统计 + 问答缓存 功能总结与面试指南

> 整理日期：2026-12-11
> 项目：multi_agent-master（FastAPI + LangChain 多智能体 + Vue3 前端）
> 本次新增两大功能：① 每轮问答的 Token 消耗实时展示与持久化；② 重复/相似问题缓存命中，跳过大模型直接复用历史答案

---

## 一、功能一：前端实时显示 Token 消耗

### 1.1 实现链路（一条完整的数据流）

```
openai_client.py          orchestrator_agent.py           agent_service.py            前端 App.vue
stream_usage=True    →    on_chat_model_end 事件    →    kind=USAGE 实时透发    →    turnUsage 实时角标
(DeepSeek 返回用量)        累加 usage_total               FINISHED 包带最终值          消息脚注 + 历史回看
                           逐次 yield USAGE 事件          assistant 消息持久化 usage   usage.cached 兼容缓存轮
```

### 1.2 关键决策与理由

| 决策 | 理由 |
|---|---|
| 显式设置 `stream_usage=True` | langchain_openai 只对官方 OpenAI 地址自动开启该参数；DeepSeek 走流式时默认不返回 usage，不开启则 `usage_metadata` 恒为 None（实测验证过） |
| 在 `on_chat_model_end` 里统计，而不是 `on_chat_model_stream` | ① 流式下 usage 只随最后一个 chunk 返回；② `AIMessageChunk` 相加合并 usage 易出错；③ `on_chat_model_end` 每次模型调用只触发一次，天然无重复计数 |
| 不排除子 agent 的事件 | 子 agent 在工具函数里用 `ainvoke` 调用，其 LLM 事件会冒泡到外层 `astream_events` 流——正好让子 agent 的消耗自动计入总计（一次带工具调用的问答实测累计 5 次调用、20543 tokens，与预期一致） |
| FINISHED 包携带最终汇总值 | 前端以"后端最终值"为权威，覆盖流式过程中的累计值，避免边界误差 |
| usage 写入 assistant 消息持久化 | 历史会话回看也能显示消耗；旧数据无该字段，前端 `v-if` 空值保护，零兼容成本 |
| 兜底读 `response_metadata.token_usage` | 非流式调用时用量不在 `usage_metadata`，双路径保证兼容 |

### 1.3 踩过的坑

1. **变量名打错静默失效**：`usage_summary` 被写成 `userage_summary`。Python 动态变量特性下**不报错**——赋值给了新变量，原变量永远是 None，FINISHED 永远发全 0。教训：动态语言的拼写错误往往不是语法错误，而是逻辑黑洞。
2. **IDE 缓冲区 vs 磁盘**：在 Trae/VSCode 里编辑不保存（Ctrl+S），Agent 读文件、git diff 看到的都是磁盘旧内容。判断方法：标签页文件名旁的圆点 ●。本轮调试中两次因此误判"后端没改"。
3. **DeepSeek 上下文缓存**：`usage_metadata.input_token_details.cache_read` 是缓存命中量（不计费），展示"实际计费输入"时应显示 `input_tokens - cache_read`。

### 1.4 验证方法

- `py_compile` 语法层 → 真实接口冒烟（验证事件顺序 `USAGE → ANSWER`、累计结构含 `llm_calls`）→ 前端 vite transform 编译验证（1414 模块）

---

## 二、功能二：重复/相似问题缓存命中

### 2.1 设计原则：复用而非新建

**不新建任何存储**——`user_memories/{user_id}/{session_id}.json` 里已有完整的「用户问题 → AI 回答」对，缓存查询直接遍历 `session_service` 的内存缓存。正常对话越多，缓存自动"生长"，零维护成本。

### 2.2 三级匹配策略（核心算法）

```
① 精确匹配：NFKC 归一化（全半角统一/小写/去标点/压空白）后完全相等 → similarity=1.0
② 包含匹配：短问题完整出现在长问题中（"怎么重装系统" ⊂ "我电脑坏了怎么重装系统"）→ similarity=1.0
             但两侧长度都必须 ≥ MIN_CONTAIN_LEN=6
③ 相似匹配：difflib.SequenceMatcher(...).ratio() ≥ 0.85
```

| 决策 | 理由 |
|---|---|
| 不用 embedding/向量做语义相似 | embedding 本身要调一次模型、耗 tokens，与"省 tokens"的目标自相矛盾；SequenceMatcher 纯本地计算零消耗 |
| 为什么要"包含匹配"这一层 | SequenceMatcher 量的是**整体相似度**（2M/T），不是包含关系。"我电脑坏了，怎么重装系统"(12字) vs "怎么重装系统"(6字)：M=6，ratio=2×6/18≈0.667<0.85，命中不了。而"补个背景前缀再问"恰是真实场景最常见的变体 |
| 为什么必须 `MIN_CONTAIN_LEN=6` | 没有它，"怎么办"是"电脑蓝屏怎么办"的子串，问"手机进水了怎么办"会复用蓝屏答案且标着 similarity=1.0。**宁可漏匹配，不可错匹配**——错答案比多花 tokens 严重得多 |
| 复用请求里闲置的 `flag` 字段做绕过开关 | `flag=True` 走缓存；`flag=False` 强制走大模型。天气/股价类实时问题用这个兜底，不需要新增字段 |
| 坏答案过滤 `_ERROR_MARKS` | 历史回答含 `[Error]`/`处理失败`/`没有提取到有效答案` 的不复用，避免把错误答案缓存成"标准答案" |
| 缓存层整体 try/except 降级 | 缓存任何异常 → 当作未命中 → 走正常大模型流程。缓存是加速器，绝不能成为新的故障点 |
| 跨会话查找 | 遍历该用户全部历史会话，新建会话重复提问也能命中——这才是缓存价值所在 |

### 2.3 踩过的坑（都是手敲代码的经典错误）

1. **导入路径双错**：`from app.service.qa_service import ...`——`service` 应为 `services`（复数），`qa_service` 应为 `qa_cache_service`。后果：一运行就 ModuleNotFoundError，被外层 try 捕获后每次提问都返回"处理失败"。
2. **cashed/cached 混用**：cash=兑现现金，cached=缓存。`cashed_hit` 未定义 → NameError。
3. **包含匹配块插错位置**：插到了 `q_norm` 定义之前，首次迭代抛 `UnboundLocalError`，被 try 捕获后**静默降级为永不命中**（日志只有一行"缓存查询失败"，极易漏看）。
4. **新旧代码残留叠加**：加了包含匹配块后，旧版 `similarity = 1.0 if ... else ratio()` 残留在后面，**把包含匹配算出的 1.0 立刻覆盖掉**——症状是"核心场景永远差一点命中"。这是本轮最隐蔽的 bug：代码块物理相邻、逻辑互相覆盖，靠假数据单测（期望 1.0 实得 0.95）才定位。

### 2.4 验证方法（零 LLM 消耗的假数据单测）

直接向 `session_service._session_cache` 注入构造好的会话数据，调用 `find_cached_answer` 断言 6 个场景：包含命中、去标点精确命中、短词闸拦截（蓝屏 vs 进水）、不相干不命中、部分重叠不命中、反向包含命中。**测缓存逻辑不需要调大模型**——分层验证省时省钱。

---

## 三、环境与工程问题汇总（两天全部实战）

### 3.1 PowerShell 虚拟环境激活（实测矩阵）

| 执行策略 | 结果 | 说明 |
|---|---|---|
| Restricted（Windows 默认） | ❌ running scripts is disabled | 拦截一切 .ps1，用户最初报错 |
| RemoteSigned | ❌ not digitally signed | 本机仍被拦（可能有企业/杀软策略层） |
| **Bypass** | ✅ 放行 | `Set-ExecutionPolicy -Scope Process Bypass` 只影响当前窗口 |

**两个关键认知**：
- 激活必须用**点源**写法：`. .\.venv\Scripts\Activate.ps1`（开头"点+空格"= 在当前会话执行）。直接 `./xxx.ps1` 是子作用域执行，PATH 改动随脚本结束丢弃。
- **激活不是运行的前提**：`.\.venv\Scripts\python.exe xxx.py` 直接调 venv 解释器，等价于激活后运行，且完全绕开执行策略——启动服务的首选方式。
- 确认当前用的是哪个 python：`python -c "import sys; print(sys.executable)"`

### 3.2 Python 模块查找（sys.path）—— 两种运行方式的本质区别

| 运行方式 | sys.path[0] | 后果 |
|---|---|---|
| `python api\main.py`（脚本模式） | 脚本所在目录 `api\` | 找不到项目根的包 → ModuleNotFoundError |
| `python -m api.main`（模块模式） | **当前工作目录** | `api.routers`、`config.settings` 全能找到 |

- 本项目**混用两种导入风格**：`app.xxx`（需要 `backend\` 在路径）+ `infrastructure.xxx`/`config.xxx`（需要 `backend\app` 在路径）→ 启动 app 服务需要 `PYTHONPATH=".."` 补上级目录；knowledge 只需一层。
- 区分两个 import 错误：`No module named 'api'` = 当前目录不在路径（换 `-m` 或 PYTHONPATH）；`No module named 'app'` = 包的**父目录**不在路径（包名 = 文件夹名，找包要去父目录找）。
- `pip install -e .`（开发模式安装）会把项目注册进 site-packages 的 .pth，从此随处可导——`backend\app` 有 egg-info 残留但 venv 里没装，所以只能手动补路径。

### 3.3 其他

- **esbuild build 报 `remove temp: Access is denied`**：Windows 下临时文件清理被拦（杀软/权限），1414 模块 transform 已成功——与代码无关，`npm run dev` 不受影响。
- **双 venv 隔离的意义**：agent 服务（LangChain/FastAPI/MCP）与知识库服务（torch/Chroma/jieba）依赖互不相干甚至版本冲突，各自独立环境 + 各自 requirements.txt，互不污染。

---

## 四、面试知识点与答题技巧

### 4.1 按主题整理

**① SSE 流式响应（Server-Sent Events）**
- `media_type="text/event-stream"` + 消息格式 `data: {json}\n\n`（两个换行=一条消息结束）
- 前端 `response.body.getReader()` + `TextDecoder` 循环读、按行分割、缓冲区保留不完整行
- 与 WebSocket 的区别：SSE 单向（服务端→客户端）、基于 HTTP、自动重连，够用场景更轻量
- 本项目消息协议：`{status: STREAMING/FINISHED/ERROR, content: {kind: THINKING/ANSWER/PROCESS/USAGE, text}}`——**先设计协议再写两端**，前后端字段约定一致是联调不扯皮的前提

**② LangChain astream_events v2 事件模型**
- 树形事件：子 agent（agent-as-tool）内部 LLM 事件会**冒泡**到外层流——既是坑（答案重复拼接，本项目 FIX-3 的终态覆盖方案）也是机会（子 agent token 自动计入）
- 关键事件：`on_tool_start/end`、`on_chat_model_stream`（逐 token）、`on_chat_model_end`（带 usage_metadata）、`on_chain_end`（终态输出）
- 答题点：为什么取终态用 `on_chain_end` 覆盖式赋值而不是流式累加——父 run 最后结束，留下的就是根 run 的最终 AIMessage，天然只有一份

**③ LLM 应用成本优化（高频考题）**
回答框架：**省调用次数 + 省单次消耗 + 用便宜模型**三层
1. 缓存复用：精确/包含/相似三级匹配（本项目）、语义缓存（向量）、缓存绕过开关、坏答案过滤
2. 减少输入 tokens：历史裁剪、上下文压缩
3. 模型分层：简单任务用小模型（本项目 sub_llm 预留）
4. 计费常识：input/output 分开计价；prompt cache（DeepSeek cache_read）命中部分不计费
5. 可观测先行：先有 token 统计才能量化优化效果——**这也是先做功能一再做功能二的原因**

**④ Python 环境管理（每场面试必问）**
- venv = 项目级独立解释器副本 + 独立 site-packages；activate 只改当前窗口 PATH（前插 venv\Scripts）
- 为什么要虚拟环境：依赖隔离、版本冲突、可复现（requirements.txt）
- py 区分：`python script.py` vs `python -m package.module` 的 sys.path 差异（高频陷阱题）

**⑤ 文本相似度算法选型**
- `difflib.SequenceMatcher`：标准库零依赖，ratio=2M/T（M=匹配字符数，T=总长），量**整体相似**不量**包含**
- 短文本变体识别要点：归一化（NFKC 全半角/大小写/标点）先行；包含关系单独处理 + 最短长度闸
- 对比选项：编辑距离（Levenshtein）、Jaccard、TF-IDF/BM25、embedding 语义相似——按"准确率需求 vs 计算成本 vs 依赖"权衡

**⑥ 缓存设计通识（后端面试通用）**
- 缓存哪里来：复用现有数据 > 新建缓存表（本项目零存储新增）
- 三要素：命中率（三级匹配提高）、正确性（坏答案过滤+长度闸）、旁路（flag 开关）
- 失效策略：本项目按用户隔离、随会话自然增长；高频场景可加 TTL 或全局热点缓存（扩展方向）
- 降级容错：缓存层异常必须降级主流程，缓存永远不能成为新故障点

### 4.2 高频面试题预测（附答题要点）

**Q1：你的项目如何降低 LLM 调用成本？**
→ 按"可观测 → 缓存 → 分层"顺序讲：先做 token 实时统计（on_chat_model_end + stream_usage），再基于历史问答做三级匹配缓存（精确/包含/相似，SequenceMatcher 零依赖零消耗），命中时 0 次模型调用；实时类问题用 flag 旁路；后续可做历史裁剪与小模型分层。**用数字说话**：命中一次省一轮 2400+ tokens。

**Q2：流式输出是怎么实现的？**
→ 后端 FastAPI StreamingResponse + SSE 协议逐条 yield；LangChain astream_events v2 拿事件流；前端 getReader 循环 + 按 kind 分发渲染。强调"先反馈后处理"（先 yield 思考信号再做耗时任务）的体验设计。

**Q3：多智能体的 token 怎么统计？子 agent 的算不算？**
→ 事件流会冒泡，子 agent（ainvoke 嵌套）的 on_chat_model_end 也到外层，逐次累加 usage_metadata 即可，实测一次带工具调用的问答 5 次调用自动累计。注意必须 stream_usage=True，且别用 stream chunk 累加（只有末尾 chunk 带 usage 且 chunk 合并易错）。

**Q4：为什么缓存不用向量/embedding？**
→ 反问式反杀：embedding 本身就是一次模型调用、耗 tokens，与省成本目标矛盾；SequenceMatcher 标准库零消耗零依赖，配合归一化+包含匹配+阈值，中文短问句场景够用；如果将来要做跨表达方式的语义缓存（"电脑坏了"≈"机器挂了"），再引入本地小模型 embedding（如 bge），不调 API。

**Q5：调试一个"功能不生效但也不报错"的问题，你的方法论？**
→ 分层验证：语法（py_compile）→ 导入（python -c "import ..."）→ 单元功能（假数据直测函数，本项目的 6 场景单测）→ 集成链路（真实接口冒烟）。本次两个静默 bug（userage_summary 静默失效、旧代码块覆盖新结果）都是靠**假数据单测的期望值断言**抓到的，不靠猜。

### 4.3 一页速答卡（口头表述版）

- **30 秒项目介绍**：FastAPI + LangChain 多智能体问答系统——Orchestrator 调度技术专家/服务站导航两个子 agent，SSE 全链路流式输出；做了两项优化：基于 LangChain 事件流的 token 实时统计与持久化，以及基于历史问答的三级匹配缓存（命中即 0 模型调用），配合 DeepSeek 上下文缓存显著降低推理成本。
- **最得意的一个细节**：包含匹配的长度闸（MIN_CONTAIN_LEN=6）——一行判断同时解决了"补前缀提问命中不了"和"短词误匹配一切"两个对立问题。
- **最深刻的一次教训**：旧代码残留覆盖新逻辑（similarity 1.0 被重算覆盖）——改逻辑时务必删干净旧路径，并靠期望值断言的单元验证兜底，肉眼 review 看不出这种 bug。

---

## 五、改动文件清单

| 文件 | 改动 |
|---|---|
| `backend/app/infrastructure/ai/openai_client.py` | main_llm 加 `stream_usage=True` |
| `backend/app/multi_agent/orchestrator_agent.py` | 事件循环加 `on_chat_model_end` 分支，累计 usage 并 yield USAGE 事件 |
| `backend/app/services/agent_service.py` | USAGE 事件收集、FINISHED 包带 usage、持久化 usage；新增缓存命中分支（2.5 节） |
| `backend/app/services/qa_cache_service.py` | 新增：三级匹配缓存服务（归一化/坏答案过滤/find_cached_answer） |
| `front/agent_web_ui/src/App.vue` | turnUsage 状态、SSE USAGE 分支、FINISHED 回填、消息脚注与顶部角标、缓存命中文案 |
| `backend/app/user_memories/` | assistant 消息新增 usage 字段（自动，无需迁移） |
