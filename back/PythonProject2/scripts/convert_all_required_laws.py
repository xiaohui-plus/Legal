#!/usr/bin/env python3
"""
转换所有需要的法律文档
"""

from pathlib import Path
from docx import Document

def convert_docx(docx_file, output_dir):
    """转换DOCX为TXT"""
    try:
        doc = Document(str(docx_file))
        
        # 提取文本
        text_lines = []
        for p in doc.paragraphs:
            text = p.text.strip()
            if text:
                text_lines.append(text)
        
        # 提取表格
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text.strip() for cell in row.cells if cell.text.strip()]
                if row_text:
                    text_lines.append(' | '.join(row_text))
        
        # 输出文件名（去掉日期后缀）
        law_name = docx_file.stem.split('_')[0]
        txt_file = output_dir / f"{law_name}.txt"
        
        with open(txt_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(text_lines))
        
        return True, txt_file.name
    except Exception as e:
        return False, str(e)


# 配置
backup_dir = Path(r"D:\pycharm\python项目\PythonProject2\备份法律文件")
output_dir = Path(r"D:\pycharm\python项目\PythonProject2\laws_raw_docs")
output_dir.mkdir(parents=True, exist_ok=True)

# 需要转换的法律文档（完整列表）
REQUIRED_LAWS = [
    # 宪法相关
    ("全国人民代表大会和地方各级人民代表大会选举法", "宪法相关"),
    ("国旗法", "宪法相关"),
    ("国歌法", "宪法相关"),
    ("国徽法", "宪法相关"),
    ("国家赔偿法", "宪法相关"),
    
    # 民商事领域
    ("民法典", "民商事"),
    ("公司法", "民商事"),
    ("合伙企业法", "民商事"),
    ("个人独资企业法", "民商事"),
    ("企业破产法", "民商事"),
    ("保险法", "民商事"),
    ("票据法", "民商事"),
    ("证券法", "民商事"),
    ("信托法", "民商事"),
    ("农村土地承包法", "民商事"),
    ("土地管理法", "民商事"),
    
    # 行政法领域
    ("行政许可法", "行政法"),
    ("行政处罚法", "行政法"),
    ("行政强制法", "行政法"),
    ("行政复议法", "行政法"),
    ("政府信息公开条例", "行政法"),
    ("治安管理处罚法", "行政法"),
    
    # 刑法领域
    ("刑法", "刑法"),
    ("刑事诉讼法", "刑法"),
    
    # 经济法领域
    ("反垄断法", "经济法"),
    ("消费者权益保护法", "经济法"),
    ("产品质量法", "经济法"),
    ("食品安全法", "经济法"),
    ("电子商务法", "经济法"),
    ("税收征收管理法", "经济法"),
    ("个人所得税法", "经济法"),
    ("企业所得税法", "经济法"),
    
    # 社会法领域
    ("劳动法", "社会法"),
    ("劳动合同法", "社会法"),
    ("社会保险法", "社会法"),
    ("未成年人保护法", "社会法"),
    ("老年人权益保障法", "社会法"),
    ("妇女权益保障法", "社会法"),
    ("残疾人保障法", "社会法"),
    ("工会法", "社会法"),
    
    # 知识产权法
    ("著作权法", "知识产权"),
    ("专利法", "知识产权"),
    ("商标法", "知识产权"),
    ("反不正当竞争法", "知识产权"),
    
    # 环境与资源保护法
    ("环境保护法", "环境保护"),
    ("水污染防治法", "环境保护"),
    ("大气污染防治法", "环境保护"),
]

print("=" * 80)
print("法律文档批量转换工具")
print("=" * 80)
print(f"📁 备份目录: {backup_dir}")
print(f"📁 输出目录: {output_dir}")
print(f"📄 需要转换: {len(REQUIRED_LAWS)} 个法律文档")
print("=" * 80)

# 统计
stats = {
    "found": 0,
    "converted": 0,
    "not_found": [],
    "failed": []
}

# 按类别分组
current_category = None

# 转换每个法律
for i, (law_keyword, category) in enumerate(REQUIRED_LAWS, 1):
    # 打印类别标题
    if category != current_category:
        print(f"\n{'=' * 80}")
        print(f"📚 {category}")
        print('=' * 80)
        current_category = category
    
    print(f"\n[{i}/{len(REQUIRED_LAWS)}] {law_keyword}")
    
    # 搜索匹配的文件
    matched_files = []
    
    for ext in ['*.docx', '*.doc']:
        for file in backup_dir.glob(ext):
            if law_keyword in file.stem and "中华人民共和国" in file.stem:
                matched_files.append(file)
    
    if not matched_files:
        print(f"  ⚠️  未找到")
        stats["not_found"].append(law_keyword)
        continue
    
    # 选择最新版本（按文件名排序，通常包含日期）
    matched_files.sort(key=lambda x: x.stem, reverse=True)
    selected_file = matched_files[0]
    
    stats["found"] += 1
    print(f"  ✅ 找到: {selected_file.name}")
    
    # 转换
    success, result = convert_docx(selected_file, output_dir)
    
    if success:
        stats["converted"] += 1
        print(f"  ✅ 转换成功: {result}")
    else:
        stats["failed"].append((law_keyword, result))
        print(f"  ❌ 转换失败: {result}")

# 输出统计
print("\n" + "=" * 80)
print("转换完成统计")
print("=" * 80)
print(f"📊 需要转换: {len(REQUIRED_LAWS)} 个")
print(f"✅ 找到文件: {stats['found']} 个")
print(f"✅ 转换成功: {stats['converted']} 个")
print(f"⚠️  未找到: {len(stats['not_found'])} 个")
print(f"❌ 转换失败: {len(stats['failed'])} 个")

if stats["not_found"]:
    print("\n⚠️  未找到的法律文档:")
    for law in stats["not_found"]:
        print(f"  - {law}")
    print("\n💡 建议:")
    print("  1. 检查备份目录中是否有这些文件")
    print("  2. 文件名可能略有不同")
    print("  3. 可以手动下载缺失的法律文档")

if stats["failed"]:
    print("\n❌ 转换失败的法律文档:")
    for law, error in stats["failed"]:
        print(f"  - {law}: {error}")

print("\n" + "=" * 80)
print(f"✅ 输出目录: {output_dir}")
print(f"📄 已转换文件数: {stats['converted']}")
print("=" * 80)
print("\n转换完成！你可以在输出目录查看转换后的TXT文件。")
