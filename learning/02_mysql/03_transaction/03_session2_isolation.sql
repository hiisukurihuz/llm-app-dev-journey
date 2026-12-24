-- 03 · 会话 2：隔离级别与 MVCC 快照读对照
-- 前置：在第二个客户端窗口执行，按时间线配合 02_session1_commit_rollback.sql。

USE tx_demo;

-- 查看当前会话隔离级别（MySQL InnoDB 默认 REPEATABLE-READ 可重复读）
SELECT @@transaction_isolation;

-- ============================================================
-- 场景 A 对照：验证「脏读」不会发生，以及 RR 下的可重复读（快照读）
-- ============================================================
-- [T2] 在会话 1 执行完 UPDATE 但未 COMMIT 时，开启会话 2 事务并查询
BEGIN;
-- 普通 SELECT 属于「快照读（MVCC）」，在 REPEATABLE READ 下读到事务首次 SELECT 时生成的 ReadView：
-- 此时结果仍为 (1000.00, 1000.00)，不会读到会话 1 未提交的数据（无脏读）
SELECT id, name, balance FROM account;

-- [T4] 在会话 1 执行 COMMIT 后，会话 2 同一事务内再次普通查询：
-- ★ 重点：在 REPEATABLE READ 下结果依然是 (1000.00, 1000.00)（同一事务内多次读取一致，避免不可重复读）
-- 对比：若会话 2 隔离级别改为 READ COMMITTED，每次 SELECT 都会生成新 ReadView，此处会读到 (900.00, 1100.00)
SELECT id, name, balance FROM account;

-- 若要在事务内读到最新已提交数据并加行锁，需使用「当前读」：
-- SELECT id, name, balance FROM account FOR UPDATE;

COMMIT;

-- 结束旧事务后新开查询，即可看到会话 1 提交后的最新数据 (900.00, 1100.00)
SELECT id, name, balance FROM account;
