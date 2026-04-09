"""
MySQL数据库配置向导
"""

import os
import sys
from pathlib import Path
import getpass


def update_env_file(mysql_config):
    """更新.env文件中的MySQL配置"""
    env_path = Path('.env')
    
    if not env_path.exists():
        print("❌ .env 文件不存在")
        return False
    
    # 读取现有内容
    with open(env_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # 更新MySQL配置
    updated_lines = []
    for line in lines:
        if line.startswith('MYSQL_HOST='):
            updated_lines.append(f"MYSQL_HOST={mysql_config['host']}\n")
        elif line.startswith('MYSQL_PORT='):
            updated_lines.append(f"MYSQL_PORT={mysql_config['port']}\n")
        elif line.startswith('MYSQL_USER='):
            updated_lines.append(f"MYSQL_USER={mysql_config['user']}\n")
        elif line.startswith('MYSQL_PASSWORD='):
            updated_lines.append(f"MYSQL_PASSWORD={mysql_config['password']}\n")
        elif line.startswith('MYSQL_DATABASE='):
            updated_lines.append(f"MYSQL_DATABASE={mysql_config['database']}\n")
        else:
            updated_lines.append(line)
    
    # 写回文件
    with open(env_path, 'w', encoding='utf-8') as f:
        f.writelines(updated_lines)
    
    print("✅ .env 文件已更新")
    return True


def update_config_yaml():
    """更新config.yaml启用MySQL"""
    config_path = Path('config.yaml')
    
    if not config_path.exists():
        print("❌ config.yaml 文件不存在")
        return False
    
    # 读取现有内容
    with open(config_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 替换数据库类型
    if 'type: "sqlite"' in content:
        content = content.replace('type: "sqlite"', 'type: "mysql"')
        
        # 写回文件
        with open(config_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        print("✅ config.yaml 已更新为使用MySQL")
        return True
    elif 'type: "mysql"' in content:
        print("ℹ️  config.yaml 已经配置为使用MySQL")
        return True
    else:
        print("⚠️  无法在config.yaml中找到数据库类型配置")
        return False


def test_mysql_connection(mysql_config):
    """测试MySQL连接"""
    try:
        import pymysql
        
        print("\n🔧 测试MySQL连接...")
        
        # 尝试连接
        connection = pymysql.connect(
            host=mysql_config['host'],
            port=int(mysql_config['port']),
            user=mysql_config['user'],
            password=mysql_config['password'],
            charset='utf8mb4'
        )
        
        print("✅ MySQL连接成功")
        
        # 检查数据库是否存在
        cursor = connection.cursor()
        cursor.execute(f"SHOW DATABASES LIKE '{mysql_config['database']}'")
        result = cursor.fetchone()
        
        if result:
            print(f"✅ 数据库 '{mysql_config['database']}' 已存在")
        else:
            print(f"⚠️  数据库 '{mysql_config['database']}' 不存在")
            create = input(f"是否创建数据库 '{mysql_config['database']}'? (y/n): ").lower()
            
            if create == 'y':
                cursor.execute(
                    f"CREATE DATABASE {mysql_config['database']} "
                    f"CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                )
                print(f"✅ 数据库 '{mysql_config['database']}' 创建成功")
        
        cursor.close()
        connection.close()
        
        return True
        
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("MySQL数据库配置向导")
    print("=" * 60)
    
    # 获取MySQL配置
    print("\n请输入MySQL连接信息:")
    print("(直接按回车使用默认值)")
    
    mysql_config = {
        'host': input("主机地址 [localhost]: ").strip() or 'localhost',
        'port': input("端口 [3306]: ").strip() or '3306',
        'user': input("用户名 [root]: ").strip() or 'root',
        'password': getpass.getpass("密码: ").strip(),
        'database': input("数据库名 [legal_ai_db]: ").strip() or 'legal_ai_db'
    }
    
    if not mysql_config['password']:
        print("❌ 密码不能为空")
        return
    
    print("\n配置信息:")
    print(f"  主机: {mysql_config['host']}")
    print(f"  端口: {mysql_config['port']}")
    print(f"  用户: {mysql_config['user']}")
    print(f"  密码: {'*' * len(mysql_config['password'])}")
    print(f"  数据库: {mysql_config['database']}")
    
    confirm = input("\n确认配置? (y/n): ").lower()
    if confirm != 'y':
        print("已取消")
        return
    
    # 测试连接
    if not test_mysql_connection(mysql_config):
        print("\n❌ MySQL连接测试失败，请检查配置")
        return
    
    # 更新配置文件
    print("\n📝 更新配置文件...")
    update_env_file(mysql_config)
    update_config_yaml()
    
    print("\n" + "=" * 60)
    print("✅ MySQL配置完成！")
    print("=" * 60)
    print("\n下一步:")
    print("  1. 运行: python api/database.py  (初始化数据库表)")
    print("  2. 运行: python test_mysql_connection.py  (测试完整功能)")
    print("  3. 重启后端服务")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n已取消")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
