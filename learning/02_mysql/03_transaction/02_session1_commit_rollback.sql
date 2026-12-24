-- 02 · 会话 1：事务提交（COMMIT）与回滚（ROLLBACK）
-- 前置：先执行 01_setup_account.sql；需开启两个客户端窗口，按 [T1] -> [T4] 时间线对照 03_session2_isolation.sql 执行。

USE tx_demo;

-- ============================================================
-- 场景 A：转账正常提交（验证原子性与持久性）
-- ============================================================
-- [T1] 会话 1 开启事务并执行扣款/加款（尚未 COMMIT）
BEGIN;
UPDATE account SET balance = balance - 100 WHERE name = '张三';
UPDATE account SET balance = balance + 100 WHERE name = '李四';

-- 本会话内可见最新修改（900 / 1100）
SELECT id, name, balance FROM account;

-- [T3] 等会话 2 执行完 [T2] 观察后再提交（持久写入 redo log + 刷盘）
COMMIT;


-- ============================================================
-- 场景 B：转账异常回滚（验证原子性：要么全成功，要么全撤销）
-- ============================================================
-- ★ 重点：InnoDB 事务日志分工（面试高频）
--   - undo log（回滚日志）：记录逻辑逆操作，支持 ROLLBACK 回滚与 MVCC 多版本快照读
--   - redo log（重做日志）：物理页修改日志，保证事务 COMMIT 后的 Crash-Safe 持久性（WAL 预写日志）
BEGIN;
UPDATE account SET balance = balance - 100 WHERE name = '张三';
-- 模拟中途异常（例如扣款错扣了另一账户，或触发业务校验失败）
UPDATE account SET balance = balance - 300 WHERE name = '李四';

SELECT id, name, balance FROM account;

-- 撤销本事务内所有未提交修改，恢复到场景 A 提交后的状态（900 / 1100）
ROLLBACK;

SELECT id, name, balance FROM account;
