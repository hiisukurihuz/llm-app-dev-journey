-- 03 · 索引设计、EXPLAIN 执行计划分析与索引失效对照
-- 依赖：需先导入 learning/02_mysql/data/tedu.sql
-- 说明：脚本末尾会自动清理演示创建的索引，不污染 tedu 原表结构。

USE tedu;

-- ============================================================
-- 1. 常见索引类型与创建
-- ============================================================
-- 主键索引（聚簇索引）：InnoDB 数据行本身按主键 B+ 树叶子节点存放，回表成本最低
-- 二级索引（辅助索引）：叶子节点存「索引列 + 主键值」，查非索引列需二次回表
CREATE INDEX idx_teacher_name ON teacher (name);
CREATE INDEX idx_teacher_salary ON teacher (salary);
CREATE INDEX idx_student_class_job ON student (class_id, job);

SHOW INDEX FROM teacher;


-- ============================================================
-- 2. 用 EXPLAIN 读懂执行计划
-- ============================================================
-- ★ 重点：EXPLAIN 重点关注 4 个字段：
--   - type：连接/访问类型，性能从好到差：system > const > eq_ref > ref > range > index > ALL（全表扫描）
--   - key：实际命中的索引（NULL 表示未走索引）
--   - rows：估算扫描行数，越小越好
--   - Extra：Using index（覆盖索引，无需回表，最优） / Using filesort（额外排序） / Using temporary（临时表）

-- 2.1 命中二级索引（type=ref）
EXPLAIN SELECT id, name, salary FROM teacher WHERE name = '王克晶';

-- 2.2 覆盖索引演示：查询列全部包含在联合索引 (class_id, job) + 主键 id 中，无需回表
EXPLAIN SELECT id, class_id, job FROM student WHERE class_id = 1 AND job = '大队长';

-- 2.3 最左前缀法则：联合索引 (class_id, job)
-- 命中：带头大哥 class_id 在 WHERE 中，可走索引
EXPLAIN SELECT id, class_id, job FROM student WHERE class_id = 1;
-- 失效：跳过左列 class_id 直接查 job，无法利用联合索引（type=ALL 或 index）
EXPLAIN SELECT id, class_id, job FROM student WHERE job = '大队长';


-- ============================================================
-- 3. 面试高频：索引失效典型场景对照
-- ============================================================
-- 场景 1：LIKE 前导通配符（'%关键字' 无法利用 B+ 树有序性）
EXPLAIN SELECT id, name FROM teacher WHERE name LIKE '%苍';    -- 失效（ALL / index）
EXPLAIN SELECT id, name FROM teacher WHERE name LIKE '王%';    -- 有效（range）

-- 场景 2：索引列参与算术运算或函数计算
EXPLAIN SELECT id, name, salary FROM teacher WHERE salary * 12 >= 60000;   -- 失效
EXPLAIN SELECT id, name, salary FROM teacher WHERE salary >= 60000 / 12;   -- 有效（常量端计算）

-- 场景 3：隐式类型转换（字符串列传数字，MySQL 相当于在索引列上套了 CAST(col AS SIGNED)）
EXPLAIN SELECT id, name FROM teacher WHERE name = 12345;       -- 失效
EXPLAIN SELECT id, name FROM teacher WHERE name = '12345';     -- 有效

-- 场景 4：OR 条件两侧存在未建索引的列（如 age 无索引）
EXPLAIN SELECT id, name, age FROM teacher WHERE name = '王克晶' OR age = 32;  -- 退化为全表扫描


-- ============================================================
-- 4. 清理演示索引
-- ============================================================
DROP INDEX idx_teacher_name ON teacher;
DROP INDEX idx_teacher_salary ON teacher;
DROP INDEX idx_student_class_job ON student;
