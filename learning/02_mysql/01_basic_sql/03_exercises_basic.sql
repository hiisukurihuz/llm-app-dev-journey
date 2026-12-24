-- 03 · 单表综合练习（books_db + tedu 经典场景）
-- 说明：精简保留核心单表 DDL / DML / 条件查询 / 排序分页场景，修复原练习中的逻辑缺陷。

-- ============================================================
-- 1. books_db 建库建表与测试数据
-- ============================================================
DROP DATABASE IF EXISTS books_db;
CREATE DATABASE books_db DEFAULT CHARSET = utf8mb4;
USE books_db;

CREATE TABLE books (
    id       INT PRIMARY KEY AUTO_INCREMENT,
    bname    VARCHAR(50)   NOT NULL,
    author   VARCHAR(30)   DEFAULT '佚名',
    press    VARCHAR(128),
    -- 踩坑：原练习使用 FLOAT UNSIGNED，金额场景浮点运算会丢失精度，统一改用 DECIMAL
    price    DECIMAL(8, 2) UNSIGNED,
    pub_year INT,
    comment  TEXT
) DEFAULT CHARSET = utf8mb4;

INSERT INTO books (bname, author, press, price)
VALUES ('林家铺子', '茅盾', '机械工业出版社', 51.00);

INSERT INTO books (bname, author, press, price, pub_year, comment)
VALUES ('边城', '沈从文', '机械工业出版社', 36.00, 2008, '小城故事多'),
       ('骆驼祥子', '老舍', '机械工业出版社', 43.00, 2010, '你是祥子吗？'),
       ('茶馆', '老舍', '中国文学出版社', 55.00, 2012, '老北京'),
       ('呐喊', '鲁迅', '人民教育出版社', 71.00, 2008, '最后的声音'),
       ('朝花夕拾', '鲁迅', '中国文学出版社', 53.00, 2020, '好时光'),
       ('围城', '钱钟书', '中国文学出版社', 44.00, 2010, '你心中的围城是什么');


-- ============================================================
-- 2. 单表 CRUD 与条件检索练习
-- ============================================================
-- 单条与批量插入
INSERT INTO books (bname, author, press, price)
VALUES ('三体', '刘慈欣', '重庆出版社', 89.90);

INSERT INTO books (bname, author, press, price, pub_year)
VALUES ('活着', '余华', '作家出版社', 45.00, 2012),
       ('百年孤独', '加西亚·马尔克斯', '南海出版公司', 55.00, 2011);

-- 基础条件查询
SELECT id, bname, author, press, price, pub_year, comment
FROM books;

SELECT bname, price
FROM books
WHERE price > 50;

SELECT bname, price
FROM books
WHERE price BETWEEN 30 AND 50;

SELECT bname, author
FROM books
WHERE author IN ('鲁迅', '老舍');

-- 踩坑：原写法 LIKE '机械工业%' 仅能匹配前缀；"包含"语义需用 '%机械工业%'（注意前导 % 会导致索引失效）
SELECT bname, press
FROM books
WHERE press LIKE '%机械工业%';

-- 价格排第 3~5 名的书籍
-- 踩坑：原写法 ORDER BY price LIMIT 2, 2 既漏了 DESC 降序，又少取了 1 条（第 3~5 名共 3 条，offset=2, count=3）
SELECT bname, price
FROM books
ORDER BY price DESC
LIMIT 2, 3;

-- 定向更新与删除
UPDATE books SET price = 50.00 WHERE bname = '围城';
UPDATE books SET comment = '推荐阅读' WHERE comment IS NULL;
DELETE FROM books WHERE bname = '呐喊';

-- 动态加列
ALTER TABLE books ADD isbn VARCHAR(20);
DESC books;

DROP DATABASE IF EXISTS books_db;


-- ============================================================
-- 3. tedu 单表复合条件查询精选
-- ============================================================
USE tedu;

-- 工资高于 5000 的男老师，或所有女老师（AND 优先于 OR，加括号提升可读性）
SELECT name, salary, gender
FROM teacher
WHERE (salary > 5000 AND gender = '男')
   OR gender = '女';

-- 工资在 4000~8000 之外的老师
SELECT name, salary
FROM teacher
WHERE salary NOT BETWEEN 4000 AND 8000;

-- 7~10 岁男同学的职位去重集合
SELECT DISTINCT job
FROM student
WHERE age BETWEEN 7 AND 10
  AND gender = '男';
