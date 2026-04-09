"""
证据链闭环管理系统 - 数据库初始化脚本
创建日期: 2026-02-10
版本: v1.0
"""

import os
import sys
from sqlalchemy import create_engine, text
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def init_database():
    """初始化数据库表结构"""
    
    # 获取数据库连接信息
    db_host = os.getenv("MYSQL_HOST", "localhost")
    db_port = os.getenv("MYSQL_PORT", "3306")
    db_user = os.getenv("MYSQL_USER", "root")
    db_password = os.getenv("MYSQL_PASSWORD", "")
    db_name = os.getenv("MYSQL_DATABASE", "legal_ai_db")
    
    # 创建数据库连接
    database_url = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}?charset=utf8mb4"
    
    try:
        engine = create_engine(database_url, echo=True)
        
        # 读取SQL文件
        with open("create_evidence_chain_tables.sql", "r", encoding="utf-8") as f:
            sql_content = f.read()
        
        # 分割SQL语句（按分号分割）
        sql_statements = [stmt.strip() for stmt in sql_content.split(";") if stmt.strip()]
        
        # 执行SQL语句
        with engine.connect() as conn:
            for i, statement in enumerate(sql_statements, 1):
                if statement:
                    print(f"\n执行SQL语句 {i}/{len(sql_statements)}...")
                    print(f"语句: {statement[:100]}...")
                    try:
                        conn.execute(text(statement))
                        conn.commit()
                        print("✓ 执行成功")
                    except Exception as e:
                        print(f"✗ 执行失败: {e}")
                        # 继续执行下一条语句
                        continue
        
        print("\n" + "="*50)
        print("数据库初始化完成！")
        print("="*50)
        print("\n创建的表:")
        print("1. evidence_positions - 证据位表")
        print("2. case_type_knowledge - 案由知识库表")
        print("3. standard_evidence_catalog - 标准证据目录表")
        print("4. legal_entities - 法律实体表")
        print("5. evidence_relations - 证据关系表")
        print("\n扩展的表:")
        print("1. evidence_analysis - 添加5W1H和隐私脱敏字段")
        print("2. evidence_chains - 添加案由和证据位分析字段")
        
    except Exception as e:
        print(f"\n数据库初始化失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    print("="*50)
    print("证据链闭环管理系统 - 数据库初始化")
    print("="*50)
    init_database()
