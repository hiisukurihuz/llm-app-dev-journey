-- 02 · 单表查询：条件过滤、模糊匹配、排序与分页
-- 依赖：需先导入 learning/02_mysql/data/tedu.sql

USE tedu;

-- ============================================================
-- 1. 显式指定查询字段
-- ============================================================
-- ★ 重点：工程开发严禁生产代码写 SELECT *，原因：
--   1) 无法利用覆盖索引（回表成本高）
--   2) 增加网络传输与内存开销（尤其含 TEXT/BLOB 大字段时）
--   3) 表结构增删列易导致下游反序列化/下标取值错位
SELECT id, name, age, title, manager, salary, comm, gender, subject_id
FROM teacher;

SELECT name, salary
FROM teacher;


-- ============================================================
-- 2. WHERE 条件过滤（比较 / 算术 / 逻辑运算符）
-- ============================================================
SELECT name, title
FROM teacher
WHERE title = '一级讲师';

SELECT name, salary, comm, title
FROM teacher
WHERE name != '刘苍松';

-- 算术运算与逻辑条件
-- 踩坑：对索引列做算术/函数运算（如 salary * 12 >= 60000）会导致索引失效，应改写为 salary >= 60000 / 12
SELECT name, salary * 12 AS annual_salary
FROM teacher
WHERE salary * 12 >= 60000;

-- ★ 重点：SQL 中 AND 优先级高于 OR，混用时必须加括号明确语义
SELECT name, class_id, age, job
FROM student
WHERE class_id <= 6
  AND (job = '大队长' OR job = '中队长');


-- ============================================================
-- 3. 范围、集合与空值判定
-- ============================================================
-- BETWEEN ... AND ... 为闭区间 [min, max]
SELECT name, age, salary
FROM teacher
WHERE salary BETWEEN 2000 AND 5000;

SELECT name, age
FROM student
WHERE age NOT BETWEEN 8 AND 10;

-- IN / NOT IN 集合匹配
-- 踩坑：NOT IN 子查询结果中若包含 NULL，整个条件会恒返回空集（工程推荐改用 NOT EXISTS）
SELECT name, gender, age, job
FROM student
WHERE job IN ('中队长', '大队长', '小队长');

SELECT name, title, salary
FROM teacher
WHERE title NOT IN ('一级讲师', '二级讲师');

-- ★ 重点：NULL 不能用 = 或 != 比较（结果恒为 UNKNOWN），必须使用 IS NULL / IS NOT NULL
SELECT name, comm
FROM teacher
WHERE comm IS NULL;


-- ============================================================
-- 4. 模糊查询 LIKE
-- ============================================================
-- 通配符：_ 匹配单个字符，% 匹配 0 个或多个字符
SELECT name
FROM teacher
WHERE name LIKE '张%';     -- 右模糊：可走 B+ 树索引范围扫描

SELECT name
FROM student
WHERE name LIKE '_苗%';    -- 第二个字为「苗」

-- ★ 重点：前导通配符（'%关键字' 或 '%关键字%'）无法利用 B+ 树最左前缀，会退化为全表扫描
SELECT name
FROM teacher
WHERE name LIKE '%苍%';

SELECT name, age, job
FROM student
WHERE age BETWEEN 9 AND 12
  AND job LIKE '%课代表';


-- ============================================================
-- 5. 别名、多列排序与分页
-- ============================================================
SELECT name AS 姓名, salary * 12 AS 年薪
FROM teacher;

-- ORDER BY：多字段排序，先按奖金升序（NULL 默认排最前），再按工资降序
SELECT name, comm, salary
FROM teacher
ORDER BY comm ASC, salary DESC;

-- LIMIT offset, count 分页公式：第 n 页每页 m 条 -> LIMIT (n - 1) * m, m
-- 补充：深分页（如 LIMIT 100000, 10）会扫描并丢弃前 10 万行；工程中可用「游标分页（WHERE id > last_id LIMIT 10）」或「延迟关联」优化
SELECT name, salary
FROM teacher
ORDER BY salary DESC
LIMIT 0, 5;

-- 第 5 页（每页 3 条）：offset = (5 - 1) * 3 = 12
SELECT name, comm
FROM teacher
ORDER BY comm DESC
LIMIT 12, 3;
