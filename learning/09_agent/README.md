# 09 · 智能体（Agent）

> 状态：🚧 进行中（已完成 Tools 强校验、Tool-Calling、ReAct 与 Plan-and-Execute） ｜ 前置：07_langchain

## 这个模块解决什么问题

大模型只会"说"，Agent 让它"自主规划并行动"：从 `@tool` / `StructuredTool` 参数边界校验、安全的工具执行，到 ReAct 动态循环与 Plan-and-Execute 显式三阶段编排。

**★ 重点、踩坑与工程取舍主要写在对应脚本注释里**，本文档只做导航与验收总结。

## 知识点

- [x] Tools 定义与强校验：`@tool` vs `StructuredTool`、`Literal` 枚举前置拦截非法参数
- [x] 安全工具执行：基于标准库 `ast` 的四则运算求值器（禁用 `eval()` 与幂运算 DoS）
- [x] Tool-Calling Agent：`create_tool_calling_agent` + `AgentExecutor`（`max_iterations` 与错误处理）
- [x] ReAct 范式：Reasoning + Acting 循环、外部 API 脱敏报错、缺失字段禁止编造
- [x] Plan-and-Execute 范式：显式 `Planner -> Executor -> Synthesizer` 三阶段与 ReAct 取舍对比
- [ ] Self-Ask / Structured Chat 范式
- [ ] Agent 长期记忆（短期会话 + 向量检索记忆）
- [ ] 自动化评测集（任务成功率、工具命中率、平均轮数与成本）

## 目录

| 子目录 | 文件 | 覆盖 |
|---|---|---|
| `01_react/` | `react_health_agent.py` | ReAct 健康出行顾问（脱敏请求、AQI 缺失兜底、`--mock`） |
| `02_plan_execute/` | `plan_and_execute_agent.py` | 显式三阶段 Plan-and-Execute 与 `max_steps` 上限保护（`--mock`） |
| `03_self_ask/` | — | 待补充：Self-Ask / Structured Chat |
| `04_tools/` | `tool_definition_and_validation.py` | `@tool` vs `StructuredTool` + Pydantic `Literal` 参数校验 |
| `04_tools/` | `tool_calling_agent.py` | `ast` 安全四则计算器 + `AgentExecutor`（`--mock`） |
| `05_memory/` ~ `07_optimize/` | — | 待补充：Agent 记忆、评测与三层优化 |

## 怎么跑

```powershell
cd D:\PythonProject\llm-app-dev-journey

# 1) 离线运行工具校验、AST 安全计算器、ReAct 与 Plan-and-Execute 闭环
python learning\09_agent\04_tools\tool_definition_and_validation.py
python learning\09_agent\04_tools\tool_calling_agent.py --mock
python learning\09_agent\01_react\react_health_agent.py --mock
python learning\09_agent\02_plan_execute\plan_and_execute_agent.py --mock

# 2) 在线完整推理（需配置 .env 中的 VOLC_API_KEY；ReAct 实测外部接口还需 AMAP_API_KEY / SENIVERSE_API_KEY）
python learning\09_agent\04_tools\tool_calling_agent.py
python learning\09_agent\01_react\react_health_agent.py
python learning\09_agent\02_plan_execute\plan_and_execute_agent.py
```

## 验收标准（能脱稿讲清）

1. ReAct 的一次完整循环包含哪几步？为什么必须设置 `max_iterations` 与 `handle_parsing_errors=True`？
2. 工具参数校验为什么优先放在 Pydantic `args_schema` 层（如 `Literal` 枚举）而不是完全靠函数内部 `if/else`？
3. 为什么绝对不能对模型生成的数学公式直接调用 Python `eval()`？如何用 `ast` 安全替代？
4. Plan-and-Execute 和 ReAct 各自适合什么任务形态？二者在上下文膨胀与动态纠错上如何权衡？
5. 调用外部带密钥 API 出错时，如何避免把包含 `key=...` 的完整 URL 泄漏到日志或控制台？

## 我的改造 / 踩坑

- **用 AST 白名单替代 `eval()`**：`tool_calling_agent.py` 通过 `ast.parse(mode="eval")` 仅放行数值常量与 `+ - * /`，同时阻断任意函数调用和 `9**9**9` 类大指数拒绝服务攻击。
- **Pydantic `Literal` 前置拦截**：在 `MathToolInput` 中将运算类型收紧为 `Literal["add", "sub", "mul", "div"]`，非法传参在 Schema 阶段即抛出 `ValidationError`，不污染下游执行逻辑。
- **显式三阶段 Plan-and-Execute**：`plan_and_execute_agent.py` 采用结构化 `Planner -> Executor -> Synthesizer` 显式编排，摆脱对已停维护 `langchain_experimental` 封装的强依赖，同时更易于观察每一步观测记录与步数上限控制。
- **外部接口脱敏与防编造**：`react_health_agent.py` 报错仅摘录状态码与业务文案（不打印带 key 的 URL），AQI 权限不足时显式置 `null` 并提示不足，绝不猜测空气质量等级。
