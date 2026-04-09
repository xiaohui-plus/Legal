#!/usr/bin/env python3
"""
搜索需要的法律文档
"""

from pathlib import Path

# 需要的法律文档
REQUIRED_LAWS = [
    "中华人民共和国刑法",
    "中华人民共和国民法典",
    "中华人民共和国行政处罚法",
    "中华人民共和国消费者权益保护法",
    "中华人民共和国社会保险法",
    "中华人民共和国著作权法",
    "中华人民共和国公司法",
    "中华人民共和国劳动法",
    "中华人民共和国劳动合同法",
]

backup_dir = Path(r"D:\pycharm\python项目\PythonProject2\备份法律文件")

print("搜索重点法律文档...\n")

for law in REQUIRED_LAWS:
    print(f"🔍 搜索: {law}")
    
    # 搜索包含该法律名称的文件
    found_files = []
    for file in backup_dir.glob('*.docx'):
        if law in file.stem:
            found_files.append(file)
    
    for file in backup_dir.glob('*.doc'):
        if law in file.stem:
            found_files.append(file)
    
    if found_files:
        print(f"  ✅ 找到 {len(found_files)} 个匹配文件:")
        for f in found_files[:3]:  # 只显示前3个
            print(f"     - {f.name}")
        if len(found_files) > 3:
            print(f"     ... 还有 {len(found_files) - 3} 个")
    else:
        print(f"  ❌ 未找到")
    
    print()
