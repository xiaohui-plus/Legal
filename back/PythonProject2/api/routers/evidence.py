"""
证据管理API路由
提供证据上传、查询、删除等功能
"""

import os
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import JSONResponse, Response
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Dict, Any, Optional

from api.database import get_db
from api.models import EvidenceFile
from api.schemas import (
    EvidenceUploadRequest,
    EvidenceUploadResponse,
    EvidenceFileResponse
)
from api.services.auth_service import AuthService
from api.services.evidence_service import EvidenceService
from api.services.evidence_analysis_service import EvidenceAnalysisService
# from api.services.evidence_chain_service import EvidenceChainService  # TODO: Create this service
from api.services.evidence_validity_service import EvidenceValidityService
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/v1/evidence",
    tags=["证据管理"]
)


@router.post("/upload", response_model=Dict[str, Any])
async def upload_evidence(
    files: List[UploadFile] = File(..., description="证据文件（最多20个）"),
    case_id: str = Form(..., description="案件ID"),
    case_title: str = Form(None, description="案件标题（首次上传时必填）"),
    tags: str = Form(None, description="标签（逗号分隔）"),
    notes: str = Form(None, description="备注"),
    folder_id: str = Form(None, description="文件夹ID"),
    device_fingerprint: str = Form(None, description="设备指纹（游客模式使用）"),
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    上传证据文件
    
    **支持的文件类型：**
    - 图片：JPG, PNG, GIF, BMP
    - PDF：PDF
    - 音频：MP3, WAV, M4A, AAC
    - 视频：MP4, AVI, MOV, WMV
    
    **限制：**
    - 单个文件最大100MB
    - 单次最多上传20个文件
    
    **返回：**
    - uploaded_count: 成功上传数量
    - failed_count: 失败数量
    - evidence_ids: 证据ID列表
    - errors: 错误信息列表（如有）
    """
    try:
        # 处理游客模式和登录用户
        user_id = current_user['user_id'] if current_user else None
        is_guest = user_id is None or user_id == 0
        
        # 验证文件数量
        if len(files) > 20:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="单次最多上传20个文件"
            )
        
        # 支持的文件类型
        allowed_types = {
            'image': ['jpg', 'jpeg', 'png', 'gif', 'bmp'],
            'pdf': ['pdf'],
            'audio': ['mp3', 'wav', 'm4a', 'aac'],
            'video': ['mp4', 'avi', 'mov', 'wmv'],
            'document': ['doc', 'docx'],
            'excel': ['xls', 'xlsx']
        }
        
        uploaded_count = 0
        failed_count = 0
        evidence_ids = []
        errors = []
        
        # 记录日志
        if current_user:
            logger.info(f"用户 {current_user['username']} 开始上传 {len(files)} 个证据到案件 {case_id}")
        else:
            logger.info(f"游客（设备指纹: {device_fingerprint[:16]}...）开始上传 {len(files)} 个证据到案件 {case_id}")
        
        for file in files:
            try:
                # 获取文件扩展名
                file_ext = file.filename.split('.')[-1].lower() if '.' in file.filename else ''
                
                # 验证文件类型
                is_valid = False
                for file_type, extensions in allowed_types.items():
                    if file_ext in extensions:
                        is_valid = True
                        break
                
                if not is_valid:
                    errors.append(f"文件 {file.filename} 类型不支持")
                    failed_count += 1
                    continue
                
                # 验证文件大小（读取前10MB）
                content = await file.read()
                file_size = len(content)
                
                if file_size > 100 * 1024 * 1024:  # 100MB
                    errors.append(f"文件 {file.filename} 大小超过100MB限制")
                    failed_count += 1
                    continue
                
                # 重新设置文件指针
                await file.seek(0)
                
                # 使用EvidenceService上传证据
                evidence = await EvidenceService.upload_evidence(
                    db=db,
                    user_id=user_id,
                    file=file,
                    case_id=case_id,
                    case_name=case_title,
                    tags=tags,
                    notes=notes,
                    folder_id=folder_id,
                    device_fingerprint=device_fingerprint,
                    is_guest=is_guest
                )
                
                evidence_ids.append(evidence.id)
                uploaded_count += 1
                
                # 记录日志
                if current_user:
                    logger.info(f"文件 {file.filename} 上传成功，证据ID: {evidence.id}")
                else:
                    logger.info(f"游客文件 {file.filename} 上传成功，证据ID: {evidence.id}")
                
            except Exception as e:
                error_msg = f"文件 {file.filename} 上传失败: {str(e)}"
                errors.append(error_msg)
                failed_count += 1
                logger.error(error_msg)
        
        return {
            "code": 200,
            "message": f"上传完成，成功 {uploaded_count} 个，失败 {failed_count} 个",
            "data": {
                "uploaded_count": uploaded_count,
                "failed_count": failed_count,
                "evidence_ids": evidence_ids,
                "errors": errors,
                "evidence": evidence_ids
            },
            "guest_mode": is_guest,
            "device_fingerprint": device_fingerprint
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"证据上传异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="证据上传失败"
        )


@router.get("/list/{case_id}", response_model=Dict[str, Any])
async def get_evidence_list(
    case_id: str,
    device_fingerprint: Optional[str] = None,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    获取案件的所有证据
    
    **参数：**
    - case_id: 案件ID
    
    **返回：**
    - 证据列表（按上传时间倒序）
    """
    try:
        # 查询证据列表
        from api.models import Evidence
        
        if current_user and not current_user.get('is_guest', False):
            logger.info(f"用户 {current_user['username']} 查询案件 {case_id} 的证据列表")
            
            # 登录用户模式：按用户ID查询
            evidences = db.query(Evidence).filter(
                Evidence.case_id == case_id,
                Evidence.user_id == current_user["user_id"]
            ).order_by(Evidence.uploaded_at.desc()).all()
        else:
            # 游客模式：根据设备指纹查询证据，确保数据隔离
            logger.info(f"游客（设备指纹: {device_fingerprint[:16]}...）查询证据")
            
            # 直接从personal_center导入Evidence模型
            from api.models.personal_center import Evidence as PersonalCenterEvidence
            
            # 使用PersonalCenterEvidence模型查询，根据设备指纹和案件ID过滤
            if device_fingerprint:
                # 只返回device_fingerprint不为None且与请求中的设备指纹匹配的证据
                evidences = db.query(PersonalCenterEvidence).filter(
                    PersonalCenterEvidence.device_fingerprint == device_fingerprint,
                    PersonalCenterEvidence.case_id == case_id,
                    PersonalCenterEvidence.device_fingerprint.isnot(None)  # 确保device_fingerprint不为None
                ).order_by(PersonalCenterEvidence.uploaded_at.desc()).all()
                logger.info(f"根据设备指纹和案件ID查询到的证据数: {len(evidences)}")
            else:
                # 没有设备指纹时返回空列表
                evidences = []
                logger.warning("游客模式但没有设备指纹，返回空证据列表")
        
        # 转换为字典列表
        evidence_list = []
        for evidence in evidences:
            evidence_list.append({
                "id": evidence.id,
                "evidence_id": evidence.id,
                "file_name": evidence.file_name,
                "file_type": evidence.file_type,
                "file_size": evidence.file_size,
                "upload_time": evidence.uploaded_at.isoformat() if evidence.uploaded_at else None,
                "ocr_status": evidence.ocr_status,
                "case_id": evidence.case_id
            })
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": evidence_list
        }
        
    except Exception as e:
        logger.error(f"获取证据列表异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取证据列表失败"
        )


@router.delete("/{evidence_id}", response_model=Dict[str, Any])
async def delete_evidence(
    evidence_id: str,
    request: Optional[Dict[str, Any]] = None,
    device_fingerprint: Optional[str] = None,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    删除证据
    
    **参数：**
    - evidence_id: 证据ID
    - device_fingerprint: 设备指纹（游客模式使用）
    
    **注意：**
    - 删除证据会同时删除相关的分析结果
    - 删除操作不可恢复
    """
    try:
        # 从请求体中获取设备指纹（如果有）
        if request and "device_fingerprint" in request:
            device_fingerprint = request["device_fingerprint"]
        
        # 查询证据列表
        from api.models.personal_center import Evidence
        
        evidence = None
        if current_user and not current_user.get('is_guest', False):
            logger.info(f"用户 {current_user['username']} 尝试删除证据 {evidence_id}")
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.user_id == current_user["user_id"]
            ).first()
        elif device_fingerprint:
            logger.info(f"游客（设备指纹: {device_fingerprint[:16]}...）尝试删除证据 {evidence_id}")
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.device_fingerprint == device_fingerprint
            ).first()
        
        if not evidence:
            return {
                "code": 404,
                "message": "证据不存在或无权删除"
            }
        
        # 删除文件
        file_path = evidence.file_path
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info(f"已删除文件: {file_path}")
            except Exception as e:
                logger.warning(f"删除文件失败: {e}")
        
        # 删除数据库记录
        db.delete(evidence)
        db.commit()
        
        logger.info(f"证据 {evidence_id} 删除成功")
        
        return {
            "code": 200,
            "message": "删除成功",
            "data": {"evidence_id": evidence_id}
        }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除证据异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="删除证据失败"
        )


@router.get("/preview/{evidence_id}", response_model=Dict[str, Any])
async def preview_evidence(
    evidence_id: str,
    device_fingerprint: Optional[str] = None,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    获取证据内容预览
    
    **参数：**
    - evidence_id: 证据ID
    
    **返回：**
    - 文件内容和格式
    """
    try:
        from api.models.personal_center import Evidence
        import tempfile
        import os
        
        evidence = None
        if current_user:
            logger.info(f"用户 {current_user['username']} 预览证据 {evidence_id}")
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.user_id == current_user["user_id"]
            ).first()
        elif device_fingerprint:
            logger.info(f"游客（设备指纹: {device_fingerprint[:16]}...）预览证据 {evidence_id}")
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.device_fingerprint == device_fingerprint
            ).first()
        
        if not evidence:
            return {
                "code": 404,
                "message": "证据不存在或无权访问"
            }
        
        # 获取文件扩展名
        file_ext = evidence.file_name.split('.')[-1].lower() if '.' in evidence.file_name else ''
        
        # 解密文件
        from api.services.evidence_service import EvidenceService
        decrypted_result = EvidenceService.download_evidence(
            db, 
            evidence_id, 
            user_id=evidence.user_id,
            device_fingerprint=evidence.device_fingerprint
        )
        
        if not decrypted_result:
            return {
                "code": 500,
                "message": "无法获取文件内容"
            }
        
        file_content, file_name, file_type = decrypted_result
        
        # 保存临时文件用于解析
        temp_file_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=f'.{file_ext}', delete=False) as temp_file:
                temp_file.write(file_content)
                temp_file_path = temp_file.name
            
            extracted_text = ""
            
            if file_ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp']:
                # 图片文件，不提取文本
                return {
                    "code": 200,
                    "message": "获取成功",
                    "data": {
                        "file_type": "image",
                        "content": "",
                        "file_name": file_name
                    }
                }
            elif file_ext == 'pdf':
                # PDF文件
                from api.services.pdf_service import pdf_service
                if pdf_service:
                    pdf_content = pdf_service.extract_structured_content(temp_file_path)
                    extracted_text = pdf_content.get('text', '')
            elif file_ext in ['docx', 'doc']:
                # DOCX文件
                import docx
                doc = docx.Document(temp_file_path)
                text = []
                for paragraph in doc.paragraphs:
                    if paragraph.text.strip():
                        text.append(paragraph.text)
                
                for table in doc.tables:
                    for row in table.rows:
                        row_text = [cell.text for cell in row.cells]
                        if any(cell.strip() for cell in row_text):
                            text.append('    '.join(row_text))
                
                extracted_text = '\n\n'.join(text)
            elif file_ext in ['xlsx', 'xls']:
                # Excel文件
                import openpyxl
                wb = openpyxl.load_workbook(temp_file_path, read_only=True)
                text = []
                for sheet_name in wb.sheetnames:
                    text.append(f"=== 工作表: {sheet_name} ===\n")
                    sheet = wb[sheet_name]
                    for row in sheet.iter_rows(values_only=True):
                        row_text = [str(cell) if cell is not None else '' for cell in row]
                        if any(cell.strip() for cell in row_text):
                            text.append('    '.join(row_text))
                    text.append('\n')
                wb.close()
                extracted_text = '\n'.join(text)
            
            return {
                "code": 200,
                "message": "获取成功",
                "data": {
                    "file_type": file_ext,
                    "content": extracted_text,
                    "file_name": file_name
                }
            }
        finally:
            if temp_file_path and os.path.exists(temp_file_path):
                try:
                    os.remove(temp_file_path)
                except Exception as e:
                    logger.warning(f"删除临时文件失败: {e}")
            
    except Exception as e:
        logger.error(f"预览证据异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="预览证据失败"
        )


@router.get("/cases", response_model=Dict[str, Any])
async def get_case_list(
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户的所有案件列表
    
    **返回：**
    - 案件列表（包含证据数量、完整性评分等）
    """
    try:
        # 获取案件列表 - 使用静态方法
        # TODO: 这里需要实现证据分析模块的案件列表逻辑
        logger.info(f"用户 {current_user['username']} 查询案件列表")
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": {
                "total": 0,
                "cases": []
            }
        }
        
    except Exception as e:
        logger.error(f"获取案件列表异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取案件列表失败"
        )


@router.post("/analyze/{evidence_id}", response_model=Dict[str, Any])
async def analyze_evidence(
    evidence_id: str,
    request: Dict[str, Any],
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    device_fingerprint = request.get("device_fingerprint")
    """
    分析证据文件（支持游客模式）
    
    **功能：**
    - 图片：OCR文字识别
    - PDF：文本提取、表格提取
    - 音频：语音转文字（待实现）
    - 视频：关键帧提取（待实现）
    
    **参数：**
    - evidence_id: 证据ID
    - device_fingerprint: 设备指纹（游客模式使用）
    
    **返回：**
    - 分析结果（提取的文本、关键信息、实体等）
    
    **游客模式：** 无需登录即可使用，但分析结果不保存到数据库
    """
    try:
        user_id = current_user["user_id"] if current_user else None
        is_guest = user_id is None or user_id == 0
        
        # 验证证据所有权（仅登录用户需要验证）
        from api.models.personal_center import Evidence
        
        if not is_guest:
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.user_id == user_id
            ).first()
            
            if not evidence:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="证据不存在"
                )
        else:
            # 游客模式：根据设备指纹查询
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.device_fingerprint == device_fingerprint
            ).first()
            
            if not evidence:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="证据不存在"
                )
        
        # 执行分析，传递设备指纹
        analysis_service = EvidenceAnalysisService(db)
        result = await analysis_service.analyze_evidence(evidence_id, device_fingerprint=device_fingerprint)
        
        if current_user:
            logger.info(f"用户 {current_user['username']} 分析了证据 {evidence_id}")
        else:
            logger.info(f"游客（设备指纹: {device_fingerprint[:16]}...）分析了证据 {evidence_id}")
        
        return {
            "code": 200,
            "message": "分析成功",
            "data": result,
            "skip_history": True,  # 游客模式标记
            "guest_mode": is_guest,
            "device_fingerprint": device_fingerprint
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"证据分析异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"证据分析失败: {str(e)}"
        )


@router.get("/analysis/{evidence_id}", response_model=Dict[str, Any])
async def get_analysis_result(
    evidence_id: int,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取证据分析结果
    
    **参数：**
    - evidence_id: 证据ID
    
    **返回：**
    - 分析结果（如果已分析）
    """
    try:
        # 验证证据所有权
        evidence = db.query(EvidenceFile).filter(
            EvidenceFile.id == evidence_id,
            EvidenceFile.user_id == current_user["user_id"]
        ).first()
        
        if not evidence:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="证据不存在"
            )
        
        # 获取分析结果
        analysis_service = EvidenceAnalysisService(db)
        result = analysis_service.get_analysis_result(evidence_id)
        
        if not result:
            return {
                "code": 404,
                "message": "分析结果不存在",
                "data": None
            }
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": result
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取分析结果异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取分析结果失败"
        )





@router.post("/batch-analyze", response_model=Dict[str, Any])
async def batch_analyze_evidence(
    evidence_ids: List[int],
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    批量分析证据（支持游客模式）
    
    **参数：**
    - evidence_ids: 证据ID列表（最多20个）
    
    **返回：**
    - 批量分析结果
    
    **游客模式：** 无需登录即可使用，但分析结果不保存到数据库
    """
    try:
        user_id = current_user["user_id"] if current_user else None
        is_guest = user_id is None or user_id == 0
        
        if len(evidence_ids) > 20:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="单次最多分析20个证据"
            )
        
        # 验证所有证据的所有权（仅登录用户需要验证）
        if not is_guest:
            evidences = db.query(EvidenceFile).filter(
                EvidenceFile.id.in_(evidence_ids),
                EvidenceFile.user_id == user_id
            ).all()
            
            if len(evidences) != len(evidence_ids):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="部分证据不存在或无权访问"
                )
        else:
            # 游客模式：允许分析任何证据（用于演示）
            evidences = db.query(EvidenceFile).filter(
                EvidenceFile.id.in_(evidence_ids)
            ).all()
            
            if len(evidences) != len(evidence_ids):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="部分证据不存在"
                )
        
        # 批量分析
        analysis_service = EvidenceAnalysisService(db)
        results = await analysis_service.batch_analyze(evidence_ids)
        
        if current_user:
            logger.info(f"用户 {current_user['username']} 批量分析了 {len(evidence_ids)} 个证据")
        else:
            logger.info(f"游客批量分析了 {len(evidence_ids)} 个证据")
        
        return {
            "code": 200,
            "message": "批量分析完成",
            "data": {
                "total": len(results),
                "results": results
            },
            "skip_history": True,  # 游客模式标记
            "guest_mode": is_guest
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"批量分析异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="批量分析失败"
        )



@router.post("/validity/assess/{evidence_id}", response_model=Dict[str, Any])
async def assess_evidence_validity(
    evidence_id: int,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    评估单个证据的效力
    
    **功能：**
    - 评估证据真实性
    - 评估证据关联性
    - 评估证据合法性
    - 计算综合效力分数
    - 确定证据强度等级
    
    **参数：**
    - evidence_id: 证据ID
    
    **返回：**
    - 证据效力评估结果
    """
    try:
        validity_service = EvidenceValidityService(db)
        result = validity_service.assess_evidence_validity(
            evidence_id=evidence_id,
            user_id=current_user["user_id"]
        )
        
        logger.info(f"用户 {current_user['username']} 评估了证据效力: {evidence_id}")
        
        return {
            "code": 200,
            "message": "评估成功",
            "data": result
        }
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"评估证据效力异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"评估证据效力失败: {str(e)}"
        )


@router.post("/validity/assess-batch/{case_id}", response_model=Dict[str, Any])
async def assess_batch_validity(
    case_id: str,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    批量评估案件的所有证据效力
    
    **功能：**
    - 评估案件所有证据
    - 统计强中弱证据数量
    - 计算平均效力分数
    - 生成改进建议
    
    **参数：**
    - case_id: 案件ID
    
    **返回：**
    - 批量评估结果和统计信息
    """
    try:
        validity_service = EvidenceValidityService(db)
        result = validity_service.assess_batch_validity(
            case_id=case_id,
            user_id=current_user["user_id"]
        )
        
        logger.info(f"用户 {current_user['username']} 批量评估了证据效力: {case_id}")
        
        return {
            "code": 200,
            "message": "批量评估成功",
            "data": result
        }
        
    except Exception as e:
        logger.error(f"批量评估证据效力异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量评估失败: {str(e)}"
        )



@router.post("/win-probability/assess/{case_id}", response_model=Dict[str, Any])
async def assess_win_probability(
    case_id: str,
    case_type: str = "civil",
    legal_basis_score: float = None,
    procedural_score: float = None,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    评估胜诉概率
    
    **功能：**
    - 评估证据充分性
    - 评估法律依据
    - 评估程序合规性
    - 评估对方抗辩风险
    - 计算综合胜诉概率
    
    **参数：**
    - case_id: 案件ID
    - case_type: 案件类型（civil/criminal/administrative）
    - legal_basis_score: 法律依据评分（可选，0-100）
    - procedural_score: 程序合规性评分（可选，0-100）
    
    **返回：**
    - 胜诉概率评估结果
    """
    try:
        from api.services.win_probability_service import WinProbabilityService
        
        win_service = WinProbabilityService(db)
        result = win_service.assess_win_probability(
            case_id=case_id,
            user_id=current_user["user_id"],
            case_type=case_type,
            legal_basis_score=legal_basis_score,
            procedural_score=procedural_score
        )
        
        logger.info(f"用户 {current_user['username']} 评估了胜诉概率: {case_id}")
        
        return {
            "code": 200,
            "message": "评估成功",
            "data": result
        }
        
    except Exception as e:
        logger.error(f"评估胜诉概率异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"评估胜诉概率失败: {str(e)}"
        )


@router.get("/win-probability/radar/{case_id}", response_model=Dict[str, Any])
async def get_win_probability_radar(
    case_id: str,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取胜诉概率雷达图配置
    
    **功能：**
    - 生成ECharts雷达图配置
    - 展示各维度评分
    - 可直接用于前端展示
    
    **参数：**
    - case_id: 案件ID
    
    **返回：**
    - ECharts雷达图配置
    """
    try:
        from api.services.win_probability_service import WinProbabilityService
        
        win_service = WinProbabilityService(db)
        chart_config = win_service.generate_radar_chart_config(
            case_id=case_id,
            user_id=current_user["user_id"]
        )
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": chart_config
        }
        
    except Exception as e:
        logger.error(f"获取雷达图配置异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取雷达图配置失败"
        )


@router.put("/update-time/{evidence_id}", response_model=Dict[str, Any])
async def update_evidence_time(
    evidence_id: str,
    request: Dict[str, Any],
    device_fingerprint: Optional[str] = None,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    更新证据的时间
    
    **功能：**
    - 更新证据的上传时间
    - 支持游客模式
    
    **参数：**
    - evidence_id: 证据ID
    - time: 新的时间（ISO格式）
    - device_fingerprint: 设备指纹（游客模式使用）
    
    **返回：**
    - 更新结果
    """
    try:
        from api.models.personal_center import Evidence
        import datetime
        
        # 获取新时间
        new_time_str = request.get("time")
        if not new_time_str:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="缺少时间参数"
            )
        
        # 解析时间
        try:
            new_time = datetime.datetime.fromisoformat(new_time_str)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="时间格式错误，请使用ISO格式"
            )
        
        # 查找证据
        evidence = None
        if current_user and not current_user.get('is_guest', False):
            # 登录用户模式
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.user_id == current_user["user_id"]
            ).first()
        else:
            # 游客模式
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.device_fingerprint == device_fingerprint
            ).first()
        
        if not evidence:
            return {
                "code": 404,
                "message": "证据不存在或无权修改"
            }
        
        # 更新时间
        evidence.uploaded_at = new_time
        db.commit()
        db.refresh(evidence)
        
        logger.info(f"证据 {evidence_id} 时间更新成功: {new_time}")
        
        return {
            "code": 200,
            "message": "时间更新成功",
            "data": {
                "evidence_id": evidence_id,
                "new_time": new_time.isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"更新证据时间异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="更新证据时间失败"
        )


@router.get("/ai-analysis/{evidence_id}", response_model=Dict[str, Any])
async def get_ai_analysis_result(
    evidence_id: str,
    device_fingerprint: Optional[str] = None,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    获取证据的AI分析结果
    
    **功能：**
    - 获取千问AI对证据的分析结果
    - 支持游客模式
    
    **参数：**
    - evidence_id: 证据ID
    - device_fingerprint: 设备指纹（游客模式使用）
    
    **返回：**
    - AI分析结果，包含优势、不足和改进建议
    """
    try:
        from api.models.personal_center import Evidence
        from api.services.qianwen_ai_service import qianwen_ai_service
        
        # 查找证据
        evidence = None
        if current_user and not current_user.get('is_guest', False):
            # 登录用户模式
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.user_id == current_user["user_id"]
            ).first()
        else:
            # 游客模式
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.device_fingerprint == device_fingerprint
            ).first()
        
        if not evidence:
            return {
                "code": 404,
                "message": "证据不存在或无权访问"
            }
        
        # 提取证据文本内容
        text = ""
        
        # 尝试获取证据内容
        from api.services.evidence_service import EvidenceService
        decrypted_result = EvidenceService.download_evidence(
            db, 
            evidence.id, 
            user_id=evidence.user_id,
            device_fingerprint=evidence.device_fingerprint
        )
        
        if decrypted_result:
            file_content, file_name, file_type = decrypted_result
            
            # 保存临时文件用于解析
            import tempfile
            file_ext = file_name.split('.')[-1].lower() if '.' in file_name else ''
            
            temp_file_path = None
            try:
                with tempfile.NamedTemporaryFile(suffix=f'.{file_ext}', delete=False) as temp_file:
                    temp_file.write(file_content)
                    temp_file_path = temp_file.name
                
                # 根据文件类型提取文本
                if file_ext in ['jpg', 'jpeg', 'png', 'gif', 'bmp']:
                    # 图片文件，使用OCR
                    from api.services.image_analysis_service import image_analysis_service
                    ocr_result = await image_analysis_service.extract_text_from_image(temp_file_path)
                    if ocr_result.get('status') == 'success':
                        text = ocr_result.get('analysis', '')
                elif file_ext == 'pdf':
                    # PDF文件
                    from api.services.pdf_service import pdf_service
                    if pdf_service:
                        pdf_content = pdf_service.extract_structured_content(temp_file_path)
                        text = pdf_content.get('text', '')
                elif file_ext in ['docx', 'doc']:
                    # DOCX文件
                    import docx
                    try:
                        doc = docx.Document(temp_file_path)
                        text = '\n\n'.join([p.text for p in doc.paragraphs if p.text.strip()])
                    except Exception:
                        # 尝试使用docx2txt
                        try:
                            import docx2txt
                            text = docx2txt.process(temp_file_path)
                        except Exception:
                            pass
                elif file_ext in ['xlsx', 'xls']:
                    # Excel文件
                    import openpyxl
                    try:
                        wb = openpyxl.load_workbook(temp_file_path, read_only=True)
                        text_parts = []
                        for sheet_name in wb.sheetnames:
                            text_parts.append(f"=== 工作表: {sheet_name} ===")
                            sheet = wb[sheet_name]
                            for row in sheet.iter_rows(values_only=True):
                                row_text = [str(cell) if cell is not None else '' for cell in row]
                                if any(cell.strip() for cell in row_text):
                                    text_parts.append('    '.join(row_text))
                            text_parts.append('')
                        wb.close()
                        text = '\n'.join(text_parts)
                    except Exception:
                        pass
            finally:
                if temp_file_path and os.path.exists(temp_file_path):
                    try:
                        os.remove(temp_file_path)
                    except Exception:
                        pass
        
        if not text:
            # 如果无法提取文本，使用文件名作为内容
            text = f"证据文件: {evidence.file_name}"
        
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
        elif file_ext in ['xlsx', 'xls']:
            evidence_type = "书证"
        
        # 使用千问AI分析证据
        ai_result = qianwen_ai_service.analyze_evidence_effectiveness(text, case_type, evidence_type)
        
        if ai_result.get("status") == "success":
            logger.info(f"获取AI分析结果成功: evidence_id={evidence_id}")
            return {
                "code": 200,
                "message": "获取AI分析结果成功",
                "data": ai_result["analysis"]
            }
        else:
            logger.error(f"获取AI分析结果失败: evidence_id={evidence_id}, error={ai_result.get('error')}")
            return {
                "code": 500,
                "message": "获取AI分析结果失败",
                "data": None
            }
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取AI分析结果异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取AI分析结果失败"
        )



# ==================== 证据链管理 ====================
# 注意：证据链相关接口已迁移到 api.routers.evidence_chain
# 请使用以下路由：
# - POST /api/v1/evidence/chain/build/{case_id} - 构建证据链
# - GET /api/v1/evidence/chain/timeline/{case_id} - 获取时序图
# - GET /api/v1/evidence/chain/graph/{case_id} - 获取关系图谱
# - POST /api/v1/evidence/chain/evaluate/{case_id} - 评估完整性
