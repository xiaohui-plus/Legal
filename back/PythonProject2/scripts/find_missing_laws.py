#!/usr/bin/env python3
"""
查找缺失的法律文档
"""

from pathlib import Path
from docx import Document

# 转换失败的法律
MISSING_LAWS = [
    "全国人民代表大会和地方各级人民代表大会选举法",
    "国旗法",
    "农村土地承包法",
    "消费者权益保护法",
    "环境保护法",
    "水污染防治法",
    "大气污染防治法",
]

backup_dir = Path(r"D:\pycharm\python项目\PythonProject2\备份法律文件")
output_dir = Path(r"D:\pycharm\python项目\PythonProject2\laws_raw_docs")

print("=" * 80)
print("查找并转换缺失的法律文档")
print("=" * 80)

for law in MISSING_LAWS:
    print(f"\n🔍 搜索: {law}")
    
    # 搜索所有匹配的文件（包括.docx）
    found = []
    for file in backup_dir.glob('*.docx'):
        if law in file.stem and "中华人民共和国" in file.stem:
            found.append(file)
    
    if found:
        # 按文件名排序，选择最新的
        found.sort(key=lambda x: x.stem, reverse=True)
        
        print(f"  ✅ 找到 {len(found)} 个DOCX文件:")
        for i, f in enumerate(found[:3], 1):
            print(f"     {i}. {f.name}")
        
        # 尝试转换第一个
        selected = found[0]
        try:
            doc = Document(str(selected))
            text_lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            
            law_name = selected.stem.split('_')[0]
            txt_file = output_dir / f"{law_name}.txt"
            
            with open(txt_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(text_lines))
            
            print(f"  ✅ 转换成功: {txt_file.name}")
        except Exception as e:
            print(f"  ❌ 转换失败: {e}")
    else:
        print(f"  ⚠️  未找到DOCX文件")

print("\n" + "=" * 80)
print("完成！")
print("=" * 80)
