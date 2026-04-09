"""
案由知识库API路由
提供案由查询、识别、对比等接口
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from pydantic import BaseModel, Field

from api.database import get_db
from api.services.case_type_knowledge_service import CaseTypeKnowledgeService
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/v1/case-type",
    tags=["案由知识库"]
)


# ==================== 请求/响应模型 ====================

class CaseTypeIdentifyRequest(BaseModel):
    """案由识别请求"""
    case_description: str = Field(..., description="案件描述", min_length=10)


class CaseTypeCompareRequest(BaseModel):
    """案由对比请求"""
    case_types: List[str] = Field(..., description="案由类型列表", min_items=2, max_items=5)


# ==================== API接口 ====================

@router.get("/list")
async def list_case_types(
    category: Optional[str] = Query(None, description="案由分类（可选）"),
    db: Session = Depends(get_db)
):
    """
    获取案由列表
    
    返回所有案由，按分类分组
    
    **参数**:
    - category: 案由分类（可选），如"合同纠纷"
    
    **返回**:
    ```json
    {
        "code": 200,
        "message": "获取成功",
        "data": {
            "categories": [
                {
                    "name": "合同纠纷",
                    "case_types": ["民间借贷纠纷", "买卖合同纠纷", "租赁合同纠纷"]
                },
                {
                    "name": "劳动争议",
                    "case_types": ["劳动争议"]
                }
            ]
        }
    }
    ```
    """
    try:
        service = CaseTypeKnowledgeService(db)
        result = service.get_all_case_types(category)
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": result
        }
    
    except Exception as e:
        logger.error(f"获取案由列表失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取案由列表失败: {str(e)}")


@router.get("/{case_type}/knowledge")
async def get_case_type_knowledge(
    case_type: str,
    db: Session = Depends(get_db)
):
    """
    获取案由知识详情
    
    返回指定案由的完整知识库信息，包括法律要件、证据要求、法律规定等
    
    **参数**:
    - case_type: 案由类型，如"民间借贷纠纷"
    
    **返回**:
    ```json
    {
        "code": 200,
        "message": "获取成功",
        "data": {
            "case_type": "民间借贷纠纷",
            "case_category": "民事 > 合同纠纷 > 民间借贷纠纷",
            "legal_elements": [...],
            "evidence_types": [...],
            "evidence_ranking": [...],
            "burden_of_proof": {...},
            "legal_provisions": [...],
            "typical_cases": [...],
            "keywords": "借款,借钱,借贷...",
            "version": "1.0"
        }
    }
    ```
    """
    try:
        service = CaseTypeKnowledgeService(db)
        knowledge = service.get_case_type_knowledge(case_type)
        
        if not knowledge:
            raise HTTPException(
                status_code=404,
                detail=f"未找到案由'{case_type}'的知识库信息"
            )
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": knowledge
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取案由知识失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取案由知识失败: {str(e)}")


@router.post("/identify")
async def identify_case_type(
    request: CaseTypeIdentifyRequest,
    db: Session = Depends(get_db)
):
    """
    识别案由类型
    
    根据案件描述，自动识别可能的案由类型
    
    **请求体**:
    ```json
    {
        "case_description": "我借给朋友10万元，约定一年后归还，现在已经过期半年了，朋友一直不还钱"
    }
    ```
    
    **返回**:
    ```json
    {
        "code": 200,
        "message": "识别成功",
        "data": {
            "identified_cases": [
                {
                    "case_type": "民间借贷纠纷",
                    "confidence": 0.85,
                    "reason": "案件描述包含借款、归还、不还钱等关键词，符合民间借贷纠纷特征"
                },
                {
                    "case_type": "买卖合同纠纷",
                    "confidence": 0.15,
                    "reason": "案件描述包含付款等关键词"
                }
            ],
            "recommended": "民间借贷纠纷"
        }
    }
    ```
    """
    try:
        service = CaseTypeKnowledgeService(db)
        result = service.identify_case_type(request.case_description)
        
        if not result.get("identified_cases"):
            return {
                "code": 200,
                "message": "未能识别出明确的案由类型，建议咨询专业律师",
                "data": {
                    "identified_cases": [],
                    "recommended": None
                }
            }
        
        return {
            "code": 200,
            "message": "识别成功",
            "data": result
        }
    
    except Exception as e:
        logger.error(f"识别案由失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"识别案由失败: {str(e)}")


@router.get("/{case_type}/requirements")
async def get_evidence_requirements(
    case_type: str,
    db: Session = Depends(get_db)
):
    """
    获取证据要求
    
    返回指定案由的证据要求，包括必需证据和可选证据
    
    **参数**:
    - case_type: 案由类型，如"民间借贷纠纷"
    
    **返回**:
    ```json
    {
        "code": 200,
        "message": "获取成功",
        "data": {
            "case_type": "民间借贷纠纷",
            "required_evidence": [
                {
                    "legal_element": "借款合意",
                    "evidence_types": ["借条", "借款合同", "微信聊天记录"],
                    "best_evidence": "借条（原件）",
                    "description": "证明双方存在借款的意思表示"
                }
            ],
            "optional_evidence": [
                {
                    "legal_element": "催款事实",
                    "evidence_types": ["催款函", "催款短信", "催款录音"],
                    "best_evidence": "催款函（邮寄凭证）",
                    "description": "证明出借人已向借款人催收借款"
                }
            ]
        }
    }
    ```
    """
    try:
        service = CaseTypeKnowledgeService(db)
        requirements = service.get_evidence_requirements(case_type)
        
        if not requirements:
            raise HTTPException(
                status_code=404,
                detail=f"未找到案由'{case_type}'的证据要求信息"
            )
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": requirements
        }
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取证据要求失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取证据要求失败: {str(e)}")


@router.post("/compare")
async def compare_case_types(
    request: CaseTypeCompareRequest,
    db: Session = Depends(get_db)
):
    """
    对比多个案由
    
    对比多个案由的法律要件、举证责任等信息
    
    **请求体**:
    ```json
    {
        "case_types": ["民间借贷纠纷", "买卖合同纠纷"]
    }
    ```
    
    **返回**:
    ```json
    {
        "code": 200,
        "message": "对比成功",
        "data": {
            "comparison": [
                {
                    "case_type": "民间借贷纠纷",
                    "legal_elements_count": 4,
                    "required_elements": ["借款合意", "款项交付", "还款义务"],
                    "burden_of_proof": {...},
                    "legal_provisions": [...]
                },
                {
                    "case_type": "买卖合同纠纷",
                    "legal_elements_count": 4,
                    "required_elements": ["合同成立", "标的物交付", "价款支付"],
                    "burden_of_proof": {...},
                    "legal_provisions": [...]
                }
            ]
        }
    }
    ```
    """
    try:
        service = CaseTypeKnowledgeService(db)
        result = service.compare_case_types(request.case_types)
        
        return {
            "code": 200,
            "message": "对比成功",
            "data": result
        }
    
    except Exception as e:
        logger.error(f"对比案由失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"对比案由失败: {str(e)}")

