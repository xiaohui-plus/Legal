"""
扩展现有表结构的Python脚本（简化版）
创建日期: 2026-02-10
"""

import os
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

load_dotenv()

def extend_tables():
    """扩展现有表结构"""
    
    # 获取数据库连接信息
    db_host = os.getenv("MYSQL_HOST", "localhost")
    db_port = os.getenv("MYSQL_PORT", "3306")
    db_user = os.getenv("MYSQL_USER", "root")
    db_password = os.getenv("MYSQL_PASSWORD", "")
    db_name = os.getenv("MYSQL_DATABASE", "legal_ai_db")
    
    database_url = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?charset=utf8mb4"
    
    try:
        engine = create_engine(database_url)
        
        # 定义要执行的SQL语句列表
        sql_statements = [
            # 扩展evidence_analysis表
            "ALTER TABLE evidence_analysis ADD COLUMN five_w1h JSON COMMENT '5W1H提取结果'",
            "ALTER TABLE evidence_analysis ADD COLUMN privacy_masked BOOLEAN DEFAULT FALSE COMMENT '是否已脱敏'",
            "ALTER TABLE evidence_analysis ADD COLUMN masked_items JSON COMMENT '脱敏项列表'",
            
            # 扩展evidence_chains表
            "ALTER TABLE evidence_chains ADD COLUMN case_type VARCHAR(100) COMMENT '案由类型'",
            "ALTER TABLE evidence_chains ADD COLUMN legal_element_coverage JSON COMMENT '法律要件覆盖情况'",
            "ALTER TABLE evidence_chains ADD COLUMN evidence_position_analysis JSON COMMENT '证据位分析结果'",
            
            # 创建索引
            "CREATE INDEX idx_evidence_files_case_id ON evidence_files(case_id)",
            "CREATE INDEX idx_evidence_files_user_id ON evidence_files(user_id)",
            "CREATE INDEX idx_evidence_files_upload_time ON evidence_files(upload_time)",
            "CREATE INDEX idx_evidence_analysis_case_id ON evidence_analysis(case_id)",
            "CREATE INDEX idx_evidence_chains_case_id ON evidence_chains(case_id)",
        ]
        
        with engine.connect() as conn:
            for i, sql in enumerate(sql_statements, 1):
                try:
                    print(f"执行SQL {i}/{len(sql_statements)}: {sql[:60]}...")
                    conn.execute(text(sql))
                    conn.commit()
                    print("✓ 成功")
                except Exception as e:
                    # 如果列或索引已存在，忽略错误
                    if "Duplicate column name" in str(e) or "Duplicate key name" in str(e):
                        print(f"⊙ 已存在，跳过")
                    else:
                        print(f"✗ 失败: {e}")
        
        print("\n" + "="*50)
        print("表扩展完成！")
        print("="*50)
            
    except Exception as e:
        print(f"✗ 表扩展失败: {e}")

if __name__ == "__main__":
    print("="*50)
    print("扩展现有表结构")
    print("="*50)
    extend_tables()
