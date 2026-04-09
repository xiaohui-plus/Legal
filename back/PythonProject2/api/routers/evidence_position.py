"""
证据位API路由
提供证据位标注、查询、分析等功能
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from pydantic import BaseModel, Field

from api.database import get_db
from api.services.auth_service import AuthService
from api.models import User

router = APIRouter(prefix="/api/v1/evidence/position", tags=["证据位管理"])


# ==================== Pydantic模型 ====================

class AnnotateRequest(BaseModel):
    """标注证据位请�?""
    case_type: str = Field(..., description="案由类型")
    auto_annotate: bool = Field(True, description="是否自动标注")


class EvidencePositionResponse(BaseModel):
    """证据位响�?""
    legal_element: str = Field(..., description="法律要件")
    proof_strength: float = Field(..., description="证明强度�?-1�?)
    is_required: bool = Field(..., description="是否必备要件")
    legal_basis: str = Field(None, description="法律依据")
    description: str = Field(None, description="证明内容描述")


# ==================== API端点 ====================

@router.post("/annotate/{evidence_id}", summary="标注证据�?)
async def annotate_evidence_position(
    evidence_id: int,
    request: AnnotateRequest,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(AuthService.get_current_user)
):
    """
    标注证据�?
    
    根据案由类型自动或手动标注证据的法律要件位置
    """
    try:
        from api.services.evidence_position_service import EvidencePositionService
        from sqlalchemy import text
        
        service = EvidencePositionService(db)
        
        # 检查证据是否存在且属于当前用户
        result = db.execute(
            text("SELECT id, user_id, case_id FROM evidence_files WHERE id = :evidence_id"),
            {"evidence_id": evidence_id}
        )
        evidence = result.fetchone()
        
        if not evidence:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="证据不存�?
            )
        
        if evidence[1] != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此证�?
            )
        
        # 标注证据�?
        positions = service.annotate(
            evidence_id=evidence_id,
            case_type=request.case_type,
            auto=request.auto_annotate
        )
        
        return {
            "code": 200,
            "message": "标注成功",
            "data": {
                "evidence_id": evidence_id,
                "positions": [
                    {
                        "legal_element": p.legal_element,
                        "proof_strength": p.proof_strength,
                        "is_required": p.is_required,
                        "legal_basis": p.legal_basis,
                        "description": p.description
                    }
                    for p in positions
                ]
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"标注失败: {str(e)}"
        )


@router.get("/{case_id}", summary="获取证据位分�?)
async def get_position_distribution(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(AuthService.get_current_user)
):
    """
    获取案件的证据位分布情况
    
    返回每个法律要件对应的证据列表及证明强度
    """
    try:
        from api.services.evidence_position_service import EvidencePositionService
        from sqlalchemy import text
        
        # 检查案件是否属于当前用�?
        result = db.execute(
            text("SELECT user_id FROM evidence_files WHERE case_id = :case_id LIMIT 1"),
            {"case_id": case_id}
        )
        case = result.fetchone()
        
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="案件不存�?
            )
        
        if case[0] != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此案�?
            )
        
        service = EvidencePositionService(db)
        distribution = service.get_position_distribution(case_id)
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": distribution
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取失败: {str(e)}"
        )


@router.get("/coverage/{case_id}", summary="获取法律要件覆盖情况")
async def get_coverage(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(AuthService.get_current_user)
):
    """
    获取案件的法律要件覆盖情�?
    
    分析哪些法律要件已有证据支持，哪些还缺失
    """
    try:
        from api.services.evidence_position_service import EvidencePositionService
        from sqlalchemy import text
        
        # 检查案件是否属于当前用�?
        result = db.execute(
            text("SELECT user_id FROM evidence_files WHERE case_id = :case_id LIMIT 1"),
            {"case_id": case_id}
        )
        case = result.fetchone()
        
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="案件不存�?
            )
        
        if case[0] != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此案�?
            )
        
        service = EvidencePositionService(db)
        coverage = service.analyze_coverage(case_id)
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": coverage
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取失败: {str(e)}"
        )


@router.post("/analyze/{case_id}", summary="分析证据位充分�?)
async def analyze_sufficiency(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: Dict = Depends(AuthService.get_current_user)
):
    """
    分析证据位充分�?
    
    评估证据链的完整性，识别薄弱环节，生成补强建�?
    """
    try:
        from api.services.evidence_position_service import EvidencePositionService
        from sqlalchemy import text
        
        # 检查案件是否属于当前用�?
        result = db.execute(
            text("SELECT user_id FROM evidence_files WHERE case_id = :case_id LIMIT 1"),
            {"case_id": case_id}
        )
        case = result.fetchone()
        
        if not case:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="案件不存�?
            )
        
        if case[0] != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此案�?
            )
        
        service = EvidencePositionService(db)
        
        # 获取覆盖情况
        coverage = service.analyze_coverage(case_id)
        
        # 生成补强建议
        suggestions = service.generate_suggestions(case_id)
        
        # 计算整体评分
        overall_score = coverage['coverage_rate']
        
        # 生成优势和劣势分�?
        strengths = []
        weaknesses = []
        
        for element_name, info in coverage['elements'].items():
            if info['is_covered'] and info['avg_proof_strength'] >= 0.7:
                strengths.append(f"{element_name}证据充分，证明强度高")
            elif info['is_required'] and not info['is_covered']:
                weaknesses.append(f"缺少{element_name}证据")
            elif info['is_covered'] and info['avg_proof_strength'] < 0.6:
                weaknesses.append(f"{element_name}证据证明力较�?)
        
        return {
            "code": 200,
            "message": "分析成功",
            "data": {
                "case_id": case_id,
                "analysis": {
                    "overall_score": overall_score,
                    "strengths": strengths,
                    "weaknesses": weaknesses,
                    "suggestions": suggestions
                }
            }
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"分析失败: {str(e)}"
        )

