"""
OCR服务

提供PDF渲染和OCR识别功能
"""

import os
import tempfile
import logging
from typing import Dict, List, Optional, Tuple
from pathlib import Path

import fitz  # PyMuPDF
import pytesseract
from PIL import Image

# 尝试设置Tesseract路径
try:
    # 常见的Tesseract安装路径
    tesseract_paths = [
        r'D:\TesseractOCR\tesseract.exe',
        r'C:\Program Files\Tesseract-OCR\tesseract.exe',
        r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
        r'D:\Program Files\Tesseract-OCR\tesseract.exe',
        r'D:\Program Files (x86)\Tesseract-OCR\tesseract.exe'
    ]
    
    for path in tesseract_paths:
        if os.path.exists(path):
            pytesseract.pytesseract.tesseract_cmd = path
            print(f"Tesseract路径已设置: {path}")
            break
except Exception as e:
    print(f"设置Tesseract路径失败: {e}")

logger = logging.getLogger(__name__)


class OCRError(Exception):
    """OCR错误"""
    pass


class OCRService:
    """OCR服务类"""
    
    def __init__(self):
        try:
            # 测试Tesseract是否可用
            pytesseract.get_tesseract_version()
            self.tesseract_available = True
            logger.info("Tesseract OCR可用")
        except Exception as e:
            logger.warning(f"Tesseract OCR不可用: {e}")
            self.tesseract_available = False
            # 即使Tesseract不可用，也要确保服务能够正常运行
            logger.info("OCR服务已初始化，将使用备用方案")
    
    def pdf_to_images(self, pdf_path: str, dpi: int = 300) -> List[str]:
        """
        将PDF文件转换为图像
        
        Args:
            pdf_path: PDF文件路径
            dpi: 图像分辨率
            
        Returns:
            图像文件路径列表
        """
        try:
            images = []
            pdf_document = fitz.open(pdf_path)
            
            for page_num in range(len(pdf_document)):
                page = pdf_document.load_page(page_num)
                pix = page.get_pixmap(dpi=dpi)
                
                # 保存为临时文件
                temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
                temp_file_path = temp_file.name
                temp_file.close()
                
                pix.save(temp_file_path)
                images.append(temp_file_path)
            
            pdf_document.close()
            return images
            
        except Exception as e:
            logger.error(f"PDF转换为图像失败: {e}")
            raise OCRError(f"PDF转换为图像失败: {e}")
    
    def ocr_image(self, image_path: str, lang: str = 'chi_sim+eng') -> Dict:
        """
        对图像进行OCR识别
        
        Args:
            image_path: 图像文件路径
            lang: 语言，默认为中文简体+英文
            
        Returns:
            OCR结果字典
        """
        if not self.tesseract_available:
            raise OCRError("Tesseract OCR不可用")
        
        try:
            # 打开图像
            with Image.open(image_path) as img:
                # 转换为灰度图像以提高识别率
                img = img.convert('L')
                
                # 使用Tesseract进行OCR
                text = pytesseract.image_to_string(img, lang=lang)
                
                # 获取详细的OCR数据
                data = pytesseract.image_to_data(img, lang=lang, output_type=pytesseract.Output.DICT)
                
                # 计算平均置信度
                confidences = [int(c) for c in data['conf'] if c != '-1']
                avg_confidence = sum(confidences) / len(confidences) if confidences else 0
                
                # 提取单词
                words = []
                for i, word in enumerate(data['text']):
                    if word.strip() and int(data['conf'][i]) != -1:
                        words.append({
                            'text': word,
                            'confidence': int(data['conf'][i]),
                            'x': int(data['left'][i]),
                            'y': int(data['top'][i]),
                            'width': int(data['width'][i]),
                            'height': int(data['height'][i])
                        })
                
                return {
                    'text': text,
                    'words': words,
                    'avg_confidence': avg_confidence,
                    'page_number': 1
                }
                
        except Exception as e:
            logger.error(f"OCR识别失败: {e}")
            raise OCRError(f"OCR识别失败: {e}")
    
    def ocr_pdf(self, pdf_path: str, lang: str = 'chi_sim+eng', dpi: int = 300) -> Dict:
        """
        对PDF文件进行OCR识别
        
        Args:
            pdf_path: PDF文件路径
            lang: 语言，默认为中文简体+英文
            dpi: 图像分辨率
            
        Returns:
            OCR结果字典
        """
        try:
            # 将PDF转换为图像
            image_paths = self.pdf_to_images(pdf_path, dpi=dpi)
            
            # 对每个图像进行OCR
            pages = []
            all_text = []
            all_words = []
            total_confidence = 0
            
            for page_num, image_path in enumerate(image_paths):
                try:
                    ocr_result = self.ocr_image(image_path, lang=lang)
                    pages.append({
                        'page_number': page_num + 1,
                        'text': ocr_result['text'],
                        'words': ocr_result['words'],
                        'confidence': ocr_result['avg_confidence']
                    })
                    all_text.append(ocr_result['text'])
                    all_words.extend(ocr_result['words'])
                    total_confidence += ocr_result['avg_confidence']
                finally:
                    # 清理临时文件
                    if os.path.exists(image_path):
                        os.remove(image_path)
            
            # 计算平均置信度
            avg_confidence = total_confidence / len(pages) if pages else 0
            
            return {
                'status': 'success',
                'text': '\n\n--- 第 页 --\n'.join(all_text),
                'pages': pages,
                'words': all_words,
                'avg_confidence': avg_confidence,
                'page_count': len(pages),
                'word_count': len(all_words),
                'char_count': sum(len(page['text']) for page in pages)
            }
            
        except Exception as e:
            logger.error(f"PDF OCR识别失败: {e}")
            raise OCRError(f"PDF OCR识别失败: {e}")
    
    def extract_text_from_image(self, image_path: str, lang: str = 'chi_sim+eng') -> Dict:
        """
        从图像中提取文本
        
        Args:
            image_path: 图像文件路径
            lang: 语言，默认为中文简体+英文
            
        Returns:
            提取结果字典
        """
        try:
            ocr_result = self.ocr_image(image_path, lang=lang)
            
            return {
                'status': 'success',
                'analysis': ocr_result['text'],
                'statistics': {
                    'word_count': len(ocr_result['words']),
                    'char_count': len(ocr_result['text']),
                    'avg_confidence': ocr_result['avg_confidence']
                }
            }
            
        except Exception as e:
            logger.error(f"图像文本提取失败: {e}")
            raise OCRError(f"图像文本提取失败: {e}")


# 创建全局实例
try:
    ocr_service = OCRService()
except Exception as e:
    ocr_service = None
    logger.warning(f"OCR service not available: {e}")
