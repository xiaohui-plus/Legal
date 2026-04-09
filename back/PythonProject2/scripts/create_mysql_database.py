"""
创建MySQL数据库
"""

import pymysql
import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def create_database():
    """创建MySQL数据库"""
    
    # 从环境变量读取配置
    host = os.getenv('MYSQL_HOST', 'localhost')
    port = int(os.getenv('MYSQL_PORT', 3306))
    user = os.getenv('MYSQL_USER', 'root')
    password = os.getenv('MYSQL_PASSWORD', '')
    database = os.getenv('MYSQL_DATABASE', 'legal_ai_db')
    
    print("=" * 60)
    print("创建MySQL数据库")
    print("=" * 60)
    print(f"\n连接信息:")
    print(f"  主机: {host}")
    print(f"  端口: {port}")
    print(f"  用户: {user}")
    print(f"  数据库: {database}")
    
    try:
        # 连接到MySQL服务器（不指定数据库）
        print(f"\n正在连接到MySQL服务器...")
        connection = pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            charset='utf8mb4'
        )
        
        print("✅ 连接成功")
        
        # 创建数据库
        with connection.cursor() as cursor:
            # 检查数据库是否存在
            cursor.execute(f"SHOW DATABASES LIKE '{database}'")
            result = cursor.fetchone()
            
            if result:
                print(f"\n⚠️  数据库 '{database}' 已存在")
                response = input("是否删除并重新创建？(y/N): ").strip().lower()
                
                if response == 'y':
                    print(f"正在删除数据库 '{database}'...")
                    cursor.execute(f"DROP DATABASE {database}")
                    print("✅ 数据库已删除")
                else:
                    print("保留现有数据库")
                    connection.close()
                    return True
            
            # 创建数据库
            print(f"\n正在创建数据库 '{database}'...")
            cursor.execute(
                f"CREATE DATABASE {database} "
                f"CHARACTER SET utf8mb4 "
                f"COLLATE utf8mb4_unicode_ci"
            )
            print(f"✅ 数据库 '{database}' 创建成功")
        
        connection.close()
        
        print("\n" + "=" * 60)
        print("✅ 数据库创建完成！")
        print("=" * 60)
        print("\n下一步:")
        print("  1. 运行: python test_mysql_connection.py")
        print("  2. 运行: python api/database.py")
        print("  3. 重启后端服务")
        
        return True
        
    except pymysql.err.OperationalError as e:
        print(f"\n❌ 连接失败: {e}")
        print("\n请检查:")
        print("  1. MySQL服务是否已启动")
        print("  2. .env 文件中的用户名和密码是否正确")
        print("  3. 用户是否有创建数据库的权限")
        return False
        
    except Exception as e:
        print(f"\n❌ 创建数据库失败: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    try:
        create_database()
    except KeyboardInterrupt:
        print("\n\n操作已取消")
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
