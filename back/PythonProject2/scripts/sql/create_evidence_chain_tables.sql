-- 证据链闭环管理系统 - 数据库表创建脚本
-- 创建日期: 2026-02-10
-- 版本: v1.0

-- 1. 证据位表 (evidence_positions)
CREATE TABLE IF NOT EXISTS evidence_positions (
    id INT PRIMARY KEY AUTO_INCREMENT,
    evidence_id INT NOT NULL COMMENT '证据ID',
    case_id VARCHAR(50) NOT NULL COMMENT '案件ID',
    case_type VARCHAR(100) NOT NULL COMMENT '案由类型',
    legal_element VARCHAR(100) NOT NULL COMMENT '法律要件',
    proof_strength DECIMAL(3,2) NOT NULL COMMENT '证明强度（0-1）',
    is_required BOOLEAN NOT NULL DEFAULT FALSE COMMENT '是否必备要件',
    legal_basis VARCHAR(500) COMMENT '法律依据',
    description TEXT COMMENT '证明内容描述',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_evidence_id (evidence_id),
    INDEX idx_case_id (case_id),
    INDEX idx_case_type (case_type),
    FOREIGN KEY (evidence_id) REFERENCES evidence_files(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='证据位表';

-- 2. 案由知识库表 (case_type_knowledge)
CREATE TABLE IF NOT EXISTS case_type_knowledge (
    id INT PRIMARY KEY AUTO_INCREMENT,
    case_type VARCHAR(100) NOT NULL UNIQUE COMMENT '案由类型',
    case_category VARCHAR(200) NOT NULL COMMENT '案由分类（一级/二级/三级）',
    legal_elements JSON NOT NULL COMMENT '法律要件清单',
    evidence_types JSON COMMENT '常见证据类型',
    evidence_ranking JSON COMMENT '证据证明力排序',
    burden_of_proof JSON COMMENT '举证责任分配',
    legal_provisions JSON COMMENT '相关法律条文',
    typical_cases JSON COMMENT '典型案例',
    keywords VARCHAR(500) COMMENT '关键词（用于案由识别）',
    version VARCHAR(20) DEFAULT '1.0' COMMENT '版本号',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_case_type (case_type),
    INDEX idx_case_category (case_category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='案由知识库表';

-- 3. 标准证据目录表 (standard_evidence_catalog)
CREATE TABLE IF NOT EXISTS standard_evidence_catalog (
    id INT PRIMARY KEY AUTO_INCREMENT,
    case_id VARCHAR(50) NOT NULL COMMENT '案件ID',
    user_id INT NOT NULL COMMENT '用户ID',
    case_number VARCHAR(100) COMMENT '案号',
    plaintiff VARCHAR(200) COMMENT '原告',
    defendant VARCHAR(200) COMMENT '被告',
    catalog_data JSON NOT NULL COMMENT '目录数据',
    format_type VARCHAR(50) DEFAULT 'supreme_court' COMMENT '格式类型',
    status VARCHAR(20) DEFAULT 'draft' COMMENT '状态（draft/generated）',
    file_path VARCHAR(500) COMMENT '文件路径',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    
    INDEX idx_case_id (case_id),
    INDEX idx_user_id (user_id),
    INDEX idx_status (status),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='标准证据目录表';

-- 4. 法律实体表 (legal_entities)
CREATE TABLE IF NOT EXISTS legal_entities (
    id INT PRIMARY KEY AUTO_INCREMENT,
    evidence_id INT NOT NULL COMMENT '证据ID',
    case_id VARCHAR(50) NOT NULL COMMENT '案件ID',
    entity_type VARCHAR(50) NOT NULL COMMENT '实体类型（person/organization/location/time/money/event）',
    entity_value VARCHAR(500) NOT NULL COMMENT '实体值',
    entity_role VARCHAR(50) COMMENT '实体角色（原告/被告/证人/第三方）',
    confidence DECIMAL(3,2) COMMENT '置信度（0-1）',
    context TEXT COMMENT '上下文',
    position_start INT COMMENT '位置起始',
    position_end INT COMMENT '位置结束',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_evidence_id (evidence_id),
    INDEX idx_case_id (case_id),
    INDEX idx_entity_type (entity_type),
    FOREIGN KEY (evidence_id) REFERENCES evidence_files(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='法律实体表';

-- 5. 证据关系表 (evidence_relations)
CREATE TABLE IF NOT EXISTS evidence_relations (
    id INT PRIMARY KEY AUTO_INCREMENT,
    case_id VARCHAR(50) NOT NULL COMMENT '案件ID',
    source_evidence_id INT NOT NULL COMMENT '源证据ID',
    target_evidence_id INT NOT NULL COMMENT '目标证据ID',
    relation_type VARCHAR(50) NOT NULL COMMENT '关系类型（temporal/causal/support/contradict）',
    relation_strength DECIMAL(3,2) COMMENT '关系强度（0-1）',
    description TEXT COMMENT '关系描述',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    
    INDEX idx_case_id (case_id),
    INDEX idx_source_evidence (source_evidence_id),
    INDEX idx_target_evidence (target_evidence_id),
    INDEX idx_relation_type (relation_type),
    FOREIGN KEY (source_evidence_id) REFERENCES evidence_files(id) ON DELETE CASCADE,
    FOREIGN KEY (target_evidence_id) REFERENCES evidence_files(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='证据关系表';

-- 6. 扩展evidence_analysis表
ALTER TABLE evidence_analysis 
ADD COLUMN IF NOT EXISTS five_w1h JSON COMMENT '5W1H提取结果',
ADD COLUMN IF NOT EXISTS privacy_masked BOOLEAN DEFAULT FALSE COMMENT '是否已脱敏',
ADD COLUMN IF NOT EXISTS masked_items JSON COMMENT '脱敏项列表';

-- 7. 扩展evidence_chains表
ALTER TABLE evidence_chains
ADD COLUMN IF NOT EXISTS case_type VARCHAR(100) COMMENT '案由类型',
ADD COLUMN IF NOT EXISTS legal_element_coverage JSON COMMENT '法律要件覆盖情况',
ADD COLUMN IF NOT EXISTS evidence_position_analysis JSON COMMENT '证据位分析结果';

-- 创建索引优化查询性能
CREATE INDEX IF NOT EXISTS idx_evidence_files_case_id ON evidence_files(case_id);
CREATE INDEX IF NOT EXISTS idx_evidence_files_user_id ON evidence_files(user_id);
CREATE INDEX IF NOT EXISTS idx_evidence_files_upload_time ON evidence_files(upload_time);
CREATE INDEX IF NOT EXISTS idx_evidence_analysis_case_id ON evidence_analysis(case_id);
CREATE INDEX IF NOT EXISTS idx_evidence_chains_case_id ON evidence_chains(case_id);
