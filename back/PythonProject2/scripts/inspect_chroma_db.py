"""
检查ChromaDB数据库结构
"""

import sqlite3
from pathlib import Path

def inspect_database():
    db_path = Path("./legal_vector_db/chroma.sqlite3")
    
    if not db_path.exists():
        print(f"❌ 数据库文件不存在: {db_path}")
        return
    
    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # 获取所有表
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        print(f"📊 数据库表列表 (共{len(tables)}个):")
        for table in tables:
            print(f"  - {table[0]}")
        
        # 检查主要表的结构
        main_tables = ['embeddings', 'collections', 'segments']
        
        for table_name in main_tables:
            try:
                cursor.execute(f"PRAGMA table_info({table_name})")
                columns = cursor.fetchall()
                
                print(f"\n📋 表 '{table_name}' 结构:")
                for col in columns:
                    print(f"  {col[1]} ({col[2]})")
                
                # 获取记录数
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = cursor.fetchone()[0]
                print(f"  记录数: {count}")
                
                # 显示前几条记录
                if count > 0:
                    cursor.execute(f"SELECT * FROM {table_name} LIMIT 3")
                    rows = cursor.fetchall()
                    print(f"  示例数据:")
                    for i, row in enumerate(rows, 1):
                        print(f"    {i}: {str(row)[:100]}...")
                
            except Exception as e:
                print(f"  ❌ 检查表 {table_name} 失败: {e}")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ 数据库连接失败: {e}")

if __name__ == "__main__":
    inspect_database()