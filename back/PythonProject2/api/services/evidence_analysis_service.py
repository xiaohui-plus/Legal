"""
证据分析服务
整合OCR、PDF解析等功能，对上传的证据进行自动分析
"""

import os
import json
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
from sqlalchemy.orm import Session

from api.models import EvidenceFile, EvidenceAnalysis
from api.services.image_analysis_service import image_analysis_service
from api.services.pdf_service import pdf_service, PDFParseError
from api.services.ocr_service import ocr_service, OCRError
from api.services.evidence_service import EvidenceService
from api.services.qianwen_ai_service import qianwen_ai_service
from logger import get_logger
import asyncio

logger = get_logger(__name__)


class EvidenceAnalysisService:
    """证据分析服务类"""
    
    def __init__(self, db: Session):
        self.db = db
    
    async def analyze_evidence(self, evidence_id: str, device_fingerprint: Optional[str] = None) -> Dict[str, Any]:
        """
        分析证据文件
        
        Args:
            evidence_id: 证据ID
            device_fingerprint: 设备指纹（游客模式使用）
            
        Returns:
            分析结果
        """
        # 获取证据记录（从personal_center的Evidence表）
        from api.models.personal_center import Evidence
        
        evidence = self.db.query(Evidence).filter(
            Evidence.id == evidence_id
        ).first()
        
        if not evidence:
            raise ValueError(f"证据不存在: {evidence_id}")
        
        try:
            # 根据文件类型选择分析方法
            file_ext = evidence.file_name.split('.')[-1].lower() if '.' in evidence.file_name else ''
            
            if file_ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp']:
                result = await self._analyze_image(evidence)
            elif file_ext == 'pdf':
                result = await self._analyze_pdf(evidence)
            elif file_ext in ['mp3', 'wav', 'm4a', 'aac']:
                result = await self._analyze_audio(evidence)
            elif file_ext in ['mp4', 'avi', 'mov', 'wmv']:
                result = await self._analyze_video(evidence)
            elif file_ext in ['docx', 'doc']:
                result = await self._analyze_docx(evidence)
            else:
                result = {
                    "status": "unsupported",
                    "message": f"不支持的文件类型: {file_ext}"
                }
            
            logger.info(f"证据分析完成: evidence_id={evidence_id}")
            
            # 启动后台任务，使用千问AI分析证据的优势和不足
            # 不等待任务完成，直接返回分析结果
            asyncio.create_task(self._analyze_evidence_with_ai(evidence_id, result, evidence))
            
            return {
                "evidence_id": evidence_id,
                "status": "success",
                "analysis": result
            }
            
        except Exception as e:
            logger.error(f"证据分析失败: evidence_id={evidence_id}, error={e}", exc_info=True)
            
            return {
                "evidence_id": evidence_id,
                "status": "failed",
                "error": str(e)
            }
    
    async def _analyze_image(self, evidence) -> Dict[str, Any]:
        """
        分析图片证据
        
        Args:
            evidence: 证据记录
            
        Returns:
            分析结果
        """
        try:
            # 使用EvidenceService解密文件
            decrypted_result = EvidenceService.download_evidence(
                self.db, 
                evidence.id, 
                user_id=evidence.user_id,
                device_fingerprint=evidence.device_fingerprint
            )
            
            if not decrypted_result:
                raise ValueError("无法解密文件")
            
            file_content, file_name, file_type = decrypted_result
            
            # 验证图片类型
            if not file_type.startswith('image/'):
                raise ValueError(f"文件类型不是图片: {file_type}")
            
            # 保存临时文件用于OCR处理
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as temp_file:
                temp_file.write(file_content)
                temp_file_path = temp_file.name
            
            try:
                # 使用图片分析服务进行OCR识别
                ocr_result = await image_analysis_service.extract_text_from_image(temp_file_path)
                
                if ocr_result.get('status') != 'success':
                    raise ValueError(f"OCR识别失败: {ocr_result.get('error', '未知错误')}")
                
                # 提取文本
                extracted_text = ocr_result.get('analysis', '')
                
                # 提取关键信息（简单版本）
                key_info = self._extract_key_info_from_text(extracted_text)
                
                # 获取图片信息
                from PIL import Image
                with Image.open(temp_file_path) as img:
                    image_info = {
                        "format": img.format,
                        "mode": img.mode,
                        "size": img.size,
                        "width": img.width,
                        "height": img.height
                    }
                
                return {
                    "text": extracted_text,
                    "ocr_result": ocr_result,
                    "image_info": image_info,
                    "key_info": key_info,
                    "confidence_score": ocr_result.get('statistics', {}).get('avg_confidence', 0.0),
                    "entities": self._extract_entities(extracted_text),
                    "evidence_type": "image",
                    "evidence_nature": "original",
                    "evidence_strength": self._assess_strength(ocr_result.get('statistics', {}).get('avg_confidence', 0.0)),
                    "legal_validity": "图片证据，需结合其他证据使用",
                    "suggestions": "建议提供原件或公证件以提高证据效力"
                }
                
            finally:
                # 删除临时文件
                import os
                if os.path.exists(temp_file_path):
                    os.remove(temp_file_path)
            
        except OCRError as e:
            logger.error(f"OCR识别失败: {e}")
            raise
        except Exception as e:
            logger.error(f"图片分析失败: {e}", exc_info=True)
            raise
    
    async def _analyze_pdf(self, evidence) -> Dict[str, Any]:
        """
        分析PDF证据
        
        Args:
            evidence: 证据记录
            
        Returns:
            分析结果
        """
        if not pdf_service:
            raise RuntimeError("PDF服务不可用")
        
        try:
            # 使用EvidenceService解密文件
            decrypted_result = EvidenceService.download_evidence(
                self.db, 
                evidence.id, 
                user_id=evidence.user_id,
                device_fingerprint=evidence.device_fingerprint
            )
            
            if not decrypted_result:
                raise ValueError("无法解密文件")
            
            file_content, file_name, file_type = decrypted_result
            
            # 验证PDF类型
            if file_type != 'application/pdf':
                raise ValueError(f"文件类型不是PDF: {file_type}")
            
            # 保存临时文件用于PDF处理
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
                temp_file.write(file_content)
                temp_file_path = temp_file.name
            
            try:
                # 验证PDF
                is_valid, error_msg = pdf_service.is_valid_pdf(temp_file_path)
                if not is_valid:
                    raise ValueError(f"PDF验证失败: {error_msg}")
                
                # 提取结构化内容
                pdf_content = pdf_service.extract_structured_content(temp_file_path)
                
                # 提取文本
                extracted_text = pdf_content.get('text', '')
                
                # 如果文本提取失败或文本内容很少，使用OCR
                use_ocr = False
                ocr_result = None
                
                if not extracted_text or len(extracted_text.strip()) < 100:
                    use_ocr = True
                    if ocr_service and ocr_service.tesseract_available:
                        try:
                            ocr_result = ocr_service.ocr_pdf(temp_file_path)
                            if ocr_result.get('status') == 'success':
                                extracted_text = ocr_result.get('text', '')
                                logger.info(f"PDF OCR成功: {evidence.id}")
                            else:
                                logger.warning(f"PDF OCR失败: {evidence.id}")
                        except Exception as e:
                            logger.warning(f"PDF OCR处理失败: {e}")
                
                # 提取关键信息
                key_info = self._extract_key_info_from_text(extracted_text)
                
                # 计算置信度
                confidence_score = 0.95  # 默认PDF文本提取置信度
                if use_ocr and ocr_result:
                    confidence_score = ocr_result.get('avg_confidence', 0.8) / 100  # 转换为0-1范围
                
                # 构建统计信息
                statistics = {
                    "page_count": pdf_content.get('page_count', 0),
                    "char_count": pdf_content.get('char_count', 0),
                    "word_count": pdf_content.get('word_count', 0),
                    "table_count": len(pdf_content.get('tables', []))
                }
                
                if use_ocr and ocr_result:
                    statistics.update({
                        "page_count": ocr_result.get('page_count', 0),
                        "char_count": ocr_result.get('char_count', 0),
                        "word_count": ocr_result.get('word_count', 0),
                        "ocr_used": True,
                        "ocr_confidence": ocr_result.get('avg_confidence', 0)
                    })
                else:
                    statistics["ocr_used"] = False
                
                return {
                    "text": extracted_text,
                    "pdf_info": pdf_content.get('info', {}),
                    "tables": pdf_content.get('tables', []),
                    "key_info": key_info,
                    "confidence_score": confidence_score,
                    "entities": self._extract_entities(extracted_text),
                    "evidence_type": "pdf",
                    "evidence_nature": "original",
                    "evidence_strength": self._assess_strength(confidence_score),
                    "legal_validity": "PDF文档证据，具有较高证明力",
                    "suggestions": "建议核实文档真实性和完整性",
                    "statistics": statistics,
                    "ocr_result": ocr_result
                }
                
            finally:
                # 删除临时文件
                import os
                if os.path.exists(temp_file_path):
                    os.remove(temp_file_path)
            
        except PDFParseError as e:
            logger.error(f"PDF解析失败: {e}")
            raise
        except Exception as e:
            logger.error(f"PDF分析失败: {e}", exc_info=True)
            raise
    
    async def _analyze_audio(self, evidence) -> Dict[str, Any]:
        """
        分析音频证据（占位符，待实现）
        
        Args:
            evidence: 证据记录
            
        Returns:
            分析结果
        """
        logger.info(f"音频分析功能待实现: {evidence.file_name}")
        
        return {
            "text": "",
            "key_info": {"type": "audio", "status": "pending"},
            "confidence_score": 0.0,
            "entities": {},
            "message": "音频分析功能将在后续版本实现"
        }
    
    async def _analyze_video(self, evidence) -> Dict[str, Any]:
        """
        分析视频证据（占位符，待实现）
        
        Args:
            evidence: 证据记录
            
        Returns:
            分析结果
        """
        logger.info(f"视频分析功能待实现: {evidence.file_name}")
        
        return {
            "text": "",
            "key_info": {"type": "video", "status": "pending"},
            "confidence_score": 0.0,
            "entities": {},
            "message": "视频分析功能将在后续版本实现"
        }
    
    async def _analyze_docx(self, evidence) -> Dict[str, Any]:
        """
        分析DOCX文档证据
        
        Args:
            evidence: 证据记录
            
        Returns:
            分析结果
        """
        try:
            # 使用EvidenceService解密文件
            decrypted_result = EvidenceService.download_evidence(
                self.db, 
                evidence.id, 
                user_id=evidence.user_id,
                device_fingerprint=evidence.device_fingerprint
            )
            
            if not decrypted_result:
                raise ValueError("无法解密文件")
            
            file_content, file_name, file_type = decrypted_result
            
            # 验证DOCX类型
            if not (file_type == 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' or 
                    file_type == 'application/msword'):
                raise ValueError(f"文件类型不是DOCX: {file_type}")
            
            # 保存临时文件用于DOCX处理
            import tempfile
            with tempfile.NamedTemporaryFile(suffix='.docx', delete=False) as temp_file:
                temp_file.write(file_content)
                temp_file_path = temp_file.name
            
            try:
                # 提取DOCX内容
                extracted_text = self._extract_text_from_docx(temp_file_path)
                
                # 提取关键信息
                key_info = self._extract_key_info_from_text(extracted_text)
                
                # 计算统计信息
                statistics = {
                    "char_count": len(extracted_text),
                    "word_count": len(extracted_text.split()),
                    "paragraph_count": len(extracted_text.split('\n\n'))
                }
                
                return {
                    "text": extracted_text,
                    "key_info": key_info,
                    "confidence_score": 0.95,  # DOCX文本提取置信度较高
                    "entities": self._extract_entities(extracted_text),
                    "evidence_type": "docx",
                    "evidence_nature": "original",
                    "evidence_strength": "strong",
                    "legal_validity": "DOCX文档证据，具有较高证明力",
                    "suggestions": "建议核实文档真实性和完整性",
                    "statistics": statistics
                }
                
            finally:
                # 删除临时文件
                import os
                if os.path.exists(temp_file_path):
                    os.remove(temp_file_path)
            
        except Exception as e:
            logger.error(f"DOCX分析失败: {e}", exc_info=True)
            raise
    
    def _extract_text_from_docx(self, docx_path: str) -> str:
        """
        从DOCX文件中提取文本
        
        Args:
            docx_path: DOCX文件路径
            
        Returns:
            提取的文本
        """
        try:
            import docx
            
            # 打开DOCX文件
            doc = docx.Document(docx_path)
            
            # 提取文本
            text = []
            for paragraph in doc.paragraphs:
                if paragraph.text.strip():
                    text.append(paragraph.text)
            
            # 提取表格内容
            for table in doc.tables:
                for row in table.rows:
                    row_text = [cell.text for cell in row.cells]
                    if any(cell.strip() for cell in row_text):
                        text.append('\t'.join(row_text))
            
            return '\n\n'.join(text)
            
        except Exception as e:
            logger.error(f"DOCX文本提取失败: {e}")
            # 尝试使用python-docx2txt作为备用
            try:
                import docx2txt
                return docx2txt.process(docx_path)
            except Exception as e2:
                logger.error(f"备用DOCX文本提取失败: {e2}")
                raise
    
    def _get_file_path(self, relative_path: str) -> str:
        """
        获取文件的绝对路径
        
        Args:
            relative_path: 相对路径
            
        Returns:
            绝对路径
        """
        # 如果是相对路径，转换为绝对路径
        if not os.path.isabs(relative_path):
            # 假设相对于项目根目录
            base_dir = Path(__file__).parent.parent.parent
            file_path = base_dir / relative_path
        else:
            file_path = Path(relative_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        return str(file_path)
    
    def _extract_key_info_from_text(self, text: str) -> Dict[str, Any]:
        """
        从文本中提取关键信息（简单版本）
        
        Args:
            text: 文本内容
            
        Returns:
            关键信息字典
        """
        import re
        
        key_info = {}
        
        # 提取日期
        date_patterns = [
            r'\d{4}年\d{1,2}月\d{1,2}日',
            r'\d{4}-\d{1,2}-\d{1,2}',
            r'\d{4}/\d{1,2}/\d{1,2}'
        ]
        dates = []
        for pattern in date_patterns:
            dates.extend(re.findall(pattern, text))
        if dates:
            key_info['dates'] = list(set(dates))
        
        # 提取金额
        money_patterns = [
            r'(\d+(?:,\d{3})*(?:\.\d{2})?)\s*元',
            r'人民币\s*(\d+(?:,\d{3})*(?:\.\d{2})?)',
            r'￥\s*(\d+(?:,\d{3})*(?:\.\d{2})?)'
        ]
        amounts = []
        for pattern in money_patterns:
            amounts.extend(re.findall(pattern, text))
        if amounts:
            key_info['amounts'] = list(set(amounts))
        
        # 提取电话号码
        phone_pattern = r'1[3-9]\d{9}'
        phones = re.findall(phone_pattern, text)
        if phones:
            key_info['phones'] = list(set(phones))
        
        # 提取身份证号
        id_pattern = r'\d{17}[\dXx]'
        ids = re.findall(id_pattern, text)
        if ids:
            key_info['id_numbers'] = list(set(ids))
        
        return key_info
    
    async def _analyze_evidence_with_ai(self, evidence_id: str, analysis_result: Dict[str, Any], evidence) -> None:
        """
        后台任务：使用千问AI分析证据的优势和不足
        
        Args:
            evidence_id: 证据ID
            analysis_result: 初步分析结果
            evidence: 证据记录
        """
        try:
            logger.info(f"启动千问AI分析证据: evidence_id={evidence_id}")
            
            # 提取证据文本内容
            text = ""
            if "text" in analysis_result:
                text = analysis_result["text"]
            elif "content" in analysis_result:
                text = analysis_result["content"]
            
            if not text:
                logger.warning(f"证据无文本内容，跳过AI分析: evidence_id={evidence_id}")
                return
            
            # 确定案件类型和证据类型
            case_type = "民事纠纷"  # 默认为民事纠纷
            evidence_type = "书证"  # 默认为书证
            
            # 根据文件类型确定证据类型
            file_ext = evidence.file_name.split('.')[-1].lower() if '.' in evidence.file_name else ''
            if file_ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp']:
                evidence_type = "物证"
            elif file_ext == 'pdf':
                evidence_type = "书证"
            elif file_ext in ['mp3', 'wav', 'm4a', 'aac']:
                evidence_type = "视听资料"
            elif file_ext in ['mp4', 'avi', 'mov', 'wmv']:
                evidence_type = "视听资料"
            elif file_ext in ['docx', 'doc']:
                evidence_type = "书证"
            
            # 使用千问AI分析证据
            ai_result = qianwen_ai_service.analyze_evidence_effectiveness(text, case_type, evidence_type)
            
            if ai_result.get("status") == "success":
                logger.info(f"千问AI分析成功: evidence_id={evidence_id}")
                
                # 这里可以将AI分析结果保存到数据库或缓存中
                # 例如，创建一个新的分析结果记录，或更新现有的分析结果
                
                # 由于这是后台任务，我们不需要返回结果，只需要记录日志
                logger.info(f"千问AI分析结果: {ai_result['analysis']}")
            else:
                logger.error(f"千问AI分析失败: evidence_id={evidence_id}, error={ai_result.get('error')}")
                
        except Exception as e:
            logger.error(f"千问AI分析任务失败: evidence_id={evidence_id}, error={e}", exc_info=True)
    
    def _extract_entities(self, text: str) -> Dict[str, List[str]]:
        """
        提取命名实体（简单版本）
        
        Args:
            text: 文本内容
            
        Returns:
            实体字典
        """
        import re
        
        entities = {}
        
        # 提取人名（简单规则：2-4个中文字符）
        name_pattern = r'[\u4e00-\u9fa5]{2,4}(?=先生|女士|同志|先生|小姐|经理|总监|主任|局长|市长|省长|主席|书记)'
        names = re.findall(name_pattern, text)
        if names:
            entities['persons'] = list(set(names))
        
        # 提取组织机构
        org_pattern = r'[\u4e00-\u9fa5]{2,20}(?:公司|企业|集团|银行|法院|检察院|政府|部门|委员会|协会|学校|医院|中心)'
        orgs = re.findall(org_pattern, text)
        if orgs:
            entities['organizations'] = list(set(orgs))
        
        # 提取地点
        location_pattern = r'[\u4e00-\u9fa5]{2,10}(?:省|市|区|县|镇|乡|村|街道|路|号)'
        locations = re.findall(location_pattern, text)
        if locations:
            entities['locations'] = list(set(locations))
        
        return entities
    
    def _assess_strength(self, confidence: float) -> str:
        """
        根据置信度评估证据强度
        
        Args:
            confidence: 置信度（0-1）
            
        Returns:
            证据强度（strong/medium/weak）
        """
        if confidence >= 0.8:
            return "strong"
        elif confidence >= 0.5:
            return "medium"
        else:
            return "weak"
    
    async def batch_analyze(self, evidence_ids: List[str]) -> List[Dict[str, Any]]:
        """
        批量分析证据
        
        Args:
            evidence_ids: 证据ID列表
            
        Returns:
            分析结果列表
        """
        results = []
        
        for evidence_id in evidence_ids:
            try:
                result = await self.analyze_evidence(evidence_id)
                results.append(result)
            except Exception as e:
                logger.error(f"批量分析失败: evidence_id={evidence_id}, error={e}")
                results.append({
                    "evidence_id": evidence_id,
                    "status": "failed",
                    "error": str(e)
                })
        
        return results
    
    def get_analysis_result(self, evidence_id: str) -> Optional[Dict[str, Any]]:
        """
        获取证据分析结果
        
        Args:
            evidence_id: 证据ID
            
        Returns:
            分析结果
        """
        analysis = self.db.query(EvidenceAnalysis).filter(
            EvidenceAnalysis.evidence_id == evidence_id
        ).first()
        
        if not analysis:
            return None
        
        return {
            "evidence_id": evidence_id,
            "extracted_text": analysis.extracted_text,
            "extracted_info": analysis.extracted_info,
            "evidence_type": analysis.evidence_type,
            "evidence_nature": analysis.evidence_nature,
            "evidence_strength": analysis.evidence_strength,
            "legal_validity": analysis.legal_validity,
            "suggestions": analysis.suggestions,
            "analyzed_at": analysis.analyzed_at.isoformat() if analysis.analyzed_at else None
        }
