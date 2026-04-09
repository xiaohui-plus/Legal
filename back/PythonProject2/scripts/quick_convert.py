#!/usr/bin/env python3
"""
快速转换工具 - 简化版
"""

from pathlib import Path
from docx import Document

def convert_one(docx_file, output_dir):
    """转换单个文件"""
    try:
        print(f"转换: {docx_file.name}")
        
        doc = Document(str(docx_file))
        text_lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        
        # 输出文件名
        law_name = docx_file.stem.split('_')[0]
        txt_file = output_dir / f"{law_name}.txt"
        
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(text_lines))
        
        print(f"✅ 成功: {txt_file.name}\n")
        return True
    except Exception as e:
        print(f"❌ 失败: {e}\n")
        return False


# 目录
backup_dir = Path(r"D:\pycharm\python项目\PythonProject2\备份法律文件")
output_dir = Path(r"D:\pycharm\python项目\PythonProject2\laws_raw_docs")
output_dir.mkdir(exist_ok=True)

# 需要的法律（简化列表）
laws = ["刑法", "民法典", "公司法", "劳动法", "劳动合同法"]

print("开始转换...\n")

for law in laws:
    # 搜索文件
    found = None
    for f in backup_dir.glob('*.docx'):
        if law in f.stem and "中华人民共和国" in f.stem:
            found = f
            break
    
    if found:
        convert_one(found, output_dir)
    else:
        print(f"⚠️  未找到: {law}\n")

print("完成！")
