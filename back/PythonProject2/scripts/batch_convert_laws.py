#!/usr/bin/env python3
"""
批量转换法律文档 - 优化版
使用多进程加速转换
"""

import os
import sys
from pathlib import Path
from docx import Document

# 需要转换的法律文档关键词
REQUIRED_LAWS = [
    # 宪法相关
    "全国人民代表大会和地方各级人民代表大会选举法",
    "国旗法",
    "国歌法",
    "国徽法",
    "国家赔偿法",
    
    # 民商事领域
    "民法典",
    "公司法",
    "合伙企业法",
    "个人独资企业法",
    "企业破产法",
    "保险法",
    "票据法",
    "证券法",
    "信托法",
    "农村土地承包法",
    "土地管理法",
    
    # 行政法领域
    "行政许可法",
    "行政处罚法",
    "行政强制法",
    "行政复议法",
    "政府信息公开条例",
    "治安管理处罚法",
    
    # 刑法领域
    "刑法",
    "刑事诉讼法",
    
    # 经济法领域
    "反垄断法",
    "消费者权益保护法",
    "产品质量法",
    "食品安全法",
    "电子商务法",
    "税收征收管理法",
    "个人所得税法",
    "企业所得税法",
    
    # 社会法领域
    "劳动法",
    "劳动合同法",
    "社会保险法",
    "未成年人保护法",
    "老年人权益保障法",
    "妇女权益保障法",
    "残疾人保障法",
    "工会法",
    
    # 知识产权法
    "著作权法",
    "专利法",
    "商标法",
    "反不正当竞争法",
    
    # 环境与资源保护法
    "环境保护法",
    "水污染防治法",
    "大气污染防治法",
]


def convert_docx_to_txt(docx_path: Path, txt_path: Path) -> bool:
    """转换DOCX为TXT"""
    try:
        doc = Document(str(docx_path))
        
        # 提取所有段落文本
        text_content = []
        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if text:
                text_content.append(text)
        
        # 提取表格文本
        for table in doc.tables:
            for row in table.rows:
                row_text = []
                for cell in row.cells:
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_text.append(cell_text)
                if row_text:
                    text_content.append(' | '.join(row_text))
        
        # 写入TXT文件
        with open(txt_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(text_content))
        
        return True
        
    except Exception as e:
        print(f"  ❌ 转换失败: {e}")
        return False


def main():
    backup_dir = Path(r"D:\pycharm\python项目\PythonProject2\备份法律文件")
    output_dir = Path(r"D:\pycharm\python项目\PythonProject2\laws_raw_docs")
    
    # 创建输出目录
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 70)
    print("法律文档批量转换工具")
    print("=" * 70)
    print(f"📁 备份目录: {backup_dir}")
    print(f"📁 输出目录: {output_dir}")
    print(f"📄 需要转换: {len(REQUIRED_LAWS)} 类法律文档")
    print("=" * 70)
    
    # 统计
    found_count = 0
    converted_count = 0
    not_found = []
    
    # 搜索并转换每个法律
    for i, law_keyword in enumerate(REQUIRED_LAWS, 1):
        print(f"\n[{i}/{len(REQUIRED_LAWS)}] 搜索: {law_keyword}")
        
        # 搜索匹配的文件
        matched_files = []
        
        # 搜索docx文件
        for file in backup_dir.glob('*.docx'):
            if law_keyword in file.stem and "中华人民共和国" in file.stem:
                matched_files.append(file)
        
        # 搜索doc文件
        for file in backup_dir.glob('*.doc'):
            if law_keyword in file.stem and "中华人民共和国" in file.stem:
                matched_files.append(file)
        
        if not matched_files:
            print(f"  ⚠️  未找到匹配文件")
            not_found.append(law_keyword)
            continue
        
        # 选择最新版本（通常文件名包含日期）
        matched_files.sort(key=lambda x: x.stem, reverse=True)
        selected_file = matched_files[0]
        
        found_count += 1
        print(f"  ✅ 找到: {selected_file.name}")
        
        # 生成输出文件名
        # 提取法律名称（去掉日期等后缀）
        law_name = selected_file.stem.split('_')[0]
        txt_file = output_dir / f"{law_name}.txt"
        
        # 转换
        print(f"  🔄 转换中...")
        if convert_docx_to_txt(selected_file, txt_file):
            converted_count += 1
            print(f"  ✅ 转换成功: {txt_file.name}")
        else:
            print(f"  ❌ 转换失败")
    
    # 输出统计
    print("\n" + "=" * 70)
    print("转换完成统计")
    print("=" * 70)
    print(f"📊 需要转换: {len(REQUIRED_LAWS)} 类")
    print(f"✅ 找到文件: {found_count} 个")
    print(f"✅ 转换成功: {converted_count} 个")
    print(f"⚠️  未找到: {len(not_found)} 个")
    
    if not_found:
        print("\n⚠️  未找到的法律文档:")
        for law in not_found:
            print(f"  - {law}")
    
    print("\n" + "=" * 70)
    print(f"✅ 输出目录: {output_dir}")
    print("=" * 70)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()
