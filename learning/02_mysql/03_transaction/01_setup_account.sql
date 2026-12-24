-- 01 · 事务演示环境初始化（account 转账演示表）
-- 说明：事务机制依赖 InnoDB 存储引擎（MyISAM 不支持事务与行锁），建表时显式指定 ENGINE=InnoDB。

DROP DATABASE IF EXISTS tx_demo;
CREATE DATABASE tx_demo DEFAULT CHARSET = utf8mb4;
USE tx_demo;

CREATE TABLE account (
    id      INT PRIMARY KEY AUTO_INCREMENT,
    name    VARCHAR(32)    NOT NULL UNIQUE,
    balance DECIMAL(10, 2) NOT NULL DEFAULT 0.00,
    CONSTRAINT chk_balance CHECK (balance >= 0)
) ENGINE = InnoDB DEFAULT CHARSET = utf8mb4;

INSERT INTO account (name, balance)
VALUES ('张三', 1000.00),
       ('李四', 1000.00);

SELECT id, name, balance FROM account;
