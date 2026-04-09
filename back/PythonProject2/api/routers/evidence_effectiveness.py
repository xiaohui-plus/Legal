"""
证据效力评估路由
提供证据效力评估API接口
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List, Optional

from api.database import get_db
from api.services.evidence_effectiveness_service import EvidenceEffectivenessService
from api.services.auth_service import AuthService
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/v1/evidence/effectiveness",
    tags=["证据效力评估"]
)


# ==================== 请求/响应模型 ====================

class EvaluateRequest(BaseModel):
    """证据效力评估请求"""
    evidence_id: str = Field(..., description="证据ID")
    case_type: str = Field(..., description="案由类型，如：民间借贷、劳动争议等")
    evidence_type: str = Field(..., description="证据类型，如：书证、物证、证人证言等")
    description: str = Field(..., description="证据描述")


class AuthenticityDetail(BaseModel):
    """真实性评估详情"""
    score: float = Field(..., description="真实性评分 (0-1)")
    level: str = Field(..., description="真实性等级：极高/高/较高/中等")
    factors: List[str] = Field(..., description="影响因素列表")
    suggestions: List[str] = Field(..., description="改进建议列表")


class LegalityDetail(BaseModel):
    """合法性评估详情"""
    score: float = Field(..., description="合法性评分 (0-1)")
    level: str = Field(..., description="合法性等级：极高/高/较高/中等")
    factors: List[str] = Field(..., description="影响因素列表")
    issues: List[str] = Field(..., description="存在的问题列表")


class RelevanceDetail(BaseModel):
    """关联性评估详情"""
    score: float = Field(..., description="关联性评分 (0-1)")
    level: str = Field(..., description="关联性等级：极高/高/较高/中等")
    factors: Optional[List[str]] = Field(default=None, description="影响因素列表")


class OverallDetail(BaseModel):
    """综合评估详情"""
    score: float = Field(..., description="综合评分 (0-1)")
    level: str = Field(..., description="综合等级描述")
    grade: str = Field(..., description="等级：A/B/C/D")


class EvaluateResponseData(BaseModel):
    """评估结果数据"""
    evidence_id: str = Field(..., description="证据ID")
    authenticity: AuthenticityDetail = Field(..., description="真实性评估")
    legality: LegalityDetail = Field(..., description="合法性评估")
    relevance: RelevanceDetail = Field(..., description="关联性评估")
    overall: OverallDetail = Field(..., description="综合评估")
    evaluated_at: str = Field(..., description="评估时间")


class EvaluateResponse(BaseModel):
    """证据效力评估响应"""
    code: int = Field(default=200, description="响应码")
    message: str = Field(default="success", description="响应消息")
    data: EvaluateResponseData = Field(..., description="评估结果")


class BatchEvaluateRequest(BaseModel):
    """批量评估请求"""
    evidences: List[EvaluateRequest] = Field(..., description="证据列表")


class BatchEvaluateResponse(BaseModel):
    """批量评估响应"""
    code: int = Field(default=200, description="响应码")
    message: str = Field(default="success", description="响应消息")
    data: List[EvaluateResponseData] = Field(..., description="评估结果列表")


class ReportRequest(BaseModel):
    """获取详细报告请求"""
    evidence_id: str = Field(..., description="证据ID")
    case_type: str = Field(..., description="案由类型")
    evidence_type: str = Field(..., description="证据类型")
    description: str = Field(..., description="证据描述")


class ReportResponse(BaseModel):
    """详细报告响应"""
    code: int = Field(default=200, description="响应码")
    message: str = Field(default="success", description="响应消息")
    data: dict = Field(..., description="报告数据")
    report: str = Field(..., description="详细评估报告")


# ==================== API接口 ====================

@router.post("/evaluate", response_model=EvaluateResponse)
async def evaluate_effectiveness(
    request: EvaluateRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(AuthService.get_current_user)
):
    """
    评估证据效力
    
    基于证据ID生成稳定的评估结果，包括真实性、合法性、关联性三个维度的评分。
    
    **关键特性**：
    - 同一证据ID返回相同评分（基于哈希算法）
    - 评分范围：0.75-0.95
    - 包含详细的影响因素和改进建议
    
    **评分维度**：
    - **真实性**：证据的真实可靠程度
    - **合法性**：取证和保存的合法性
    - **关联性**：与案件事实的关联程度
    - **综合评分**：整体证据效力评价
    
    **示例**：
    ```json
    {
      "evidence_id": "ev_001",
      "case_type": "民间借贷",
      "evidence_type": "书证",
      "description": "借款合同原件"
    }
    ```
    """
    try:
        logger.info(f"收到证据效力评估请求: evidence_id={request.evidence_id}")
        
        service = EvidenceEffectivenessService(db)
        result = service.evaluate_effectiveness(
            evidence_id=request.evidence_id,
            case_type=request.case_type,
            evidence_type=request.evidence_type,
            description=request.description,
            user_id=current_user['id']
        )
        
        return EvaluateResponse(
            code=200,
            message="评估完成",
            data=result
        )
    
    except Exception as e:
        logger.error(f"证据效力评估失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"证据效力评估失败: {str(e)}"
        )


@router.post("/batch-evaluate", response_model=BatchEvaluateResponse)
async def batch_evaluate_effectiveness(
    request: BatchEvaluateRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(AuthService.get_current_user)
):
    """
    批量评估证据效力
    
    一次性评估多个证据的效力，适用于案件中有多个证据需要评估的场景。
    
    **示例**：
    ```json
    {
      "evidences": [
        {
          "evidence_id": "ev_001",
          "case_type": "民间借贷",
          "evidence_type": "书证",
          "description": "借款合同原件"
        },
        {
          "evidence_id": "ev_002",
          "case_type": "民间借贷",
          "evidence_type": "电子数据",
          "description": "转账记录截图"
        }
      ]
    }
    ```
    """
    try:
        logger.info(f"收到批量证据效力评估请求: 证据数量={len(request.evidences)}")
        
        service = EvidenceEffectivenessService(db)
        
        # 转换为服务层需要的格式
        evidences = [
            {
                "evidence_id": ev.evidence_id,
                "case_type": ev.case_type,
                "evidence_type": ev.evidence_type,
                "description": ev.description,
                "user_id": current_user['id']
            }
            for ev in request.evidences
        ]
        
        results = service.batch_evaluate(evidences)
        
        return BatchEvaluateResponse(
            code=200,
            message="批量评估完成",
            data=results
        )
    
    except Exception as e:
        logger.error(f"批量证据效力评估失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"批量证据效力评估失败: {str(e)}"
        )


@router.get("/types")
async def get_evidence_types():
    """
    获取支持的证据类型列表
    
    返回系统支持的所有证据类型及其说明。
    """
    return {
        "code": 200,
        "message": "success",
        "data": {
            "evidence_types": [
                {
                    "type": "书证",
                    "description": "合同、协议、收据、发票等书面材料",
                    "examples": ["劳动合同", "借款合同", "收据", "发票"]
                },
                {
                    "type": "物证",
                    "description": "实物证据",
                    "examples": ["产品样品", "工具", "物品"]
                },
                {
                    "type": "证人证言",
                    "description": "证人的陈述",
                    "examples": ["目击者陈述", "知情人证词"]
                },
                {
                    "type": "视听资料",
                    "description": "录音、录像等音视频材料",
                    "examples": ["通话录音", "监控录像", "现场视频"]
                },
                {
                    "type": "电子数据",
                    "description": "电子形式存在的数据",
                    "examples": ["微信聊天记录", "电子邮件", "网页截图", "转账记录"]
                }
            ]
        }
    }


@router.get("/case-types")
async def get_case_types():
    """
    获取支持的案由类型列表
    
    返回系统支持的常见案由类型。
    """
    return {
        "code": 200,
        "message": "success",
        "data": {
            "case_types": [
                "民间借贷",
                "劳动争议",
                "合同纠纷",
                "侵权责任",
                "婚姻家庭",
                "房屋买卖",
                "交通事故",
                "知识产权",
                "公司纠纷",
                "其他"
            ]
        }
    }


@router.post("/report", response_model=ReportResponse)
async def get_detailed_report(
    request: ReportRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(AuthService.get_current_user)
):
    """
    获取证据详细评估报告
    
    使用通义千问生成详细的证据效力评估报告，包括：
    - 证据概况
    - 真实性、合法性、关联性的详细分析
    - 效力不足的具体分析和原因
    - 改进建议和法律风险提示
    
    **示例**：
    ```json
    {
      "evidence_id": "ev_001",
      "case_type": "民间借贷",
      "evidence_type": "书证",
      "description": "借款合同原件"
    }
    ```
    """
    try:
        logger.info(f"收到获取证据详细评估报告请求: evidence_id={request.evidence_id}")
        
        service = EvidenceEffectivenessService(db)
        
        # 先获取评估结果
        evaluation_result = service.evaluate_effectiveness(
            evidence_id=request.evidence_id,
            case_type=request.case_type,
            evidence_type=request.evidence_type,
            description=request.description,
            user_id=current_user['id']
        )
        
        # 生成详细报告
        report = service.generate_detailed_report(
            evidence_id=request.evidence_id,
            case_type=request.case_type,
            evidence_type=request.evidence_type,
            description=request.description,
            evaluation_result=evaluation_result,
            user_id=current_user['id']
        )
        
        return ReportResponse(
            code=200,
            message="报告生成成功",
            data=evaluation_result,
            report=report
        )
    
    except Exception as e:
        logger.error(f"获取证据详细评估报告失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取证据详细评估报告失败: {str(e)}"
        )
