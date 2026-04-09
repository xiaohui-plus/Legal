"""
证据效力分析路由
提供证据三性分析、场景判定、冲突检测等功能
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from api.database import get_db
from api.services.auth_service import AuthService
from api.models import User
from api.schemas.evidence_validity import (
    EvidenceValidityAssessRequest,
    BatchValidityAssessRequest,
    EvidenceValidityResponse,
    BatchValidityResponse,
    ScenarioAnalysisResponse,
    DigitalEvidenceVerification
)
from api.services.evidence_validity_service import EvidenceValidityService

router = APIRouter(
    prefix="/api/v1/evidence/validity",
    tags=["证据效力分析"]
)


@router.post("/assess", response_model=EvidenceValidityResponse)
async def assess_evidence_validity(
    request: EvidenceValidityAssessRequest,
    current_user: User = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    评估单个证据的效力
    
    基于"三性"原则（真实性、关联性、合法性）对证据进行综合评估
    """
    try:
        service = EvidenceValidityService(db)
        result = service.assess_evidence_validity(
            evidence_id=request.evidence_id,
            user_id=current_user.id
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"证据效力评估失败: {str(e)}"
        )


@router.post("/batch-assess", response_model=BatchValidityResponse)
async def batch_assess_validity(
    request: BatchValidityAssessRequest,
    current_user: User = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    批量评估案件中所有证据的效力
    
    生成案件整体证据质量报告，包括证据链强度分析
    """
    try:
        service = EvidenceValidityService(db)
        result = service.assess_batch_validity(
            case_id=request.case_id,
            user_id=current_user.id
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量效力评估失败: {str(e)}"
        )


@router.get("/scenario-analysis/{case_id}", response_model=ScenarioAnalysisResponse)
async def analyze_scenario(
    case_id: str,
    scenario_type: str,
    current_user: User = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    场景专项分析
    
    支持的场景类型:
    - labor_relationship: 劳动关系认定
    - overtime: 加班费争议
    - termination: 违法解除
    """
    try:
        service = EvidenceValidityService(db)
        result = service.analyze_scenario(
            case_id=case_id,
            scenario_type=scenario_type,
            user_id=current_user.id
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"场景分析失败: {str(e)}"
        )


@router.get("/conflicts/{case_id}")
async def detect_conflicts(
    case_id: str,
    current_user: User = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    检测案件中证据之间的冲突
    
    识别时间矛盾和逻辑矛盾
    """
    try:
        service = EvidenceValidityService(db)
        result = service.detect_conflicts(
            case_id=case_id,
            user_id=current_user.id
        )
        return {
            "case_id": case_id,
            "conflicts": result
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"冲突检测失败: {str(e)}"
        )


@router.get("/digital-verification/{evidence_id}", response_model=DigitalEvidenceVerification)
async def verify_digital_evidence(
    evidence_id: int,
    current_user: User = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    验证数字证据的真实性
    
    包括Hash验证、时间戳验证、区块链存证验证等
    """
    try:
        service = EvidenceValidityService(db)
        result = service.verify_digital_evidence(
            evidence_id=evidence_id,
            user_id=current_user.id
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"数字证据验证失败: {str(e)}"
        )


@router.get("/chain-strength/{case_id}")
async def assess_chain_strength(
    case_id: str,
    current_user: User = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    评估证据链整体强度
    
    分析证据链完整性、覆盖情况和薄弱环节
    """
    try:
        service = EvidenceValidityService(db)
        result = service.assess_chain_strength(
            case_id=case_id,
            user_id=current_user.id
        )
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"证据链强度评估失败: {str(e)}"
        )


@router.get("/requirements/{scenario_type}")
async def get_evidence_requirements(
    scenario_type: str,
    current_user: User = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取特定场景的证据要求清单
    
    支持的场景类型:
    - labor_relationship: 劳动关系认定
    - overtime: 加班费争议
    - termination: 违法解除
    """
    try:
        service = EvidenceValidityService(db)
        result = service.get_evidence_requirements(scenario_type)
        return result
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取证据要求失败: {str(e)}"
        )
