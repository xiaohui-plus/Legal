"""
创建证据链管理和风险评估数据库表
Phase 1 MVP - 数据库初始化脚本
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from api.database import SessionLocal, engine
from sqlalchemy import text

def create_connection():
    """创建数据库会话"""
    try:
        db = SessionLocal()
        # 测试连接
        db.execute(text("SELECT 1"))
        print(f"✅ 成功连接到MySQL数据库")
        return db
    except Exception as e:
        print(f"❌ 连接MySQL失败: {e}")
        return None


def create_evidence_tables(db):
    """创建证据链管理相关表"""
    
    # 1. 证据文件表
    evidence_files_table = """
    CREATE TABLE IF NOT EXISTS evidence_files (
        id INT PRIMARY KEY AUTO_INCREMENT,
        user_id INT NOT NULL,
        case_id VARCHAR(50) NOT NULL COMMENT '案件ID（关联多个证据）',
        file_name VARCHAR(255) NOT NULL COMMENT '文件名',
        file_type VARCHAR(50) NOT NULL COMMENT '文件类型：image/pdf/audio/video',
        file_path VARCHAR(500) NOT NULL COMMENT '文件存储路径',
        file_size INT NOT NULL COMMENT '文件大小（字节）',
        upload_time DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP COMMENT '上传时间',
        status VARCHAR(20) NOT NULL DEFAULT 'pending' COMMENT '状态：pending/processing/completed/failed',
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        INDEX idx_user_case (user_id, case_id),
        INDEX idx_upload_time (upload_time DESC),
        INDEX idx_status (status),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='证据文件表';
    """
    
    # 2. 证据分析表
    evidence_analysis_table = """
    CREATE TABLE IF NOT EXISTS evidence_analysis (
        id INT PRIMARY KEY AUTO_INCREMENT,
        evidence_id INT NOT NULL COMMENT '证据文件ID',
        user_id INT NOT NULL,
        case_id VARCHAR(50) NOT NULL,
        
        -- OCR/语音识别结果
        extracted_text TEXT COMMENT 'OCR或语音识别提取的文字',
        
        -- 提取的关键信息（JSON格式）
        extracted_info JSON COMMENT '关键信息：{time, person, amount, event}',
        
        -- 证据类型和性质
        evidence_type VARCHAR(50) COMMENT '证据类型：chat/transfer/contract/recording/video',
        evidence_nature VARCHAR(20) COMMENT '证据性质：original/indirect',
        evidence_strength VARCHAR(20) COMMENT '证据强度：strong/medium/weak',
        
        -- 法律效力评估
        legal_validity TEXT COMMENT '法律效力评估说明',
        suggestions TEXT COMMENT '补充建议',
        
        -- 分析时间
        analyzed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        
        INDEX idx_case (case_id),
        INDEX idx_user (user_id),
        INDEX idx_evidence (evidence_id),
        FOREIGN KEY (evidence_id) REFERENCES evidence_files(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='证据分析表';
    """
    
    # 3. 证据链表
    evidence_chains_table = """
    CREATE TABLE IF NOT EXISTS evidence_chains (
        id INT PRIMARY KEY AUTO_INCREMENT,
        user_id INT NOT NULL,
        case_id VARCHAR(50) NOT NULL UNIQUE COMMENT '案件ID（唯一）',
        case_title VARCHAR(255) NOT NULL COMMENT '案件标题',
        
        -- 证据链数据（JSON格式）
        chain_data JSON COMMENT '时序图数据：{nodes: [], edges: []}',
        
        -- 完整性评估
        completeness_score DECIMAL(3,2) COMMENT '完整性评分：0.00-1.00',
        weak_points TEXT COMMENT '薄弱环节',
        suggestions TEXT COMMENT '补强建议',
        
        -- 创建和更新时间
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        
        INDEX idx_user (user_id),
        INDEX idx_updated (updated_at DESC),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='证据链表';
    """
    
    # 4. 风险评估表
    risk_assessments_table = """
    CREATE TABLE IF NOT EXISTS risk_assessments (
        id INT PRIMARY KEY AUTO_INCREMENT,
        user_id INT NOT NULL,
        case_id VARCHAR(50) NOT NULL COMMENT '案件ID',
        
        -- 案件信息
        case_type VARCHAR(50) NOT NULL COMMENT '案件类型：civil/criminal/administrative',
        case_category VARCHAR(100) COMMENT '具体类别（如：民间借贷）',
        claim_amount DECIMAL(15,2) COMMENT '诉讼请求金额',
        case_description TEXT COMMENT '案件描述',
        
        -- 多维度评估（JSON格式）
        dimensions JSON COMMENT '评估维度：{evidence: 85, legal_basis: 90, ...}',
        
        -- 胜诉概率
        win_probability DECIMAL(5,2) COMMENT '胜诉概率：0.00-100.00',
        confidence_interval JSON COMMENT '置信区间：{min: 70, max: 85}',
        
        -- 赔偿金额预测
        compensation_min DECIMAL(15,2) COMMENT '最低赔偿金额',
        compensation_max DECIMAL(15,2) COMMENT '最高赔偿金额',
        compensation_likely DECIMAL(15,2) COMMENT '最可能赔偿金额',
        
        -- 影响因素
        key_factors JSON COMMENT '关键影响因素',
        risk_points TEXT COMMENT '风险点',
        
        -- 评估时间
        assessed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        
        INDEX idx_user_case (user_id, case_id),
        INDEX idx_assessed (assessed_at DESC),
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='风险评估表';
    """
    
    # 5. 案件模拟表
    case_simulations_table = """
    CREATE TABLE IF NOT EXISTS case_simulations (
        id INT PRIMARY KEY AUTO_INCREMENT,
        assessment_id INT NOT NULL COMMENT '风险评估ID',
        user_id INT NOT NULL,
        
        -- 模拟场景
        scenario_name VARCHAR(255) COMMENT '场景名称',
        variables JSON COMMENT '调整的变量',
        
        -- 模拟结果
        simulated_probability DECIMAL(5,2) COMMENT '模拟后的胜诉概率',
        simulated_compensation JSON COMMENT '模拟后的赔偿金额',
        
        -- 对比数据
        probability_change DECIMAL(5,2) COMMENT '概率变化值',
        compensation_change DECIMAL(15,2) COMMENT '赔偿金额变化值',
        
        -- 创建时间
        created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
        
        INDEX idx_assessment (assessment_id),
        INDEX idx_user (user_id),
        FOREIGN KEY (assessment_id) REFERENCES risk_assessments(id) ON DELETE CASCADE,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='案件模拟表';
    """
    
    tables = [
        ("evidence_files", evidence_files_table),
        ("evidence_analysis", evidence_analysis_table),
        ("evidence_chains", evidence_chains_table),
        ("risk_assessments", risk_assessments_table),
        ("case_simulations", case_simulations_table)
    ]
    
    print("\n开始创建证据链管理和风险评估表...")
    print("=" * 60)
    
    for table_name, table_sql in tables:
        try:
            db.execute(text(table_sql))
            print(f"✅ 表 {table_name} 创建成功")
        except Exception as e:
            print(f"❌ 表 {table_name} 创建失败: {e}")
    
    db.commit()
    print("=" * 60)


def verify_tables(db):
    """验证表是否创建成功"""
    
    print("\n验证表结构...")
    print("=" * 60)
    
    tables = [
        'evidence_files',
        'evidence_analysis',
        'evidence_chains',
        'risk_assessments',
        'case_simulations'
    ]
    
    for table_name in tables:
        try:
            result = db.execute(text(f"SHOW TABLES LIKE '{table_name}'")).fetchone()
            
            if result:
                # 获取表的列信息
                columns = db.execute(text(f"DESCRIBE {table_name}")).fetchall()
                print(f"✅ {table_name} - {len(columns)} 个字段")
            else:
                print(f"❌ {table_name} - 不存在")
                
        except Exception as e:
            print(f"❌ 验证 {table_name} 失败: {e}")
    
    print("=" * 60)


def main():
    """主函数"""
    print("=" * 60)
    print("证据链管理和风险评估 - 数据库初始化")
    print("Phase 1 MVP - Task 1.1")
    print("=" * 60)
    
    # 创建数据库连接
    db = create_connection()
    
    if db:
        try:
            # 创建表
            create_evidence_tables(db)
            
            # 验证表
            verify_tables(db)
            
            print("\n✅ 数据库初始化完成！")
            print("\n创建的表：")
            print("  1. evidence_files - 证据文件表")
            print("  2. evidence_analysis - 证据分析表")
            print("  3. evidence_chains - 证据链表")
            print("  4. risk_assessments - 风险评估表")
            print("  5. case_simulations - 案件模拟表")
            print("\n下一步：执行 Task 2 - 实现证据上传功能")
            
        except Exception as e:
            print(f"\n❌ 数据库初始化失败: {e}")
            import traceback
            traceback.print_exc()
            
        finally:
            db.close()
            print("\n数据库连接已关闭")
    else:
        print("\n❌ 无法连接到数据库，请检查配置")


if __name__ == "__main__":
    main()
