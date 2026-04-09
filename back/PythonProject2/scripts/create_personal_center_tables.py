"""
个人中心数据库表创建脚本
创建时间: 2026-02-09
"""

import pymysql
from config_loader import get_config

def create_personal_center_tables():
    """创建个人中心所需的所有数据库表"""
    
    # 获取数据库配置
    db_config = {
        'host': get_config('database.mysql.host', 'localhost'),
        'port': get_config('database.mysql.port', 3306),
        'user': get_config('database.mysql.user', 'root'),
        'password': get_config('database.mysql.password', ''),
        'database': get_config('database.mysql.database', 'legal_ai_db')
    }
    
    # 连接数据库
    connection = pymysql.connect(
        host=db_config['host'],
        port=db_config['port'],
        user=db_config['user'],
        password=db_config['password'],
        database=db_config['database'],
        charset='utf8mb4'
    )
    
    try:
        with connection.cursor() as cursor:
            # 1. 扩展users表（添加新字段）
            print("扩展users表...")
            # 检查字段是否存在，不存在则添加
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN real_name VARCHAR(100)")
            except:
                pass  # 字段已存在
            
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN id_card_number VARCHAR(18)")
            except:
                pass
            
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN real_name_verified BOOLEAN DEFAULT FALSE")
            except:
                pass
            
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN privacy_mode VARCHAR(50) DEFAULT 'normal'")
            except:
                pass
            
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN master_key_salt VARCHAR(255)")
            except:
                pass
            
            # 2. 创建consultations表（咨询记录）
            print("创建consultations表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS consultations (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id INT NOT NULL,
                    category VARCHAR(100) NOT NULL,
                    title VARCHAR(255),
                    message_count INT DEFAULT 0,
                    is_encrypted BOOLEAN DEFAULT FALSE,
                    is_hidden BOOLEAN DEFAULT FALSE,
                    burn_after_reading BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id),
                    INDEX idx_category (category),
                    INDEX idx_created_at (created_at DESC)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # 3. 创建messages表（消息）
            print("创建messages表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id VARCHAR(36) PRIMARY KEY,
                    consultation_id VARCHAR(36) NOT NULL,
                    role VARCHAR(20) NOT NULL,
                    content TEXT NOT NULL,
                    has_feedback BOOLEAN DEFAULT FALSE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (consultation_id) REFERENCES consultations(id) ON DELETE CASCADE,
                    INDEX idx_consultation_id (consultation_id),
                    FULLTEXT INDEX idx_content_fulltext (content)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # 4. 创建user_documents表（个人中心文书）
            print("创建user_documents表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_documents (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id INT NOT NULL,
                    title VARCHAR(255) NOT NULL,
                    type VARCHAR(100) NOT NULL,
                    current_version INT DEFAULT 1,
                    file_size BIGINT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id),
                    INDEX idx_type (type)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # 5. 创建user_document_versions表（个人中心文书版本）
            print("创建user_document_versions表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS user_document_versions (
                    id VARCHAR(36) PRIMARY KEY,
                    document_id VARCHAR(36) NOT NULL,
                    version_number INT NOT NULL,
                    file_path VARCHAR(500) NOT NULL,
                    file_size BIGINT NOT NULL,
                    file_format VARCHAR(20) NOT NULL,
                    notes TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (document_id) REFERENCES user_documents(id) ON DELETE CASCADE,
                    INDEX idx_document_id (document_id),
                    UNIQUE KEY idx_document_version (document_id, version_number)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # 6. 创建evidence表（证据）
            print("创建evidence表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS evidence (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id INT NOT NULL,
                    case_id VARCHAR(100),
                    case_name VARCHAR(255),
                    file_name VARCHAR(255) NOT NULL,
                    file_type VARCHAR(50) NOT NULL,
                    file_size BIGINT NOT NULL,
                    file_path VARCHAR(500) NOT NULL,
                    encrypted_key TEXT NOT NULL,
                    encryption_nonce VARCHAR(255) NOT NULL,
                    tags JSON,
                    notes TEXT,
                    thumbnail_url VARCHAR(500),
                    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id),
                    INDEX idx_case_id (case_id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # 7. 创建favorites表（收藏）
            print("创建favorites表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS favorites (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id INT NOT NULL,
                    type VARCHAR(50) NOT NULL,
                    content_id VARCHAR(255),
                    title VARCHAR(500) NOT NULL,
                    content TEXT NOT NULL,
                    url VARCHAR(500),
                    notes TEXT,
                    tags JSON,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id),
                    INDEX idx_type (type)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # 8. 创建calculations表（计算历史）
            print("创建calculations表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS calculations (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id INT NOT NULL,
                    tool_type VARCHAR(100) NOT NULL,
                    tool_name VARCHAR(100) NOT NULL,
                    input_data JSON NOT NULL,
                    result_data JSON NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id),
                    INDEX idx_tool_type (tool_type)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # 9. 创建service_requests表（人工服务请求）
            print("创建service_requests表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS service_requests (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id INT NOT NULL,
                    consultation_id VARCHAR(36),
                    urgency VARCHAR(20) NOT NULL,
                    description TEXT NOT NULL,
                    status VARCHAR(50) NOT NULL DEFAULT 'pending',
                    lawyer_name VARCHAR(100),
                    lawyer_phone VARCHAR(20),
                    lawyer_firm VARCHAR(200),
                    summary TEXT,
                    progress TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (consultation_id) REFERENCES consultations(id) ON DELETE SET NULL,
                    INDEX idx_user_id (user_id),
                    INDEX idx_status (status)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # 10. 创建feedback表（反馈）
            print("创建feedback表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS feedback (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id INT NOT NULL,
                    message_id VARCHAR(36),
                    error_type VARCHAR(100) NOT NULL,
                    description TEXT NOT NULL,
                    status VARCHAR(50) DEFAULT 'pending',
                    admin_response TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    resolved_at TIMESTAMP NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    FOREIGN KEY (message_id) REFERENCES messages(id) ON DELETE SET NULL,
                    INDEX idx_user_id (user_id),
                    INDEX idx_status (status)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # 11. 创建login_devices表（登录设备）
            print("创建login_devices表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS login_devices (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id INT NOT NULL,
                    device_name VARCHAR(255) NOT NULL,
                    device_type VARCHAR(50) NOT NULL,
                    browser VARCHAR(100),
                    os VARCHAR(100),
                    ip_address VARCHAR(45),
                    location VARCHAR(100),
                    last_active_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    is_current BOOLEAN DEFAULT FALSE,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            # 12. 创建data_exports表（数据导出）
            print("创建data_exports表...")
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS data_exports (
                    id VARCHAR(36) PRIMARY KEY,
                    user_id INT NOT NULL,
                    status VARCHAR(50) NOT NULL DEFAULT 'processing',
                    file_path VARCHAR(500),
                    file_size BIGINT,
                    expires_at TIMESTAMP NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    completed_at TIMESTAMP NULL,
                    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                    INDEX idx_user_id (user_id),
                    INDEX idx_status (status)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
            """)
            
            connection.commit()
            print("\n✅ 所有表创建成功！")
            
            # 显示创建的表
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()
            print("\n📊 数据库中的表：")
            for table in tables:
                print(f"  - {table[0]}")
                
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        connection.rollback()
    finally:
        connection.close()

if __name__ == "__main__":
    print("=" * 60)
    print("个人中心数据库表创建脚本")
    print("=" * 60)
    print()
    
    create_personal_center_tables()
    
    print("\n" + "=" * 60)
    print("完成！")
    print("=" * 60)
