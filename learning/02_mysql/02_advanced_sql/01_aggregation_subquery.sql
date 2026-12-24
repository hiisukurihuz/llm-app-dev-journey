-- 01 · 聚合函数、GROUP BY / HAVING、去重与子查询
-- 依赖：需先导入 learning/02_mysql/data/tedu.sql

USE tedu;

-- ============================================================
-- 1. 聚合函数（AVG / MAX / MIN / SUM / COUNT）
-- ============================================================
SELECT AVG(salary) AS avg_salary,
       MAX(salary) AS max_salary,
       MIN(salary) AS min_salary,
       SUM(salary) AS total_salary
FROM teacher;

-- ★ 重点：COUNT(*) vs COUNT(1) vs COUNT(col)
-- 1) COUNT(*) / COUNT(1) 统计总行数（InnoDB 下二者优化一致，不会解析所有列）
-- 2) COUNT(col) 会自动忽略该列为 NULL 的行（例如 COUNT(comm) 只统计有奖金的老师人数）
SELECT COUNT(*)    AS total_teachers,
       COUNT(comm) AS teachers_with_comm
FROM teacher;


-- ============================================================
-- 2. GROUP BY 分组与 HAVING 过滤
-- ============================================================
-- 单字段分组
SELECT title, AVG(salary) AS avg_salary
FROM teacher
GROUP BY title;

SELECT job, COUNT(id) AS cnt, MAX(birth) AS youngest_birth, MIN(birth) AS oldest_birth
FROM student
GROUP BY job;

-- 多字段分组（所有分组列值完全相同才归为一组）
SELECT class_id, gender, COUNT(id) AS cnt
FROM student
GROUP BY class_id, gender;

-- ★ 重点：SQL 逻辑执行顺序（面试高频）
-- FROM -> JOIN -> WHERE -> GROUP BY -> 聚合函数 -> HAVING -> SELECT -> DISTINCT -> ORDER BY -> LIMIT
-- 1) WHERE 在分组前过滤原始行，不能引用聚合函数
-- 2) HAVING 在分组后过滤聚合结果，可以引用聚合函数
-- 3) 仅能从 SELECT 中引用 GROUP BY 出现的列或聚合表达式（严格模式 ONLY_FULL_GROUP_BY）
SELECT subject_id, AVG(salary) AS avg_salary
FROM teacher
WHERE gender = '男'
GROUP BY subject_id
HAVING MIN(salary) >= 4000
ORDER BY avg_salary DESC
LIMIT 0, 2;


-- ============================================================
-- 3. DISTINCT 去重与子查询
-- ============================================================
-- DISTINCT 作用于紧随其后的所有列组合
SELECT DISTINCT age, job
FROM student;

-- 标量子查询（返回单行单列）
SELECT name, salary
FROM teacher
WHERE salary > (SELECT AVG(salary) FROM teacher);

-- 多行单列子查询（配合 IN / NOT IN）
SELECT name, class_id
FROM student
WHERE class_id IN (
    SELECT class_id
    FROM student
    WHERE name IN ('李费水', '祝雷')
);


-- ============================================================
-- 4. 综合分组练习（sanguo 数据集）
-- ============================================================
DROP DATABASE IF EXISTS egdb2;
CREATE DATABASE egdb2 DEFAULT CHARSET = utf8mb4;
USE egdb2;

CREATE TABLE sanguo (
    id      INT PRIMARY KEY AUTO_INCREMENT,
    name    VARCHAR(30) NOT NULL,
    gender  CHAR(1)     NOT NULL,
    country CHAR(1)     NOT NULL,
    attack  INT         NOT NULL,
    defence INT         NOT NULL
) DEFAULT CHARSET = utf8mb4;

INSERT INTO sanguo (id, name, gender, country, attack, defence)
VALUES (1, '曹操', '男', '魏', 256, 63),
       (2, '张辽', '男', '魏', 328, 69),
       (3, '甄姬', '女', '魏', 168, 34),
       (4, '夏侯渊', '男', '魏', 366, 83),
       (5, '刘备', '男', '蜀', 220, 59),
       (6, '诸葛亮', '男', '蜀', 170, 54),
       (7, '赵云', '男', '蜀', 377, 66),
       (8, '张飞', '男', '蜀', 370, 80),
       (9, '孙尚香', '女', '蜀', 249, 62),
       (10, '大乔', '女', '吴', 190, 44),
       (11, '小乔', '女', '吴', 188, 39),
       (12, '周瑜', '男', '吴', 303, 60),
       (13, '吕蒙', '男', '吴', 330, 71);

-- 多列排序：攻击力降序，同攻击力按防御升序
SELECT name, attack, defence
FROM sanguo
ORDER BY attack DESC, defence ASC;

-- 魏国防御力第 2~3 名
SELECT name, defence, country
FROM sanguo
WHERE country = '魏'
ORDER BY defence DESC
LIMIT 1, 2;

-- 蜀国中攻击力 >= 200 的英雄数量
-- 踩坑：原练习遗漏了 country = '蜀' 条件，导致统计成全表
SELECT COUNT(id) AS shu_high_attack_cnt
FROM sanguo
WHERE country = '蜀'
  AND attack >= 200;

-- 各国男女英雄平均攻击力
SELECT country, gender, AVG(attack) AS avg_attack
FROM sanguo
GROUP BY country, gender;

-- 男英雄人数最多的前 2 个国家
SELECT country, COUNT(id) AS male_cnt
FROM sanguo
WHERE gender = '男'
GROUP BY country
ORDER BY male_cnt DESC
LIMIT 0, 2;

-- 平均攻击力 >= 250 的国家及其英雄总数
SELECT country, COUNT(id) AS hero_cnt, AVG(attack) AS avg_attack
FROM sanguo
GROUP BY country
HAVING AVG(attack) >= 250;

DROP DATABASE IF EXISTS egdb2;
