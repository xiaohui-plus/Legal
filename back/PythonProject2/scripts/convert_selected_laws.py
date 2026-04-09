#!/usr/bin/env python3
"""
选择性转换法律文档
从备份目录中选择指定的法律文档并转换为TXT格式
"""

import os
import sys
import shutil
from pathlib import Path

# 添加scripts目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from docx_to_txt import DocxToTxtConverter

# 需要转换的法律文档列表
REQUIRED_LAWS = [
    # 宪法相关
    "中华人民共和国全国人民代表大会和地方各级人民代表大会选举法",
    "中华人民共和国国旗法",
    "中华人民共和国国歌法",
    "中华人民共和国国徽法",
    "中华人民共和国国家赔偿法",
    
    # 民商事领域
    "中华人民共和国民法典",
    "中华人民共和国公司法",
    "中华人民共和国合伙企业法",
    "中华人民共和国个人独资企业法",
    "中华人民共和国企业破产法",
    "中华人民共和国保险法",
    "中华人民共和国票据法",
    "中华人民共和国证券法",
    "中华人民共和国信托法",
    "中华人民共和国农村土地承包法",
    "中华人民共和国土地管理法",
    
    # 行政法领域
    "中华人民共和国行政许可法",
    "中华人民共和国行政处罚法",
    "中华人民共和国行政强制法",
    "中华人民共和国行政复议法",
    "中华人民共和国政府信息公开条例",
    "中华人民共和国治安管理处罚法",
    
    # 刑法领域
    "中华人民共和国刑法",
    "中华人民共和国刑事诉讼法",
    
    # 经济法领域
    "中华人民共和国反垄断法",
    "中华人民共和国消费者权益保护法",
    "中华人民共和国产品质量法",
    "中华人民共和国食品安全法",
    "中华人民共和国电子商务法",
    "中华人民共和国税收征收管理法",
    "中华人民共和国个人所得税法",
    "中华人民共和国企业所得税法",
    
    # 社会法领域
    "中华人民共和国劳动法",
    "中华人民共和国劳动合同法",
    "中华人民共和国社会保险法",
    "中华人民共和国未成年人保护法",
    "中华人民共和国老年人权益保障法",
    "中华人民共和国妇女权益保障法",
    "中华人民共和国残疾人保障法",
    "中华人民共和国工会法",
    
    # 知识产权法
    "中华人民共和国著作权法",
    "中华人民共和国专利法",
    "中华人民共和国商标法",
    "中华人民共和国反不正当竞争法",
    
    # 环境与资源保护法
    "中华人民共和国环境保护法",
    "中华人民共和国水污染防治法",
    "中华人民共和国大气污染防治法",
]


def find_law_file(backup_dir: Path, law_name: str) -> Path:
    """
    在备份目录中查找法律文档
    
    Args:
        backup_dir: 备份目录
        law_name: 法律名称
    
    Returns:
        找到的文件路径，未找到返回None
    """
    # 可能的文件扩展名
    extensions = ['.docx', '.doc', '.DOCX', '.DOC']
    
    # 可能的文件名变体
    name_variants = [
        law_name,
        law_name + "（最新版）",
        law_name + "（2024年修订）",
        law_name + "（2023年修订）",
        law_name + "（2022年修订）",
        law_name + "（现行有效）",
    ]
    
    # 搜索文件
    for variant in name_variants:
        for ext in extensions:
            file_path = backup_dir / (variant + ext)
            if file_path.exists():
                return file_path
    
    # 模糊搜索
    for file in backup_dir.glob('*.docx'):
        if law_name in file.stem:
            return file
    
    for file in backup_dir.glob('*.doc'):
        if law_name in file.stem:
            return file
    
    return None


def convert_selected_laws(
    backup_dir: str = r"D:\pycharm\python项目\PythonProject2\备份法律文件",
    output_dir: str = r"D:\pycharm\python项目\PythonProject2\laws_raw_docs"
):
    """
    转换选定的法律文档
    
    Args:
        backup_dir: 备份目录路径
        output_dir: 输出目录路径
    """
    backup_dir = Path(backup_dir)
    output_dir = Path(output_dir)
    
    # 检查目录
    if not backup_dir.exists():
        print(f"❌ 备份目录不存在: {backup_dir}")
        return
    
    # 创建输出目录
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("=" * 60)
    print("法律文档选择性转换工具")
    print("=" * 60)
    print(f"📁 备份目录: {backup_dir}")
    print(f"📁 输出目录: {output_dir}")
    print(f"📄 需要转换: {len(REQUIRED_LAWS)} 个法律文档")
    print("=" * 60)
    
    # 初始化转换器
    converter = DocxToTxtConverter()
    
    # 统计
    found_count = 0
    converted_count = 0
    not_found = []
    failed = []
    
    # 处理每个法律文档
    for i, law_name in enumerate(REQUIRED_LAWS, 1):
        print(f"\n[{i}/{len(REQUIRED_LAWS)}] 处理: {law_name}")
        
        # 查找文件
        docx_file = find_law_file(backup_dir, law_name)
        
        if not docx_file:
            print(f"  ⚠️  未找到文件")
            not_found.append(law_name)
            continue
        
        found_count += 1
        print(f"  ✅ 找到: {docx_file.name}")
        
        # 转换为TXT
        txt_file = output_dir / (law_name + ".txt")
        
        if converter.convert_docx_to_txt(str(docx_file), str(txt_file)):
            converted_count += 1
            print(f"  ✅ 转换成功: {txt_file.name}")
        else:
            failed.append(law_name)
            print(f"  ❌ 转换失败")
    
    # 输出统计
    print("\n" + "=" * 60)
    print("转换完成统计")
    print("=" * 60)
    print(f"📊 需要转换: {len(REQUIRED_LAWS)} 个")
    print(f"✅ 找到文件: {found_count} 个")
    print(f"✅ 转换成功: {converted_count} 个")
    print(f"⚠️  未找到: {len(not_found)} 个")
    print(f"❌ 转换失败: {len(failed)} 个")
    
    # 输出未找到的文件
    if not_found:
        print("\n⚠️  未找到的法律文档:")
        for law in not_found:
            print(f"  - {law}")
        print("\n💡 建议:")
        print("  1. 检查文件名是否正确")
        print("  2. 检查文件是否在备份目录中")
        print("  3. 手动下载缺失的法律文档")
    
    # 输出转换失败的文件
    if failed:
        print("\n❌ 转换失败的法律文档:")
        for law in failed:
            print(f"  - {law}")
    
    print("\n" + "=" * 60)
    print(f"✅ 输出目录: {output_dir}")
    print("=" * 60)


def list_backup_files(backup_dir: str = r"D:\pycharm\python项目\PythonProject2\备份法律文件"):
    """
    列出备份目录中的所有文件
    
    Args:
        backup_dir: 备份目录路径
    """
    backup_dir = Path(backup_dir)
    
    if not backup_dir.exists():
        print(f"❌ 目录不存在: {backup_dir}")
        return
    
    docx_files = list(backup_dir.glob('*.docx')) + list(backup_dir.glob('*.doc'))
    
    print(f"\n📁 备份目录: {backup_dir}")
    print(f"📄 找到 {len(docx_files)} 个文档:\n")
    
    for i, file in enumerate(sorted(docx_files), 1):
        print(f"{i:3d}. {file.name}")


if __name__ == '__main__':
    import argparse
    
    parser = argparse.ArgumentParser(description='选择性转换法律文档')
    parser.add_argument(
        '--backup-dir',
        default=r"D:\pycharm\python项目\PythonProject2\备份法律文件",
        help='备份目录路径'
    )
    parser.add_argument(
        '--output-dir',
        default=r"D:\pycharm\python项目\PythonProject2\laws_raw_docs",
        help='输出目录路径'
    )
    parser.add_argument(
        '--list',
        action='store_true',
        help='列出备份目录中的所有文件'
    )
    
    args = parser.parse_args()
    
    if args.list:
        list_backup_files(args.backup_dir)
    else:
        convert_selected_laws(args.backup_dir, args.output_dir)
