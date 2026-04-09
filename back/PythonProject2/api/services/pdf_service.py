"""
PDF文档解析服务

提供PDF文档的文本提取、结构识别等功能
"""

import io
import logging
from typing import Dict, List, Optional, Tuple
from pathlib import Path

try:
    import PyPDF2
    import pdfplumber
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False
    logging.warning("PDF libraries not available. Install with: pip install PyPDF2 pdfplumber")


logger = logging.getLogger(__name__)


class PDFParseError(Exception):
    """PDF解析错误"""
    pass


class PDFService:
    """PDF文档解析服务"""
    
    def __init__(self):
        if not PDF_AVAILABLE:
            raise ImportError("PDF libraries not installed")
    
    def extract_text_pypdf2(self, file_path: str) -> str:
        """
        使用PyPDF2提取PDF文本
        
        Args:
            file_path: PDF文件路径
            
        Returns:
            提取的文本内容
        """
        try:
            text_content = []
            
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                # 提取每一页的文本
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text = page.extract_text()
                    if text.strip():
                        text_content.append(f"--- 第 {page_num + 1} 页 ---\n{text}")
            
            return "\n\n".join(text_content)
            
        except Exception as e:
            logger.error(f"PyPDF2提取文本失败: {str(e)}")
            raise PDFParseError(f"PDF文本提取失败: {str(e)}")
    
    def extract_text_pdfplumber(self, file_path: str) -> str:
        """
        使用pdfplumber提取PDF文本（更准确）
        
        Args:
            file_path: PDF文件路径
            
        Returns:
            提取的文本内容
        """
        try:
            text_content = []
            
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    text = page.extract_text()
                    if text and text.strip():
                        text_content.append(f"--- 第 {page_num} 页 ---\n{text}")
            
            return "\n\n".join(text_content)
            
        except Exception as e:
            logger.error(f"pdfplumber提取文本失败: {str(e)}")
            raise PDFParseError(f"PDF文本提取失败: {str(e)}")
    
    def extract_text(self, file_path: str, method: str = "pdfplumber") -> str:
        """
        提取PDF文本（自动选择最佳方法）
        
        Args:
            file_path: PDF文件路径
            method: 提取方法 ("pdfplumber" 或 "pypdf2")
            
        Returns:
            提取的文本内容
        """
        if method == "pdfplumber":
            try:
                return self.extract_text_pdfplumber(file_path)
            except Exception as e:
                logger.warning(f"pdfplumber失败，尝试PyPDF2: {str(e)}")
                return self.extract_text_pypdf2(file_path)
        else:
            return self.extract_text_pypdf2(file_path)
    
    def get_pdf_info(self, file_path: str) -> Dict:
        """
        获取PDF文档信息
        
        Args:
            file_path: PDF文件路径
            
        Returns:
            PDF文档信息字典
        """
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                info = {
                    "page_count": len(pdf_reader.pages),
                    "metadata": {},
                    "encrypted": pdf_reader.is_encrypted
                }
                
                # 提取元数据
                if pdf_reader.metadata:
                    metadata = pdf_reader.metadata
                    info["metadata"] = {
                        "title": metadata.get("/Title", ""),
                        "author": metadata.get("/Author", ""),
                        "subject": metadata.get("/Subject", ""),
                        "creator": metadata.get("/Creator", ""),
                        "producer": metadata.get("/Producer", ""),
                        "creation_date": metadata.get("/CreationDate", ""),
                        "modification_date": metadata.get("/ModDate", "")
                    }
                
                return info
                
        except Exception as e:
            logger.error(f"获取PDF信息失败: {str(e)}")
            raise PDFParseError(f"获取PDF信息失败: {str(e)}")
    
    def extract_tables(self, file_path: str) -> List[List[Dict]]:
        """
        提取PDF中的表格
        
        Args:
            file_path: PDF文件路径
            
        Returns:
            表格列表，每个表格是一个二维数组
        """
        try:
            all_tables = []
            
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    tables = page.extract_tables()
                    if tables:
                        for table_num, table in enumerate(tables, 1):
                            all_tables.append({
                                "page": page_num,
                                "table_index": table_num,
                                "data": table
                            })
            
            return all_tables
            
        except Exception as e:
            logger.error(f"提取表格失败: {str(e)}")
            raise PDFParseError(f"提取表格失败: {str(e)}")
    
    def extract_structured_content(self, file_path: str) -> Dict:
        """
        提取PDF的结构化内容
        
        Args:
            file_path: PDF文件路径
            
        Returns:
            结构化内容字典
        """
        try:
            result = {
                "info": self.get_pdf_info(file_path),
                "text": self.extract_text(file_path),
                "tables": self.extract_tables(file_path),
                "page_count": 0,
                "char_count": 0,
                "word_count": 0
            }
            
            # 统计信息
            result["page_count"] = result["info"]["page_count"]
            result["char_count"] = len(result["text"])
            result["word_count"] = len(result["text"].split())
            
            return result
            
        except Exception as e:
            logger.error(f"提取结构化内容失败: {str(e)}")
            raise PDFParseError(f"提取结构化内容失败: {str(e)}")
    
    def search_text_in_pdf(self, file_path: str, search_term: str) -> List[Dict]:
        """
        在PDF中搜索文本
        
        Args:
            file_path: PDF文件路径
            search_term: 搜索关键词
            
        Returns:
            搜索结果列表
        """
        try:
            results = []
            
            with pdfplumber.open(file_path) as pdf:
                for page_num, page in enumerate(pdf.pages, 1):
                    text = page.extract_text()
                    if text and search_term.lower() in text.lower():
                        # 找到包含关键词的行
                        lines = text.split('\n')
                        for line_num, line in enumerate(lines, 1):
                            if search_term.lower() in line.lower():
                                results.append({
                                    "page": page_num,
                                    "line": line_num,
                                    "content": line.strip(),
                                    "context": self._get_context(lines, line_num - 1, 2)
                                })
            
            return results
            
        except Exception as e:
            logger.error(f"搜索文本失败: {str(e)}")
            raise PDFParseError(f"搜索文本失败: {str(e)}")
    
    def _get_context(self, lines: List[str], index: int, context_size: int = 2) -> str:
        """
        获取文本上下文
        
        Args:
            lines: 文本行列表
            index: 目标行索引
            context_size: 上下文行数
            
        Returns:
            上下文文本
        """
        start = max(0, index - context_size)
        end = min(len(lines), index + context_size + 1)
        return "\n".join(lines[start:end])
    
    def is_valid_pdf(self, file_path: str) -> Tuple[bool, str]:
        """
        检查是否为有效的PDF文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            (是否有效, 错误信息)
        """
        try:
            with open(file_path, 'rb') as file:
                # 检查PDF文件头
                header = file.read(5)
                if header != b'%PDF-':
                    return False, "不是有效的PDF文件"
                
                # 尝试读取PDF
                file.seek(0)
                pdf_reader = PyPDF2.PdfReader(file)
                
                # 检查是否加密
                if pdf_reader.is_encrypted:
                    return False, "PDF文件已加密"
                
                # 检查是否有页面
                if len(pdf_reader.pages) == 0:
                    return False, "PDF文件没有页面"
                
                return True, ""
                
        except Exception as e:
            return False, f"PDF验证失败: {str(e)}"


# 创建全局实例
try:
    pdf_service = PDFService()
except ImportError:
    pdf_service = None
    logger.warning("PDF service not available")
