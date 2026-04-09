"""
标准证据目录服务
生成符合法院要求的标准证据目录
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
import os
from pathlib import Path

from logger import get_logger

logger = get_logger(__name__)


class StandardEvidenceCatalogService:
    """标准证据目录服务"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def generate_catalog(
        self,
        case_id: int,
        court_format: str = "standard",
        include_description: bool = True
    ) -> Dict[str, Any]:
        """
        生成证据目录
        
        Args:
            case_id: 案件ID
            court_format: 法院格式（standard/beijing/shanghai/guangzhou）
            include_description: 是否包含证据描述
            
        Returns:
            证据目录信息
        """
        # 获取案件信息
        case_result = self.db.execute(
            text("SELECT case_name, case_number, plaintiff, defendant FROM cases WHERE id = :case_id"),
            {"case_id": case_id}
        )
        case_row = case_result.fetchone()
        
        if not case_row:
            raise ValueError(f"案件ID {case_id} 不存在")
        
        case_name = case_row[0]
        case_number = case_row[1] or "待分配"
        plaintiff = case_row[2]
        defendant = case_row[3]
        
        # 获取证据列表
        evidence_result = self.db.execute(
            text("""
                SELECT id, evidence_name, evidence_type, upload_time, file_path, description
                FROM evidence
                WHERE case_id = :case_id
                ORDER BY upload_time
            """),
            {"case_id": case_id}
        )
        
        evidence_list = []
        for idx, row in enumerate(evidence_result, start=1):
            evidence_id = row[0]
            evidence_name = row[1]
            evidence_type = row[2]
            upload_time = row[3]
            file_path = row[4]
            description = row[5]
            
            # 确定证明目的（从证据位信息获取）
            purpose_result = self.db.execute(
                text("""
                    SELECT DISTINCT legal_element
                    FROM evidence_positions
                    WHERE evidence_id = :evidence_id
                    ORDER BY relevance DESC
                    LIMIT 3
                """),
                {"evidence_id": evidence_id}
            )
            
            purposes = [row[0] for row in purpose_result]
            proof_purpose = "、".join(purposes) if purposes else self._auto_generate_purpose(evidence_type)
            
            # 计算页数/份数
            pages = self._calculate_pages(file_path)
            
            evidence_list.append({
                "序号": idx,
                "证据名称": evidence_name,
                "证据类型": evidence_type,
                "证明目的": proof_purpose,
                "页数/份数": pages,
                "备注": description if include_description else ""
            })
        
        # 保存到数据库
        catalog_id = self._save_catalog(case_id, evidence_list, court_format)
        
        return {
            "catalog_id": catalog_id,
            "case_name": case_name,
            "case_number": case_number,
            "plaintiff": plaintiff,
            "defendant": defendant,
            "evidence_count": len(evidence_list),
            "evidence_list": evidence_list,
            "court_format": court_format,
            "generated_time": datetime.now().isoformat()
        }
    
    def _auto_generate_purpose(self, evidence_type: str) -> str:
        """自动生成证明目的"""
        purpose_map = {
            "书证": "证明案件事实",
            "物证": "证明案件事实",
            "视听资料": "证明案件事实",
            "电子数据": "证明案件事实",
            "证人证言": "证明案件事实",
            "鉴定意见": "证明专业事实",
            "勘验笔录": "证明现场情况",
            "合同": "证明合同关系",
            "借条": "证明借款事实",
            "收据": "证明款项交付",
            "转账记录": "证明款项交付",
            "聊天记录": "证明双方沟通内容",
            "录音": "证明对话内容",
            "照片": "证明现场情况",
            "视频": "证明事件经过"
        }
        
        return purpose_map.get(evidence_type, "证明案件事实")
    
    def _calculate_pages(self, file_path: Optional[str]) -> str:
        """计算页数/份数"""
        if not file_path:
            return "1份"
        
        try:
            file_path_obj = Path(file_path)
            if not file_path_obj.exists():
                return "1份"
            
            # 根据文件类型判断
            ext = file_path_obj.suffix.lower()
            
            if ext in ['.pdf']:
                # TODO: 实际项目中可以使用PyPDF2计算PDF页数
                return "若干页"
            elif ext in ['.doc', '.docx']:
                return "若干页"
            elif ext in ['.jpg', '.jpeg', '.png', '.gif']:
                return "1页"
            elif ext in ['.mp3', '.wav', '.m4a']:
                return "1份"
            elif ext in ['.mp4', '.avi', '.mov']:
                return "1份"
            else:
                return "1份"
        except:
            return "1份"
    
    def _save_catalog(self, case_id: int, evidence_list: List[Dict], court_format: str) -> int:
        """保存证据目录到数据库"""
        import json
        
        result = self.db.execute(
            text("""
                INSERT INTO standard_evidence_catalog 
                (case_id, catalog_data, court_format, generated_time)
                VALUES (:case_id, :catalog_data, :court_format, :generated_time)
            """),
            {
                "case_id": case_id,
                "catalog_data": json.dumps(evidence_list, ensure_ascii=False),
                "court_format": court_format,
                "generated_time": datetime.now()
            }
        )
        self.db.commit()
        
        # 获取插入的ID
        catalog_id = result.lastrowid
        return catalog_id
    
    def get_catalog_preview(self, catalog_id: int) -> Dict[str, Any]:
        """
        获取证据目录预览
        
        Args:
            catalog_id: 证据目录ID
            
        Returns:
            证据目录预览数据
        """
        result = self.db.execute(
            text("""
                SELECT c.case_id, c.catalog_data, c.court_format, c.generated_time,
                       cs.case_name, cs.case_number, cs.plaintiff, cs.defendant
                FROM standard_evidence_catalog c
                JOIN cases cs ON c.case_id = cs.case_id
                WHERE c.id = :catalog_id
            """),
            {"catalog_id": catalog_id}
        )
        
        row = result.fetchone()
        if not row:
            raise ValueError(f"证据目录ID {catalog_id} 不存在")
        
        import json
        
        return {
            "catalog_id": catalog_id,
            "case_id": row[0],
            "evidence_list": json.loads(row[1]),
            "court_format": row[2],
            "generated_time": row[3].isoformat() if row[3] else None,
            "case_name": row[4],
            "case_number": row[5],
            "plaintiff": row[6],
            "defendant": row[7]
        }
    
    def generate_word_document(
        self,
        catalog_id: int,
        output_dir: str = "outputs"
    ) -> str:
        """
        生成Word文档
        
        Args:
            catalog_id: 证据目录ID
            output_dir: 输出目录
            
        Returns:
            生成的文件路径
        """
        # 获取证据目录数据
        catalog_data = self.get_catalog_preview(catalog_id)
        
        # 创建Word文档
        doc = Document()
        
        # 设置中文字体
        doc.styles['Normal'].font.name = '宋体'
        doc.styles['Normal']._element.rPr.rFonts.set(qn('w:eastAsia'), '宋体')
        doc.styles['Normal'].font.size = Pt(12)
        
        # 标题
        title = doc.add_paragraph()
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title_run = title.add_run("证据目录")
        title_run.font.size = Pt(16)
        title_run.font.bold = True
        title_run.font.name = '黑体'
        title_run._element.rPr.rFonts.set(qn('w:eastAsia'), '黑体')
        
        # 案件信息
        doc.add_paragraph()
        case_info = doc.add_paragraph()
        case_info.add_run(f"案号：{catalog_data['case_number']}\n")
        case_info.add_run(f"案由：{catalog_data['case_name']}\n")
        case_info.add_run(f"原告：{catalog_data['plaintiff']}\n")
        case_info.add_run(f"被告：{catalog_data['defendant']}\n")
        
        doc.add_paragraph()
        
        # 创建表格
        evidence_list = catalog_data['evidence_list']
        table = doc.add_table(rows=1, cols=5)
        table.style = 'Table Grid'
        
        # 表头
        header_cells = table.rows[0].cells
        headers = ['序号', '证据名称', '证据类型', '证明目的', '页数/份数']
        for idx, header in enumerate(headers):
            cell = header_cells[idx]
            cell.text = header
            # 设置表头格式
            for paragraph in cell.paragraphs:
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                for run in paragraph.runs:
                    run.font.bold = True
                    run.font.size = Pt(11)
        
        # 填充数据
        for evidence in evidence_list:
            row_cells = table.add_row().cells
            row_cells[0].text = str(evidence['序号'])
            row_cells[1].text = evidence['证据名称']
            row_cells[2].text = evidence['证据类型']
            row_cells[3].text = evidence['证明目的']
            row_cells[4].text = evidence['页数/份数']
            
            # 设置单元格格式
            for idx, cell in enumerate(row_cells):
                for paragraph in cell.paragraphs:
                    if idx == 0:  # 序号居中
                        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    for run in paragraph.runs:
                        run.font.size = Pt(10.5)
        
        # 落款
        doc.add_paragraph()
        signature = doc.add_paragraph()
        signature.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        signature.add_run(f"提交人：{catalog_data['plaintiff']}\n")
        signature.add_run(f"日期：{datetime.now().strftime('%Y年%m月%d日')}")
        
        # 保存文件
        os.makedirs(output_dir, exist_ok=True)
        filename = f"证据目录_{catalog_data['case_id']}_{datetime.now().strftime('%Y%m%d%H%M%S')}.docx"
        filepath = os.path.join(output_dir, filename)
        doc.save(filepath)
        
        logger.info(f"证据目录Word文档已生成: {filepath}")
        
        return filepath

