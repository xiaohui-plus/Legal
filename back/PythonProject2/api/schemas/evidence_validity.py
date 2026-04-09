"""
证据效力分析 - Pydantic Schema定义
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Optional, Any
from datetime import datetime
from decimal import Decimal


class EvidenceValidityAssessRequest(BaseModel):
    """证据效力评估请求"""
    evidence_id: int = Field(..., description="证据ID")
    
    class Config:
        json_schema_extra = {
            "example": {
                "evidence_id": 1
            }
        }


class BatchValidityAssessRequest(BaseModel):
    """批量证据效力评估请求"""
    case_id: str = Field(..., description="案件ID")
    
    class Config:
        json_schema_extra = {
            "example": {
                "case_id": "CASE_2024_001"
            }
        }


class ThreePropertiesScore(BaseModel):
    """三性评分"""
    authenticity: float = Field(..., ge=0, le=100, description="真实性评分")
    relevance: float = Field(..., ge=0, le=100, description="关联性评分")
    legality: float = Field(..., ge=0, le=100, description="合法性评分")
    
    authenticity_details: str = Field(..., description="真实性评估详情")
    relevance_details: str = Field(..., description="关联性评估详情")
    legality_details: str = Field(..., description="合法性评估详情")


class ConflictInfo(BaseModel):
    """冲突信息"""
    conflict_type: str = Field(..., description="冲突类型: time/logic")
    severity: str = Field(..., description="严重程度: critical/moderate/minor")
    description: str = Field(..., description="冲突描述")
    conflicting_evidence_ids: List[int] = Field(default_factory=list, description="冲突证据ID列表")


class RiskWarning(BaseModel):
    """风险警告"""
    level: str = Field(..., description="风险等级: high/medium/low")
    category: str = Field(..., description="风险类别: authenticity/relevance/legality")
    message: str = Field(..., description="警告信息")
    recommendation: str = Field(..., description="改进建议")


class EvidenceValidityResponse(BaseModel):
    """证据效力评估响应"""
    evidence_id: int
    evidence_name: str
    evidence_type: str
    
    # 三性评分
    three_properties: ThreePropertiesScore
    
    # 综合评分
    overall_score: float = Field(..., ge=0, le=100, description="综合效力评分")
    strength_level: str = Field(..., description="证明力等级: strong/medium/weak")
    
    # 风险警告
    risk_warnings: List[RiskWarning] = Field(default_factory=list)
    
    # 冲突检测
    conflicts: List[ConflictInfo] = Field(default_factory=list)
    
    # 改进建议
    recommendations: List[str] = Field(default_factory=list)
    
    # 评估时间
    assessed_at: datetime
    
    class Config:
        from_attributes = True


class LaborRelationshipAnalysis(BaseModel):
    """劳动关系认定分析"""
    level1_evidence: List[Dict[str, Any]] = Field(default_factory=list, description="核心证据(权重>0.8)")
    level2_evidence: List[Dict[str, Any]] = Field(default_factory=list, description="辅助证据(权重0.5)")
    level3_evidence: List[Dict[str, Any]] = Field(default_factory=list, description="弱关联证据(权重0.2)")
    
    overall_score: float = Field(..., description="劳动关系认定综合评分")
    is_sufficient: bool = Field(..., description="证据是否充分")
    warnings: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)


class OvertimeAnalysis(BaseModel):
    """加班费争议分析"""
    time_dimension: Dict[str, Any] = Field(..., description="时间维度数据")
    location_dimension: Dict[str, Any] = Field(..., description="空间维度数据")
    behavior_dimension: Dict[str, Any] = Field(..., description="行为维度数据")
    
    overlap_degree: float = Field(..., ge=0, le=100, description="三维数据重合度")
    overtime_validity: str = Field(..., description="加班事实认定效力: high/medium/low")
    burden_of_proof_reversal: bool = Field(..., description="是否触发举证责任倒置")
    
    correlation_matrix: Dict[str, Any] = Field(..., description="三维关联矩阵")
    gaps: List[str] = Field(default_factory=list, description="证据链缺口")


class TerminationComplianceCheck(BaseModel):
    """违法解除合规性检查"""
    step1_system_basis: Dict[str, Any] = Field(..., description="制度依据检查")
    step2_fact_basis: Dict[str, Any] = Field(..., description="事实依据检查")
    step3_union_procedure: Dict[str, Any] = Field(..., description="工会程序检查")
    step4_delivery_procedure: Dict[str, Any] = Field(..., description="送达程序检查")
    step5_procedural_chain: Dict[str, Any] = Field(..., description="程序闭环检查")
    
    compliance_score: float = Field(..., ge=0, le=100, description="合规性评分")
    violations: List[str] = Field(default_factory=list, description="程序违规项")
    compliance_checklist: Dict[str, bool] = Field(..., description="合规检查清单")


class ScenarioAnalysisResponse(BaseModel):
    """场景分析响应"""
    scenario_type: str = Field(..., description="场景类型: labor_relationship/overtime/termination")
    
    labor_relationship: Optional[LaborRelationshipAnalysis] = None
    overtime: Optional[OvertimeAnalysis] = None
    termination: Optional[TerminationComplianceCheck] = None


class EvidenceChainStrength(BaseModel):
    """证据链强度评估"""
    completeness_score: float = Field(..., ge=0, le=100, description="证据链完整性评分")
    
    well_supported_points: List[str] = Field(default_factory=list, description="证据充分的争议焦点")
    insufficient_points: List[str] = Field(default_factory=list, description="证据不足的争议焦点")
    
    evidence_map: Dict[str, Any] = Field(..., description="证据地图")
    gaps: List[str] = Field(default_factory=list, description="证据链缺口")
    priority_recommendations: List[Dict[str, Any]] = Field(default_factory=list, description="优先级建议")


class BatchValidityResponse(BaseModel):
    """批量效力评估响应"""
    case_id: str
    total_evidence_count: int
    
    # 统计信息
    average_score: float
    strong_evidence_count: int
    medium_evidence_count: int
    weak_evidence_count: int
    
    # 证据列表
    evidence_list: List[EvidenceValidityResponse]
    
    # 证据链强度
    chain_strength: EvidenceChainStrength
    
    # 整体风险
    overall_risks: List[RiskWarning]
    
    # 优先处理事项
    priority_issues: List[str]
    
    assessed_at: datetime


class DigitalEvidenceVerification(BaseModel):
    """数字证据验证结果"""
    evidence_id: int
    
    hash_verified: bool = Field(..., description="Hash值验证")
    timestamp_verified: bool = Field(..., description="时间戳验证")
    blockchain_verified: bool = Field(..., description="区块链存证验证")
    metadata_consistent: bool = Field(..., description="元数据一致性")
    
    modification_detected: bool = Field(..., description="是否检测到修改")
    verification_mechanisms: List[str] = Field(default_factory=list, description="验证机制列表")
    
    authenticity_score: float = Field(..., ge=0, le=100, description="真实性评分")
    verification_report: str = Field(..., description="验证报告")
