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

- **彻底清理明文密钥与无效模型名**：移除原 `demo06`/`demo07` 中硬编码的高德/心知第三方密钥及 `global_var.py` 依赖，统一通过 `common.llm.deepseek_client()` 与 `.env` 管理；将 `demo01~demo03` 误写的 `deepseek-flash` 修正为 `deepseek-chat`。
- **补全空文件并统一调度架构**：整合空文件 `demo05` 与 `demo06`/`demo07` 为 `02_multi_tool_travel.py`，使用 `TOOL_REGISTRY` 映射调度、`days` 限幅 `1~3`、HTTP 超时与 `--mock` 离线工具模式。
- **修复多轮对话序列化隐患**：`03_multi_turn_chat.py` 不再直接向 `messages` 追加 SDK Pydantic 对象，统一转成纯 `dict` 并增加 `trim_history` 窗口裁剪。
- **强化 Text-to-SQL 安全性**：在 `03_text_to_sql_tool.py` 将非标准 `STR` 列类型修正为 `TEXT`，并在 `ask_database` 增加只读 SQL 白名单正则校验与 SQLite `set_authorizer` 引擎级拦截，同时保留出错回传模型自我修正机制。
