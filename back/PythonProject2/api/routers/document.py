"""
文书生成API路由
包括模板列表、交互式生成、文书下载等
"""

from fastapi import APIRouter, Depends, HTTPException, status, Body, Header
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
from pathlib import Path
import sys

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from api.database import get_db
from api.schemas import (
    DocumentGenerateRequest, 
    DocumentResponse,
    DocumentAnalyzeRequest,
    DocumentAnalyzeResponse,
    DocumentTemplateInfo,
    ResponseModel
)
from api.services.auth_service import AuthService
from api.services.document_service import DocumentService
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/v1/document",
    tags=["文书生成"]
)

# 初始化文书服务
document_service = DocumentService()


# ==================== 4.4.1 文书模板列表API ====================

@router.get("/templates", response_model=ResponseModel)
async def get_templates(
    current_user: Dict = Depends(AuthService.get_current_user)
):
    """
    获取文书模板列表
    
    返回所有可用的文书模板信息，包括：
    - 文书类型
    - 显示名称
    - 描述
    - 字段定义
    - 法律效力要求
    """
    try:
        templates = document_service.list_templates()
        
        return {
            "code": 200,
            "message": "获取模板列表成功",
            "data": {
                "templates": templates,
                "total": len(templates)
            }
        }
    except Exception as e:
        logger.error(f"获取模板列表失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模板列表失败: {str(e)}"
        )


@router.get("/templates/{document_type}", response_model=ResponseModel)
async def get_template_detail(
    document_type: str,
    current_user: Dict = Depends(AuthService.get_current_user)
):
    """
    获取指定文书模板的详细信息
    
    Args:
        document_type: 文书类型（如：rental_contract, labor_contract等）
    """
    try:
        template_info = document_service.get_template_info(document_type)
        
        if not template_info:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"未找到文书类型: {document_type}"
            )
        
        return {
            "code": 200,
            "message": "获取模板详情成功",
            "data": template_info
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取模板详情失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取模板详情失败: {str(e)}"
        )


# ==================== 4.4.2 交互式文书生成API ====================

@router.post("/generate/start", response_model=ResponseModel)
async def start_document_generation(
    document_type: str = Body(..., description="文书类型"),
    initial_data: Optional[Dict[str, Any]] = Body(None, description="初始数据（可选）"),
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    开始交互式文书生成会话
    
    Args:
        document_type: 文书类型
        initial_data: 初始数据（可选）
    
    Returns:
        会话ID和第一个问题
    """
    try:
        user_id = current_user['user_id']
        
        # 开始生成会话
        success, session_id, first_question = document_service.start_generation(
            document_type=document_type,
            user_id=user_id,
            initial_data=initial_data,
            db=db
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=session_id  # 错误信息
            )
        
        return {
            "code": 200,
            "message": "开始文书生成会话成功",
            "data": {
                "session_id": session_id,
                "document_type": document_type,
                "first_question": first_question
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"开始文书生成失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"开始文书生成失败: {str(e)}"
        )


@router.post("/generate/answer", response_model=ResponseModel)
async def answer_document_question(
    session_id: str = Body(..., description="会话ID"),
    field_name: str = Body(..., description="字段名"),
    value: Any = Body(..., description="字段值"),
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    回答文书生成问题
    
    Args:
        session_id: 会话ID
        field_name: 字段名
        value: 字段值
    
    Returns:
        下一个问题或完成状态
    """
    try:
        user_id = current_user['user_id']
        
        # 回答问题
        success, error_msg, next_question = document_service.answer_question(
            session_id=session_id,
            field_name=field_name,
            value=value,
            user_id=user_id,
            db=db
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
        
        # 获取会话进度
        progress = document_service.get_session_progress(session_id)
        
        return {
            "code": 200,
            "message": "回答成功",
            "data": {
                "session_id": session_id,
                "next_question": next_question,
                "progress": progress
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"回答问题失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"回答问题失败: {str(e)}"
        )


@router.get("/generate/progress/{session_id}", response_model=ResponseModel)
async def get_generation_progress(
    session_id: str,
    current_user: Dict = Depends(AuthService.get_current_user)
):
    """
    获取文书生成进度
    
    Args:
        session_id: 会话ID
    """
    try:
        progress = document_service.get_session_progress(session_id)
        
        if not progress:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="会话不存在"
            )
        
        return {
            "code": 200,
            "message": "获取进度成功",
            "data": progress
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取进度失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取进度失败: {str(e)}"
        )


# ==================== 4.4.3 文书下载API ====================

@router.post("/generate/finish", response_model=ResponseModel)
async def finish_document_generation(
    session_id: str = Body(..., description="会话ID"),
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    完成文书生成并生成Word文档
    
    Args:
        session_id: 会话ID
    
    Returns:
        文档ID和下载链接
    """
    try:
        user_id = current_user['user_id']
        
        # 生成文书
        success, message, document_id = document_service.finish_generation(
            session_id=session_id,
            user_id=user_id,
            db=db
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )
        
        return {
            "code": 200,
            "message": message,
            "data": {
                "document_id": document_id,
                "download_url": f"/api/v1/document/download/{document_id}"
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"完成文书生成失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"完成文书生成失败: {str(e)}"
        )


@router.get("/download/{document_id}")
async def download_document(
    document_id: int,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    下载生成的文档
    
    Args:
        document_id: 文档ID
    """
    try:
        user_id = current_user['user_id']
        
        # 获取文档信息
        document = document_service.get_document(document_id, user_id, db)
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文档不存在或无权访问"
            )
        
        # 检查文件是否存在
        file_path = Path(document.file_path)
        if not file_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在"
            )
        
        # 返回文件
        return FileResponse(
            path=str(file_path),
            filename=file_path.name,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"下载文档失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"下载文档失败: {str(e)}"
        )


# ==================== 辅助功能API ====================

@router.post("/analyze", response_model=ResponseModel)
async def analyze_document_data(
    request: DocumentAnalyzeRequest,
    current_user: Dict = Depends(AuthService.get_current_user)
):
    """
    分析文书数据，识别缺失字段
    
    Args:
        request: 包含文书类型和已有字段数据
    """
    try:
        analysis = document_service.analyze_document_data(
            document_type=request.document_type,
            fields=request.fields
        )
        
        if not analysis:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"未找到文书类型: {request.document_type}"
            )
        
        return {
            "code": 200,
            "message": "分析成功",
            "data": analysis
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"分析文书数据失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"分析文书数据失败: {str(e)}"
        )


@router.post("/validate", response_model=ResponseModel)
async def validate_document_data(
    document_type: str = Body(..., description="文书类型"),
    fields: Dict[str, Any] = Body(..., description="字段数据"),
    current_user: Dict = Depends(AuthService.get_current_user)
):
    """
    验证文书数据的有效性
    
    Args:
        document_type: 文书类型
        fields: 字段数据
    """
    try:
        is_valid, errors = document_service.validate_document_data(
            document_type=document_type,
            fields=fields
        )
        
        return {
            "code": 200,
            "message": "验证完成",
            "data": {
                "is_valid": is_valid,
                "errors": errors
            }
        }
    except Exception as e:
        logger.error(f"验证文书数据失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"验证文书数据失败: {str(e)}"
        )


@router.post("/preview", response_model=ResponseModel)
async def preview_document(
    document_type: str = Body(..., description="文书类型"),
    fields: Dict[str, Any] = Body(None, description="字段数据（旧格式，兼容）"),
    data: Dict[str, Any] = Body(None, description="字段数据（新格式）"),
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    预览文书内容（文本格式）
    
    支持游客模式（无需登录）
    兼容新旧两种数据格式：fields（旧）和 data（新）
    
    Args:
        document_type: 文书类型
        fields: 字段数据（旧格式）
        data: 字段数据（新格式）
    """
    try:
        # 可选认证
        current_user = None
        if authorization and authorization.startswith('Bearer '):
            token = authorization.replace('Bearer ', '')
            try:
                auth_service = AuthService(db)
                payload = auth_service.decode_token(token)
                user_id = int(payload.get("sub"))
                if user_id:
                    current_user = {"user_id": user_id, "username": payload.get("username")}
            except:
                pass  # 忽略token验证失败，继续以游客模式执行
        
        # 兼容新旧格式
        form_data = data if data else fields
        if not form_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="缺少字段数据（data 或 fields）"
            )
        
        # 使用新的生成服务
        from api.services.document_generator_service import document_generator_service
        
        # 验证数据
        is_valid, errors = document_generator_service.validate_data(document_type, form_data)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"数据验证失败: {'; '.join(errors)}"
            )
        
        # 生成预览内容
        preview_text = document_generator_service._generate_content(document_type, form_data)
        
        if not preview_text:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"未找到文书类型或模板: {document_type}"
            )
        
        return {
            "code": 200,
            "message": "预览成功",
            "data": {
                "preview": preview_text,
                "content": preview_text,  # 新格式
                "document_type": document_type,
                "preview_mode": True,
                "guest_mode": current_user is None
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"预览文书失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"预览文书失败: {str(e)}"
        )


@router.get("/history", response_model=ResponseModel)
async def get_document_history(
    page: int = 1,
    page_size: int = 20,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户的文书生成历史
    
    Args:
        page: 页码
        page_size: 每页数量
    """
    # 游客模式：返回空列表
    if current_user.get("is_guest", False) or current_user["user_id"] == 0:
        return {
            "code": 200,
            "message": "获取历史记录成功",
            "data": {
                "documents": [],
                "total": 0,
                "page": page,
                "page_size": page_size,
                "total_pages": 0
            }
        }
    
    try:
        user_id = current_user['user_id']
        
        documents, total = document_service.get_user_documents(
            user_id=user_id,
            page=page,
            page_size=page_size,
            db=db
        )
        
        return {
            "code": 200,
            "message": "获取历史记录成功",
            "data": {
                "documents": documents,
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": (total + page_size - 1) // page_size
            }
        }
    except Exception as e:
        logger.error(f"获取文书历史失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取文书历史失败: {str(e)}"
        )
