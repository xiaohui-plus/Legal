"""
自动检测MySQL连接信息
"""

import subprocess
import re
import os


def check_mysql_service():
    """检查MySQL服务状态"""
    print("=" * 60)
    print("检查MySQL服务状态")
    print("=" * 60)
    
    try:
        # 检查MySQL服务
        result = subprocess.run(
            ['powershell', '-Command', 'Get-Service -Name "*mysql*" | Select-Object Name, Status, DisplayName'],
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        
        if result.returncode == 0 and result.stdout:
            print("\n✅ 找到MySQL服务:")
            print(result.stdout)
            return True
        else:
            print("\n❌ 未找到MySQL服务")
            return False
            
    except Exception as e:
        print(f"\n❌ 检查失败: {e}")
        return False


def check_mysql_version():
    """检查MySQL版本"""
    print("\n" + "=" * 60)
    print("检查MySQL版本")
    print("=" * 60)
    
    try:
        result = subprocess.run(
            ['mysql', '--version'],
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        
        if result.returncode == 0:
            print(f"\n✅ MySQL版本信息:")
            print(result.stdout.strip())
            return True
        else:
            print("\n⚠️  无法获取MySQL版本（可能未添加到PATH）")
            return False
            
    except FileNotFoundError:
        print("\n⚠️  mysql命令不可用（未添加到PATH）")
        return False
    except Exception as e:
        print(f"\n❌ 检查失败: {e}")
        return False


def get_mysql_port():
    """获取MySQL端口"""
    print("\n" + "=" * 60)
    print("检查MySQL端口")
    print("=" * 60)
    
    try:
        # 尝试通过netstat查看3306端口
        result = subprocess.run(
            ['netstat', '-ano'],
            capture_output=True,
            text=True,
            encoding='gbk'  # Windows中文系统使用gbk
        )
        
        if result.returncode == 0:
            lines = result.stdout.split('\n')
            mysql_ports = []
            
            for line in lines:
                if ':3306' in line and 'LISTENING' in line:
                    mysql_ports.append(line.strip())
            
            if mysql_ports:
                print("\n✅ MySQL正在监听端口 3306:")
                for port_info in mysql_ports[:3]:  # 只显示前3个
                    print(f"  {port_info}")
                return 3306
            else:
                print("\n⚠️  未检测到3306端口监听")
                print("   MySQL可能使用其他端口")
                return None
        
    except Exception as e:
        print(f"\n⚠️  无法检测端口: {e}")
        return None


def check_mysql_config():
    """查找MySQL配置文件"""
    print("\n" + "=" * 60)
    print("查找MySQL配置文件")
    print("=" * 60)
    
    # 常见的MySQL配置文件位置
    possible_paths = [
        r"C:\ProgramData\MySQL\MySQL Server 8.0\my.ini",
        r"C:\Program Files\MySQL\MySQL Server 8.0\my.ini",
        r"C:\MySQL\my.ini",
        r"C:\Windows\my.ini",
    ]
    
    found = False
    for path in possible_paths:
        if os.path.exists(path):
            print(f"\n✅ 找到配置文件: {path}")
            found = True
            
            # 尝试读取端口配置
            try:
                with open(path, 'r', encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    port_match = re.search(r'port\s*=\s*(\d+)', content)
                    if port_match:
                        print(f"   配置的端口: {port_match.group(1)}")
            except Exception as e:
                print(f"   无法读取配置文件: {e}")
    
    if not found:
        print("\n⚠️  未找到常见位置的配置文件")
        print("   配置文件可能在其他位置")


def print_summary():
    """打印配置总结"""
    print("\n" + "=" * 60)
    print("📋 MySQL连接信息总结")
    print("=" * 60)
    
    print("\n根据检测结果，你的MySQL配置应该是:")
    print("\n┌─────────────────────────────────────┐")
    print("│  主机地址: localhost                │")
    print("│  端口:     3306                      │")
    print("│  用户名:   root                      │")
    print("│  密码:     [你安装时设置的密码]     │")
    print("│  数据库:   legal_ai_db (需要创建)   │")
    print("└─────────────────────────────────────┘")
    
    print("\n💡 提示:")
    print("  1. 主机地址使用 'localhost' 或 '127.0.0.1'")
    print("  2. 端口通常是 3306")
    print("  3. 用户名通常是 'root'")
    print("  4. 密码是你安装MySQL时设置的")
    
    print("\n🚀 下一步:")
    print("  运行配置向导: python setup_mysql.py")


def main():
    """主函数"""
    print("\n🔍 自动检测MySQL连接信息\n")
    
    # 1. 检查服务
    service_ok = check_mysql_service()
    
    # 2. 检查版本
    version_ok = check_mysql_version()
    
    # 3. 检查端口
    port = get_mysql_port()
    
    # 4. 查找配置文件
    check_mysql_config()
    
    # 5. 打印总结
    print_summary()
    
    # 6. 提供测试命令
    print("\n" + "=" * 60)
    print("🧪 测试MySQL连接")
    print("=" * 60)
    print("\n在命令行中运行以下命令测试连接:")
    print("  mysql -u root -p")
    print("\n然后输入密码，如果能登录成功，说明配置正确。")
    
    if not service_ok:
        print("\n⚠️  警告: MySQL服务未运行或未安装")
        print("   请先安装并启动MySQL服务")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n已取消")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
