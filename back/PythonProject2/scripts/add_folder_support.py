"""
添加文件夹支持的数据库迁移脚本
"""

import pymysql
import os
from dotenv import load_dotenv

load_dotenv()

def migrate_database():
    """执行数据库迁移"""
    
    # 连接数据库
    connection = pymysql.connect(
        host=os.getenv('MYSQL_HOST', 'localhost'),
        port=int(os.getenv('MYSQL_PORT', 3306)),
        user=os.getenv('MYSQL_USER', 'root'),
        password=os.getenv('MYSQL_PASSWORD', ''),
        database=os.getenv('MYSQL_DATABASE', 'legal_ai_db'),
        charset='utf8mb4'
    )
    
    try:
        with connection.cursor() as cursor:
            print("开始数据库迁移...")
            
            # 1. 创建证据文件夹表
            print("\n1. 创建 evidence_folders 表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS evidence_folders (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id INT NOT NULL,
                    name VARCHAR(100) NOT NULL,
                    icon VARCHAR(10) DEFAULT '📁',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            print("   ✅ evidence_folders 表创建成功")
            
            # 2. 创建下载任务表
            print("\n2. 创建 download_tasks 表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS download_tasks (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id INT NOT NULL,
                    task_type VARCHAR(20) NOT NULL,
                    status VARCHAR(20) DEFAULT 'pending',
                    progress INT DEFAULT 0,
                    total_count INT DEFAULT 0,
                    completed_count INT DEFAULT 0,
                    file_path VARCHAR(500),
                    expires_at TIMESTAMP NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id),
                    INDEX idx_status (status)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            print("   ✅ download_tasks 表创建成功")
            
            # 3. 检查 evidence 表是否已有 folder_id 字段
            print("\n3. 检查 evidence 表...")
            cursor.execute("""
                SELECT COUNT(*) as count
                FROM information_schema.COLUMNS
                WHERE TABLE_SCHEMA = %s
                AND TABLE_NAME = 'evidence'
                AND COLUMN_NAME = 'folder_id'
            """, (os.getenv('MYSQL_DATABASE', 'legal_ai_db'),))
            
            result = cursor.fetchone()
            if result[0] == 0:
                print("   添加 folder_id 字段...")
                cursor.execute("""
                    ALTER TABLE evidence
                    ADD COLUMN folder_id VARCHAR(36) NULL AFTER encryption_nonce,
                    ADD FOREIGN KEY (folder_id) REFERENCES evidence_folders(id) ON DELETE SET NULL,
                    ADD INDEX idx_folder_id (folder_id)
                """)
                print("   ✅ folder_id 字段添加成功")
            else:
                print("   ✅ folder_id 字段已存在")
            
            # 提交事务
            connection.commit()
            
            print("\n" + "=" * 60)
            print("✅ 数据库迁移完成！")
            print("=" * 60)
            print("\n新增表:")
            print("  1. evidence_folders - 证据文件夹表")
            print("  2. download_tasks - 下载任务表")
            print("\n修改表:")
            print("  1. evidence - 添加 folder_id 字段")
            print("\n现在可以使用文件夹管理功能了！")
            
    except Exception as e:
        connection.rollback()
        print(f"\n❌ 迁移失败: {e}")
        raise
    finally:
        connection.close()

if __name__ == "__main__":
    migrate_database()
