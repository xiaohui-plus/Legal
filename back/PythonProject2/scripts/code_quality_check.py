"""
代码质量检查脚本
使用pylint和flake8检查代码规范
"""

import subprocess
import sys
import os
from pathlib import Path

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
        if result.stderr:
            print(result.stderr)
            
        return result.returncode == 0
    except Exception as e:
        print(f"❌ 执行失败: {e}")
        return False

def check_dependencies():
    """检查并安装必要的依赖"""
    print("📦 检查代码质量工具...")
    
    tools = {
        'pylint': 'pylint',
        'flake8': 'flake8',
        'black': 'black',
        'mypy': 'mypy'
    }
    
    for tool_name, package_name in tools.items():
        try:
            __import__(tool_name)
            print(f"✅ {tool_name} 已安装")
        except ImportError:
            print(f"⚠️  {tool_name} 未安装，正在安装...")
            subprocess.run([sys.executable, "-m", "pip", "install", package_name], 
                         capture_output=True)

def run_pylint():
    """运行pylint检查"""
    print("\n" + "="*60)
    print("🔍 运行 Pylint 代码规范检查")
    print("="*60)
    
    # 检查api目录
    api_score = run_command(
        "pylint api --rcfile=.pylintrc --output-format=text",
        "检查 api/ 目录"
    )
    
    # 检查主要Python文件
    files = [
        "legal_answer.py",
        "config_loader.py",
        "logger.py"
    ]
    
    for file in files:
        if os.path.exists(file):
            run_command(
                f"pylint {file} --rcfile=.pylintrc",
                f"检查 {file}"
            )

def run_flake8():
    """运行flake8检查"""
    print("\n" + "="*60)
    print("🔍 运行 Flake8 代码风格检查")
    print("="*60)
    
    # 检查所有Python文件
    run_command(
        "flake8 api --max-line-length=100 --ignore=E501,W503",
        "检查 api/ 目录"
    )
    
    run_command(
        "flake8 *.py --max-line-length=100 --ignore=E501,W503",
        "检查根目录Python文件"
    )

def run_black_check():
    """运行black格式检查"""
    print("\n" + "="*60)
    print("🔍 运行 Black 代码格式检查")
    print("="*60)
    
    run_command(
        "black --check api",
        "检查 api/ 目录格式"
    )

def run_mypy():
    """运行mypy类型检查"""
    print("\n" + "="*60)
    print("🔍 运行 Mypy 类型检查")
    print("="*60)
    
    run_command(
        "mypy api --ignore-missing-imports",
        "检查 api/ 目录类型注解"
    )

def generate_report():
    """生成代码质量报告"""
    print("\n" + "="*60)
    print("📊 生成代码质量报告")
    print("="*60)
    
    report_content = """# 代码质量检查报告

## 检查时间
{timestamp}

## 检查工具
- Pylint: Python代码规范检查
- Flake8: PEP 8风格检查
- Black: 代码格式检查
- Mypy: 类型注解检查

## 检查结果

### Pylint检查
- 检查目录: api/, 根目录Python文件
- 配置文件: .pylintrc
- 评分标准: 10分制

### Flake8检查
- 检查目录: api/, 根目录Python文件
- 最大行长度: 100
- 忽略规则: E501, W503

### Black检查
- 检查目录: api/
- 格式标准: Black默认格式

### Mypy检查
- 检查目录: api/
- 忽略缺失导入

## 主要问题

### 1. 代码规范问题
- [ ] 待填写实际检查结果

### 2. 代码风格问题
- [ ] 待填写实际检查结果

### 3. 类型注解问题
- [ ] 待填写实际检查结果

## 改进建议

### 短期改进（1天）
1. 修复所有Flake8错误
2. 添加缺失的文档字符串
3. 修复明显的代码规范问题

### 中期改进（1周）
1. 提升Pylint评分到8分以上
2. 完善类型注解
3. 统一代码格式

### 长期改进（持续）
1. 建立代码审查流程
2. 集成CI/CD自动检查
3. 定期代码质量审计

## 下一步行动
1. [ ] 修复高优先级问题
2. [ ] 更新代码规范文档
3. [ ] 培训团队成员
4. [ ] 建立自动化检查

---
**报告生成**: {timestamp}
**检查工具版本**: 
- pylint: 待填写
- flake8: 待填写
- black: 待填写
- mypy: 待填写
"""
    
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    report_path = "CODE_QUALITY_REPORT.md"
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report_content.format(timestamp=timestamp))
    
    print(f"✅ 报告已生成: {report_path}")

def create_pylintrc():
    """创建pylint配置文件"""
    pylintrc_content = """[MASTER]
# 忽略的文件或目录
ignore=CVS,.git,__pycache__,venv,env

[MESSAGES CONTROL]
# 禁用的检查
disable=
    C0111,  # missing-docstring
    C0103,  # invalid-name
    R0903,  # too-few-public-methods
    R0913,  # too-many-arguments
    W0212,  # protected-access

[FORMAT]
# 最大行长度
max-line-length=100

# 缩进字符串
indent-string='    '

[BASIC]
# 好的变量名
good-names=i,j,k,ex,Run,_,id,db

[DESIGN]
# 最大参数数量
max-args=7

# 最大局部变量数量
max-locals=20

# 最大返回语句数量
max-returns=6

# 最大分支数量
max-branches=15
"""
    
    if not os.path.exists('.pylintrc'):
        with open('.pylintrc', 'w', encoding='utf-8') as f:
            f.write(pylintrc_content)
        print("✅ 已创建 .pylintrc 配置文件")

def main():
    """主函数"""
    print("="*60)
    print("🚀 法律AI系统代码质量检查")
    print("="*60)
    
    # 检查依赖
    check_dependencies()
    
    # 创建配置文件
    create_pylintrc()
    
    # 运行各项检查
    print("\n开始代码质量检查...\n")
    
    # 1. Pylint检查
    run_pylint()
    
    # 2. Flake8检查
    run_flake8()
    
    # 3. Black检查
    run_black_check()
    
    # 4. Mypy检查
    run_mypy()
    
    # 生成报告
    generate_report()
    
    print("\n" + "="*60)
    print("✅ 代码质量检查完成！")
    print("📊 请查看 CODE_QUALITY_REPORT.md 获取详细报告")
    print("="*60)

if __name__ == "__main__":
    main()
