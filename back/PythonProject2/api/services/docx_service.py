"""
DOCX文档处理服务
提供Word文档的读取、解析和信息提取功能
"""

from pathlib import Path
from typing import Dict, List, Optional, Any
import sys

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from logger import get_logger

logger = get_logger(__name__)

# 尝试导入依赖
try:
    from docx import Document
    from docx.oxml.table import CT_Tbl
    from docx.oxml.text.paragraph import CT_P
    from docx.table import _Cell, Table
    from docx.text.paragraph import Paragraph
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    logger.warning("python-docx未安装，DOCX功能不可用。安装命令: pip install python-docx")


class DocxParseError(Exception):
    """DOCX解析错误"""
    pass


class DocxService:
    """DOCX文档处理服务"""
    
    def __init__(self):
        if not DOCX_AVAILABLE:
            raise ImportError("python-docx未安装")
    
    def is_valid_docx(self, file_path: str) -> tuple[bool, Optional[str]]:
        """
        验证是否为有效的DOCX文件
        
        Args:
            file_path: 文件路径
            
        Returns:
            (是否有效, 错误信息)
        """
        try:
            Document(file_path)
            return True, None
        except Exception as e:
            return False, f"无效的DOCX文件: {str(e)}"
    
    def get_docx_info(self, file_path: str) -> Dict[str, Any]:
        """
        获取DOCX文档信息
        
        Args:
            file_path: 文件路径
            
        Returns:
            文档信息字典
        """
        try:
            doc = Document(file_path)
            
            # 获取核心属性
            core_props = doc.core_properties
            
            # 统计信息
            paragraph_count = len(doc.paragraphs)
            table_count = len(doc.tables)
            
            # 计算总字符数
            total_chars = sum(len(p.text) for p in doc.paragraphs)
            
            info = {
                "paragraph_count": paragraph_count,
                "table_count": table_count,
                "char_count": total_chars,
                "metadata": {
                    "title": core_props.title or "",
                    "author": core_props.author or "",
                    "subject": core_props.subject or "",
                    "keywords": core_props.keywords or "",
                    "comments": core_props.comments or "",
                    "created": core_props.created.isoformat() if core_props.created else None,
                    "modified": core_props.modified.isoformat() if core_props.modified else None,
                    "last_modified_by": core_props.last_modified_by or "",
                }
            }
            
            return info
            
        except Exception as e:
            logger.error(f"获取DOCX信息失败: {e}", exc_info=True)
            raise DocxParseError(f"获取DOCX信息失败: {str(e)}")
    
    def extract_text(self, file_path: str) -> str:
        """
        提取DOCX文档的所有文本内容
        
        Args:
            file_path: 文件路径
            
        Returns:
            文本内容
        """
        try:
            # 尝试直接打开文档
            doc = Document(file_path)
            
            # 提取所有段落文本
            paragraphs = []
            for paragraph in doc.paragraphs:
                try:
                    text = paragraph.text.strip()
                    if text:  # 只添加非空段落
                        paragraphs.append(text)
                except Exception as e:
                    logger.warning(f"跳过损坏的段落: {e}")
                    continue
            
            # 提取表格中的文本
            for table in doc.tables:
                try:
                    table_text = self._extract_table_text(table)
                    if table_text:
                        paragraphs.append(table_text)
                except Exception as e:
                    logger.warning(f"跳过损坏的表格: {e}")
                    continue
            
            return "\n".join(paragraphs)
            
        except KeyError as e:
            # 处理DOCX文件损坏（如引用不存在的图片）
            if "There is no item named" in str(e) and "media/" in str(e):
                logger.warning(f"DOCX文件包含损坏的图片引用: {e}，尝试使用更健壮的方法提取文本")
                return self._extract_text_from_corrupt_docx(file_path)
            else:
                logger.error(f"提取DOCX文本失败: {e}", exc_info=True)
                raise DocxParseError(f"提取DOCX文本失败: {str(e)}")
        except Exception as e:
            logger.error(f"提取DOCX文本失败: {e}", exc_info=True)
            raise DocxParseError(f"提取DOCX文本失败: {str(e)}")
    
    def _extract_text_from_corrupt_docx(self, file_path: str) -> str:
        """
        从损坏的DOCX文件中提取文本（处理缺失图片等问题）
        
        Args:
            file_path: 文件路径
            
        Returns:
            提取的文本内容
        """
        import zipfile
        from xml.etree import ElementTree as ET
        from pathlib import Path
        
        try:
            # 直接解析ZIP文件结构
            text_parts = []
            
            with zipfile.ZipFile(file_path, 'r') as zf:
                # 检查是否存在document.xml
                if 'word/document.xml' in zf.namelist():
                    with zf.open('word/document.xml') as f:
                        xml_content = f.read()
                        
                    # 解析XML并提取文本
                    root = ET.fromstring(xml_content)
                    namespace = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                    
                    # 提取所有文本节点
                    for text_elem in root.findall('.//w:t', namespace):
                        if text_elem.text:
                            text_parts.append(text_elem.text)
                        
                    # 提取段落分隔符
                    for para in root.findall('.//w:p', namespace):
                        text_parts.append('\n')
            
            return ''.join(text_parts).strip()
            
        except Exception as e:
            logger.error(f"从损坏的DOCX文件提取文本失败: {e}", exc_info=True)
            raise DocxParseError(f"无法从损坏的DOCX文件提取文本: {str(e)}")
    
    def _extract_table_text(self, table: Table) -> str:
        """
        提取表格中的文本
        
        Args:
            table: 表格对象
            
        Returns:
            表格文本
        """
        rows = []
        for row in table.rows:
            cells = []
            for cell in row.cells:
                cell_text = cell.text.strip()
                if cell_text:
                    cells.append(cell_text)
            if cells:
                rows.append(" | ".join(cells))
        
        return "\n".join(rows)
    
    def extract_tables(self, file_path: str) -> List[Dict[str, Any]]:
        """
        提取DOCX文档中的所有表格
        
        Args:
            file_path: 文件路径
            
        Returns:
            表格列表
        """
        try:
            doc = Document(file_path)
            tables_data = []
            
            for idx, table in enumerate(doc.tables):
                table_data = {
                    "table_index": idx + 1,
                    "row_count": len(table.rows),
                    "col_count": len(table.columns) if table.rows else 0,
                    "data": []
                }
                
                # 提取表格数据
                for row in table.rows:
                    row_data = []
                    for cell in row.cells:
                        row_data.append(cell.text.strip())
                    table_data["data"].append(row_data)
                
                tables_data.append(table_data)
            
            return tables_data
            
        except Exception as e:
            logger.error(f"提取DOCX表格失败: {e}", exc_info=True)
            raise DocxParseError(f"提取DOCX表格失败: {str(e)}")
    
    def extract_paragraphs_with_style(self, file_path: str) -> List[Dict[str, Any]]:
        """
        提取段落及其样式信息
        
        Args:
            file_path: 文件路径
            
        Returns:
            段落列表，包含文本和样式信息
        """
        try:
            doc = Document(file_path)
            paragraphs_data = []
            
            for idx, paragraph in enumerate(doc.paragraphs):
                text = paragraph.text.strip()
                if not text:
                    continue
                
                para_data = {
                    "index": idx + 1,
                    "text": text,
                    "style": paragraph.style.name if paragraph.style else "Normal",
                    "alignment": str(paragraph.alignment) if paragraph.alignment else None,
                }
                
                # 检查是否为标题
                if paragraph.style and paragraph.style.name.startswith('Heading'):
                    para_data["is_heading"] = True
                    para_data["heading_level"] = int(paragraph.style.name.replace('Heading ', ''))
                else:
                    para_data["is_heading"] = False
                
                paragraphs_data.append(para_data)
            
            return paragraphs_data
            
        except Exception as e:
            logger.error(f"提取DOCX段落失败: {e}", exc_info=True)
            raise DocxParseError(f"提取DOCX段落失败: {str(e)}")
    
    def search_text_in_docx(self, file_path: str, search_term: str) -> List[Dict[str, Any]]:
        """
        在DOCX文档中搜索文本
        
        Args:
            file_path: 文件路径
            search_term: 搜索关键词
            
        Returns:
            搜索结果列表
        """
        try:
            doc = Document(file_path)
            results = []
            
            # 在段落中搜索
            for idx, paragraph in enumerate(doc.paragraphs):
                text = paragraph.text
                if search_term.lower() in text.lower():
                    # 找到关键词的位置
                    start_pos = text.lower().find(search_term.lower())
                    
                    # 提取上下文（前后50个字符）
                    context_start = max(0, start_pos - 50)
                    context_end = min(len(text), start_pos + len(search_term) + 50)
                    context = text[context_start:context_end]
                    
                    results.append({
                        "paragraph_index": idx + 1,
                        "text": text,
                        "context": context,
                        "position": start_pos
                    })
            
            # 在表格中搜索
            for table_idx, table in enumerate(doc.tables):
                for row_idx, row in enumerate(table.rows):
                    for cell_idx, cell in enumerate(row.cells):
                        text = cell.text
                        if search_term.lower() in text.lower():
                            results.append({
                                "table_index": table_idx + 1,
                                "row_index": row_idx + 1,
                                "cell_index": cell_idx + 1,
                                "text": text,
                                "location": "table"
                            })
            
            return results
            
        except Exception as e:
            logger.error(f"搜索DOCX文本失败: {e}", exc_info=True)
            raise DocxParseError(f"搜索DOCX文本失败: {str(e)}")
    
    def extract_structure(self, file_path: str) -> Dict[str, Any]:
        """
        提取文档结构（标题层级）
        
        Args:
            file_path: 文件路径
            
        Returns:
            文档结构信息
        """
        try:
            doc = Document(file_path)
            structure = {
                "title": "",
                "sections": []
            }
            
            current_section = None
            
            for paragraph in doc.paragraphs:
                text = paragraph.text.strip()
                if not text:
                    continue
                
                # 检查是否为标题
                if paragraph.style and paragraph.style.name.startswith('Heading'):
                    level = int(paragraph.style.name.replace('Heading ', ''))
                    
                    if level == 1:
                        # 一级标题作为文档标题
                        if not structure["title"]:
                            structure["title"] = text
                        else:
                            # 如果已有标题，作为新章节
                            current_section = {
                                "title": text,
                                "level": level,
                                "subsections": [],
                                "content": []
                            }
                            structure["sections"].append(current_section)
                    else:
                        # 其他级别标题
                        if current_section is None:
                            current_section = {
                                "title": text,
                                "level": level,
                                "subsections": [],
                                "content": []
                            }
                            structure["sections"].append(current_section)
                        else:
                            current_section["subsections"].append({
                                "title": text,
                                "level": level
                            })
                else:
                    # 普通段落
                    if current_section:
                        current_section["content"].append(text)
            
            return structure
            
        except Exception as e:
            logger.error(f"提取DOCX结构失败: {e}", exc_info=True)
            raise DocxParseError(f"提取DOCX结构失败: {str(e)}")


# 创建全局实例（如果依赖可用）
try:
    docx_service = DocxService() if DOCX_AVAILABLE else None
except Exception as e:
    logger.warning(f"DOCX服务初始化失败: {e}")
    docx_service = None
