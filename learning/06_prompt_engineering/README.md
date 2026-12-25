# 06 · 提示工程

> 状态：✅ 已完成（精简重构版） ｜ 前置：04_llm_basics

## 这个模块解决什么问题

围绕「运营商流量包客服」与「课程客服攻防」两个主线场景，梳理提示词从基础指令到工程化落地的完整方法论：结构化 NLU 抽取 → 多轮对话状态跟踪（DST）+ 确定性检索 → 思维链质检（CoT）→ 自洽性多数投票（Self-Consistency）→ 提示词注入多层防御。

**★ 重点、踩坑与工程取舍主要写在对应脚本注释里**，自洽性的实测数据与深度面试笔记见 [`04_self_consistency/README.md`](04_self_consistency/README.md)。

## 知识点

- [x] 提示词演进：指令明确 → Schema 约束 → 合法 Few-shot 示例 → JSON Mode 校验
- [x] Few-shot 避坑：避免手写非法 JSON 或重复键覆盖，统一由结构化字典序列化生成示例
- [x] 多轮对话系统：`NLU` 槽位抽取 → `DST` 状态累积与冲突消解 → 参数化 SQLite 查询 → 模板生成
- [x] 思维链（CoT）：分步核对事实提升多轮复杂场景判断准确率，权衡延迟与噪声风险
- [x] 自洽性（Self-Consistency）：`temperature > 0` 多次采样、废票过滤、一致率与 Token 成本实测
- [x] 提示词注入攻防：多轮角色劫持基线 vs 规则初筛 + `<user_input>` 定界转义隔离 + 系统优先级 + 输出校验

## 目录

| 子目录 | 文件 | 覆盖 |
|---|---|---|
| `01_basics/` | `structured_nlu_prompt.py` | 指令 v1→v3 演进、合法 Few-shot 与 JSON Mode 意图抽取 |
| `02_advanced/` | `telecom_dialog_system.py` | 多轮 `NLU -> DST -> PackageDB -> DialogManager`（支持 `--mock`） |
| `03_cot/` | `cot_qa_audit.py` | 客服质检：直出结果 vs CoT 分步核对对照与抗噪解析 |
| `04_self_consistency/` | `self_consistency.py` + `README.md` | 5 次采样投票、废票过滤、缓存命中与成本实测记录 |
| `05_injection/` | `prompt_injection_defense.py` | 无防护多轮劫持对照与三层纵深防御实现（支持 `--mock`） |

## 怎么跑

```powershell
cd D:\PythonProject\llm-app-dev-journey

# 1) 离线运行多轮对话系统与注入防御演示（无需 API 密钥）
python learning\06_prompt_engineering\02_advanced\telecom_dialog_system.py --mock
python learning\06_prompt_engineering\05_injection\prompt_injection_defense.py --mock

# 2) 在线运行（需在仓库根 .env 配置 DEEPSEEK_API_KEY）
python learning\06_prompt_engineering\01_basics\structured_nlu_prompt.py
python learning\06_prompt_engineering\02_advanced\telecom_dialog_system.py
python learning\06_prompt_engineering\03_cot\cot_qa_audit.py
python learning\06_prompt_engineering\04_self_consistency\self_consistency.py
python learning\06_prompt_engineering\05_injection\prompt_injection_defense.py
```

## 验收标准

1. 提示词从 v1 到 v3 分别补充了哪些约束，Few-shot 示例格式错误会带来什么后果？
2. 多轮对话中 `DST` 如何做槽位累积与冲突消解？为什么结构化槽位后直接走参数化 SQL 比再调一次 LLM 生成 SQL 更稳？
3. CoT 为什么在复杂核对任务上有效？什么简单任务上反而会引入噪声或拖慢延迟？
4. 自洽性为什么需要 `temperature > 0` 且必须过滤解析废票？成本主要增加在输入还是输出端？
5. 提示词注入为什么不能只靠关键词黑名单？架构上如何落地输入隔离、权限最小化与输出审计？

## 我的改造 / 踩坑

- **Few-shot 样例必须机器生成**：手工编写示例字符串极易混入 `=` 代替 `:` 或重复 JSON 键（如两个 `"data"` 键静默覆盖）；`structured_nlu_prompt.py` 一律由 Python 字典经 `json.dumps()` 渲染，确保示范本身 100% 合法。
- **确定性 SQL 替代二次 LLM**：`telecom_dialog_system.py` 在 `NLU` 产出结构化槽位后，直接由白名单映射 + `?` 参数化拼接 SQLite 查询，消除二次模型往返延迟与 SQL 幻觉风险，并修正缺失槽位时的未命中模板占位符残留问题。
- **防御需多轮实测与多层兜底**：`prompt_injection_defense.py` 的无防护基线完整透传多轮 `messages` 历史以真实复现角色劫持；防御侧结合闭合标签转义、`<user_input>` 定界、系统最高优先级声明与输出泄露审计，不把安全寄托在单一正则拦截上。
- **正则提取与废票处理**：`cot_qa_audit.py` 与 `self_consistency.py` 均收紧提取模式至 `{"accurate": true|false}`，避免推理过程里的数学花括号提前触发截断与 `JSONDecodeError`。
