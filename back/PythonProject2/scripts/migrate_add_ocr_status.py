"""
数据库迁移脚本：添加 ocr_status 字段到 evidence 表
"""

import sys
import os
from sqlalchemy import text
from api.database import engine, SessionLocal

def run_migration():
    """执行数据库迁移"""
    print("=" * 60)
    print("开始数据库迁移：添加 ocr_status 字段")
    print("=" * 60)
    
    db = SessionLocal()
    
    try:
        # 1. 检查字段是否已存在
        print("\n1️⃣ 检查 ocr_status 字段是否已存在...")
        check_query = text("""
            SELECT COUNT(*) as count
            FROM information_schema.COLUMNS 
            WHERE TABLE_SCHEMA = DATABASE()
            AND TABLE_NAME = 'evidence' 
            AND COLUMN_NAME = 'ocr_status'
        """)
        result = db.execute(check_query).fetchone()
        
        if result[0] > 0:
            print("   ✅ ocr_status 字段已存在，跳过迁移")
            return True
        
        print("   ℹ️  ocr_status 字段不存在，开始添加...")
        
        # 2. 添加字段
        print("\n2️⃣ 添加 ocr_status 字段...")
        add_column_query = text("""
            ALTER TABLE evidence 
            ADD COLUMN ocr_status VARCHAR(20) DEFAULT 'uploaded' 
            COMMENT 'OCR识别状态: uploaded(已上传), processing(识别中), completed(已完成), failed(失败)'
        """)
        db.execute(add_column_query)
        db.commit()
        print("   ✅ 字段添加成功")
        
        # 3. 更新现有记录
        print("\n3️⃣ 更新现有记录的默认值...")
        update_query = text("""
            UPDATE evidence 
            SET ocr_status = 'uploaded' 
            WHERE ocr_status IS NULL
        """)
        result = db.execute(update_query)
        db.commit()
        print(f"   ✅ 已更新 {result.rowcount} 条记录")
        
        # 4. 添加索引
        print("\n4️⃣ 添加索引...")
        try:
            index_query = text("""
                CREATE INDEX idx_evidence_ocr_status ON evidence(ocr_status)
            """)
            db.execute(index_query)
            db.commit()
            print("   ✅ 索引创建成功")
        except Exception as e:
            if "Duplicate key name" in str(e):
                print("   ℹ️  索引已存在，跳过创建")
            else:
                raise
        
        # 5. 验证迁移结果
        print("\n5️⃣ 验证迁移结果...")
        verify_query = text("""
            SELECT 
                COUNT(*) as total_records,
                COUNT(CASE WHEN ocr_status IS NOT NULL THEN 1 END) as records_with_status,
                COUNT(CASE WHEN ocr_status = 'uploaded' THEN 1 END) as uploaded_status
            FROM evidence
        """)
        result = db.execute(verify_query).fetchone()
        
        print(f"   📊 总记录数: {result[0]}")
        print(f"   📊 有状态的记录数: {result[1]}")
        print(f"   📊 状态为'uploaded'的记录数: {result[2]}")
        
        if result[0] == result[1] == result[2]:
            print("   ✅ 验证通过：所有记录都已正确设置状态")
        else:
            print("   ⚠️  警告：部分记录状态可能不正确")
        
        print("\n" + "=" * 60)
        print("✅ 数据库迁移完成！")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n❌ 迁移失败: {str(e)}")
        db.rollback()
        import traceback
        traceback.print_exc()
        return False
        
    finally:
        db.close()


if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)
