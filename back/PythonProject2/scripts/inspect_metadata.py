"""
检查ChromaDB的metadata表结构
"""

import sqlite3
from pathlib import Path
import json

def inspect_metadata():
    db_path = Path("./legal_vector_db/chroma.sqlite3")
    
    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # 检查embedding_metadata表
        cursor.execute("PRAGMA table_info(embedding_metadata)")
        columns = cursor.fetchall()
        
        print("📋 embedding_metadata 表结构:")
        for col in columns:
            print(f"  {col[1]} ({col[2]})")
        
        # 获取记录数
        cursor.execute("SELECT COUNT(*) FROM embedding_metadata")
        count = cursor.fetchone()[0]
        print(f"  记录数: {count}")
        
        # 显示前几条记录
        if count > 0:
            cursor.execute("SELECT * FROM embedding_metadata LIMIT 5")
            rows = cursor.fetchall()
            print(f"\n📄 示例数据:")
            for i, row in enumerate(rows, 1):
                print(f"\n{i}. ID: {row[1]}")  # embedding_id
                if len(row) > 2 and row[2]:  # string_value
                    print(f"   文档: {row[2][:100]}...")
                if len(row) > 3 and row[3]:  # metadata
                    try:
                        metadata = json.loads(row[3])
                        print(f"   元数据: {metadata}")
                    except:
                        print(f"   元数据: {row[3][:100]}...")
        
        conn.close()
        
    except Exception as e:
        print(f"❌ 检查失败: {e}")

if __name__ == "__main__":
    inspect_metadata()