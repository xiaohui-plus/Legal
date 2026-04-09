"""
文书生成API路由 - 简化版
支持表单式填写和多格式导出
"""

from fastapi import APIRouter, Depends, HTTPException, status, Body, Header
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from pathlib import Path

from api.database import get_db
from api.schemas import ResponseModel
from api.services.auth_service import AuthService
from api.services.document_generator_service import document_generator_service
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/v1/doc-gen",
    tags=["文书生成（简化版）"]
)


@router.get("/templates", response_model=ResponseModel)
async def get_templates(
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional)
):
    """
    获取所有可用的文书模板
    
    Returns:
        模板列表
    """
    try:
        templates = document_generator_service.list_templates()
        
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


@router.get("/templates/{document_type}/form", response_model=ResponseModel)
async def get_template_form(
    document_type: str,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional)
):
    """
    获取文书模板的表单结构
    
    Args:
        document_type: 文书类型
    
    Returns:
        表单结构，包含所有字段定义（区分必填和非必填）
    """
    try:
        form = document_generator_service.get_template_form(document_type)
        
        if not form:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"未找到文书类型: {document_type}"
            )
        
        return {
            "code": 200,
            "message": "获取表单结构成功",
            "data": form
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取表单结构失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取表单结构失败: {str(e)}"
        )


@router.post("/generate", response_model=ResponseModel)
async def generate_document(
    document_type: str = Body(..., description="文书类型"),
    data: Dict[str, Any] = Body(..., description="表单数据"),
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional)
):
    """
    生成文书（支持游客模式）
    
    Args:
        document_type: 文书类型
        data: 用户填写的表单数据
    
    Returns:
        生成结果，包含文件路径和下载链接
    
    **游客模式：** 无需登录即可使用，但文书不保存到数据库
    """
    try:
        user_id = current_user.get('user_id') if current_user else None
        is_guest = user_id is None or user_id == 0
        
        # 生成文书
        success, message, file_path = document_generator_service.generate_document(
            document_type=document_type,
            data=data,
            user_id=user_id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )
        
        # 获取文件名
        filename = Path(file_path).name
        file_id = filename.replace('.txt', '')
        
        return {
            "code": 200,
            "message": message,
            "data": {
                "file_id": file_id,
                "file_path": file_path,
                "filename": filename,
                "download_urls": {
                    "txt": f"/api/v1/doc-gen/download/{file_id}?format=txt",
                    "docx": f"/api/v1/doc-gen/download/{file_id}?format=docx",
                    "pdf": f"/api/v1/doc-gen/download/{file_id}?format=pdf"
                }
            },
            "skip_history": True,  # 游客模式标记
            "guest_mode": is_guest
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"生成文书失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"生成文书失败: {str(e)}"
        )


@router.get("/download/{file_id}")
async def download_document(
    file_id: str,
    format: str = "txt",
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional)
):
    """
    下载生成的文书
    
    Args:
        file_id: 文件ID
        format: 文件格式 (txt, docx, pdf)
    
    Returns:
        文件下载
    """
    try:
        # 查找文件
        output_dir = Path("outputs")
        
        # 如果有用户ID，先在用户目录查找
        if current_user:
            user_id = current_user.get('user_id')
            user_dir = output_dir / str(user_id)
            txt_path = user_dir / f"{file_id}.txt"
        else:
            txt_path = output_dir / f"{file_id}.txt"
        
        # 如果用户目录没有，在根目录查找
        if not txt_path.exists():
            txt_path = output_dir / f"{file_id}.txt"
        
        if not txt_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在"
            )
        
        # 根据格式返回文件
        if format == "txt":
            file_path = txt_path
            media_type = "text/plain"
        elif format == "docx":
            # 转换为DOCX
            docx_path = document_generator_service.convert_to_docx(str(txt_path))
            if not docx_path or not Path(docx_path).exists():
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="DOCX转换失败"
                )
            file_path = Path(docx_path)
            media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        elif format == "pdf":
            # 转换为PDF
            pdf_path = document_generator_service.convert_to_pdf(str(txt_path))
            if not pdf_path or not Path(pdf_path).exists():
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="PDF转换失败"
                )
            file_path = Path(pdf_path)
            media_type = "application/pdf"
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不支持的文件格式"
            )
        
        return FileResponse(
            path=str(file_path),
            filename=file_path.name,
            media_type=media_type
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"下载文件失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"下载文件失败: {str(e)}"
        )


@router.get("/preview/{file_id}", response_model=ResponseModel)
async def preview_document(
    file_id: str,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional)
):
    """
    预览生成的文书内容
    
    Args:
        file_id: 文件ID
    
    Returns:
        文书内容
    """
    try:
        # 查找文件
        output_dir = Path("outputs")
        
        if current_user:
            user_id = current_user.get('user_id')
            user_dir = output_dir / str(user_id)
            txt_path = user_dir / f"{file_id}.txt"
        else:
            txt_path = output_dir / f"{file_id}.txt"
        
        if not txt_path.exists():
            txt_path = output_dir / f"{file_id}.txt"
        
        if not txt_path.exists():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="文件不存在"
            )
        
        # 读取内容
        with open(txt_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        return {
            "code": 200,
            "message": "获取预览成功",
            "data": {
                "file_id": file_id,
                "content": content,
                "filename": txt_path.name
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"预览文件失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"预览文件失败: {str(e)}"
        )


# ==================== 新增接口（兼容前端） ====================

# 创建一个新的router用于这些特殊路径（使用完整路径，不使用prefix）
document_router = APIRouter(tags=["文书生成（前端兼容）"])


@document_router.post("/api/v1/document/preview", response_model=ResponseModel)
async def preview_document_before_generate(
    document_type: str = Body(..., description="文书类型"),
    data: Dict[str, Any] = Body(..., description="表单数据"),
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    预览文书内容（生成前预览，不保存文件）
    
    前端可以在用户填写完表单后，点击"预览"按钮调用此接口
    查看生成的文书内容，确认无误后再正式生成
    
    Args:
        document_type: 文书类型
        data: 用户填写的表单数据
    
    Returns:
        预览内容（不保存文件）
    
    **游客模式：** 无需登录即可使用
    """
    try:
        # 可选认证：尝试从Authorization header获取用户信息
        current_user = None
        is_guest = True
        if authorization and authorization.startswith('Bearer '):
            token = authorization.replace('Bearer ', '')
            try:
                auth_service = AuthService(db)
                payload = auth_service.decode_token(token)
                user_id = int(payload.get("sub"))
                if user_id:
                    current_user = {"user_id": user_id, "username": payload.get("username")}
                    is_guest = False
            except:
                pass  # 忽略token验证失败，继续以游客模式执行
        
        # 验证数据
        is_valid, errors = document_generator_service.validate_data(document_type, data)
        if not is_valid:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"数据验证失败: {'; '.join(errors)}"
            )
        
        # 生成内容（不保存文件）
        content = document_generator_service._generate_content(document_type, data)
        
        return {
            "code": 200,
            "message": "预览生成成功",
            "data": {
                "document_type": document_type,
                "content": content,
                "preview_mode": True,
                "guest_mode": is_guest
            },
            "skip_history": True,  # 游客模式标记
            "guest_mode": is_guest
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"预览生成失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"预览生成失败: {str(e)}"
        )


@document_router.post("/api/v1/document/generate/direct", response_model=ResponseModel)
async def generate_document_direct(
    document_type: str = Body(..., description="文书类型"),
    data: Dict[str, Any] = Body(..., description="表单数据"),
    authorization: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    直接生成文书（一步到位）
    
    前端可以在用户填写完表单后，点击"生成"按钮直接调用此接口
    跳过预览步骤，直接生成并保存文书
    
    Args:
        document_type: 文书类型
        data: 用户填写的表单数据
    
    Returns:
        生成结果，包含文件ID、内容和下载链接
    
    **游客模式：** 无需登录即可使用，但文书不保存到数据库
    """
    try:
        # 可选认证：尝试从Authorization header获取用户信息
        current_user = None
        user_id = None
        is_guest = True
        if authorization and authorization.startswith('Bearer '):
            token = authorization.replace('Bearer ', '')
            try:
                auth_service = AuthService(db)
                payload = auth_service.decode_token(token)
                user_id = int(payload.get("sub"))
                if user_id:
                    current_user = {"user_id": user_id, "username": payload.get("username")}
                    is_guest = False
            except:
                pass  # 忽略token验证失败，继续以游客模式执行
        
        # 生成文书
        success, message, file_path = document_generator_service.generate_document(
            document_type=document_type,
            data=data,
            user_id=user_id
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )
        
        # 读取内容
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 获取文件名
        filename = Path(file_path).name
        file_id = filename.replace('.txt', '')
        
        return {
            "code": 200,
            "message": message,
            "data": {
                "file_id": file_id,
                "file_path": file_path,
                "filename": filename,
                "content": content,  # 直接返回内容，方便前端显示
                "guest_mode": is_guest,
                "download_urls": {
                    "txt": f"/api/v1/doc-gen/download/{file_id}?format=txt",
                    "docx": f"/api/v1/doc-gen/download/{file_id}?format=docx",
                    "pdf": f"/api/v1/doc-gen/download/{file_id}?format=pdf"
                }
            },
            "skip_history": True,  # 游客模式标记
            "guest_mode": is_guest
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"直接生成文书失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"直接生成文书失败: {str(e)}"
        )
