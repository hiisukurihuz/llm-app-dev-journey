# 10 · LangGraph

> 状态：✅ 已完成（基础图谱 01~04 已实测，综合售后客服案例见 `06_customer_service_agent/`） ｜ 前置：09_agent

## 这个模块解决什么问题

当 Agent 涉及分支路由、有界循环、持久断点续跑、人工审批中断以及多专家协同并行时，线性链（Chain）会变得难以维护。LangGraph 通过显式的 **State + Node + Edge + Checkpointer** 将智能体工作流建模为可观测、可中断、可恢复的状态机。

**★ 重点、踩坑与工程取舍主要写在对应脚本注释里**，本文档只做导航与验收总结。

## 知识点

- [x] `StateGraph`、`MessagesState`、`START` / `END` 与增量状态更新机制
- [x] 自定义 `TypedDict` 状态与 Reducer（`add_messages` 追加 vs 标量覆盖、`operator.add` 聚合）
- [x] 条件边路由（`add_conditional_edges`）与有界循环终止控制
- [x] 工具节点图：`bind_tools` + `ToolNode` + `ast` 安全表达式求值闭环
- [x] Checkpoint 持久化：`SqliteSaver` 快照读写（`get_state` / `get_state_history`）与 `thread_id` 跨轮恢复
- [x] Human-in-the-Loop：`interrupt()` 暂停审批与 `Command(resume=...)` 恢复执行
- [x] 并行编排：`Send` 动态扇出与 Map-Reduce 扇入聚合
- [x] 子图嵌套（Subgraph）与 LangGraph 1.x `Runtime[Context]` + `InMemoryStore` 多专家路由
- [x] 综合案例：电商售后多智能体客服（见 [`06_customer_service_agent/`](06_customer_service_agent/)）

## 目录

| 子目录 | 文件 | 覆盖 |
|---|---|---|
| `01_basic_graph/` | `01_minimal_graph.py` | 最小 `StateGraph(MessagesState)` 对话图（`--mock`） |
| `01_basic_graph/` | `02_tool_node_graph.py` | `ToolNode` + `ast` 安全计算器回环图（`--mock`） |
| `02_state_reducer/` | `01_custom_state_and_router.py` | `add_messages` vs 标量覆盖 + 意图条件边路由 |
| `02_state_reducer/` | `02_loop_and_checkpoint.py` | 有界循环 + `SqliteSaver` 快照与 `thread_id` 恢复 |
| `02_state_reducer/` | `03_map_reduce_send.py` | `Send` 动态扇出并发 + `operator.add` 聚合 |
| `03_human_in_loop/` | `interrupt_approval.py` | `interrupt()` 审批挂起与 `Command(resume=...)` 恢复 |
| `04_multi_agent/` | `01_subgraph_composition.py` | 子图编译并嵌入父图节点 |
| `04_multi_agent/` | `02_multi_expert_router.py` | `Runtime[Context]` + `InMemoryStore` + 投诉审批流（`--mock`） |
| `05_case_diagnosis/` | — | 规划占位（售后诊断核心已合入 `06_customer_service_agent/`） |
| `06_customer_service_agent/` | `customer_service_agent.py` + `README.md` | 电商售后多智能体综合案例（LangGraph 1.x） |

## 怎么跑

依赖见根 `requirements.txt`（需 `langgraph>=1.0` 与 `langgraph-checkpoint-sqlite>=3.0`，0.4.x 缺少 `langgraph.runtime`）：

```powershell
cd D:\PythonProject\llm-app-dev-journey

# 1) 离线运行全部核心图谱示例（无需 API 密钥，不落盘 .db）
python learning\10_langgraph\01_basic_graph\01_minimal_graph.py --mock
python learning\10_langgraph\01_basic_graph\02_tool_node_graph.py --mock
python learning\10_langgraph\02_state_reducer\01_custom_state_and_router.py
python learning\10_langgraph\02_state_reducer\02_loop_and_checkpoint.py
python learning\10_langgraph\02_state_reducer\03_map_reduce_send.py
python learning\10_langgraph\03_human_in_loop\interrupt_approval.py
python learning\10_langgraph\04_multi_agent\01_subgraph_composition.py
python learning\10_langgraph\04_multi_agent\02_multi_expert_router.py --mock

# 2) 在线模型运行（去掉 --mock，需在 .env 配置 VOLC_API_KEY）
python learning\10_langgraph\01_basic_graph\02_tool_node_graph.py
python learning\10_langgraph\04_multi_agent\02_multi_expert_router.py
```

## 验收标准（能脱稿讲清）

1. 图执行时状态如何在节点间合并？为什么 `messages` 需要 `add_messages` Reducer 而普通字段直接覆盖？
2. `interrupt()` 在底层如何挂起执行？为什么 `interrupt()` 之前不应该放带副作用的外部写操作？
3. `SqliteSaver` 按 `thread_id` 存储了什么？恢复对话时如何与 `InMemoryStore` 长期记忆区分职责？
4. `Send` 动态扇出与 `operator.add` 扇入如何避免并发写同一状态键时的相互覆盖？
5. 多专家协作图（Router + 专职节点 + 人工审批）相比"单 Agent 挂载全部工具"在提示词聚焦度与权限控制上的优势。

## 我的改造 / 踩坑

- **隔离运行期数据库产物**：`02_loop_and_checkpoint.py` 默认使用内存 `:memory:` SQLite 配合 `SqliteSaver` 演示持久化快照与恢复（支持 `--db-path` 切换落盘），避免测试产生 `.db` 文件污染仓库。
- **修复状态透传错位**：`02_multi_expert_router.py` 在 `AgentState` 中单独增设 `complaint_text` 字段保存用户原始投诉，确保 `human_approval_node` 中断提示展示真实投诉内容而非前序助手的安抚语；同时保留 `use_mock` 分支便于离线端到端验证 5 类路由。
- **幂等与安全规范**：`02_tool_node_graph.py` 使用 `ast` 白名单求值取代 `eval()`；所有在线图谱统一经 `common.llm.chat_model()` 加载，无模块顶层模型请求。
