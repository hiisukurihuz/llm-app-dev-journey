-- 04 · 窗口函数（MySQL 8.0+）与视图（VIEW）
-- 依赖：需先导入 learning/02_mysql/data/tedu.sql
-- 说明：脚本末尾会自动清理演示视图，不污染 tedu 原表结构。

USE tedu;

-- ============================================================
-- 1. 窗口函数：排名函数三兄弟对照（ROW_NUMBER / RANK / DENSE_RANK）
-- ============================================================
-- ★ 重点：
--   - ROW_NUMBER()：1, 2, 3, 4（同分也强制唯一递增，适合严格分页与取 Top-1）
--   - RANK()      ：1, 2, 2, 4（同分并列，后续名次跳过）
--   - DENSE_RANK()：1, 2, 2, 3（同分并列，后续名次连续不跳号）
SELECT subject_id,
       name,
       salary,
       ROW_NUMBER() OVER (PARTITION BY subject_id ORDER BY salary DESC, id ASC) AS rn,
       RANK()       OVER (PARTITION BY subject_id ORDER BY salary DESC)         AS rnk,
       DENSE_RANK() OVER (PARTITION BY subject_id ORDER BY salary DESC)         AS dense_rnk
FROM teacher;


-- ============================================================
-- 2. 面试高频：每组 Top-N（各科目工资前 2 名的老师）
-- ============================================================
-- ★ 重点：逻辑执行顺序中，窗口函数在 SELECT 阶段才计算（晚于 WHERE），
--         因此不能直接在 WHERE rn <= 2 过滤，必须用 CTE（WITH）或子查询包一层
WITH ranked_teachers AS (
    SELECT subject_id,
           name,
           salary,
           ROW_NUMBER() OVER (PARTITION BY subject_id ORDER BY salary DESC, id ASC) AS rn
    FROM teacher
)
SELECT subject_id, name, salary, rn
FROM ranked_teachers
WHERE rn <= 2;


-- ============================================================
-- 3. 聚合窗口函数 vs GROUP BY（保留明细行的同时计算组内统计）
-- ============================================================
-- GROUP BY 会把多行折叠成 1 行；窗口函数保留每行明细，并附加学科平均工资与差值
WITH salary_stats AS (
    SELECT name,
           subject_id,
           salary,
           ROUND(AVG(salary) OVER (PARTITION BY subject_id), 2) AS subject_avg_salary
    FROM teacher
)
SELECT name,
       subject_id,
       salary,
       subject_avg_salary,
       salary - subject_avg_salary AS diff_from_avg
FROM salary_stats
WHERE salary > subject_avg_salary
ORDER BY subject_id, salary DESC;


-- ============================================================
-- 4. 偏移窗口函数：LAG / LEAD（与同组上一行/下一行对比）
-- ============================================================
-- 按同科目工资从高到低排序，计算每位老师与上一档高薪同事的薪资差
SELECT subject_id,
       name,
       salary,
       LAG(salary, 1) OVER (PARTITION BY subject_id ORDER BY salary DESC, id ASC) AS prev_salary,
       LAG(salary, 1) OVER (PARTITION BY subject_id ORDER BY salary DESC, id ASC) - salary AS gap_to_prev
FROM teacher;


-- ============================================================
-- 5. 视图（VIEW）：查询封装与列级脱敏
-- ============================================================
-- ★ 重点：普通视图是虚拟表，不实际存储数据，每次查询动态展开底层 SQL；
--   1) 适合封装常用多表关联，或向非敏感角色隐藏 salary / comm 等隐私列
--   2) 踩坑：多层视图嵌套容易导致优化器无法下推条件、执行计划退化，高并发核心链路慎用
CREATE OR REPLACE VIEW v_teacher_public AS
SELECT t.id,
       t.name        AS teacher_name,
       t.title,
       t.gender,
       s.name        AS subject_name
FROM teacher t
LEFT JOIN subject s ON t.subject_id = s.id;

SELECT id, teacher_name, title, gender, subject_name
FROM v_teacher_public
ORDER BY id ASC;

-- 清理演示视图
DROP VIEW IF EXISTS v_teacher_public;
