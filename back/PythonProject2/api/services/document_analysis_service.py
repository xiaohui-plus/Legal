"""
文档智能分析服务

提供文档类型识别、关键信息提取、结构化数据输出等功能
"""

import logging
import re
from typing import Dict, List, Optional, Any
from pathlib import Path
from datetime import datetime

try:
    from api.services.pdf_service import pdf_service, PDFParseError
    from api.services.ocr_service import ocr_service, OCRError
    from api.services.docx_service import docx_service, DocxParseError
    SERVICES_AVAILABLE = True
except ImportError:
    SERVICES_AVAILABLE = False
    logging.warning("Document analysis services not available")


logger = logging.getLogger(__name__)


class DocumentAnalysisError(Exception):
    """文档分析错误"""
    pass


class DocumentAnalysisService:
    """文档智能分析服务"""
    
    # 文档类型模式
    DOCUMENT_PATTERNS = {
        "rental_contract": {
            "keywords": ["租赁合同", "出租方", "承租方", "租金", "租赁期限"],
            "min_matches": 3
        },
        "labor_contract": {
            "keywords": ["劳动合同", "用人单位", "劳动者", "工作内容", "劳动报酬"],
            "min_matches": 3
        },
        "loan_contract": {
            "keywords": ["借款合同", "借款人", "贷款人", "借款金额", "还款期限"],
            "min_matches": 3
        },
        "divorce_agreement": {
            "keywords": ["离婚协议", "男方", "女方", "子女抚养", "财产分割"],
            "min_matches": 3
        },
        "will": {
            "keywords": ["遗嘱", "立遗嘱人", "继承人", "遗产", "见证人"],
            "min_matches": 3
        },
        "legal_document": {
            "keywords": ["法律", "法规", "条例", "规定", "办法"],
            "min_matches": 2
        }
    }
    
    def __init__(self):
        if not SERVICES_AVAILABLE:
            raise ImportError("Document analysis services not available")
    
    def analyze_document(self, file_path: str, file_type: str) -> Dict:
        """
        分析文档
        
        Args:
            file_path: 文件路径
            file_type: 文件类型 (pdf, docx, doc, jpg, jpeg, png等)
            
        Returns:
            分析结果字典
        """
        try:
            # 根据文件类型选择处理方法
            if file_type.lower() == 'pdf':
                return self._analyze_pdf(file_path)
            elif file_type.lower() in ['docx', 'doc']:
                return self._analyze_docx(file_path)
            elif file_type.lower() in ['jpg', 'jpeg', 'png', 'bmp', 'tiff']:
                return self._analyze_image(file_path)
            else:
                raise DocumentAnalysisError(f"不支持的文件类型: {file_type}")
                
        except Exception as e:
            logger.error(f"文档分析失败: {str(e)}")
            raise DocumentAnalysisError(f"文档分析失败: {str(e)}")
    
    def _analyze_pdf(self, file_path: str) -> Dict:
        """分析PDF文档"""
        if pdf_service is None:
            raise DocumentAnalysisError("PDF服务不可用")
        
        try:
            # 提取PDF内容
            text = pdf_service.extract_text(file_path)
            info = pdf_service.get_pdf_info(file_path)
            
            # 识别文档类型
            doc_type = self.identify_document_type(text)
            
            # 提取关键信息
            key_info = self.extract_key_information(text, doc_type)
            
            # 提取日期
            dates = self.extract_dates(text)
            
            # 提取金额
            amounts = self.extract_amounts(text)
            
            # 提取人名
            names = self.extract_names(text)
            
            return {
                "file_type": "pdf",
                "document_type": doc_type,
                "page_count": info["page_count"],
                "metadata": info["metadata"],
                "text_length": len(text),
                "word_count": len(text.split()),
                "key_information": key_info,
                "extracted_data": {
                    "dates": dates,
                    "amounts": amounts,
                    "names": names
                },
                "full_text": text[:1000] + "..." if len(text) > 1000 else text  # 限制返回长度
            }
            
        except PDFParseError as e:
            raise DocumentAnalysisError(f"PDF分析失败: {str(e)}")
    
    def _analyze_docx(self, file_path: str) -> Dict:
        """分析DOCX文档"""
        if docx_service is None:
            raise DocumentAnalysisError("DOCX服务不可用，请安装依赖: pip install python-docx")
        
        try:
            # 提取DOCX内容
            text = docx_service.extract_text(file_path)
            info = docx_service.get_docx_info(file_path)
            
            # 识别文档类型
            doc_type = self.identify_document_type(text)
            
            # 提取关键信息
            key_info = self.extract_key_information(text, doc_type)
            
            # 提取日期
            dates = self.extract_dates(text)
            
            # 提取金额
            amounts = self.extract_amounts(text)
            
            # 提取人名
            names = self.extract_names(text)
            
            # 提取文档结构
            structure = docx_service.extract_structure(file_path)
            
            return {
                "file_type": "docx",
                "document_type": doc_type,
                "paragraph_count": info["paragraph_count"],
                "table_count": info["table_count"],
                "char_count": info["char_count"],
                "metadata": info["metadata"],
                "text_length": len(text),
                "word_count": len(text.split()),
                "structure": structure,
                "key_information": key_info,
                "extracted_data": {
                    "dates": dates,
                    "amounts": amounts,
                    "names": names
                },
                "full_text": text[:1000] + "..." if len(text) > 1000 else text  # 限制返回长度
            }
            
        except DocxParseError as e:
            raise DocumentAnalysisError(f"DOCX分析失败: {str(e)}")
    
    def _analyze_image(self, file_path: str) -> Dict:
        """分析图片文档"""
        if ocr_service is None:
            raise DocumentAnalysisError("OCR服务不可用")
        
        try:
            # OCR识别
            result = ocr_service.recognize_with_structure(file_path)
            text = result["full_text"]
            
            # 识别文档类型
            doc_type = self.identify_document_type(text)
            
            # 提取关键信息
            key_info = self.extract_key_information(text, doc_type)
            
            # 提取日期
            dates = self.extract_dates(text)
            
            # 提取金额
            amounts = self.extract_amounts(text)
            
            # 提取人名
            names = self.extract_names(text)
            
            return {
                "file_type": "image",
                "document_type": doc_type,
                "text_blocks": len(result["text_blocks"]),
                "avg_confidence": result["statistics"]["avg_confidence"],
                "text_length": len(text),
                "word_count": len(text.split()),
                "key_information": key_info,
                "extracted_data": {
                    "dates": dates,
                    "amounts": amounts,
                    "names": names
                },
                "full_text": text[:1000] + "..." if len(text) > 1000 else text
            }
            
        except OCRError as e:
            raise DocumentAnalysisError(f"图片分析失败: {str(e)}")
    
    def identify_document_type(self, text: str) -> str:
        """
        识别文档类型
        
        Args:
            text: 文档文本
            
        Returns:
            文档类型
        """
        # 先尝试使用合同审查服务识别
        try:
            from api.services.contract_review_service import contract_review_service
            contract_type, confidence = contract_review_service.identify_contract_type(text)
            
            # 如果置信度足够高，直接返回
            if confidence >= 0.5:
                return contract_type
        except Exception as e:
            logger.warning(f"合同类型识别失败，使用默认方法: {str(e)}")
        
        # 使用原有方法
        text_lower = text.lower()
        best_match = "unknown"
        max_matches = 0
        
        for doc_type, pattern in self.DOCUMENT_PATTERNS.items():
            matches = sum(1 for keyword in pattern["keywords"] if keyword in text)
            
            if matches >= pattern["min_matches"] and matches > max_matches:
                max_matches = matches
                best_match = doc_type
        
        return best_match
    
    def extract_key_information(self, text: str, doc_type: str) -> Dict:
        """
        提取关键信息
        
        Args:
            text: 文档文本
            doc_type: 文档类型
            
        Returns:
            关键信息字典
        """
        key_info = {}
        
        # 根据文档类型提取不同的信息
        if doc_type == "rental_contract":
            key_info = self._extract_rental_info(text)
        elif doc_type == "labor_contract":
            key_info = self._extract_labor_info(text)
        elif doc_type == "loan_contract":
            key_info = self._extract_loan_info(text)
        elif doc_type == "divorce_agreement":
            key_info = self._extract_divorce_info(text)
        elif doc_type == "will":
            key_info = self._extract_will_info(text)
        
        return key_info
    
    def _extract_rental_info(self, text: str) -> Dict:
        """提取租赁合同信息"""
        info = {}
        
        # 提取出租方
        lessor_match = re.search(r'出租方[：:]\s*([^\n，,。.]{2,20})', text)
        if lessor_match:
            info["lessor"] = lessor_match.group(1).strip()
        
        # 提取承租方
        lessee_match = re.search(r'承租方[：:]\s*([^\n，,。.]{2,20})', text)
        if lessee_match:
            info["lessee"] = lessee_match.group(1).strip()
        
        # 提取租金
        rent_match = re.search(r'租金[：:]\s*([0-9,，]+)\s*元', text)
        if rent_match:
            info["rent"] = rent_match.group(1).strip()
        
        return info
    
    def _extract_labor_info(self, text: str) -> Dict:
        """提取劳动合同信息"""
        info = {}
        
        # 提取用人单位
        employer_match = re.search(r'用人单位[：:]\s*([^\n，,。.]{2,30})', text)
        if employer_match:
            info["employer"] = employer_match.group(1).strip()
        
        # 提取劳动者
        employee_match = re.search(r'劳动者[：:]\s*([^\n，,。.]{2,20})', text)
        if employee_match:
            info["employee"] = employee_match.group(1).strip()
        
        # 提取工资
        salary_match = re.search(r'工资|薪资|劳动报酬[：:]\s*([0-9,，]+)\s*元', text)
        if salary_match:
            info["salary"] = salary_match.group(1).strip()
        
        return info
    
    def _extract_loan_info(self, text: str) -> Dict:
        """提取借款合同信息"""
        info = {}
        
        # 提取借款人
        borrower_match = re.search(r'借款人[：:]\s*([^\n，,。.]{2,20})', text)
        if borrower_match:
            info["borrower"] = borrower_match.group(1).strip()
        
        # 提取贷款人
        lender_match = re.search(r'贷款人|出借人[：:]\s*([^\n，,。.]{2,20})', text)
        if lender_match:
            info["lender"] = lender_match.group(1).strip()
        
        # 提取借款金额
        amount_match = re.search(r'借款金额[：:]\s*([0-9,，]+)\s*元', text)
        if amount_match:
            info["amount"] = amount_match.group(1).strip()
        
        return info
    
    def _extract_divorce_info(self, text: str) -> Dict:
        """提取离婚协议信息"""
        info = {}
        
        # 提取男方
        male_match = re.search(r'男方[：:]\s*([^\n，,。.]{2,20})', text)
        if male_match:
            info["male"] = male_match.group(1).strip()
        
        # 提取女方
        female_match = re.search(r'女方[：:]\s*([^\n，,。.]{2,20})', text)
        if female_match:
            info["female"] = female_match.group(1).strip()
        
        return info
    
    def _extract_will_info(self, text: str) -> Dict:
        """提取遗嘱信息"""
        info = {}
        
        # 提取立遗嘱人
        testator_match = re.search(r'立遗嘱人[：:]\s*([^\n，,。.]{2,20})', text)
        if testator_match:
            info["testator"] = testator_match.group(1).strip()
        
        return info
    
    def extract_dates(self, text: str) -> List[str]:
        """
        提取日期
        
        Args:
            text: 文本内容
            
        Returns:
            日期列表
        """
        dates = []
        
        # 匹配各种日期格式
        patterns = [
            r'\d{4}年\d{1,2}月\d{1,2}日',
            r'\d{4}-\d{1,2}-\d{1,2}',
            r'\d{4}/\d{1,2}/\d{1,2}',
            r'\d{4}\.\d{1,2}\.\d{1,2}'
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            dates.extend(matches)
        
        return list(set(dates))  # 去重
    
    def extract_amounts(self, text: str) -> List[str]:
        """
        提取金额
        
        Args:
            text: 文本内容
            
        Returns:
            金额列表
        """
        amounts = []
        
        # 匹配金额格式
        patterns = [
            r'[0-9,，]+\s*元',
            r'￥\s*[0-9,，]+',
            r'人民币\s*[0-9,，]+',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            amounts.extend(matches)
        
        return list(set(amounts))  # 去重
    
    def extract_names(self, text: str) -> List[str]:
        """
        提取人名（简单实现）
        
        Args:
            text: 文本内容
            
        Returns:
            人名列表
        """
        names = []
        
        # 匹配常见的人名模式
        patterns = [
            r'(?:甲方|乙方|出租方|承租方|借款人|贷款人|用人单位|劳动者|男方|女方|立遗嘱人)[：:]\s*([^\n，,。.]{2,10})',
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text)
            names.extend(matches)
        
        return [name.strip() for name in list(set(names)) if name.strip()]  # 去重并清理
    
    def compare_documents(self, file_path1: str, file_type1: str, 
                         file_path2: str, file_type2: str) -> Dict:
        """
        比较两个文档
        
        Args:
            file_path1: 第一个文件路径
            file_type1: 第一个文件类型
            file_path2: 第二个文件路径
            file_type2: 第二个文件类型
            
        Returns:
            比较结果
        """
        try:
            # 分析两个文档
            doc1 = self.analyze_document(file_path1, file_type1)
            doc2 = self.analyze_document(file_path2, file_type2)
            
            # 比较文档类型
            same_type = doc1["document_type"] == doc2["document_type"]
            
            # 比较关键信息
            common_keys = set(doc1["key_information"].keys()) & set(doc2["key_information"].keys())
            differences = {}
            
            for key in common_keys:
                if doc1["key_information"][key] != doc2["key_information"][key]:
                    differences[key] = {
                        "doc1": doc1["key_information"][key],
                        "doc2": doc2["key_information"][key]
                    }
            
            return {
                "same_type": same_type,
                "doc1_type": doc1["document_type"],
                "doc2_type": doc2["document_type"],
                "common_keys": list(common_keys),
                "differences": differences,
                "similarity_score": self._calculate_similarity(doc1, doc2)
            }
            
        except Exception as e:
            logger.error(f"文档比较失败: {str(e)}")
            raise DocumentAnalysisError(f"文档比较失败: {str(e)}")
    
    def _calculate_similarity(self, doc1: Dict, doc2: Dict) -> float:
        """
        计算文档相似度（简单实现）
        
        Args:
            doc1: 第一个文档分析结果
            doc2: 第二个文档分析结果
            
        Returns:
            相似度分数 (0-1)
        """
        score = 0.0
        
        # 文档类型相同加分
        if doc1["document_type"] == doc2["document_type"]:
            score += 0.3
        
        # 关键信息相似度
        keys1 = set(doc1["key_information"].keys())
        keys2 = set(doc2["key_information"].keys())
        
        if keys1 or keys2:
            common_keys = keys1 & keys2
            all_keys = keys1 | keys2
            score += 0.7 * (len(common_keys) / len(all_keys))
        
        return round(score, 2)


# 创建全局实例
try:
    document_analysis_service = DocumentAnalysisService()
except Exception as e:
    document_analysis_service = None
    logger.warning(f"Document analysis service not available: {str(e)}")
