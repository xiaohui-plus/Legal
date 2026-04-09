"""
文档AI智能分析API路由
支持文件上传并使用AI进行智能分析
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from pathlib import Path
import shutil
import uuid
from datetime import datetime

from api.database import get_db
from api.services.auth_service import AuthService
from api.services.document_ai_service import document_ai_service
from api.services.pdf_service import pdf_service
from api.services.docx_service import docx_service
from api.services.ocr_service import ocr_service
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/document-ai",
    tags=["文档AI分析"]
)

# 上传目录
UPLOAD_DIR = Path("uploads/document_ai")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# 允许的文件类型
ALLOWED_EXTENSIONS = {
    '.pdf': 'application/pdf',
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '.doc': 'application/msword',
    '.txt': 'text/plain',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation'
}

MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB


@router.post("/extract-content", response_model=Dict[str, Any])
async def extract_content(
    file: UploadFile = File(..., description="要提取内容的文档文件"),
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional)
):
    """
    提取文档文件的文本内容用于预览
    
    支持游客模式，无需登录即可使用
    
    - **file**: 要提取内容的文档文件 (PDF, Word, TXT, 图片)
    
    返回提取的文本内容
    """
    try:
        user_id = current_user['user_id'] if current_user else None
        is_guest = user_id is None
        
        # 验证文件
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的文件类型: {file_ext}。支持的类型: {', '.join(ALLOWED_EXTENSIONS.keys())}"
            )
        
        # 生成唯一文件名
        unique_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{file_ext}"
        file_path = UPLOAD_DIR / unique_filename
        
        # 保存文件
        try:
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        except Exception as e:
            logger.error(f"保存文件失败: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="文件保存失败"
            )
        
        # 检查文件大小
        file_size = file_path.stat().st_size
        if file_size > MAX_FILE_SIZE:
            file_path.unlink()  # 删除文件
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件大小超过限制（最大{MAX_FILE_SIZE / 1024 / 1024:.0f}MB）"
            )
        
        logger.info(f"{'游客' if is_guest else '用户 ' + str(user_id)} 提取文件内容: {file.filename}")
        
        # 提取文件内容
        try:
            file_content = await extract_file_content(str(file_path), file_ext[1:])
            if not file_content or len(file_content.strip()) == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="无法从文件中提取文本内容，请检查文件是否损坏或为空"
                )
        except Exception as e:
            logger.error(f"提取文件内容失败: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"文件内容提取失败: {str(e)}"
            )
        finally:
            # 删除临时文件
            if file_path.exists():
                file_path.unlink()
        
        return {
            "code": 200,
            "message": "内容提取成功",
            "data": {
                "content": file_content,
                "file_info": {
                    "original_name": file.filename,
                    "file_type": file_ext[1:],
                    "file_size": file_size,
                    "guest_mode": is_guest
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文档内容提取失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"提取失败: {str(e)}"
        )


@router.post("/analyze", response_model=Dict[str, Any])
async def analyze_document(
    file: UploadFile = File(..., description="要分析的文档文件"),
    document_type: str = Form("general", description="文档类型: general, rental, labor, divorce, will, loan, custom"),
    sensitivity: str = Form("medium", description="敏感级别: high, medium, low"),
    custom_rule: Optional[str] = Form(None, description="自定义审查规则"),
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    上传文件并使用AI进行智能分析
    
    支持游客模式，无需登录即可使用
    
    - **file**: 要分析的文档文件 (PDF, Word, TXT, 图片)
    - **document_type**: 文档类型，用于优化分析结果
        - general: 通用合同
        - rental: 租赁合同
        - labor: 劳动合同
        - divorce: 离婚协议
        - will: 遗嘱
        - loan: 借款合同
        - custom: 自定义规则
    - **sensitivity**: 敏感级别，控制审查严格程度
        - high: 高（严格审查）
        - medium: 中（平衡审查）
        - low: 低（宽松审查）
    - **custom_rule**: 自定义审查规则（仅当document_type为custom时使用）
    
    返回AI分析结果，包含：
    - total_issues: 问题总数
    - risk_summary: 风险摘要
    - issues: 问题列表（包含级别、标题、描述、建议）
    """
    try:
        user_id = current_user['user_id'] if current_user else None
        is_guest = user_id is None
        
        # 验证文件
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"不支持的文件类型: {file_ext}。支持的类型: {', '.join(ALLOWED_EXTENSIONS.keys())}"
            )
        
        # 生成唯一文件名
        unique_filename = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}{file_ext}"
        file_path = UPLOAD_DIR / unique_filename
        
        # 保存文件
        try:
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        except Exception as e:
            logger.error(f"保存文件失败: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="文件保存失败"
            )
        
        # 检查文件大小
        file_size = file_path.stat().st_size
        if file_size > MAX_FILE_SIZE:
            file_path.unlink()  # 删除文件
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件大小超过限制（最大{MAX_FILE_SIZE / 1024 / 1024:.0f}MB）"
            )
        
        logger.info(f"{'游客' if is_guest else '用户 ' + str(user_id)} 上传文件: {file.filename}, 类型: {document_type}")
        
        # 提取文件内容
        try:
            file_content = await extract_file_content(str(file_path), file_ext[1:])
            if not file_content or len(file_content.strip()) == 0:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="无法从文件中提取文本内容，请检查文件是否损坏或为空"
                )
        except Exception as e:
            logger.error(f"提取文件内容失败: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"文件内容提取失败: {str(e)}"
            )
        
        # 使用AI分析文档
        logger.info(f"开始AI分析文档: {file.filename}, 敏感级别: {sensitivity}")
        analysis_result = document_ai_service.analyze_document(
            file_content=file_content,
            file_type=file_ext[1:],
            document_type=document_type,
            sensitivity=sensitivity,
            custom_rule=custom_rule
        )
        
        # 添加文件信息到结果
        analysis_result["file_info"] = {
            "original_name": file.filename,
            "file_type": file_ext[1:],
            "file_size": file_size,
            "document_type": document_type,
            "guest_mode": is_guest
        }
        
        logger.info(f"AI分析完成: {file.filename}, 发现问题: {analysis_result.get('total_issues', 0)}")
        
        return {
            "code": 200,
            "message": "分析成功",
            "data": analysis_result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文档AI分析失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"分析失败: {str(e)}"
        )


async def extract_file_content(file_path: str, file_type: str) -> str:
    """
    从文件中提取文本内容
    
    Args:
        file_path: 文件路径
        file_type: 文件类型 (pdf, docx, txt, jpg等)
        
    Returns:
        提取的文本内容
    """
    try:
        if file_type.lower() == 'pdf':
            return pdf_service.extract_text(file_path)
        
        elif file_type.lower() in ['docx', 'doc']:
            try:
                return docx_service.extract_text(file_path)
            except KeyError as e:
                # 处理DOCX文件损坏（如引用不存在的图片）
                if "There is no item named" in str(e) and "media/" in str(e):
                    logger.warning(f"DOCX文件包含损坏的图片引用: {e}，尝试使用更健壮的方法提取文本")
                    try:
                        import zipfile
                        from xml.etree import ElementTree as ET
                        
                        text_parts = []
                        with zipfile.ZipFile(file_path, 'r') as zf:
                            if 'word/document.xml' in zf.namelist():
                                with zf.open('word/document.xml') as f:
                                    xml_content = f.read()
                                
                                root = ET.fromstring(xml_content)
                                namespace = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                                
                                for text_elem in root.findall('.//w:t', namespace):
                                    if text_elem.text:
                                        text_parts.append(text_elem.text)
                                
                                for para in root.findall('.//w:p', namespace):
                                    text_parts.append('\n')
                        
                        return ''.join(text_parts).strip()
                    except Exception as inner_e:
                        logger.error(f"从损坏的DOCX文件提取文本失败: {inner_e}")
                        raise
                else:
                    raise
        
        elif file_type.lower() == 'txt':
            with open(file_path, 'r', encoding='utf-8') as f:
                return f.read()
        
        elif file_type.lower() in ['jpg', 'jpeg', 'png']:
            # 使用OCR识别图片文字
            result = ocr_service.recognize_with_structure(file_path)
            return result.get("full_text", "")
        
        elif file_type.lower() == 'xlsx':
            # 处理Excel文件
            import pandas as pd
            df = pd.read_excel(file_path)
            text_content = []
            text_content.append("Excel文件内容:\n")
            text_content.append(f"行数: {len(df)}")
            text_content.append(f"列数: {len(df.columns)}")
            text_content.append("列名: " + ", ".join(df.columns.tolist()))
            text_content.append("\n前10行数据:\n")
            text_content.append(df.head(10).to_string(index=False))
            return "\n".join(text_content)
        
        elif file_type.lower() == 'pptx':
            # 处理PowerPoint文件
            from pptx import Presentation
            prs = Presentation(file_path)
            text_content = []
            text_content.append("PowerPoint文件内容:\n")
            text_content.append(f"幻灯片数: {len(prs.slides)}")
            
            for i, slide in enumerate(prs.slides, 1):
                slide_text = []
                for shape in slide.shapes:
                    if hasattr(shape, 'text') and shape.text.strip():
                        slide_text.append(shape.text)
                if slide_text:
                    text_content.append(f"\n幻灯片 {i}: " + " ".join(slide_text))
            
            return "\n".join(text_content)
        
        else:
            raise ValueError(f"不支持的文件类型: {file_type}")
            
    except Exception as e:
        logger.error(f"提取文件内容失败: {e}")
        raise
