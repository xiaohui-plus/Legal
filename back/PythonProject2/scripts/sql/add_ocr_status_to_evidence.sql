-- 添加 ocr_status 字段到 evidence 表
-- 用于跟踪证据文件的OCR识别状态

-- 1. 添加 ocr_status 列
ALTER TABLE evidence 
ADD COLUMN ocr_status VARCHAR(20) DEFAULT 'uploaded' 
COMMENT 'OCR识别状态: uploaded(已上传), processing(识别中), completed(已完成), failed(失败)';

-- 2. 为现有记录设置默认值
UPDATE evidence 
SET ocr_status = 'uploaded' 
WHERE ocr_status IS NULL;

-- 3. 添加索引以提高查询性能
CREATE INDEX idx_evidence_ocr_status ON evidence(ocr_status);

-- 4. 验证更新
SELECT 
    COUNT(*) as total_records,
    COUNT(CASE WHEN ocr_status IS NOT NULL THEN 1 END) as records_with_status,
    COUNT(CASE WHEN ocr_status = 'uploaded' THEN 1 END) as uploaded_status
FROM evidence;

-- 预期结果：total_records = records_with_status = uploaded_status
