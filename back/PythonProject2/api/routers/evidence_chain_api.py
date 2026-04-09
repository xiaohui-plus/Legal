"""
证据链闭环管理系统 - API路由
包含证据位、案由知识库、标准证据目录等接口
"""

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from api.database import get_db
from api.services.evidence_position_service import EvidencePositionService
from api.services.case_type_knowledge_service import CaseTypeKnowledgeService
from api.services.standard_evidence_catalog_service import StandardEvidenceCatalogService
from api.services.wechat_ocr_service import WeChatOCRService
from api.schemas.evidence_chain import (
    EvidencePositionResponse,
    EvidencePositionDistribution,
    EvidencePositionCoverage,
    CaseTypeKnowledgeResponse,
    CaseTypeIdentifyRequest,
    CaseTypeIdentifyResponse,
    StandardEvidenceCatalogRequest,
    StandardEvidenceCatalogResponse,
    WeChatOCRResult
)
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/api/v1/evidence-chain", tags=["证据链管理"])


# ==================== 证据位接口 ====================

@router.post("/position/annotate/{evidence_id}", response_model=List[EvidencePositionResponse])
async def annotate_evidence_position(
    evidence_id: int,
    case_id: str,
    case_type: str,
    evidence_text: str,
    auto: bool = True,
    db: Session = Depends(get_db)
):
    """
    标注证据位
    
    Args:
        evidence_id: 证据ID
        case_id: 案件ID
        case_type: 案由类型
        evidence_text: 证据文本内容
        auto: 是否自动标注
        
    Returns:
        List[EvidencePositionResponse]: 证据位列表
    """
    try:
        service = EvidencePositionService(db)
        positions = service.annotate(
            evidence_id=evidence_id,
            case_id=case_id,
            case_type=case_type,
            evidence_text=evidence_text,
            auto=auto
        )
        return positions
    except Exception as e:
        logger.error(f"标注证据位失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"标注证据位失败: {str(e)}")


@router.get("/position/distribution/{case_id}", response_model=List[EvidencePositionDistribution])
async def get_position_distribution(
    case_id: str,
    db: Session = Depends(get_db)
):
    """
    获取证据位分布
    
    Args:
        case_id: 案件ID
        
    Returns:
        List[EvidencePositionDistribution]: 证据位分布列表
    """
    try:
        service = EvidencePositionService(db)
        distribution = service.get_distribution(case_id)
        return distribution
    except Exception as e:
        logger.error(f"获取证据位分布失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取证据位分布失败: {str(e)}")


@router.get("/position/coverage/{case_id}", response_model=EvidencePositionCoverage)
async def get_position_coverage(
    case_id: str,
    case_type: str,
    db: Session = Depends(get_db)
):
    """
    获取法律要件覆盖情况
    
    Args:
        case_id: 案件ID
        case_type: 案由类型
        
    Returns:
        EvidencePositionCoverage: 覆盖情况分析
    """
    try:
        service = EvidencePositionService(db)
        coverage = service.analyze_coverage(case_id, case_type)
        return coverage
    except Exception as e:
        logger.error(f"获取法律要件覆盖失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取法律要件覆盖失败: {str(e)}")


@router.post("/position/analyze/{case_id}")
async def analyze_position_sufficiency(
    case_id: str,
    case_type: str,
    db: Session = Depends(get_db)
):
    """
    分析证据位充分性
    
    Args:
        case_id: 案件ID
        case_type: 案由类型
        
    Returns:
        Dict: 分析结果和补强建议
    """
    try:
        service = EvidencePositionService(db)
        
        # 获取覆盖情况
        coverage = service.analyze_coverage(case_id, case_type)
        
        # 生成补强建议
        suggestions = service.generate_suggestions(case_id, case_type)
        
        return {
            "code": 200,
            "message": "分析成功",
            "data": {
                "case_id": case_id,
                "coverage": coverage.dict(),
                "suggestions": suggestions
            }
        }
    except Exception as e:
        logger.error(f"分析证据位充分性失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"分析失败: {str(e)}")


# ==================== 案由知识库接口 ====================

@router.get("/case-type/list")
async def list_case_types(
    category: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    获取案由列表
    
    Args:
        category: 案由分类（可选）
        
    Returns:
        Dict: 案由列表
    """
    try:
        service = CaseTypeKnowledgeService(db)
        result = service.list_case_types(category)
        return {
            "code": 200,
            "message": "获取成功",
            "data": result
        }
    except Exception as e:
        logger.error(f"获取案由列表失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.get("/case-type/{case_type}/knowledge", response_model=CaseTypeKnowledgeResponse)
async def get_case_type_knowledge(
    case_type: str,
    db: Session = Depends(get_db)
):
    """
    获取案由知识
    
    Args:
        case_type: 案由类型
        
    Returns:
        CaseTypeKnowledgeResponse: 案由知识
    """
    try:
        service = CaseTypeKnowledgeService(db)
        knowledge = service.get_knowledge(case_type)
        
        if not knowledge:
            raise HTTPException(status_code=404, detail=f"未找到案由知识: {case_type}")
        
        return knowledge
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取案由知识失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@router.post("/case-type/identify", response_model=CaseTypeIdentifyResponse)
async def identify_case_type(
    request: CaseTypeIdentifyRequest,
    db: Session = Depends(get_db)
):
    """
    识别案由
    
    Args:
        request: 案由识别请求
        
    Returns:
        CaseTypeIdentifyResponse: 识别结果
    """
    try:
        service = CaseTypeKnowledgeService(db)
        result = service.identify_case_type(
            case_description=request.case_description,
            top_k=request.top_k
        )
        return result
    except Exception as e:
        logger.error(f"识别案由失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"识别失败: {str(e)}")


@router.get("/case-type/{case_type}/requirements")
async def get_evidence_requirements(
    case_type: str,
    db: Session = Depends(get_db)
):
    """
    获取证据要求
    
    Args:
        case_type: 案由类型
        
    Returns:
        Dict: 证据要求
    """
    try:
        service = CaseTypeKnowledgeService(db)
        requirements = service.get_evidence_requirements(case_type)
        
        if not requirements:
            raise HTTPException(status_code=404, detail=f"未找到案由: {case_type}")
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": requirements
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取证据要求失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


# ==================== 标准证据目录接口 ====================

@router.post("/catalog/generate/{case_id}", response_model=StandardEvidenceCatalogResponse)
async def generate_evidence_catalog(
    case_id: str,
    user_id: int,
    case_type: str,
    case_number: str,
    plaintiff: str,
    defendant: str,
    court_format: str = "standard",
    include_proof_purpose: bool = True,
    output_format: str = "docx",
    db: Session = Depends(get_db)
):
    """
    生成标准证据目录
    
    Args:
        case_id: 案件ID
        user_id: 用户ID
        case_type: 案由类型
        case_number: 案号
        plaintiff: 原告
        defendant: 被告
        court_format: 法院格式
        include_proof_purpose: 是否包含证明目的
        output_format: 输出格式
        
    Returns:
        StandardEvidenceCatalogResponse: 证据目录响应
    """
    try:
        service = StandardEvidenceCatalogService(db)
        catalog = service.generate_catalog(
            case_id=case_id,
            user_id=user_id,
            case_type=case_type,
            case_number=case_number,
            plaintiff=plaintiff,
            defendant=defendant,
            court_format=court_format,
            include_proof_purpose=include_proof_purpose,
            output_format=output_format
        )
        return catalog
    except Exception as e:
        logger.error(f"生成证据目录失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"生成失败: {str(e)}")


@router.get("/catalog/preview/{catalog_id}", response_model=StandardEvidenceCatalogResponse)
async def preview_evidence_catalog(
    catalog_id: int,
    db: Session = Depends(get_db)
):
    """
    预览证据目录
    
    Args:
        catalog_id: 目录ID
        
    Returns:
        StandardEvidenceCatalogResponse: 证据目录
    """
    try:
        service = StandardEvidenceCatalogService(db)
        catalog = service.get_catalog(catalog_id)
        
        if not catalog:
            raise HTTPException(status_code=404, detail=f"未找到证据目录: {catalog_id}")
        
        return catalog
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"预览证据目录失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"预览失败: {str(e)}")


@router.get("/catalog/download/{catalog_id}")
async def download_evidence_catalog(
    catalog_id: int,
    db: Session = Depends(get_db)
):
    """
    下载证据目录
    
    Args:
        catalog_id: 目录ID
        
    Returns:
        FileResponse: 文件下载
    """
    try:
        from fastapi.responses import FileResponse
        
        service = StandardEvidenceCatalogService(db)
        file_path = service.download_catalog(catalog_id)
        
        if not file_path:
            raise HTTPException(status_code=404, detail=f"文件不存在: {catalog_id}")
        
        return FileResponse(
            path=file_path,
            filename=f"evidence_catalog_{catalog_id}.docx",
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"下载证据目录失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"下载失败: {str(e)}")


# ==================== 微信OCR接口 ====================

@router.post("/wechat-ocr", response_model=WeChatOCRResult)
async def recognize_wechat_screenshot(
    file: UploadFile = File(...),
    evidence_id: Optional[int] = None
):
    """
    识别微信截图
    
    Args:
        file: 图片文件
        evidence_id: 证据ID（可选，用于缓存）
        
    Returns:
        WeChatOCRResult: 识别结果
    """
    try:
        import tempfile
        import os
        
        # 保存上传的文件到临时目录
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as tmp_file:
            content = await file.read()
            tmp_file.write(content)
            tmp_path = tmp_file.name
        
        try:
            # 执行识别
            service = WeChatOCRService()
            result = service.recognize_wechat(tmp_path, evidence_id)
            return result
        finally:
            # 清理临时文件
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)
                
    except Exception as e:
        logger.error(f"识别微信截图失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"识别失败: {str(e)}")

