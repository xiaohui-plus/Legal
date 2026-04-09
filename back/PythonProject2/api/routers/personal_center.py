"""
个人中心路由
提供42个API接口，涵盖咨询历史、文书管理、证据管理等功能
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import StreamingResponse, JSONResponse
from sqlalchemy.orm import Session
from typing import Optional, List
import io

from api.database import get_db
from api.services.auth_service import AuthService
from api.models import User
from api.schemas.personal_center import *
from api.services.consultation_service import ConsultationService
from api.services.document_service import DocumentService
from api.services.security_service import SecurityService
from api.services.evidence_service import EvidenceService
from api.services.folder_service import FolderService
from api.services.batch_service import BatchService
from api.services.favorite_service import FavoriteService
from api.services.calculator_service import CalculatorService
from api.services.lawyer_service import LawyerService
from api.services.feedback_service import FeedbackService
from api.services.help_service import HelpService
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/user", tags=["个人中心"])


# ==================== 咨询历史管理 ====================

@router.get("/consultations")
async def get_consultations(
    page: int = 1,
    pageSize: int = 20,
    startDate: Optional[str] = None,
    endDate: Optional[str] = None,
    keyword: Optional[str] = None,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取咨询历史列表"""
    # 游客模式：返回空列表
    if current_user.get("is_guest", False) or current_user["user_id"] == 0:
        return {
            "code": 200,
            "message": "success",
            "data": {
                "list": [],
                "total": 0,
                "page": page,
                "pageSize": pageSize,
                "totalPages": 0
            }
        }
    
    consultations = ConsultationService.get_consultations(
        db, current_user["user_id"], page, pageSize, startDate, endDate, keyword
    )
    return {
        "code": 200,
        "message": "success",
        "data": consultations
    }


@router.get("/consultations/{consultation_id}")
async def get_consultation_detail(
    consultation_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取咨询详情"""
    consultation = ConsultationService.get_consultation_detail(db, consultation_id, current_user["user_id"])
    
    if not consultation:
        raise HTTPException(status_code=404, detail="咨询记录不存在")
    
    return {
        "code": 200,
        "message": "success",
        "data": consultation
    }


@router.post("/consultations/search")
async def search_consultations(
    request: ConsultationSearchRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """搜索咨询记录"""
    results = ConsultationService.search_consultations(db, current_user["user_id"], request.keyword)
    return {
        "code": 200,
        "message": "success",
        "data": results
    }


@router.delete("/consultations/{consultation_id}")
async def delete_consultation(
    consultation_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """删除咨询记录"""
    success = ConsultationService.delete_consultation(db, consultation_id, current_user["user_id"])
    
    if not success:
        raise HTTPException(status_code=404, detail="咨询记录不存在")
    
    return {
        "code": 200,
        "message": "删除成功"
    }


# ==================== 文书合同库管理 ====================

@router.get("/documents")
async def get_documents(
    page: int = 1,
    pageSize: int = 20,
    type: Optional[str] = None,
    keyword: Optional[str] = None,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取文书列表"""
    # 游客模式：返回空列表
    if current_user.get("is_guest", False) or current_user["user_id"] == 0:
        return {
            "code": 200,
            "message": "success",
            "data": {
                "list": [],
                "total": 0,
                "page": page,
                "pageSize": pageSize,
                "totalPages": 0
            }
        }
    
    documents = DocumentService.get_documents(db, current_user["user_id"], page, pageSize, type, keyword)
    return {
        "code": 200,
        "message": "success",
        "data": documents
    }


@router.get("/documents/{document_id}")
async def get_document_detail(
    document_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取文书详情"""
    document = DocumentService.get_document_detail(db, document_id, current_user["user_id"])
    
    if not document:
        raise HTTPException(status_code=404, detail="文书不存在")
    
    return {
        "code": 200,
        "message": "success",
        "data": document
    }


@router.get("/documents/{document_id}/download")
async def download_document(
    document_id: str,
    version_id: Optional[str] = None,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """下载文书（带详细日志和错误处理）"""
    import logging
    logger = logging.getLogger(__name__)
    
    user_id = current_user["user_id"]
    logger.info(f"📥 文书下载请求: document_id={document_id}, version_id={version_id}, user_id={user_id}")
    
    try:
        # 1. 获取文件数据
        logger.info(f"🔍 查询文书数据: document_id={document_id}")
        file_data = DocumentService.get_download_url(db, document_id, user_id, version_id)
        
        if not file_data:
            logger.warning(f"❌ 文书不存在: document_id={document_id}, user_id={user_id}")
            raise HTTPException(status_code=404, detail="文书不存在")
        
        # 2. 验证文件内容
        content = file_data.get("content")
        filename = file_data.get("filename", "document.pdf")
        
        if not content:
            logger.error(f"❌ 文件内容为空: document_id={document_id}")
            raise HTTPException(status_code=500, detail="文件内容为空")
        
        file_size = len(content)
        logger.info(f"📦 文件信息: filename={filename}, size={file_size} bytes ({file_size/1024:.2f} KB)")
        
        # 3. 检查文件大小
        if file_size == 0:
            logger.error(f"❌ 文件大小为0: document_id={document_id}")
            raise HTTPException(status_code=500, detail="文件已损坏")
        
        # 4. 返回文件流
        logger.info(f"✅ 开始下载: filename={filename}, size={file_size} bytes")
        
        return StreamingResponse(
            io.BytesIO(content),
            media_type="application/octet-stream",
            headers={
                "Content-Disposition": f'attachment; filename="{filename}"',
                "Content-Length": str(file_size),
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, OPTIONS",
                "Access-Control-Allow-Headers": "*",
                "Access-Control-Expose-Headers": "Content-Disposition, Content-Length"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 文书下载失败: document_id={document_id}, error={str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"下载失败: {str(e)}"
        )


# ==================== 证据清单管理 ====================

@router.post("/evidence/upload")
async def upload_evidence(
    file: UploadFile = File(...),
    caseId: str = Form(...),
    caseName: str = Form(...),
    folderId: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """上传证据文件（加密存储）"""
    evidence = await EvidenceService.upload_evidence(
        db, current_user["user_id"], file, caseId, caseName, tags, notes, folderId
    )
    return {
        "code": 200,
        "message": "上传成功",
        "data": evidence
    }


@router.post("/evidence")
async def upload_evidence_short(
    file: UploadFile = File(...),
    caseId: str = Form(...),
    caseName: str = Form(...),
    folderId: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    notes: Optional[str] = Form(None),
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """上传证据文件（短路径别名）"""
    evidence = await EvidenceService.upload_evidence(
        db, current_user["user_id"], file, caseId, caseName, tags, notes, folderId
    )
    return {
        "code": 200,
        "message": "上传成功",
        "data": evidence
    }


@router.get("/evidence")
async def get_evidence_list(
    page: int = 1,
    pageSize: int = 20,
    caseId: Optional[str] = None,
    tags: Optional[str] = None,
    keyword: Optional[str] = None,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取证据列表"""
    # 游客模式：返回空列表
    if current_user.get("is_guest", False) or current_user["user_id"] == 0:
        return {
            "code": 200,
            "message": "success",
            "data": {
                "list": [],
                "total": 0,
                "page": page,
                "pageSize": pageSize,
                "totalPages": 0
            }
        }
    
    try:
        logger.info(f"获取证据列表请求: user_id={current_user['user_id']}, page={page}, pageSize={pageSize}, caseId={caseId}, tags={tags}, keyword={keyword}")
        
        evidence_list = EvidenceService.get_evidence_list(
            db, current_user["user_id"], page, pageSize, caseId, tags, keyword
        )
        
        logger.info(f"证据列表获取成功: total={evidence_list.get('total', 0)}")
        
        return {
            "code": 200,
            "message": "success",
            "data": evidence_list
        }
    except Exception as e:
        logger.error(f"获取证据列表失败: {e}", exc_info=True)
        return JSONResponse(
            status_code=500,
            content={
                "code": 500,
                "message": f"获取证据列表失败: {str(e)}",
                "data": None
            },
            headers={
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "*",
                "Access-Control-Allow-Headers": "*"
            }
        )


@router.get("/evidence/{evidence_id}")
async def get_evidence_detail(
    evidence_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取证据详情"""
    evidence = EvidenceService.get_evidence_detail(db, evidence_id, current_user["user_id"])
    
    if not evidence:
        raise HTTPException(status_code=404, detail="证据不存在")
    
    return {
        "code": 200,
        "message": "success",
        "data": evidence
    }


@router.put("/evidence/{evidence_id}")
async def update_evidence(
    evidence_id: str,
    request: EvidenceUpdateRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """更新证据元数据"""
    evidence = EvidenceService.update_evidence(
        db, 
        evidence_id, 
        current_user["user_id"],
        case_id=request.caseId,
        case_name=request.caseName,
        tags=request.tags,
        notes=request.notes
    )
    
    if not evidence:
        raise HTTPException(status_code=404, detail="证据不存在")
    
    return {
        "code": 200,
        "message": "更新成功",
        "data": evidence
    }


@router.get("/evidence/{evidence_id}/download")
async def download_evidence(
    evidence_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """下载证据文件（自动解密，带详细日志和错误处理）"""
    import logging
    import os
    logger = logging.getLogger(__name__)
    
    user_id = current_user["user_id"]
    logger.info(f"📥 证据下载请求: evidence_id={evidence_id}, user_id={user_id}")
    
    try:
        # 1. 查询证据记录
        from api.models.personal_center import Evidence
        logger.info(f"🔍 查询证据记录: evidence_id={evidence_id}")
        
        evidence = db.query(Evidence).filter(
            Evidence.id == evidence_id
        ).first()
        
        if not evidence:
            logger.warning(f"❌ 证据不存在: evidence_id={evidence_id}")
            raise HTTPException(status_code=404, detail="证据不存在")
        
        # 2. 权限检查
        if evidence.user_id != user_id:
            logger.warning(f"❌ 无权限访问: user_id={user_id}, evidence_user_id={evidence.user_id}")
            raise HTTPException(status_code=403, detail="无权限访问此文件")
        
        logger.info(f"✅ 权限验证通过: evidence_id={evidence_id}, user_id={user_id}")
        
        # 3. 检查文件路径
        file_path = evidence.file_path
        logger.info(f"📂 文件路径: {file_path}")
        
        if not file_path:
            logger.error(f"❌ 文件路径为空: evidence_id={evidence_id}")
            raise HTTPException(status_code=500, detail="文件路径配置错误")
        
        # 4. 检查文件是否存在
        if not os.path.exists(file_path):
            logger.error(f"❌ 文件不存在: path={file_path}")
            raise HTTPException(status_code=404, detail="文件不存在或已被删除")
        
        # 5. 检查文件权限
        if not os.access(file_path, os.R_OK):
            logger.error(f"❌ 文件无读取权限: path={file_path}")
            raise HTTPException(status_code=500, detail="文件无法读取，请联系管理员")
        
        # 6. 获取文件信息
        file_size = os.path.getsize(file_path)
        file_name = evidence.file_name or os.path.basename(file_path)
        file_type = evidence.file_type or "application/octet-stream"
        
        logger.info(f"📦 文件信息: name={file_name}, size={file_size} bytes ({file_size/1024:.2f} KB), type={file_type}")
        
        # 7. 检查文件大小
        if file_size == 0:
            logger.error(f"❌ 文件大小为0: path={file_path}")
            raise HTTPException(status_code=500, detail="文件已损坏")
        
        # 8. 检查磁盘空间（可选）
        try:
            stat = os.statvfs(os.path.dirname(file_path))
            free_space = stat.f_bavail * stat.f_frsize
            free_space_gb = free_space / (1024 ** 3)
            if free_space_gb < 0.5:
                logger.warning(f"⚠️ 磁盘空间不足: {free_space_gb:.2f} GB")
        except Exception as disk_err:
            logger.warning(f"⚠️ 无法检查磁盘空间: {disk_err}")
        
        # 9. 调用服务层下载（解密）
        logger.info(f"🔓 开始解密文件: evidence_id={evidence_id}")
        result = EvidenceService.download_evidence(db, evidence_id, user_id)
        
        if not result:
            logger.error(f"❌ 文件解密失败: evidence_id={evidence_id}")
            raise HTTPException(status_code=500, detail="文件解密失败或已损坏")
        
        file_content, file_name, file_type = result
        
        # 10. 验证解密后的内容
        if not file_content:
            logger.error(f"❌ 解密后内容为空: evidence_id={evidence_id}")
            raise HTTPException(status_code=500, detail="文件内容为空")
        
        decrypted_size = len(file_content)
        logger.info(f"✅ 文件解密成功: size={decrypted_size} bytes ({decrypted_size/1024:.2f} KB)")
        
        # 11. 返回文件流
        logger.info(f"✅ 开始下载: filename={file_name}, size={decrypted_size} bytes")
        
        return StreamingResponse(
            io.BytesIO(file_content),
            media_type=file_type,
            headers={
                "Content-Disposition": f'attachment; filename="{file_name}"',
                "Content-Type": file_type,
                "Content-Length": str(decrypted_size),
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "GET, OPTIONS",
                "Access-Control-Allow-Headers": "*",
                "Access-Control-Expose-Headers": "Content-Disposition, Content-Length"
            }
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"❌ 证据下载失败: evidence_id={evidence_id}, error={str(e)}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"下载失败: {str(e)}"
        )


@router.delete("/evidence/{evidence_id}")
async def delete_evidence(
    evidence_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """删除证据"""
    success = EvidenceService.delete_evidence(db, evidence_id, current_user["user_id"])
    
    if not success:
        raise HTTPException(status_code=404, detail="证据不存在")
    
    return {
        "code": 200,
        "message": "删除成功"
    }


# ==================== 文件夹管理 ====================

@router.get("/evidence/folders")
async def get_folders(
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取文件夹列表"""
    folders = FolderService.get_folders(db, current_user["user_id"])
    return {
        "code": 200,
        "message": "success",
        "data": {"folders": folders}
    }


@router.post("/evidence/folders")
async def create_folder(
    request: dict,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """创建文件夹"""
    name = request.get("name")
    icon = request.get("icon", "📁")
    
    if not name:
        raise HTTPException(status_code=400, detail="文件夹名称不能为空")
    
    folder = FolderService.create_folder(db, current_user["user_id"], name, icon)
    return {
        "code": 200,
        "message": "创建成功",
        "data": {"folder": folder}
    }


@router.get("/evidence/folders/{folder_id}")
async def get_folder_detail(
    folder_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取文件夹详情"""
    folder_detail = FolderService.get_folder_detail(db, folder_id, current_user["user_id"])
    
    if not folder_detail:
        raise HTTPException(status_code=404, detail="文件夹不存在")
    
    return {
        "code": 200,
        "message": "success",
        "data": folder_detail
    }


@router.put("/evidence/folders/{folder_id}")
async def update_folder(
    folder_id: str,
    request: dict,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """更新文件夹"""
    name = request.get("name")
    icon = request.get("icon")
    
    folder = FolderService.update_folder(db, folder_id, current_user["user_id"], name, icon)
    
    if not folder:
        raise HTTPException(status_code=404, detail="文件夹不存在")
    
    return {
        "code": 200,
        "message": "更新成功",
        "data": {"folder": folder}
    }


@router.delete("/evidence/folders/{folder_id}")
async def delete_folder(
    folder_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """删除文件夹"""
    moved_count = FolderService.delete_folder(db, folder_id, current_user["user_id"])
    
    if moved_count is None:
        raise HTTPException(status_code=404, detail="文件夹不存在")
    
    return {
        "code": 200,
        "message": "删除成功",
        "data": {
            "deleted_folder_id": folder_id,
            "moved_evidence_count": moved_count
        }
    }


# ==================== 批量操作 ====================

@router.post("/evidence/batch/move")
async def batch_move(
    request: dict,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """批量移动证据"""
    evidence_ids = request.get("evidence_ids", [])
    target_folder_id = request.get("target_folder_id")
    
    if not evidence_ids:
        raise HTTPException(status_code=400, detail="证据ID列表不能为空")
    
    moved_count = BatchService.batch_move(
        db, evidence_ids, current_user["user_id"], target_folder_id
    )
    
    return {
        "code": 200,
        "message": "批量移动成功",
        "data": {"moved_count": moved_count}
    }


@router.post("/evidence/batch/delete")
async def batch_delete(
    request: dict,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """批量删除证据"""
    evidence_ids = request.get("evidence_ids", [])
    
    if not evidence_ids:
        raise HTTPException(status_code=400, detail="证据ID列表不能为空")
    
    result = BatchService.batch_delete(db, evidence_ids, current_user["user_id"])
    
    return {
        "code": 200,
        "message": "批量删除完成",
        "data": result
    }


@router.post("/evidence/batch/download")
async def batch_download(
    request: dict,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """批量下载证据（创建打包任务）"""
    evidence_ids = request.get("evidence_ids", [])
    
    if not evidence_ids:
        raise HTTPException(status_code=400, detail="证据ID列表不能为空")
    
    task = await BatchService.create_zip_task(
        db, current_user["user_id"], evidence_ids
    )
    
    return {
        "code": 200,
        "message": "打包任务已创建",
        "data": {
            "task_id": task.id,
            "status": task.status,
            "total_count": task.total_count
        }
    }


@router.get("/evidence/batch/download/{task_id}")
async def get_download_task_status(
    task_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取打包任务状态"""
    from api.models.personal_center import DownloadTask
    
    task = db.query(DownloadTask).filter(
        DownloadTask.id == task_id,
        DownloadTask.user_id == current_user["user_id"]
    ).first()
    
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return {
        "code": 200,
        "message": "success",
        "data": {
            "task_id": task.id,
            "status": task.status,
            "progress": task.progress,
            "total_count": task.total_count,
            "completed_count": task.completed_count,
            "file_path": task.file_path,
            "expires_at": task.expires_at.isoformat() if task.expires_at else None
        }
    }



# ==================== 收藏夹管理 ====================

@router.post("/favorites")
async def add_favorite(
    request: FavoriteCreateRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """添加收藏"""
    favorite = FavoriteService.add_favorite(
        db, current_user["user_id"], request.itemType, request.itemId, 
        request.itemTitle, request.tags
    )
    return {
        "code": 200,
        "message": "收藏成功",
        "data": favorite
    }


@router.get("/favorites")
async def get_favorites(
    page: int = 1,
    pageSize: int = 20,
    itemType: Optional[str] = None,
    tags: Optional[str] = None,
    keyword: Optional[str] = None,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取收藏列表"""
    # 游客模式：返回空列表
    if current_user.get("is_guest", False) or current_user["user_id"] == 0:
        return {
            "code": 200,
            "message": "success",
            "data": {
                "list": [],
                "total": 0,
                "page": page,
                "pageSize": pageSize,
                "totalPages": 0
            }
        }
    
    favorites = FavoriteService.get_favorites(
        db, current_user["user_id"], page, pageSize, itemType, tags, keyword
    )
    return {
        "code": 200,
        "message": "success",
        "data": favorites
    }


@router.put("/favorites/{favorite_id}")
async def update_favorite(
    favorite_id: str,
    request: FavoriteUpdateRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """更新收藏"""
    favorite = FavoriteService.update_favorite(
        db, favorite_id, current_user["user_id"], request.tags, request.notes
    )
    
    if not favorite:
        raise HTTPException(status_code=404, detail="收藏不存在")
    
    return {
        "code": 200,
        "message": "更新成功",
        "data": favorite
    }


@router.delete("/favorites/{favorite_id}")
async def delete_favorite(
    favorite_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """删除收藏"""
    success = FavoriteService.delete_favorite(db, favorite_id, current_user["user_id"])
    
    if not success:
        raise HTTPException(status_code=404, detail="收藏不存在")
    
    return {
        "code": 200,
        "message": "删除成功"
    }


# ==================== 法律工具箱 ====================

@router.post("/tools/litigation-fee")
async def calculate_litigation_fee(
    request: LitigationFeeRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """计算诉讼费"""
    result = CalculatorService.calculate_litigation_fee(
        db, current_user["user_id"], request.claimAmount, request.caseType
    )
    return {
        "code": 200,
        "message": "计算成功",
        "data": result
    }


@router.post("/tools/injury-compensation")
async def calculate_injury_compensation(
    request: InjuryCompensationRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """计算工伤赔偿"""
    result = CalculatorService.calculate_injury_compensation(
        db, current_user["user_id"], 
        request.disabilityLevel,
        request.monthlyWage,
        request.province,
        request.age
    )
    return {
        "code": 200,
        "message": "计算成功",
        "data": result
    }


@router.post("/tools/tax")
async def calculate_tax(
    request: TaxCalculatorRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """计算个人所得税"""
    result = CalculatorService.calculate_tax(
        db, current_user["user_id"],
        request.monthlyIncome,
        request.socialInsurance,
        request.specialDeductions,
        request.otherDeductions
    )
    return {
        "code": 200,
        "message": "计算成功",
        "data": result
    }


@router.post("/tools/compensation")
async def calculate_compensation(
    request: CompensationCalculatorRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """计算经济补偿金"""
    result = CalculatorService.calculate_compensation(
        db, current_user["user_id"],
        request.type,
        request.monthlyWage,
        request.workYears,
        request.reason
    )
    return {
        "code": 200,
        "message": "计算成功",
        "data": result
    }


@router.get("/tools/history")
async def get_calculation_history(
    page: int = 1,
    pageSize: int = 20,
    toolType: Optional[str] = None,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取计算历史"""
    # 游客模式：返回空列表
    if current_user.get("is_guest", False) or current_user["user_id"] == 0:
        return {
            "code": 200,
            "message": "success",
            "data": {
                "list": [],
                "total": 0,
                "page": page,
                "pageSize": pageSize,
                "totalPages": 0
            }
        }
    
    history = CalculatorService.get_calculation_history(
        db, current_user["user_id"], page, pageSize, toolType
    )
    return {
        "code": 200,
        "message": "success",
        "data": history
    }


# ==================== 安全与隐私控制 ====================

@router.post("/security/change-password")
async def change_password(
    request: ChangePasswordRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """修改密码"""
    success = SecurityService.change_password(
        db, current_user["user_id"], request.oldPassword, request.newPassword
    )
    
    if not success:
        raise HTTPException(status_code=400, detail="原密码错误")
    
    return {
        "code": 200,
        "message": "密码修改成功"
    }


@router.get("/security/devices")
async def get_login_devices(
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取登录设备列表"""
    devices = SecurityService.get_login_devices(db, current_user["user_id"])
    return {
        "code": 200,
        "message": "success",
        "data": devices
    }


@router.delete("/security/devices/{device_id}")
async def logout_device(
    device_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """远程登出设备"""
    success = SecurityService.logout_device(db, device_id, current_user["user_id"])
    
    if not success:
        raise HTTPException(status_code=404, detail="设备不存在")
    
    return {
        "code": 200,
        "message": "登出成功"
    }


@router.post("/security/privacy-mode")
async def enable_privacy_mode(
    request: PrivacyModeRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """启用/禁用隐私模式"""
    success = SecurityService.set_privacy_mode(
        db, current_user["user_id"], request.enabled, request.mode
    )
    return {
        "code": 200,
        "message": "设置成功",
        "data": {"enabled": request.enabled}
    }


@router.post("/security/export-data")
async def export_data(
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """导出个人数据"""
    export_task = SecurityService.create_data_export(db, current_user["user_id"])
    return {
        "code": 200,
        "message": "导出任务已创建",
        "data": export_task
    }


@router.get("/security/export-data/{export_id}")
async def get_export_status(
    export_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取导出状态"""
    export_info = SecurityService.get_export_status(db, export_id, current_user["user_id"])
    
    if not export_info:
        raise HTTPException(status_code=404, detail="导出任务不存在")
    
    return {
        "code": 200,
        "message": "success",
        "data": export_info
    }


@router.post("/security/delete-account")
async def delete_account(
    request: DeleteAccountRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """注销账号"""
    success = SecurityService.delete_account(
        db, current_user["user_id"], request.password, request.reason
    )
    
    if not success:
        raise HTTPException(status_code=400, detail="密码错误或注销失败")
    
    return {
        "code": 200,
        "message": "账号已注销"
    }


@router.post("/security/real-name-auth")
async def real_name_auth(
    request: RealNameAuthRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """实名认证"""
    result = SecurityService.real_name_auth(
        db, current_user["user_id"], request.realName, request.idCard
    )
    return {
        "code": 200,
        "message": "认证成功",
        "data": result
    }


# ==================== 人工服务接驳 ====================

@router.post("/lawyer/call")
async def call_lawyer(
    request: CallLawyerRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """呼叫律师"""
    service_request = LawyerService.call_lawyer(
        db, current_user["user_id"], request.consultationId, 
        request.urgency, request.description
    )
    return {
        "code": 200,
        "message": "律师呼叫成功",
        "data": service_request
    }


@router.get("/lawyer/history")
async def get_lawyer_history(
    page: int = 1,
    pageSize: int = 20,
    status: Optional[str] = None,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取服务历史"""
    # 游客模式：返回空列表
    if current_user.get("is_guest", False) or current_user["user_id"] == 0:
        return {
            "code": 200,
            "message": "success",
            "data": {
                "list": [],
                "total": 0,
                "page": page,
                "pageSize": pageSize,
                "totalPages": 0
            }
        }
    
    history = LawyerService.get_service_history(
        db, current_user["user_id"], page, pageSize, status
    )
    return {
        "code": 200,
        "message": "success",
        "data": history
    }


@router.get("/lawyer/status/{service_request_id}")
async def get_service_status(
    service_request_id: str,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取服务状态"""
    service_info = LawyerService.get_service_status(
        db, service_request_id, current_user["user_id"]
    )
    
    if not service_info:
        raise HTTPException(status_code=404, detail="服务请求不存在")
    
    return {
        "code": 200,
        "message": "success",
        "data": service_info
    }


# ==================== 意见反馈 ====================

@router.post("/feedback")
async def create_feedback(
    request: FeedbackCreateRequest,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """提交反馈"""
    feedback = FeedbackService.create_feedback(
        db, current_user["user_id"], request.type, request.content, request.contact
    )
    return {
        "code": 200,
        "message": "反馈提交成功",
        "data": feedback
    }


@router.get("/feedback")
async def get_feedback_history(
    page: int = 1,
    pageSize: int = 20,
    status: Optional[str] = None,
    current_user: dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """获取反馈历史"""
    # 游客模式：返回空列表
    if current_user.get("is_guest", False) or current_user["user_id"] == 0:
        return {
            "code": 200,
            "message": "success",
            "data": {
                "list": [],
                "total": 0,
                "page": page,
                "pageSize": pageSize,
                "totalPages": 0
            }
        }
    
    feedback_list = FeedbackService.get_feedback_history(
        db, current_user["user_id"], page, pageSize, status
    )
    return {
        "code": 200,
        "message": "success",
        "data": feedback_list
    }


# ==================== 帮助中心 ====================

@router.get("/help/categories")
async def get_help_categories():
    """获取帮助分类"""
    categories = HelpService.get_categories()
    return {
        "code": 200,
        "message": "success",
        "data": categories
    }


@router.get("/help/documents/{document_id}")
async def get_help_document(document_id: str):
    """获取帮助文档详情"""
    document = HelpService.get_document(document_id)
    
    if not document:
        raise HTTPException(status_code=404, detail="帮助文档不存在")
    
    return {
        "code": 200,
        "message": "success",
        "data": document
    }


@router.get("/help/search")
async def search_help(keyword: str):
    """搜索帮助文档"""
    results = HelpService.search(keyword)
    return {
        "code": 200,
        "message": "success",
        "data": results
    }
