-- =====================================================
-- 数据库索引优化脚本
-- 用于提升历史记录查询速度
-- =====================================================

USE legal_ai_db;

-- =====================================================
-- 1. 查看当前索引
-- =====================================================
SHOW INDEX FROM qa_history;

-- =====================================================
-- 2. 添加性能优化索引
-- =====================================================

-- 索引1: 用户历史记录查询（最常用）
-- 用于: SELECT * FROM qa_history WHERE user_id = ? ORDER BY created_at DESC
CREATE INDEX IF NOT EXISTS idx_qa_user_created 
ON qa_history(user_id, created_at DESC);

-- 索引2: 会话历史查询
-- 用于: SELECT * FROM qa_history WHERE session_id = ? ORDER BY created_at ASC
CREATE INDEX IF NOT EXISTS idx_qa_session 
ON qa_history(session_id, created_at ASC);

-- 索引3: 用户会话组合查询
-- 用于: SELECT * FROM qa_history WHERE user_id = ? AND session_id = ?
CREATE INDEX IF NOT EXISTS idx_qa_user_session 
ON qa_history(user_id, session_id, created_at DESC);

-- 索引4: 评分查询（可选）
-- 用于: SELECT * FROM qa_history WHERE user_id = ? AND rating IS NOT NULL
CREATE INDEX IF NOT EXISTS idx_qa_user_rating 
ON qa_history(user_id, rating);

-- =====================================================
-- 3. 验证索引创建
-- =====================================================
SHOW INDEX FROM qa_history;

-- =====================================================
-- 4. 分析查询性能
-- =====================================================

-- 测试查询1: 用户历史记录
EXPLAIN SELECT id, question, created_at, rating 
FROM qa_history 
WHERE user_id = 1 
ORDER BY created_at DESC 
LIMIT 20;

-- 测试查询2: 会话历史
EXPLAIN SELECT id, question, answer, created_at 
FROM qa_history 
WHERE session_id = 'test-session-id' 
ORDER BY created_at ASC;

-- 测试查询3: 用户会话组合
EXPLAIN SELECT * 
FROM qa_history 
WHERE user_id = 1 AND session_id = 'test-session-id' 
ORDER BY created_at DESC;

-- =====================================================
-- 5. 查看表统计信息
-- =====================================================
SELECT 
    COUNT(*) as total_records,
    COUNT(DISTINCT user_id) as total_users,
    COUNT(DISTINCT session_id) as total_sessions,
    AVG(LENGTH(question)) as avg_question_length,
    AVG(LENGTH(answer)) as avg_answer_length
FROM qa_history;

-- =====================================================
-- 6. 优化表（可选，重建索引）
-- =====================================================
-- OPTIMIZE TABLE qa_history;

-- =====================================================
-- 7. 删除索引（如果需要回滚）
-- =====================================================
-- DROP INDEX idx_qa_user_created ON qa_history;
-- DROP INDEX idx_qa_session ON qa_history;
-- DROP INDEX idx_qa_user_session ON qa_history;
-- DROP INDEX idx_qa_user_rating ON qa_history;

-- =====================================================
-- 完成！
-- =====================================================
SELECT '✅ 索引优化完成！' as status;
