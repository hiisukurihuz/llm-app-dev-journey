# 04 · 大模型基础与工具调用

> 状态：✅ 已完成（精简重构版） ｜ 前置：01_python_core

## 这个模块解决什么问题

从"能在网页上用大模型"到"能在代码里稳定地驱动大模型"：理解缩放点积注意力直觉 → 规范化 API 调用与流式输出 → 约束可解析 JSON → 管理多轮上下文窗口 → 实现安全的 Function Calling（含外部 API 与只读 Text-to-SQL）。

**★ 重点、踩坑与工程取舍主要写在对应脚本注释里**，本文档只做导航与验收总结。

## 知识点

- [x] Attention 数学直觉：`Q @ K.T`、除以 `sqrt(d_k)` 防止 Softmax 饱和、数值稳定 Softmax、因果掩码
- [x] 统一客户端接入：`common.llm.deepseek_client()`（`.env` 密钥隔离与 `fail-fast` 检查）
- [x] `messages` 角色职责（system / user / assistant / tool）、`temperature`、`max_tokens` 与流式输出（TTFT）
- [x] 结构化输出：`response_format={"type": "json_object"}` + one-shot 示例 + 代码侧 Schema 校验
- [x] 多轮对话无状态本质与滑动窗口上下文裁剪（`trim_history` 保留 `system` + 最近 N 轮）
- [x] Function Calling 四步闭环：工具声明 → 解析 `tool_calls` → 本地执行 → 回传 `role="tool"`
- [x] 多工具协同：工具注册表 `TOOL_REGISTRY`、最大轮次防护与 `--mock` 离线工具模式
- [x] Text-to-SQL 安全边界：只读白名单校验 + SQLite `set_authorizer` 引擎级拦截

## 目录

| 子目录 | 文件 | 覆盖 |
|---|---|---|
| `00_attention_intuition/` | `scaled_dot_product_attention.py` | 点积/余弦相似度、`sqrt(d_k)` 缩放方差实验、因果掩码 |
| `01_hello_llm/` | `01_quick_start.py` | 非流式问答（`usage`/`finish_reason`）与流式 SSE 输出 |
| `01_hello_llm/` | `02_json_output.py` | JSON Mode + one-shot + 字段解析校验 |
| `01_hello_llm/` | `03_multi_turn_chat.py` | 多轮上下文透传、字典归一化与滑动窗口裁剪 |
| `02_function_calling/` | `01_single_tool_math.py` | 单工具求和闭环与 `max_rounds` 防死循环 |
| `02_function_calling/` | `02_multi_tool_travel.py` | 高德 POI + 心知天气多工具调度（支持 `--mock`） |
| `02_function_calling/` | `03_text_to_sql_tool.py` | 只读 SQL 白名单 + SQLite Authorizer 双重防护 |

## 怎么跑

```powershell
# 0) 离线运行注意力直觉演示（仅依赖 numpy）
python learning\04_llm_basics\00_attention_intuition\scaled_dot_product_attention.py

# 1) 基础调用、JSON 输出与多轮对话（需在 .env 配好 DEEPSEEK_API_KEY）
python learning\04_llm_basics\01_hello_llm\01_quick_start.py
python learning\04_llm_basics\01_hello_llm\02_json_output.py
python learning\04_llm_basics\01_hello_llm\03_multi_turn_chat.py

# 2) Function Calling（多工具无需高德/心知密钥时可加 --mock）
python learning\04_llm_basics\02_function_calling\01_single_tool_math.py
python learning\04_llm_basics\02_function_calling\02_multi_tool_travel.py --mock
python learning\04_llm_basics\02_function_calling\03_text_to_sql_tool.py
```

## 验收标准（能脱稿讲清）

1. `messages` 里 system / user / assistant / tool 各承担什么职责；长对话如何做滑动窗口裁剪。
2. Function Calling 的完整闭环有几步？为什么工具执行异常也要作为观测文本喂回模型？
3. 仅设 `temperature=0` 为什么仍不能保证稳定 JSON？生产如何约束输出格式？
4. Text-to-SQL 如果直接执行模型生成的 SQL 有什么风险？如何做应用层与引擎层双重拦截？
5. `Q @ K.T` 为什么要除以 `sqrt(d_k)`？不除在维度较大时会出现什么现象？

## 我的改造 / 踩坑

- **密钥隔离与客户端统一**：所有密钥全部收口到仓库根 `.env`，统一经由 `common.llm.deepseek_client()` 与环境变量读取（地图/天气第三方密钥可选，未配置时可用 `--mock` 模式离线体验多工具调度）。
- **多工具调度解耦**：`02_multi_tool_travel.py` 采用 `TOOL_REGISTRY` 映射分发替代硬编码分支，对 `days` 做类型容错与 `1~3` 限幅，工具执行异常也会转为观测文本回传模型而非直接崩溃中断。
- **多轮历史规范化**：`03_multi_turn_chat.py` 将助手回复统一转为纯字典 `{"role": "assistant", "content": ...}` 便于序列化存储，并配合 `trim_history` 做滑动窗口裁剪控制上下文长度。
- **Text-to-SQL 只读安全防线**：`03_text_to_sql_tool.py` 在应用层做单条 `SELECT/WITH` 白名单与关键字拦截，并在数据库引擎层挂载 SQLite `set_authorizer` 拒绝一切写操作；校验或语法出错时将错误信息喂回模型尝试自我修正。
