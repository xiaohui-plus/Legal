#!/usr/bin/env python3
"""
环境检查脚本
检查Python环境和依赖包是否正确安装
"""

import sys
import subprocess
from pathlib import Path

def check_python_version():
    """检查Python版本"""
    print("=" * 50)
    print("检查Python版本...")
    print("=" * 50)
    
    version = sys.version_info
    print(f"当前Python版本: {version.major}.{version.minor}.{version.micro}")
    
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python版本过低，需要3.8或更高版本")
        return False
    else:
        print("✅ Python版本符合要求")
        return True

def check_required_packages():
    """检查必需的包是否安装"""
    print("\n" + "=" * 50)
    print("检查必需的包...")
    print("=" * 50)
    
    required_packages = [
        'fastapi',
        'uvicorn',
        'sqlalchemy',
        'pymysql',
        'pydantic',
        'python-dotenv',
        'python-jose',
        'passlib',
        'chromadb',
        'requests',
        'openai',
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - 未安装")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n缺少 {len(missing_packages)} 个包:")
        for pkg in missing_packages:
            print(f"  - {pkg}")
        return False
    else:
        print("\n✅ 所有必需的包都已安装")
        return True

def check_optional_packages():
    """检查可选的包"""
    print("\n" + "=" * 50)
    print("检查可选的包...")
    print("=" * 50)
    
    optional_packages = {
        'paddleocr': 'OCR功能',
        'opencv': 'OpenCV图像处理',
        'redis': 'Redis缓存',
    }
    
    for package, description in optional_packages.items():
        try:
            __import__(package.replace('-', '_'))
            print(f"✅ {package} ({description})")
        except ImportError:
            print(f"⚠️  {package} ({description}) - 未安装（可选）")

def check_config_files():
    """检查配置文件"""
    print("\n" + "=" * 50)
    print("检查配置文件...")
    print("=" * 50)
    
    config_files = [
        '.env',
        'config.yaml',
        'requirements.txt',
    ]
    
    all_exist = True
    for file in config_files:
        if Path(file).exists():
            print(f"✅ {file}")
        else:
            print(f"❌ {file} - 不存在")
            all_exist = False
    
    return all_exist

def check_env_variables():
    """检查环境变量"""
    print("\n" + "=" * 50)
    print("检查环境变量...")
    print("=" * 50)
    
    try:
        from dotenv import load_dotenv
        import os
        
        load_dotenv()
        
        required_vars = [
            'ZHIPU_API_KEY',
            'JWT_SECRET_KEY',
        ]
        
        missing_vars = []
        for var in required_vars:
            value = os.getenv(var)
            if value and value != f'your_{var.lower()}_here':
                print(f"✅ {var}")
            else:
                print(f"❌ {var} - 未配置")
                missing_vars.append(var)
        
        if missing_vars:
            print(f"\n缺少 {len(missing_vars)} 个环境变量")
            return False
        else:
            print("\n✅ 所有必需的环境变量都已配置")
            return True
            
    except Exception as e:
        print(f"❌ 检查环境变量时出错: {e}")
        return False

def get_package_versions():
    """获取已安装包的版本"""
    print("\n" + "=" * 50)
    print("已安装包的版本...")
    print("=" * 50)
    
    try:
        result = subprocess.run(
            [sys.executable, '-m', 'pip', 'list', '--format=freeze'],
            capture_output=True,
            text=True
        )
        
        packages = result.stdout.strip().split('\n')
        key_packages = [
            'fastapi', 'uvicorn', 'sqlalchemy', 'pydantic',
            'chromadb', 'openai', 'zhipuai'
        ]
        
        for line in packages:
            for pkg in key_packages:
                if line.lower().startswith(pkg.lower()):
                    print(f"  {line}")
                    
    except Exception as e:
        print(f"❌ 获取包版本时出错: {e}")

def main():
    """主函数"""
    print("\n" + "=" * 50)
    print("法律AI系统 - 环境检查")
    print("=" * 50)
    
    checks = [
        ("Python版本", check_python_version()),
        ("必需的包", check_required_packages()),
        ("配置文件", check_config_files()),
        ("环境变量", check_env_variables()),
    ]
    
    check_optional_packages()
    get_package_versions()
    
    print("\n" + "=" * 50)
    print("检查结果汇总")
    print("=" * 50)
    
    all_passed = True
    for name, passed in checks:
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"{name}: {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "=" * 50)
    if all_passed:
        print("✅ 环境检查全部通过！可以启动服务。")
        print("\n启动命令:")
        print("  Windows: start_server_8001.bat")
        print("  Linux:   bash start_server_8001.sh")
    else:
        print("❌ 环境检查未通过，请先解决上述问题。")
        print("\n安装依赖:")
        print("  pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple")
    print("=" * 50)
    
    return 0 if all_passed else 1

if __name__ == '__main__':
    sys.exit(main())
