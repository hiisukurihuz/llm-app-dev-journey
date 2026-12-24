-- 01 · DDL、数据类型选型、DML 与表约束
-- 说明：使用独立演示库 sql_basic_demo，支持幂等重复执行；故意触发约束报错的验证语句保持注释状态。

-- ============================================================
-- 1. DDL：库与表结构操作
-- ============================================================
SHOW DATABASES;

DROP DATABASE IF EXISTS sql_basic_demo;
-- ★ 重点：MySQL 中 utf8 是 utf8mb3 的别名（最多 3 字节，不支持 emoji 与部分生僻字），工程一律使用 utf8mb4
CREATE DATABASE sql_basic_demo DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci;
USE sql_basic_demo;

CREATE TABLE user_demo (
    id       INT,
    username VARCHAR(32),
    password VARCHAR(64),
    nickname VARCHAR(32),
    age      TINYINT UNSIGNED
) DEFAULT CHARSET = utf8mb4;

SHOW TABLES;
DESC user_demo;
SHOW CREATE TABLE user_demo;
DROP TABLE IF EXISTS user_demo;

-- 表字段变更：ADD / MODIFY / DROP
CREATE TABLE product (
    name  VARCHAR(100),
    price DECIMAL(10, 2)
) DEFAULT CHARSET = utf8mb4;

ALTER TABLE product ADD stock INT;                  -- 默认追加到末尾
ALTER TABLE product ADD id INT FIRST;               -- 插入到首列
ALTER TABLE product ADD sales INT AFTER name;       -- 插入到指定列之后
ALTER TABLE product DROP COLUMN stock;
ALTER TABLE product MODIFY name VARCHAR(64);
DESC product;
DROP TABLE IF EXISTS product;


-- ============================================================
-- 2. 数据类型选型心得
-- ============================================================
-- 整数：TINYINT (1B, -128~127) / INT (4B) / BIGINT (8B, 主键与雪花 ID 首选)
-- 小数：★ 重点：涉及金额、单价必须用 DECIMAL(m, n) 定点数，禁止用 FLOAT / DOUBLE（二进制浮点存在精度丢失）
-- 字符：CHAR(m) 定长适合固定编码（如手机号/状态码），VARCHAR(m) 变长节省空间；长文本用 TEXT / LONGTEXT
-- 时间：DATE (yyyy-MM-dd) / TIME (HH:mm:ss) / DATETIME (无时区转换，最常用) / TIMESTAMP (4B，受 2038 年上限限制)

CREATE TABLE type_demo (
    id           BIGINT PRIMARY KEY AUTO_INCREMENT,
    age          TINYINT,
    amount       DECIMAL(8, 2),
    gender       CHAR(1),
    username     VARCHAR(20) NOT NULL,
    comment      TEXT,
    birthday     DATE,
    created_time DATETIME DEFAULT CURRENT_TIMESTAMP
) DEFAULT CHARSET = utf8mb4;

INSERT INTO type_demo (age, amount, gender, username, comment, birthday)
VALUES (18, 100.13, '男', '张三', '类型选型演示', '2000-05-20');
-- 触发越界/超长示例（保持注释，确保脚本可顺序跑通）：
-- INSERT INTO type_demo (age, username) VALUES (188, '越界测试');        -- TINYINT 有符号上限 127
-- INSERT INTO type_demo (amount, username) VALUES (1000000.00, '溢出'); -- 超出 DECIMAL(8,2) 整数位上限


-- ============================================================
-- 3. DML：INSERT / UPDATE / DELETE
-- ============================================================
CREATE TABLE carts (
    id       INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(20) DEFAULT '匿名用户',
    numbers  INT         DEFAULT 0
) DEFAULT CHARSET = utf8mb4;

-- 单条与批量插入（指定列名可防止后续加字段导致位置错位）
INSERT INTO carts (username, numbers) VALUES ('TOM', 16);
INSERT INTO carts (username, numbers) VALUES
    ('TONY', 10),
    ('JIMMY', 20),
    ('JERRY', 50);
INSERT INTO carts (username) VALUES ('张三');
INSERT INTO carts (numbers, username) VALUES (60, '李四');

-- ★ 重点：UPDATE / DELETE 必须带 WHERE 条件（生产可开启 sql_safe_updates=1 防止全表误更新）
UPDATE carts SET numbers = 80 WHERE username = 'JIMMY';
UPDATE carts SET numbers = numbers + 10 WHERE numbers < 50;
DELETE FROM carts WHERE username = '张三';

-- ★ 重点：DELETE vs TRUNCATE vs DROP 面试对比
-- DELETE   (DML)：逐行删除，写 undo/redo 日志，支持 WHERE 与事务回滚，不重置自增计数
-- TRUNCATE (DDL)：清空整表并重建页，不可回滚（隐式提交），重置 AUTO_INCREMENT，速度极快
-- DROP     (DDL)：删除整张表结构与数据，不可回滚


-- ============================================================
-- 4. 约束（Constraints）
-- ============================================================
-- 4.1 主键（非空+唯一+聚簇索引）、非空（NOT NULL）、唯一（UNIQUE）
CREATE TABLE constraint_demo (
    user_id  INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(20) NOT NULL,
    email    VARCHAR(64) UNIQUE
) DEFAULT CHARSET = utf8mb4;

INSERT INTO constraint_demo (user_id, username, email) VALUES (NULL, '张三', 'zhangsan@example.com');
-- INSERT INTO constraint_demo (username, email) VALUES (NULL, 'a@b.com');               -- 触发 NOT NULL 报错
-- INSERT INTO constraint_demo (username, email) VALUES ('李四', 'zhangsan@example.com'); -- 触发 UNIQUE 报错

-- 4.2 CHECK 检查约束
-- 踩坑：MySQL 8.0.16 之前会解析 CHECK 语法但直接忽略不生效；8.0.16+ 才真正强制校验
CREATE TABLE check_demo (
    age    INT,
    gender CHAR(1),
    CONSTRAINT chk_age CHECK (age >= 1 AND age <= 120),
    CONSTRAINT chk_gender CHECK (gender IN ('男', '女'))
) DEFAULT CHARSET = utf8mb4;

INSERT INTO check_demo (age, gender) VALUES (25, '男');
-- INSERT INTO check_demo (age, gender) VALUES (158, '男');  -- 8.0.16+ 触发 CHECK 约束报错

-- 4.3 外键约束（FOREIGN KEY）
-- 补充：外键保证强引用一致性，但高并发业务中会带来锁竞争与分库分表困难；工程中常改用「应用层维护逻辑外键」
CREATE TABLE classes (
    id   INT PRIMARY KEY,
    name VARCHAR(20) NOT NULL
) DEFAULT CHARSET = utf8mb4;

CREATE TABLE students (
    id       INT PRIMARY KEY,
    name     VARCHAR(20) NOT NULL,
    class_id INT,
    CONSTRAINT fk_stu_class FOREIGN KEY (class_id) REFERENCES classes (id)
) DEFAULT CHARSET = utf8mb4;

INSERT INTO classes (id, name) VALUES (1, '1年级1班'), (2, '1年级2班');
INSERT INTO students (id, name, class_id) VALUES (1, '张三', 1);
-- INSERT INTO students (id, name, class_id) VALUES (2, '李四', 3); -- 父表不存在 id=3，插入报错
-- DELETE FROM classes WHERE id = 1;                                -- 已被子表引用，直接删除报错
DELETE FROM classes WHERE id = 2;                                   -- 未被引用，可正常删除

-- 清理演示库，保持本地环境整洁
DROP DATABASE IF EXISTS sql_basic_demo;
