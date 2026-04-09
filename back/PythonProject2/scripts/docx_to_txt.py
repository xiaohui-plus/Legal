#!/usr/bin/env python3
"""
DOCX转TXT工具
将Word文档转换为纯文本格式
"""

import os
from pathlib import Path
from typing import Optional
from docx import Document


class DocxToTxtConverter:
    """DOCX到TXT转换器"""
    
    def __init__(self, input_dir: str = None, output_dir: str = None):
        """
        初始化转换器
        
        Args:
            input_dir: 输入目录（可选）
            output_dir: 输出目录（可选）
        """
        self.input_dir = Path(input_dir) if input_dir else None
        self.output_dir = Path(output_dir) if output_dir else None
        
        if self.output_dir:
            self.output_dir.mkdir(parents=True, exist_ok=True)
    
    def convert_docx_to_txt(self, docx_path: str, txt_path: str = None) -> bool:
        """
        转换单个DOCX文件为TXT
        
        Args:
            docx_path: DOCX文件路径
            txt_path: TXT输出路径（可选，默认同名.txt）
        
        Returns:
            是否成功
        """
        try:
            docx_path = Path(docx_path)
            
            if not docx_path.exists():
                print(f"❌ 文件不存在: {docx_path}")
                return False
            
            # 确定输出路径
            if txt_path is None:
                txt_path = docx_path.with_suffix('.txt')
            else:
                txt_path = Path(txt_path)
            
            # 读取DOCX文档
            doc = Document(str(docx_path))
            
            # 提取所有段落文本
            text_content = []
            for paragraph in doc.paragraphs:
                text = paragraph.text.strip()
                if text:  # 只保留非空段落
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
            print(f"❌ 转换失败 {docx_path.name}: {e}")
            return False
    
    def convert_directory(self, input_dir: str = None, output_dir: str = None) -> tuple:
        """
        批量转换目录中的所有DOCX文件
        
        Args:
            input_dir: 输入目录
            output_dir: 输出目录
        
        Returns:
            (成功数量, 失败数量)
        """
        input_dir = Path(input_dir) if input_dir else self.input_dir
        output_dir = Path(output_dir) if output_dir else self.output_dir
        
        if not input_dir or not input_dir.exists():
            print(f"❌ 输入目录不存在: {input_dir}")
            return 0, 0
        
        if output_dir:
            output_dir.mkdir(parents=True, exist_ok=True)
        
        # 查找所有DOCX文件
        docx_files = list(input_dir.glob('*.docx')) + list(input_dir.glob('*.doc'))
        
        if not docx_files:
            print(f"⚠️  未找到DOCX文件: {input_dir}")
            return 0, 0
        
        print(f"📄 找到 {len(docx_files)} 个文档")
        
        success = 0
        failed = 0
        
        for docx_file in docx_files:
            # 确定输出路径
            if output_dir:
                txt_file = output_dir / docx_file.with_suffix('.txt').name
            else:
                txt_file = docx_file.with_suffix('.txt')
            
            if self.convert_docx_to_txt(str(docx_file), str(txt_file)):
                success += 1
                print(f"✅ {docx_file.name} -> {txt_file.name}")
            else:
                failed += 1
        
        return success, failed


def main():
    """命令行入口"""
    import argparse
    
    parser = argparse.ArgumentParser(description='DOCX转TXT工具')
    parser.add_argument('input', help='输入DOCX文件或目录')
    parser.add_argument('-o', '--output', help='输出TXT文件或目录')
    
    args = parser.parse_args()
    
    input_path = Path(args.input)
    
    if input_path.is_file():
        # 转换单个文件
        converter = DocxToTxtConverter()
        output_path = args.output if args.output else input_path.with_suffix('.txt')
        
        if converter.convert_docx_to_txt(str(input_path), output_path):
            print(f"✅ 转换成功: {output_path}")
        else:
            print(f"❌ 转换失败")
    
    elif input_path.is_dir():
        # 批量转换目录
        output_dir = args.output if args.output else input_path
        converter = DocxToTxtConverter(str(input_path), output_dir)
        
        success, failed = converter.convert_directory()
        print(f"\n📊 转换完成 - 成功: {success}, 失败: {failed}")
    
    else:
        print(f"❌ 路径不存在: {input_path}")


if __name__ == '__main__':
    main()
