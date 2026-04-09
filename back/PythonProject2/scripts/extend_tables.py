"""
扩展现有表结构的Python脚本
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
        
        with engine.connect() as conn:
            # 读取SQL文件
            with open("extend_evidence_tables.sql", "r", encoding="utf-8") as f:
                sql_content = f.read()
            
            print("执行表扩展SQL...")
            conn.execute(text(sql_content))
            conn.commit()
            print("✓ 表扩展完成")
            
    except Exception as e:
        print(f"✗ 表扩展失败: {e}")

if __name__ == "__main__":
    extend_tables()
