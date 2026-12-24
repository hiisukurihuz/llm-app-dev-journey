# 02 · MySQL 与 SQL

> 状态：✅ 已完成（精简重构版） ｜ 前置：01_python_core

## 这个模块解决什么问题

从"会写 SELECT"到"知道为什么慢、如何安全接入应用"：建表设计与数据类型选型、约束、单表查询、聚合与多表关联、索引与 `EXPLAIN` 失效分析、事务隔离与 MVCC，以及使用 `pymysql` 进行参数化与上下文管理访问。

**★ 重点、踩坑与工程取舍主要写在对应脚本注释里**，本文档只做导航与总结。

## 知识点

- [x] 数据库/表/字段/记录基本概念，数据类型选型（`DECIMAL` vs `FLOAT`、`utf8mb4` vs `utf8mb3`）
- [x] 建库建表、`ALTER TABLE`、增删改查（`DELETE` / `TRUNCATE` / `DROP` 差异）
- [x] 条件、逻辑优先级、范围、`IS NULL`、模糊查询、多列排序、分页与深分页优化思路
- [x] 聚合函数（`COUNT(*)` vs `COUNT(col)`）、`GROUP BY` / `HAVING`、SQL 逻辑执行顺序、子查询
- [x] 多表关联（显式 `INNER` / `LEFT` / `RIGHT` / 自连接、`ON` vs `WHERE` 过滤差异）、约束与外键取舍
- [x] 索引原理、最左前缀原则、覆盖索引、`EXPLAIN` 读法与 4 类索引失效场景对照
- [x] 事务 ACID、`undo log` / `redo log`、两会话并发与 `REPEATABLE READ` 下 MVCC 快照读对照
- [x] `pymysql`：环境变量加载、`@contextmanager` 管理连接与事务提交/回滚、`%s` 参数化防注入
- [ ] 视图、存储过程与窗口函数（`ROW_NUMBER` / `RANK` 等，待后续结合业务统计补充）

## 目录

| 子目录 | 文件 | 覆盖 |
|---|---|---|
| `01_basic_sql/` | `01_ddl_dml_constraints.sql` | 建库建表、`utf8mb4`、数据类型选型、DML、主键/唯一/非空/`CHECK`/外键约束 |
| `01_basic_sql/` | `02_single_table_query.sql` | 显式列名、逻辑优先级、`BETWEEN`/`IN`/`IS NULL`、`LIKE`、排序与 `LIMIT` 分页 |
| `01_basic_sql/` | `03_exercises_basic.sql` | `books_db` 与 `tedu` 典型单表练习（修正原 `LIMIT` / `LIKE` / `FLOAT` 缺陷） |
| `02_advanced_sql/` | `01_aggregation_subquery.sql` | 聚合、`GROUP BY`/`HAVING`、SQL 执行顺序、子查询、`sanguo` 分组练习 |
| `02_advanced_sql/` | `02_joins.sql` | 显式 `JOIN`、`LEFT JOIN` 的 `ON` vs `WHERE` 坑、自连接、多表聚合 |
| `02_advanced_sql/` | `03_index_explain.sql` | 索引创建、最左前缀、覆盖索引、`EXPLAIN` 读法与索引失效 4 组对照 |
| `03_transaction/` | `01_setup_account.sql` | 初始化 InnoDB 演示库 `tx_demo` 与 `account` 转账表 |
| `03_transaction/` | `02_session1_commit_rollback.sql` | 会话 1：正常提交（`COMMIT`）与异常撤销（`ROLLBACK`） |
| `03_transaction/` | `03_session2_isolation.sql` | 会话 2：按时间线对照观测 `REPEATABLE READ` 快照读与隔离性 |
| `04_python_mysql/` | `crud_demo.py` | `pymysql` 上下文管理 + `%s` 参数化查询 + 环境变量密钥管理 |
| `data/` | `tedu.sql` | 教学示例库建库与测试数据脚本 |

## 怎么跑

```powershell
# 1) 启动本地 MySQL（或容器），导入示例库
mysql -u root -p < learning\02_mysql\data\tedu.sql

# 2) 按顺序执行 01_basic_sql / 02_advanced_sql 下的 .sql 脚本
#    注意：涉及故意报错演示的语句已注释，可直接整份执行；脚本末尾会清理临时演示库/索引

# 3) 事务隔离演示（需开两个 MySQL 客户端窗口）
#    先执行 01_setup_account.sql 初始化账户表，再按 [T1]->[T4] 交替执行 session1 / session2

# 4) 运行 Python 侧参数化 CRUD 演示（需先在仓库根 .env 配置 MYSQL_PASSWORD）
python learning\02_mysql\04_python_mysql\crud_demo.py
```

## 验收标准（能脱稿讲清）

1. 主键（聚簇索引）、唯一索引、普通索引（二级索引回表）的区别；覆盖索引为什么更快。
2. 什么情况下索引会失效（前导模糊 `%`、索引列做算术/函数运算、隐式类型转换、`OR` 含未索引列、违反最左前缀）。
3. `LEFT JOIN` 中过滤右表的条件放在 `ON` 后和放在 `WHERE` 后有什么区别？
4. 事务的四个特性分别对应什么底层机制（`undo log`、`redo log`、锁、MVCC + `ReadView`）。
5. `DELETE` / `TRUNCATE` / `DROP` 的差异、执行速度与能否回滚。
6. 为什么必须用参数化查询（`%s` 占位）而不是字符串拼接；为什么用 `DictCursor` 与上下文管理器。

## 我的改造 / 踩坑

- **去掉教学口吻与明文密钥**：删除课堂练习题号与"请写出…"等提问句式，将 `P01_MySQL_PY.py` 的硬编码密码与字符串拼接 SQL 重构为 `.env` 环境变量读取 + `fail-fast` 校验 + `%s` 参数化 + `@contextmanager` 统一事务提交/回滚。
- **修复原练习中的真实缺陷**：
  - `books_db` 中价格由 `FLOAT` 改为 `DECIMAL(8,2)`；修正"第 3~5 名"漏写 `DESC` 且条数不对（`LIMIT 2, 2` → `LIMIT 2, 3`）及"包含机械工业"前缀匹配错误（`LIKE '机械工业%'` → `LIKE '%机械工业%'`）。
  - `sanguo` 第 8 题补全漏掉的 `country = '蜀'` 条件；多表分组练习修正了 MySQL 8.0 默认 `ONLY_FULL_GROUP_BY` 下会报错的 `GROUP BY` 写法。
- **补全工程关键盲区**：原笔记缺少事务测试建表脚本与索引实操，本次补齐 `01_setup_account.sql`（显式 `ENGINE=InnoDB`）及 `03_index_explain.sql`（`EXPLAIN` 与 4 类索引失效对照），并将全部脚本统一升级为 `utf8mb4`。
- **事务演示自洽**：将原分散在两文件夹的事务脚本整合为 `01_setup` + `session1` + `session2` 并标明 `[T1]`~`[T4]` 并发时序。
