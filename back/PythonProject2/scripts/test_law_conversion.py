#!/usr/bin/env python3
"""
测试法律文档转换
"""

import os
from pathlib import Path

# 目录路径
backup_dir = Path(r"D:\pycharm\python项目\PythonProject2\备份法律文件")
output_dir = Path(r"D:\pycharm\python项目\PythonProject2\laws_raw_docs")

print("=" * 60)
print("法律文档转换测试")
print("=" * 60)

# 检查备份目录
print(f"\n📁 检查备份目录: {backup_dir}")
if backup_dir.exists():
    print("✅ 目录存在")
    
    # 列出所有文档
    docx_files = list(backup_dir.glob('*.docx')) + list(backup_dir.glob('*.doc'))
    print(f"📄 找到 {len(docx_files)} 个文档\n")
    
    if docx_files:
        print("前10个文件:")
        for i, file in enumerate(sorted(docx_files)[:10], 1):
            print(f"  {i}. {file.name}")
        
        if len(docx_files) > 10:
            print(f"  ... 还有 {len(docx_files) - 10} 个文件")
    else:
        print("⚠️  未找到任何DOCX/DOC文件")
else:
    print("❌ 目录不存在")

# 检查输出目录
print(f"\n📁 检查输出目录: {output_dir}")
if output_dir.exists():
    print("✅ 目录存在")
    txt_files = list(output_dir.glob('*.txt'))
    print(f"📄 已有 {len(txt_files)} 个TXT文件")
else:
    print("⚠️  目录不存在（将自动创建）")

print("\n" + "=" * 60)
print("准备开始转换...")
print("=" * 60)
