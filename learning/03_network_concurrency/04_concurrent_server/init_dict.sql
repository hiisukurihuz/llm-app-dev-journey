-- 04 · 词典与并发消息日志表初始化脚本（幂等）

CREATE DATABASE IF NOT EXISTS dict DEFAULT CHARSET = utf8mb4 COLLATE = utf8mb4_unicode_ci;
USE dict;

CREATE TABLE IF NOT EXISTS words (
    id   INT PRIMARY KEY AUTO_INCREMENT,
    word VARCHAR(64) NOT NULL UNIQUE,
    mean VARCHAR(64) NOT NULL
) DEFAULT CHARSET = utf8mb4;

INSERT IGNORE INTO words (word, mean)
VALUES ('hello', '你好'),
       ('student', '学生'),
       ('apple', '苹果'),
       ('orange', '橙子'),
       ('grape', '葡萄'),
       ('car', '小汽车'),
       ('banana', '香蕉'),
       ('dog', '狗');

CREATE TABLE IF NOT EXISTS client_msg (
    id            INT PRIMARY KEY AUTO_INCREMENT,
    client_ip     VARCHAR(45)  NOT NULL,
    client_port   INT          NOT NULL,
    msg           VARCHAR(255) NOT NULL,
    send_datetime DATETIME     NOT NULL
) DEFAULT CHARSET = utf8mb4;
