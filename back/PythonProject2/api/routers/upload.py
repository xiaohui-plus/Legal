"""
文件上传API路由
支持多种文件格式的上传、列表查询和删除
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from pathlib import Path
import sys
import uuid
import shutil
from datetime import datetime

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from api.database import get_db
from api.models import UploadedFile
from api.schemas import FileUploadResponse, ResponseModel
from api.services.auth_service import AuthService
from api.services.pdf_service import pdf_service, PDFParseError
from api.services.ocr_service import ocr_service, OCRError
from api.services.docx_service import docx_service, DocxParseError
from api.services.document_analysis_service import document_analysis_service, DocumentAnalysisError
from config_loader import get_config
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/v1/upload",
    tags=["文件上传"]
)

# 配置
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# 允许的文件类型和大小
ALLOWED_EXTENSIONS = {
    '.pdf': 'application/pdf',
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    '.doc': 'application/msword',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.png': 'image/png',
    '.txt': 'text/plain',
    '.md': 'text/markdown',
    '.zip': 'application/zip'
}

MAX_FILE_SIZE = get_config('server.upload.max_file_size', 10 * 1024 * 1024)  # 10MB


def validate_file(file: UploadFile) -> tuple[bool, Optional[str]]:
    """
    验证文件
    
    Returns:
        (是否有效, 错误信息)
    """
    # 检查文件扩展名
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        return False, f"不支持的文件类型: {file_ext}。支持的类型: {', '.join(ALLOWED_EXTENSIONS.keys())}"
    
    # 检查文件大小（如果可以获取）
    if hasattr(file, 'size') and file.size:
        if file.size > MAX_FILE_SIZE:
            return False, f"文件大小超过限制（最大{MAX_FILE_SIZE / 1024 / 1024:.1f}MB）"
    
    return True, None


def generate_unique_filename(original_filename: str) -> str:
    """生成唯一的文件名"""
    file_ext = Path(original_filename).suffix.lower()
    unique_id = uuid.uuid4().hex
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    return f"{timestamp}_{unique_id}{file_ext}"


@router.post("/file", response_model=ResponseModel)
async def upload_file(
    file: UploadFile = File(..., description="要上传的文件"),
    purpose: str = Form("other", description="文件用途：document, evidence, template, other"),
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    上传文件（支持游客模式）
    
    支持的文件类型：
    - 文档：pdf, docx, doc, txt, md
    - 图片：jpg, jpeg, png
    - 压缩包：zip
    
    最大文件大小：10MB
    
    游客模式：无需登录即可上传，但文件不会保存到数据库
    """
    try:
        user_id = current_user['user_id'] if current_user else None
        
        # 验证文件
        is_valid, error_msg = validate_file(file)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        
        # 生成唯一文件名
        unique_filename = generate_unique_filename(file.filename)
        file_path = UPLOAD_DIR / unique_filename
        
        # 保存文件
        try:
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        except Exception as e:
            logger.error(f"保存文件失败: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="文件保存失败"
            )
        
        # 获取文件大小
        file_size = file_path.stat().st_size
        
        # 获取文件类型
        file_ext = Path(file.filename).suffix.lower()
        mime_type = ALLOWED_EXTENSIONS.get(file_ext, 'application/octet-stream')
        
        # 如果是登录用户，保存到数据库
        if user_id:
            uploaded_file = UploadedFile(
                user_id=user_id,
                filename=unique_filename,
                original_filename=file.filename,
                file_path=str(file_path),
                file_size=file_size,
                file_type=file_ext[1:],  # 去掉点号
                mime_type=mime_type,
                purpose=purpose
            )
            
            db.add(uploaded_file)
            db.commit()
            db.refresh(uploaded_file)
            
            logger.info(f"用户 {user_id} 上传文件成功: {file.filename} -> {unique_filename}")
            
            return {
                "code": 200,
                "message": "上传成功",
                "data": {
                    "file_id": uploaded_file.id,
                    "filename": uploaded_file.original_filename,
                    "unique_filename": uploaded_file.filename,
                    "file_path": str(file_path),
                    "file_size": file_size,
                    "file_type": uploaded_file.file_type,
                    "mime_type": mime_type,
                    "purpose": purpose,
                    "uploaded_at": uploaded_file.created_at.isoformat(),
                    "download_url": f"/api/v1/upload/download/{uploaded_file.id}",
                    "guest_mode": False
                }
            }
        else:
            # 游客模式：文件已保存但不记录到数据库
            logger.info(f"游客上传文件成功: {file.filename} -> {unique_filename}")
            
            return {
                "code": 200,
                "message": "上传成功（游客模式）",
                "data": {
                    "file_id": None,
                    "filename": file.filename,
                    "unique_filename": unique_filename,
                    "file_path": str(file_path),
                    "file_size": file_size,
                    "file_type": file_ext[1:],
                    "mime_type": mime_type,
                    "purpose": purpose,
                    "uploaded_at": datetime.now().isoformat(),
                    "download_url": None,
                    "guest_mode": True,
                    "note": "游客模式下文件不会永久保存，建议登录后使用"
                }
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"上传文件失败: {e}", exc_info=True)
        if db:
            db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"上传失败: {str(e)}"
        )
    finally:
        await file.close()


@router.get("/list", response_model=ResponseModel)
async def list_files(
    page: int = 1,
    page_size: int = 20,
    purpose: Optional[str] = None,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户的文件列表
    
    Args:
        page: 页码（从1开始）
        page_size: 每页数量（最多100）
        purpose: 文件用途过滤（可选）
    """
    try:
        user_id = current_user['user_id']
        
        # 限制每页数量
        page_size = min(page_size, 100)
        
        # 构建查询
        query = db.query(UploadedFile).filter(UploadedFile.user_id == user_id)
        
        # 按用途过滤
        if purpose:
            query = query.filter(UploadedFile.purpose == purpose)
        
        # 获取总数
        total = query.count()
        
        # 分页查询
        files = query.order_by(
            UploadedFile.created_at.desc()
        ).offset(
            (page - 1) * page_size
        ).limit(page_size).all()
        
        # 格式化结果
        file_list = []
        for f in files:
            file_list.append({
                'id': f.id,
                'filename': f.original_filename,
                'unique_filename': f.filename,
                'file_size': f.file_size,
                'file_type': f.file_type,
                'purpose': f.purpose,
                'uploaded_at': f.created_at.isoformat(),
                'download_url': f"/api/v1/upload/download/{f.id}"
            })
        
        return {
            "code": 200,
            "message": "获取文件列表成功",
            "data": {
                "files": file_list,
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": (total + page_size - 1) // page_size
            }
        }
    except Exception as e:
        logger.error(f"获取文件列表失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文件列表失败: {str(e)}"
        )


@router.get("/download/{file_id}")
async def download_file(
    file_id: int,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    下载文件
    
    Args:
        file_id: 文件ID
    """
    try:
        user_id = current_user['user_id']
        
        # 查询文件
        uploaded_file = db.query(UploadedFile).filter(
            UploadedFile.id == file_id,
            UploadedFile.user_id == user_id
        ).first()
        
        if not uploaded_file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在或无权访问"
            )
        
        # 检查文件是否存在
        file_path = Path(uploaded_file.file_path)
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件已被删除"
            )
        
        # 返回文件
        return FileResponse(
            path=str(file_path),
            filename=uploaded_file.original_filename,
            media_type=uploaded_file.mime_type
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"下载文件失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"下载文件失败: {str(e)}"
        )


@router.delete("/{file_id}", response_model=ResponseModel)
async def delete_file(
    file_id: int,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除文件
    
    Args:
        file_id: 文件ID
    """
    try:
        user_id = current_user['user_id']
        
        # 查询文件
        uploaded_file = db.query(UploadedFile).filter(
            UploadedFile.id == file_id,
            UploadedFile.user_id == user_id
        ).first()
        
        if not uploaded_file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在或无权访问"
            )
        
        # 删除物理文件
        file_path = Path(uploaded_file.file_path)
        if file_path.exists():
            try:
                file_path.unlink()
                logger.info(f"删除物理文件: {file_path}")
            except Exception as e:
                logger.warning(f"删除物理文件失败: {e}")
        
        # 删除数据库记录
        db.delete(uploaded_file)
        db.commit()
        
        logger.info(f"用户 {user_id} 删除文件: {uploaded_file.original_filename}")
        
        return {
            "code": 200,
            "message": "删除成功",
            "data": None
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除文件失败: {e}", exc_info=True)
        if db:
            db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除文件失败: {str(e)}"
        )


@router.get("/info/{file_id}", response_model=ResponseModel)
async def get_file_info(
    file_id: int,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取文件信息
    
    Args:
        file_id: 文件ID
    """
    try:
        user_id = current_user['user_id']
        
        # 查询文件
        uploaded_file = db.query(UploadedFile).filter(
            UploadedFile.id == file_id,
            UploadedFile.user_id == user_id
        ).first()
        
        if not uploaded_file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在或无权访问"
            )
        
        return {
            "code": 200,
            "message": "获取文件信息成功",
            "data": {
                'id': uploaded_file.id,
                'filename': uploaded_file.original_filename,
                'unique_filename': uploaded_file.filename,
                'file_size': uploaded_file.file_size,
                'file_type': uploaded_file.file_type,
                'mime_type': uploaded_file.mime_type,
                'purpose': uploaded_file.purpose,
                'uploaded_at': uploaded_file.created_at.isoformat(),
                'download_url': f"/api/v1/upload/download/{uploaded_file.id}"
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取文件信息失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文件信息失败: {str(e)}"
        )


@router.post("/parse-pdf/{file_id}", response_model=ResponseModel)
async def parse_pdf(
    file_id: int,
    extract_tables: bool = False,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    解析PDF文件
    
    Args:
        file_id: 文件ID
        extract_tables: 是否提取表格
    
    Returns:
        PDF解析结果，包括文本内容、元数据、表格等
    """
    try:
        user_id = current_user['user_id']
        
        # 检查PDF服务是否可用
        if pdf_service is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="PDF解析服务不可用，请安装相关依赖: pip install PyPDF2 pdfplumber"
            )
        
        # 查询文件
        uploaded_file = db.query(UploadedFile).filter(
            UploadedFile.id == file_id,
            UploadedFile.user_id == user_id
        ).first()
        
        if not uploaded_file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在或无权访问"
            )
        
        # 检查文件类型
        if uploaded_file.file_type.lower() != 'pdf':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件类型错误，期望PDF，实际为{uploaded_file.file_type}"
            )
        
        # 检查文件是否存在
        file_path = Path(uploaded_file.file_path)
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件已被删除"
            )
        
        # 验证PDF文件
        is_valid, error_msg = pdf_service.is_valid_pdf(str(file_path))
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        
        # 解析PDF
        try:
            result = {
                "file_id": file_id,
                "filename": uploaded_file.original_filename,
                "info": pdf_service.get_pdf_info(str(file_path)),
                "text": pdf_service.extract_text(str(file_path))
            }
            
            # 如果需要提取表格
            if extract_tables:
                result["tables"] = pdf_service.extract_tables(str(file_path))
            
            # 添加统计信息
            result["statistics"] = {
                "page_count": result["info"]["page_count"],
                "char_count": len(result["text"]),
                "word_count": len(result["text"].split()),
                "table_count": len(result.get("tables", []))
            }
            
            logger.info(f"用户 {user_id} 解析PDF成功: {uploaded_file.original_filename}")
            
            return {
                "code": 200,
                "message": "PDF解析成功",
                "data": result
            }
            
        except PDFParseError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"解析PDF失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"解析PDF失败: {str(e)}"
        )


@router.post("/search-pdf/{file_id}", response_model=ResponseModel)
async def search_in_pdf(
    file_id: int,
    search_term: str,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    在PDF文件中搜索文本
    
    Args:
        file_id: 文件ID
        search_term: 搜索关键词
    
    Returns:
        搜索结果列表
    """
    try:
        user_id = current_user['user_id']
        
        # 检查PDF服务是否可用
        if pdf_service is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="PDF解析服务不可用"
            )
        
        # 查询文件
        uploaded_file = db.query(UploadedFile).filter(
            UploadedFile.id == file_id,
            UploadedFile.user_id == user_id
        ).first()
        
        if not uploaded_file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在或无权访问"
            )
        
        # 检查文件类型
        if uploaded_file.file_type.lower() != 'pdf':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件类型错误，期望PDF，实际为{uploaded_file.file_type}"
            )
        
        # 检查文件是否存在
        file_path = Path(uploaded_file.file_path)
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件已被删除"
            )
        
        # 搜索文本
        try:
            results = pdf_service.search_text_in_pdf(str(file_path), search_term)
            
            logger.info(f"用户 {user_id} 在PDF中搜索 '{search_term}': 找到{len(results)}个结果")
            
            return {
                "code": 200,
                "message": "搜索完成",
                "data": {
                    "file_id": file_id,
                    "filename": uploaded_file.original_filename,
                    "search_term": search_term,
                    "result_count": len(results),
                    "results": results
                }
            }
            
        except PDFParseError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"搜索PDF失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"搜索PDF失败: {str(e)}"
        )


@router.post("/ocr/{file_id}", response_model=ResponseModel)
async def ocr_recognize(
    file_id: int,
    min_confidence: float = 0.5,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    OCR识别图片中的文字
    
    Args:
        file_id: 文件ID
        min_confidence: 最小置信度阈值（0-1）
    
    Returns:
        OCR识别结果，包括文本内容、置信度、位置坐标等
    """
    try:
        user_id = current_user['user_id']
        
        # 检查OCR服务是否可用
        if ocr_service is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OCR识别服务不可用，请安装相关依赖: pip install paddleocr Pillow"
            )
        
        # 查询文件
        uploaded_file = db.query(UploadedFile).filter(
            UploadedFile.id == file_id,
            UploadedFile.user_id == user_id
        ).first()
        
        if not uploaded_file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在或无权访问"
            )
        
        # 检查文件类型
        if uploaded_file.file_type.lower() not in ['jpg', 'jpeg', 'png', 'bmp', 'tiff']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件类型错误，期望图片文件，实际为{uploaded_file.file_type}"
            )
        
        # 检查文件是否存在
        file_path = Path(uploaded_file.file_path)
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件已被删除"
            )
        
        # 验证图片文件
        is_valid, error_msg = ocr_service.is_valid_image(str(file_path))
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        
        # 执行OCR识别
        try:
            result = ocr_service.recognize_with_structure(str(file_path))
            
            # 过滤低置信度的结果
            filtered_blocks = [
                block for block in result["text_blocks"]
                if block["confidence"] >= min_confidence
            ]
            
            result["text_blocks"] = filtered_blocks
            result["full_text"] = "\n".join(block["text"] for block in filtered_blocks)
            result["statistics"]["filtered_block_count"] = len(filtered_blocks)
            
            # 添加文件信息
            result["file_id"] = file_id
            result["filename"] = uploaded_file.original_filename
            result["min_confidence"] = min_confidence
            
            logger.info(f"用户 {user_id} OCR识别成功: {uploaded_file.original_filename}")
            
            return {
                "code": 200,
                "message": "OCR识别成功",
                "data": result
            }
            
        except OCRError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OCR识别失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"OCR识别失败: {str(e)}"
        )


@router.post("/ocr-search/{file_id}", response_model=ResponseModel)
async def ocr_search(
    file_id: int,
    search_term: str,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    在图片中搜索特定文字
    
    Args:
        file_id: 文件ID
        search_term: 搜索关键词
    
    Returns:
        包含关键词的文本块列表
    """
    try:
        user_id = current_user['user_id']
        
        # 检查OCR服务是否可用
        if ocr_service is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="OCR识别服务不可用"
            )
        
        # 查询文件
        uploaded_file = db.query(UploadedFile).filter(
            UploadedFile.id == file_id,
            UploadedFile.user_id == user_id
        ).first()
        
        if not uploaded_file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在或无权访问"
            )
        
        # 检查文件类型
        if uploaded_file.file_type.lower() not in ['jpg', 'jpeg', 'png', 'bmp', 'tiff']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件类型错误，期望图片文件，实际为{uploaded_file.file_type}"
            )
        
        # 检查文件是否存在
        file_path = Path(uploaded_file.file_path)
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件已被删除"
            )
        
        # 搜索文本
        try:
            matches = ocr_service.search_text_in_image(str(file_path), search_term)
            
            logger.info(f"用户 {user_id} 在图片中搜索 '{search_term}': 找到{len(matches)}个结果")
            
            return {
                "code": 200,
                "message": "搜索完成",
                "data": {
                    "file_id": file_id,
                    "filename": uploaded_file.original_filename,
                    "search_term": search_term,
                    "result_count": len(matches),
                    "matches": matches
                }
            }
            
        except OCRError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"OCR搜索失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"OCR搜索失败: {str(e)}"
        )


@router.post("/analyze/{file_id}", response_model=ResponseModel)
async def analyze_document(
    file_id: int,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    智能分析文档
    
    自动识别文档类型、提取关键信息、结构化数据输出
    
    Args:
        file_id: 文件ID
    
    Returns:
        文档分析结果
    """
    try:
        user_id = current_user['user_id']
        
        # 检查文档分析服务是否可用
        if document_analysis_service is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="文档分析服务不可用"
            )
        
        # 查询文件
        uploaded_file = db.query(UploadedFile).filter(
            UploadedFile.id == file_id,
            UploadedFile.user_id == user_id
        ).first()
        
        if not uploaded_file:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在或无权访问"
            )
        
        # 检查文件是否存在
        file_path = Path(uploaded_file.file_path)
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件已被删除"
            )
        
        # 分析文档
        try:
            result = document_analysis_service.analyze_document(
                str(file_path),
                uploaded_file.file_type
            )
            
            # 添加文件信息
            result["file_id"] = file_id
            result["filename"] = uploaded_file.original_filename
            
            logger.info(f"用户 {user_id} 分析文档成功: {uploaded_file.original_filename}")
            
            return {
                "code": 200,
                "message": "文档分析成功",
                "data": result
            }
            
        except DocumentAnalysisError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文档分析失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文档分析失败: {str(e)}"
        )


@router.post("/analyze", response_model=ResponseModel)
async def analyze_document_upload(
    file: UploadFile = File(..., description="要分析的文件"),
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    上传并智能分析文档（支持游客模式）
    
    自动识别文档类型、提取关键信息、结构化数据输出
    支持PDF、图片等格式
    
    Args:
        file: 要分析的文件
    
    Returns:
        文档分析结果
        
    游客模式：无需登录即可使用
    """
    try:
        user_id = current_user['user_id'] if current_user else None
        
        # 检查文档分析服务是否可用
        if document_analysis_service is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="文档分析服务不可用"
            )
        
        # 验证文件
        is_valid, error_msg = validate_file(file)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        
        # 生成临时文件名
        unique_filename = generate_unique_filename(file.filename)
        temp_file_path = UPLOAD_DIR / f"temp_{unique_filename}"
        
        # 保存临时文件
        try:
            with open(temp_file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        except Exception as e:
            logger.error(f"保存临时文件失败: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="文件保存失败"
            )
        
        try:
            # 获取文件类型
            file_ext = Path(file.filename).suffix.lower()
            file_type = file_ext[1:] if file_ext else 'unknown'
            
            # 分析文档
            result = document_analysis_service.analyze_document(
                str(temp_file_path),
                file_type
            )
            
            # 添加文件信息
            result["filename"] = file.filename
            result["guest_mode"] = user_id is None
            
            if user_id:
                logger.info(f"用户 {user_id} 上传并分析文档成功: {file.filename}")
            else:
                logger.info(f"游客上传并分析文档成功: {file.filename}")
            
            return {
                "code": 200,
                "message": "文档分析成功",
                "data": result
            }
            
        except DocumentAnalysisError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        finally:
            # 删除临时文件
            if temp_file_path.exists():
                try:
                    temp_file_path.unlink()
                except Exception as e:
                    logger.warning(f"删除临时文件失败: {e}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"上传并分析文档失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"文档分析失败: {str(e)}"
        )
    finally:
        await file.close()


@router.post("/parse-pdf", response_model=ResponseModel)
async def parse_pdf_upload(
    file: UploadFile = File(..., description="要解析的PDF文件"),
    extract_tables: bool = Form(False, description="是否提取表格"),
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    上传并解析PDF文件（支持游客模式）
    
    Args:
        file: PDF文件
        extract_tables: 是否提取表格
    
    Returns:
        PDF解析结果，包括文本内容、元数据、表格等
        
    游客模式：无需登录即可使用
    """
    try:
        user_id = current_user['user_id'] if current_user else None
        
        # 检查PDF服务是否可用
        if pdf_service is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="PDF解析服务不可用，请安装相关依赖: pip install PyPDF2 pdfplumber"
            )
        
        # 检查文件类型
        file_ext = Path(file.filename).suffix.lower()
        if file_ext != '.pdf':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件类型错误，期望PDF，实际为{file_ext}"
            )
        
        # 生成临时文件名
        unique_filename = generate_unique_filename(file.filename)
        temp_file_path = UPLOAD_DIR / f"temp_{unique_filename}"
        
        # 保存临时文件
        try:
            with open(temp_file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        except Exception as e:
            logger.error(f"保存临时文件失败: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="文件保存失败"
            )
        
        try:
            # 验证PDF文件
            is_valid, error_msg = pdf_service.is_valid_pdf(str(temp_file_path))
            if not is_valid:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=error_msg
                )
            
            # 解析PDF
            result = {
                "filename": file.filename,
                "info": pdf_service.get_pdf_info(str(temp_file_path)),
                "text": pdf_service.extract_text(str(temp_file_path))
            }
            
            # 如果需要提取表格
            if extract_tables:
                result["tables"] = pdf_service.extract_tables(str(temp_file_path))
            
            # 添加统计信息
            result["statistics"] = {
                "page_count": result["info"]["page_count"],
                "char_count": len(result["text"]),
                "word_count": len(result["text"].split()),
                "table_count": len(result.get("tables", []))
            }
            result["guest_mode"] = user_id is None
            
            if user_id:
                logger.info(f"用户 {user_id} 上传并解析PDF成功: {file.filename}")
            else:
                logger.info(f"游客上传并解析PDF成功: {file.filename}")
            
            return {
                "code": 200,
                "message": "PDF解析成功",
                "data": result
            }
            
        except PDFParseError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        finally:
            # 删除临时文件
            if temp_file_path.exists():
                try:
                    temp_file_path.unlink()
                except Exception as e:
                    logger.warning(f"删除临时文件失败: {e}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"上传并解析PDF失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"PDF解析失败: {str(e)}"
        )
    finally:
        await file.close()


@router.post("/parse-docx", response_model=ResponseModel)
async def parse_docx_upload(
    file: UploadFile = File(..., description="要解析的DOCX文件"),
    extract_tables: bool = Form(False, description="是否提取表格"),
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    上传并解析DOCX文件（支持游客模式）
    
    Args:
        file: DOCX文件
        extract_tables: 是否提取表格
    
    Returns:
        DOCX解析结果，包括文本内容、元数据、表格等
        
    游客模式：无需登录即可使用
    """
    try:
        user_id = current_user['user_id'] if current_user else None
        
        # 检查DOCX服务是否可用
        if docx_service is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="DOCX解析服务不可用，请安装相关依赖: pip install python-docx"
            )
        
        # 检查文件类型
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in ['.docx', '.doc']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件类型错误，期望DOCX/DOC，实际为{file_ext}"
            )
        
        # 生成临时文件名
        unique_filename = generate_unique_filename(file.filename)
        temp_file_path = UPLOAD_DIR / f"temp_{unique_filename}"
        
        # 保存临时文件
        try:
            with open(temp_file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
        except Exception as e:
            logger.error(f"保存临时文件失败: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="文件保存失败"
            )
        
        try:
            # 验证DOCX文件（允许损坏的图片引用）
            is_valid = False
            error_msg = ""
            try:
                is_valid, error_msg = docx_service.is_valid_docx(str(temp_file_path))
                logger.info(f"DOCX验证结果: is_valid={is_valid}, error_msg={error_msg}")
                if not is_valid:
                    # 检查是否是因为损坏的图片引用
                    logger.info(f"检查错误信息: contains 'There is no item named'={"There is no item named" in error_msg}, contains 'media/'={"media/" in error_msg}")
                    if "There is no item named" in error_msg and "media/" in error_msg:
                        logger.warning(f"DOCX文件包含损坏的图片引用: {error_msg}，继续处理")
                        # 手动设置为有效，继续处理
                        is_valid = True
                    else:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=error_msg
                        )
            except KeyError as e:
                # 处理DOCX文件损坏（如引用不存在的图片）
                logger.info(f"捕获到KeyError: {e}")
                if "There is no item named" in str(e) and "media/" in str(e):
                    logger.warning(f"DOCX文件包含损坏的图片引用: {e}，继续处理")
                    is_valid = True
                else:
                    raise
            except Exception as e:
                # 捕获其他异常
                logger.error(f"DOCX验证过程中发生异常: {e}")
                raise
            
            # 解析DOCX
            try:
                # 尝试获取DOCX信息
                try:
                    info = docx_service.get_docx_info(str(temp_file_path))
                except Exception as e:
                    # 处理DOCX文件损坏（如引用不存在的图片）
                    if "There is no item named" in str(e) and "media/" in str(e):
                        logger.warning(f"DOCX文件包含损坏的图片引用: {e}，使用默认信息")
                        # 使用默认信息
                        info = {
                            "paragraph_count": 0,
                            "table_count": 0,
                            "char_count": 0,
                            "metadata": {}
                        }
                    else:
                        raise
                
                # 尝试提取文本
                try:
                    text = docx_service.extract_text(str(temp_file_path))
                except Exception as e:
                    # 处理DOCX文件损坏（如引用不存在的图片）
                    if "There is no item named" in str(e) and "media/" in str(e):
                        logger.warning(f"DOCX文件包含损坏的图片引用: {e}，尝试使用更健壮的方法提取文本")
                        try:
                            import zipfile
                            from xml.etree import ElementTree as ET
                            
                            text_parts = []
                            with zipfile.ZipFile(str(temp_file_path), 'r') as zf:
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
                            
                            text = ''.join(text_parts).strip()
                            # 更新信息
                            info["paragraph_count"] = text.count('\n') + 1
                            info["char_count"] = len(text)
                        except Exception as inner_e:
                            logger.error(f"从损坏的DOCX文件提取文本失败: {inner_e}")
                            raise
                    else:
                        raise
                
                # 尝试提取结构
                try:
                    structure = docx_service.extract_structure(str(temp_file_path))
                except Exception as e:
                    # 处理DOCX文件损坏（如引用不存在的图片）
                    if "There is no item named" in str(e) and "media/" in str(e):
                        logger.warning(f"DOCX文件包含损坏的图片引用: {e}，使用默认结构")
                        structure = {"title": "", "sections": []}
                    else:
                        raise
                
                result = {
                    "filename": file.filename,
                    "info": info,
                    "text": text,
                    "structure": structure
                }
            except Exception as e:
                # 处理其他异常
                logger.error(f"解析DOCX文件失败: {e}")
                raise
            
            # 如果需要提取表格
            if extract_tables:
                try:
                    result["tables"] = docx_service.extract_tables(str(temp_file_path))
                except Exception as e:
                    # 处理DOCX文件损坏（如引用不存在的图片）
                    if "There is no item named" in str(e) and "media/" in str(e):
                        logger.warning(f"DOCX文件包含损坏的图片引用: {e}，跳过表格提取")
                        result["tables"] = []
                    else:
                        raise
            
            # 添加统计信息
            result["statistics"] = {
                "paragraph_count": result["info"]["paragraph_count"],
                "table_count": result["info"]["table_count"],
                "char_count": result["info"]["char_count"],
                "word_count": len(result["text"].split()),
                "extracted_table_count": len(result.get("tables", []))
            }
            result["guest_mode"] = user_id is None
            
            if user_id:
                logger.info(f"用户 {user_id} 上传并解析DOCX成功: {file.filename}")
            else:
                logger.info(f"游客上传并解析DOCX成功: {file.filename}")
            
            return {
                "code": 200,
                "message": "DOCX解析成功",
                "data": result
            }
            
        except DocxParseError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        finally:
            # 删除临时文件
            if temp_file_path.exists():
                try:
                    temp_file_path.unlink()
                except Exception as e:
                    logger.warning(f"删除临时文件失败: {e}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"上传并解析DOCX失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"DOCX解析失败: {str(e)}"
        )
    finally:
        await file.close()


@router.post("/parse-docx/{file_id}", response_model=ResponseModel)
async def parse_docx_by_id(
    file_id: int,
    extract_tables: bool = False,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    解析已上传的DOCX文件
    
    Args:
        file_id: 文件ID
        extract_tables: 是否提取表格
    
    Returns:
        DOCX解析结果
    """
    try:
        user_id = current_user['user_id'] if current_user else None
        
        # 检查DOCX服务是否可用
        if docx_service is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="DOCX解析服务不可用"
            )
        
        # 查询文件（如果是登录用户）
        if user_id:
            uploaded_file = db.query(UploadedFile).filter(
                UploadedFile.id == file_id,
                UploadedFile.user_id == user_id
            ).first()
            
            if not uploaded_file:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="文件不存在或无权访问"
                )
            
            file_path = Path(uploaded_file.file_path)
            filename = uploaded_file.original_filename
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="游客模式不支持通过file_id解析文件，请直接上传文件"
            )
        
        # 检查文件是否存在
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件已被删除"
            )
        
        # 检查文件类型
        if uploaded_file.file_type.lower() not in ['docx', 'doc']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件类型错误，期望DOCX/DOC，实际为{uploaded_file.file_type}"
            )
        
        # 解析DOCX
        try:
            result = {
                "file_id": file_id,
                "filename": filename,
                "info": docx_service.get_docx_info(str(file_path)),
                "text": docx_service.extract_text(str(file_path)),
                "structure": docx_service.extract_structure(str(file_path))
            }
            
            if extract_tables:
                result["tables"] = docx_service.extract_tables(str(file_path))
            
            result["statistics"] = {
                "paragraph_count": result["info"]["paragraph_count"],
                "table_count": result["info"]["table_count"],
                "char_count": result["info"]["char_count"],
                "word_count": len(result["text"].split()),
                "extracted_table_count": len(result.get("tables", []))
            }
            
            logger.info(f"用户 {user_id} 解析DOCX成功: {filename}")
            
            return {
                "code": 200,
                "message": "DOCX解析成功",
                "data": result
            }
            
        except DocxParseError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"解析DOCX失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"解析DOCX失败: {str(e)}"
        )


@router.post("/search-docx/{file_id}", response_model=ResponseModel)
async def search_in_docx(
    file_id: int,
    search_term: str,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    在DOCX文件中搜索文本
    
    Args:
        file_id: 文件ID
        search_term: 搜索关键词
    
    Returns:
        搜索结果列表
    """
    try:
        user_id = current_user['user_id'] if current_user else None
        
        # 检查DOCX服务是否可用
        if docx_service is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="DOCX解析服务不可用"
            )
        
        # 查询文件
        if user_id:
            uploaded_file = db.query(UploadedFile).filter(
                UploadedFile.id == file_id,
                UploadedFile.user_id == user_id
            ).first()
            
            if not uploaded_file:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="文件不存在或无权访问"
                )
            
            file_path = Path(uploaded_file.file_path)
            filename = uploaded_file.original_filename
        else:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="游客模式不支持搜索已上传的文件"
            )
        
        # 检查文件是否存在
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件已被删除"
            )
        
        # 检查文件类型
        if uploaded_file.file_type.lower() not in ['docx', 'doc']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"文件类型错误，期望DOCX/DOC，实际为{uploaded_file.file_type}"
            )
        
        # 搜索文本
        try:
            results = docx_service.search_text_in_docx(str(file_path), search_term)
            
            logger.info(f"用户 {user_id} 在DOCX中搜索 '{search_term}': 找到{len(results)}个结果")
            
            return {
                "code": 200,
                "message": "搜索完成",
                "data": {
                    "file_id": file_id,
                    "filename": filename,
                    "search_term": search_term,
                    "result_count": len(results),
                    "results": results
                }
            }
            
        except DocxParseError as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(e)
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"搜索DOCX失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"搜索DOCX失败: {str(e)}"
        )
