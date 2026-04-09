"""
依赖检查和更新脚本
检查依赖版本、安全漏洞、未使用的依赖
"""

import subprocess
import sys
import json
from datetime import datetime

def run_command(command, description):
    """运行命令并返回结果"""
    print(f"\n{'='*60}")
    print(f"🔍 {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            encoding='utf-8'
        )
        
        if result.stdout:
            print(result.stdout)
        if result.stderr and result.returncode != 0:
            print(f"⚠️  {result.stderr}")
            
        return result.returncode == 0, result.stdout
    except Exception as e:
        print(f"❌ 执行失败: {e}")
        return False, ""

def check_outdated_packages():
    """检查过期的包"""
    print("\n" + "="*60)
    print("📦 检查过期的依赖包")
    print("="*60)
    
    success, output = run_command(
        "pip list --outdated --format=json",
        "获取过期包列表"
    )
    
    if success and output:
        try:
            outdated = json.loads(output)
            if outdated:
                print(f"\n发现 {len(outdated)} 个可更新的包:\n")
                print(f"{'包名':<30} {'当前版本':<15} {'最新版本':<15}")
                print("-" * 60)
                for pkg in outdated:
                    print(f"{pkg['name']:<30} {pkg['version']:<15} {pkg['latest_version']:<15}")
                return outdated
            else:
                print("✅ 所有包都是最新版本")
                return []
        except json.JSONDecodeError:
            print("⚠️  无法解析输出")
            return []
    return []

def check_security_vulnerabilities():
    """检查安全漏洞"""
    print("\n" + "="*60)
    print("🔒 检查安全漏洞")
    print("="*60)
    
    # 检查safety是否安装
    try:
        __import__('safety')
    except ImportError:
        print("⚠️  safety未安装，正在安装...")
        subprocess.run([sys.executable, "-m", "pip", "install", "safety"], 
                      capture_output=True)
    
    success, output = run_command(
        "safety check --json",
        "使用Safety检查已知漏洞"
    )
    
    if success:
        print("✅ 未发现已知安全漏洞")
    else:
        print("⚠️  发现安全漏洞，请查看上面的详细信息")

def check_unused_dependencies():
    """检查未使用的依赖"""
    print("\n" + "="*60)
    print("🧹 检查未使用的依赖")
    print("="*60)
    
    # 检查pipdeptree是否安装
    try:
        __import__('pipdeptree')
    except ImportError:
        print("⚠️  pipdeptree未安装，正在安装...")
        subprocess.run([sys.executable, "-m", "pip", "install", "pipdeptree"], 
                      capture_output=True)
    
    run_command(
        "pipdeptree --warn silence",
        "显示依赖树"
    )

def generate_requirements():
    """生成requirements.txt"""
    print("\n" + "="*60)
    print("📝 生成依赖清单")
    print("="*60)
    
    success, output = run_command(
        "pip freeze",
        "导出当前环境依赖"
    )
    
    if success:
        with open("requirements-freeze.txt", "w", encoding="utf-8") as f:
            f.write(output)
        print("✅ 已生成 requirements-freeze.txt")

def update_package(package_name):
    """更新指定包"""
    print(f"\n更新 {package_name}...")
    success, _ = run_command(
        f"pip install --upgrade {package_name}",
        f"更新 {package_name}"
    )
    return success

def generate_report(outdated_packages):
    """生成依赖报告"""
    print("\n" + "="*60)
    print("📊 生成依赖报告")
    print("="*60)
    
    report = f"""# 依赖检查报告

## 检查时间
{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

## 过期包统计
- 总数: {len(outdated_packages)}

## 过期包列表

| 包名 | 当前版本 | 最新版本 | 类型 |
|------|---------|---------|------|
"""
    
    for pkg in outdated_packages:
        pkg_type = "核心依赖" if pkg['name'] in ['fastapi', 'sqlalchemy', 'chromadb'] else "其他"
        report += f"| {pkg['name']} | {pkg['version']} | {pkg['latest_version']} | {pkg_type} |\n"
    
    report += """
## 更新建议

### 高优先级（立即更新）
- 有安全漏洞的包
- 核心框架包（FastAPI, SQLAlchemy等）

### 中优先级（本周更新）
- 功能增强的包
- 性能优化的包

### 低优先级（可选更新）
- 小版本更新
- 非关键依赖

## 更新命令

```bash
# 更新所有包（谨慎使用）
pip install --upgrade -r requirements.txt

# 更新单个包
pip install --upgrade <package_name>

# 更新并测试
pip install --upgrade <package_name>
pytest tests/
```

## 注意事项

1. 更新前备份当前环境
2. 更新后运行完整测试
3. 检查API兼容性
4. 更新文档

---
**报告生成**: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
"""
    
    with open("DEPENDENCY_REPORT.md", "w", encoding="utf-8") as f:
        f.write(report)
    
    print("✅ 已生成 DEPENDENCY_REPORT.md")

def main():
    """主函数"""
    print("="*60)
    print("🚀 依赖检查和更新工具")
    print("="*60)
    
    # 1. 检查过期包
    outdated = check_outdated_packages()
    
    # 2. 检查安全漏洞
    check_security_vulnerabilities()
    
    # 3. 检查未使用的依赖
    check_unused_dependencies()
    
    # 4. 生成requirements
    generate_requirements()
    
    # 5. 生成报告
    generate_report(outdated)
    
    # 6. 询问是否更新
    if outdated:
        print("\n" + "="*60)
        print("是否要更新包？")
        print("="*60)
        print("1. 更新所有包")
        print("2. 选择性更新")
        print("3. 不更新")
        
        choice = input("\n请选择 (1/2/3): ").strip()
        
        if choice == "1":
            print("\n⚠️  更新所有包可能导致兼容性问题")
            confirm = input("确认更新所有包？(yes/no): ").strip().lower()
            if confirm == "yes":
                for pkg in outdated:
                    update_package(pkg['name'])
        elif choice == "2":
            print("\n请输入要更新的包名（用空格分隔）:")
            packages = input().strip().split()
            for pkg in packages:
                update_package(pkg)
    
    print("\n" + "="*60)
    print("✅ 依赖检查完成！")
    print("📊 请查看 DEPENDENCY_REPORT.md 获取详细报告")
    print("="*60)

if __name__ == "__main__":
    main()
