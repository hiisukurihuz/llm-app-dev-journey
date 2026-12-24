-- 02 · 多表关联查询（INNER / LEFT / RIGHT / 自连接）与复杂聚合
-- 依赖：需先导入 learning/02_mysql/data/tedu.sql

USE tedu;

-- ============================================================
-- 1. 隐式连接 vs 显式 JOIN
-- ============================================================
-- 不推荐：逗号隐式连接把「表连接条件」和「业务过滤条件」混在 WHERE 中，漏写连接条件会引发笛卡尔积（M * N 行）
SELECT t.name AS teacher_name, s.name AS subject_name
FROM teacher t, subject s
WHERE t.subject_id = s.id;

-- ★ 重点：工程规范一律使用显式 JOIN ... ON，语义清晰且与 WHERE 过滤分离
SELECT t.name AS teacher_name, s.name AS subject_name
FROM teacher t
INNER JOIN subject s ON t.subject_id = s.id;


-- ============================================================
-- 2. 内连接、左外连接与右外连接
-- ============================================================
-- INNER JOIN：仅保留两表均匹配的行
SELECT t.name AS teacher_name, c.name AS class_name, s.name AS student_name, s.gender
FROM teacher t
INNER JOIN class c ON t.id = c.teacher_id
INNER JOIN student s ON c.id = s.class_id
WHERE t.name = '王克晶'
  AND s.gender = '女';

-- LEFT JOIN：以左表为驱动表，右表无匹配时补 NULL
SELECT c.name AS class_name, t.name AS teacher_name
FROM class c
LEFT JOIN teacher t ON c.teacher_id = t.id;

-- ★ 重点面试坑：LEFT JOIN 中过滤右表条件放 ON 还是 WHERE？
--   - 放在 ON 后：先按条件过滤右表再关联，左表不匹配的行仍会保留（右表字段为 NULL）
--   - 放在 WHERE 后：关联后再过滤掉右表为 NULL 的行，导致 LEFT JOIN 退化为 INNER JOIN！
SELECT c.name AS class_name, t.name AS teacher_name
FROM class c
LEFT JOIN teacher t ON c.teacher_id = t.id AND t.gender = '女';

-- RIGHT JOIN：以右表为驱动表（生产中通常调换表顺序改写为 LEFT JOIN，阅读更统一）
SELECT c.name AS class_name, t.name AS teacher_name
FROM class c
RIGHT JOIN teacher t ON c.teacher_id = t.id;


-- ============================================================
-- 3. 自连接（同一张表按层级/引用关系关联自身）
-- ============================================================
-- 查询刘苍松的直接下属
SELECT t.name AS subordinate_name, m.name AS manager_name
FROM teacher t
INNER JOIN teacher m ON t.manager = m.id
WHERE m.name = '刘苍松';

-- 查询 3 年级 2 班的班长（学生表 team_leader 指向本表学生 id）
SELECT c.name AS class_name, s.id, s.name AS leader_name
FROM student s
INNER JOIN class c ON s.class_id = c.id
WHERE c.name = '3年级2班'
  AND s.id = s.team_leader;


-- ============================================================
-- 4. 多表关联 + 聚合 + 子查询实战
-- ============================================================
-- 4.1 统计 6 年级英语平均分（4 表关联）
SELECT sub.name AS subject_name, AVG(tsu.score) AS avg_score
FROM student stu
INNER JOIN class c ON stu.class_id = c.id
INNER JOIN t_stu_subject_score tsu ON stu.id = tsu.stu_id
INNER JOIN subject sub ON tsu.subject_id = sub.id
WHERE c.name LIKE '6年级%'
  AND sub.name = '英语'
GROUP BY sub.name;

-- 4.2 教语文的老师所带各班人数
SELECT t.name AS teacher_name, c.name AS class_name, sub.name AS subject_name, COUNT(stu.id) AS student_cnt
FROM class c
INNER JOIN teacher t ON c.teacher_id = t.id
INNER JOIN subject sub ON t.subject_id = sub.id
INNER JOIN student stu ON stu.class_id = c.id
WHERE sub.name = '语文'
GROUP BY t.name, c.name, sub.name;

-- 4.3 高于平均工资的老师所带班级分别有多少学生（多表 + 分组 + 子查询）
SELECT t.name AS teacher_name, c.name AS class_name, COUNT(s.id) AS student_cnt
FROM teacher t
INNER JOIN class c ON t.id = c.teacher_id
INNER JOIN student s ON s.class_id = c.id
WHERE t.salary >= (SELECT AVG(salary) FROM teacher)
GROUP BY t.name, c.name;

-- 4.4 教语文的老师所带的班级清单
-- 踩坑：原写法只写了 GROUP BY t.name 却 SELECT c.name，在 MySQL 8.0 默认 ONLY_FULL_GROUP_BY 下会直接报错；
--       查一对多明细去重应使用 DISTINCT 或将 c.name 加入 GROUP BY
SELECT DISTINCT t.name AS teacher_name, sub.name AS subject_name, c.name AS class_name
FROM teacher t
INNER JOIN subject sub ON t.subject_id = sub.id
INNER JOIN class c ON t.id = c.teacher_id
WHERE sub.name = '语文';

-- 4.5 每个城市的学生人数（使用 LEFT JOIN 保留暂无学生的城市）
SELECT l.name AS city, COUNT(s.id) AS student_cnt
FROM location l
LEFT JOIN student s ON l.id = s.location_id
GROUP BY l.id, l.name
ORDER BY student_cnt DESC;
