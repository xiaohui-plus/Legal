"""
Pydantic数据模型（请求/响应模式）
用于API接口的数据验证和序列化
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field, validator


# ==================== 通用响应模型 ====================

class ResponseModel(BaseModel):
    """统一响应格式"""
    code: int = Field(200, description="状态码")
    message: str = Field("success", description="响应消息")
    data: Optional[Any] = Field(None, description="响应数据")
    
    class Config:
        json_schema_extra = {
            "example": {
                "code": 200,
                "message": "success",
                "data": {"key": "value"}
            }
        }


class ErrorResponse(BaseModel):
    """错误响应格式"""
    code: int = Field(..., description="错误码")
    message: str = Field(..., description="错误消息")
    data: Optional[Any] = None
    error: Optional[str] = Field(None, description="详细错误信息（仅调试模式）")


# ==================== 用户相关模型 ====================

class UserBase(BaseModel):
    """用户基础模型"""
    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    email: EmailStr = Field(..., description="邮箱")
    full_name: Optional[str] = Field(None, max_length=100, description="真实姓名")
    phone: Optional[str] = Field(None, max_length=20, description="手机号")


class UserCreate(UserBase):
    """用户注册模型"""
    password: str = Field(..., min_length=6, max_length=50, description="密码")
    
    @validator('password')
    def validate_password(cls, v):
        if len(v) < 6:
            raise ValueError('密码长度至少6位')
        
        # 密码强度检查
        has_upper = any(c.isupper() for c in v)
        has_lower = any(c.islower() for c in v)
        has_digit = any(c.isdigit() for c in v)
        
        strength_count = sum([has_upper, has_lower, has_digit])
        
        if strength_count < 2:
            raise ValueError('密码必须包含大写字母、小写字母、数字中的至少两种')
        
        return v


class UserLogin(BaseModel):
    """用户登录模型"""
    username: str = Field(..., description="用户名或邮箱")
    password: str = Field(..., description="密码")


class UserResponse(UserBase):
    """用户响应模型"""
    id: int
    is_active: bool
    is_admin: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    """Token响应模型"""
    access_token: str = Field(..., description="访问令牌")
    refresh_token: Optional[str] = Field(None, description="刷新令牌")
    token_type: str = Field("bearer", description="令牌类型")
    expires_in: int = Field(..., description="过期时间（秒）")


# ==================== 法律问答相关模型 ====================

class LegalQuestionRequest(BaseModel):
    """法律问题请求模型"""
    question: str = Field(..., min_length=1, max_length=2000, description="法律问题")
    session_id: Optional[str] = Field(None, description="会话ID（多轮对话）")
    top_k: Optional[int] = Field(3, ge=1, le=10, description="检索法条数量")
    include_similar_cases: Optional[bool] = Field(True, description="是否包含相似案例")
    model: Optional[str] = Field("tencent", description="AI模型选择：tencent(腾讯元器)、qwen(通义千问)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "question": "公司要求员工每周工作6天，每天工作10小时，这样合法吗？",
                "session_id": "session_123456",
                "top_k": 3,
                "include_similar_cases": True,
                "model": "tencent"
            }
        }


class LegalAnswerResponse(BaseModel):
    """法律回答响应模型"""
    answer: str = Field(..., description="AI回答")
    relevant_laws: List[Dict[str, str]] = Field([], description="相关法条")
    similar_cases: Optional[List[Dict[str, Any]]] = Field(None, description="相似案例")
    session_id: str = Field(..., description="会话ID")
    qa_id: Optional[int] = Field(None, description="问答记录ID")


class QAHistoryResponse(BaseModel):
    """问答历史响应模型"""
    id: int
    question: str
    answer: str
    relevant_laws: Optional[List[Dict[str, str]]] = None
    rating: Optional[int] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class QARatingRequest(BaseModel):
    """问答评分请求模型"""
    qa_id: int = Field(..., description="问答记录ID")
    rating: int = Field(..., ge=1, le=5, description="评分（1-5）")


# ==================== 文书生成相关模型 ====================

class DocumentGenerateRequest(BaseModel):
    """文书生成请求模型"""
    document_type: str = Field(..., description="文书类型")
    fields: Dict[str, Any] = Field(..., description="文书字段数据")
    auto_complete: Optional[bool] = Field(False, description="是否自动补全缺失字段")
    
    class Config:
        json_schema_extra = {
            "example": {
                "document_type": "rental_contract",
                "fields": {
                    "lessor_name": "张三",
                    "lessee_name": "李四",
                    "property_address": "北京市朝阳区XX路XX号",
                    "rent_amount": "5000",
                    "rent_period": "12个月"
                },
                "auto_complete": False
            }
        }


class DocumentAnalyzeRequest(BaseModel):
    """文书分析请求模型（识别缺失字段）"""
    document_type: str = Field(..., description="文书类型")
    fields: Dict[str, Any] = Field(..., description="已有字段数据")


class DocumentAnalyzeResponse(BaseModel):
    """文书分析响应模型"""
    missing_fields: List[Dict[str, Any]] = Field(..., description="缺失字段列表")
    completion_rate: float = Field(..., ge=0, le=1, description="完成度（0-1）")
    can_generate: bool = Field(..., description="是否可以生成文书")


class DocumentResponse(BaseModel):
    """文书响应模型"""
    id: int
    document_type: str
    title: str
    status: str
    file_path: Optional[str] = None
    validity_check: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class DocumentTemplateInfo(BaseModel):
    """文书模板信息模型"""
    document_type: str = Field(..., description="文书类型")
    display_name: str = Field(..., description="显示名称")
    description: str = Field(..., description="文书描述")
    fields: List[Dict[str, Any]] = Field(..., description="字段定义")
    legal_requirements: List[str] = Field(..., description="法律效力要求")


# ==================== 文件上传相关模型 ====================

class FileUploadResponse(BaseModel):
    """文件上传响应模型"""
    file_id: int = Field(..., description="文件ID")
    filename: str = Field(..., description="文件名")
    file_path: str = Field(..., description="文件路径")
    file_size: int = Field(..., description="文件大小（字节）")
    file_type: str = Field(..., description="文件类型")
    uploaded_at: datetime = Field(..., description="上传时间")


# ==================== 反馈相关模型 ====================

class FeedbackCreate(BaseModel):
    """反馈创建模型"""
    feedback_type: str = Field(..., description="反馈类型：bug, suggestion, complaint, praise")
    content: str = Field(..., min_length=10, max_length=2000, description="反馈内容")
    related_qa_id: Optional[int] = Field(None, description="关联的问答记录ID")
    related_doc_id: Optional[int] = Field(None, description="关联的文书ID")
    
    @validator('feedback_type')
    def validate_feedback_type(cls, v):
        allowed_types = ['bug', 'suggestion', 'complaint', 'praise']
        if v not in allowed_types:
            raise ValueError(f'反馈类型必须是以下之一: {", ".join(allowed_types)}')
        return v


class FeedbackResponse(BaseModel):
    """反馈响应模型"""
    id: int
    feedback_type: str
    content: str
    status: str
    admin_reply: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== 健康检查模型 ====================

class HealthCheckResponse(BaseModel):
    """健康检查响应模型"""
    status: str = Field(..., description="服务状态：healthy, unhealthy")
    checks: Dict[str, str] = Field(..., description="各组件检查结果")
    timestamp: Optional[datetime] = Field(None, description="检查时间")


# ==================== 分页模型 ====================

class PaginationParams(BaseModel):
    """分页参数模型"""
    page: int = Field(1, ge=1, description="页码")
    page_size: int = Field(20, ge=1, le=100, description="每页数量")


class PaginatedResponse(BaseModel):
    """分页响应模型"""
    items: List[Any] = Field(..., description="数据列表")
    total: int = Field(..., description="总数量")
    page: int = Field(..., description="当前页码")
    page_size: int = Field(..., description="每页数量")
    total_pages: int = Field(..., description="总页数")
    
    @validator('total_pages', always=True)
    def calculate_total_pages(cls, v, values):
        if 'total' in values and 'page_size' in values:
            return (values['total'] + values['page_size'] - 1) // values['page_size']
        return v



# ==================== 证据链管理相关模型 ====================

class EvidenceUploadRequest(BaseModel):
    """证据上传请求模型"""
    case_id: str = Field(..., min_length=1, max_length=50, description="案件ID")
    case_title: Optional[str] = Field(None, max_length=255, description="案件标题")
    
    class Config:
        json_schema_extra = {
            "example": {
                "case_id": "case_20260209_001",
                "case_title": "民间借贷纠纷案"
            }
        }


class EvidenceFileResponse(BaseModel):
    """证据文件响应模型"""
    id: int
    case_id: str
    file_name: str
    file_type: str
    file_size: int
    status: str
    upload_time: datetime
    
    class Config:
        from_attributes = True


class EvidenceUploadResponse(BaseModel):
    """证据上传响应模型"""
    uploaded_count: int = Field(..., description="成功上传数量")
    failed_count: int = Field(0, description="失败数量")
    evidence_ids: List[int] = Field(..., description="证据ID列表")
    case_id: str = Field(..., description="案件ID")
    errors: Optional[List[str]] = Field(None, description="错误信息列表")


class EvidenceAnalysisResponse(BaseModel):
    """证据分析响应模型"""
    evidence_id: int
    extracted_text: Optional[str] = None
    extracted_info: Optional[Dict[str, Any]] = None
    evidence_type: Optional[str] = None
    evidence_nature: Optional[str] = None
    evidence_strength: Optional[str] = None
    legal_validity: Optional[str] = None
    suggestions: Optional[str] = None
    analyzed_at: datetime
    
    class Config:
        from_attributes = True


class EvidenceChainNode(BaseModel):
    """证据链节点模型"""
    id: str = Field(..., description="节点ID")
    time: str = Field(..., description="时间")
    event: str = Field(..., description="事件")
    evidence_id: int = Field(..., description="证据ID")
    strength: str = Field(..., description="证据强度：strong/medium/weak")


class EvidenceChainEdge(BaseModel):
    """证据链边模型"""
    from_node: str = Field(..., alias="from", description="起始节点ID")
    to_node: str = Field(..., alias="to", description="目标节点ID")
    relation: str = Field(..., description="关系类型")
    
    class Config:
        populate_by_name = True


class EvidenceChainData(BaseModel):
    """证据链数据模型"""
    nodes: List[EvidenceChainNode] = Field(..., description="节点列表")
    edges: List[EvidenceChainEdge] = Field(..., description="边列表")


class EvidenceChainResponse(BaseModel):
    """证据链响应模型"""
    case_id: str
    case_title: str
    chain_data: Optional[EvidenceChainData] = None
    completeness_score: Optional[float] = None
    weak_points: Optional[str] = None
    suggestions: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ==================== 风险评估相关模型 ====================

class RiskAssessmentRequest(BaseModel):
    """风险评估请求模型"""
    case_id: str = Field(..., min_length=1, max_length=50, description="案件ID")
    case_type: str = Field(..., description="案件类型：civil/criminal/administrative")
    case_category: Optional[str] = Field(None, max_length=100, description="具体类别（如：民间借贷）")
    claim_amount: Optional[float] = Field(None, ge=0, description="诉讼请求金额")
    case_description: Optional[str] = Field(None, max_length=5000, description="案件描述")
    
    @validator('case_type')
    def validate_case_type(cls, v):
        allowed_types = ['civil', 'criminal', 'administrative']
        if v not in allowed_types:
            raise ValueError(f'案件类型必须是以下之一: {", ".join(allowed_types)}')
        return v
    
    class Config:
        json_schema_extra = {
            "example": {
                "case_id": "case_20260209_001",
                "case_type": "civil",
                "case_category": "民间借贷",
                "claim_amount": 100000,
                "case_description": "借款人未按约定归还借款..."
            }
        }


class RiskDimensions(BaseModel):
    """风险评估维度模型"""
    evidence: float = Field(..., ge=0, le=100, description="证据充分性")
    legal_basis: float = Field(..., ge=0, le=100, description="法律依据")
    procedure: float = Field(..., ge=0, le=100, description="程序合规性")
    opponent_defense: float = Field(..., ge=0, le=100, description="对方抗辩")


class CompensationPrediction(BaseModel):
    """赔偿金额预测模型"""
    min_amount: float = Field(..., ge=0, description="最低金额")
    max_amount: float = Field(..., ge=0, description="最高金额")
    likely_amount: float = Field(..., ge=0, description="最可能金额")


class RiskAssessmentResponse(BaseModel):
    """风险评估响应模型"""
    id: int
    case_id: str
    case_type: str
    case_category: Optional[str] = None
    dimensions: Optional[RiskDimensions] = None
    win_probability: Optional[float] = None
    confidence_interval: Optional[Dict[str, float]] = None
    compensation: Optional[CompensationPrediction] = None
    key_factors: Optional[List[str]] = None
    risk_points: Optional[str] = None
    assessed_at: datetime
    
    class Config:
        from_attributes = True


class CaseSimulationRequest(BaseModel):
    """案件模拟请求模型"""
    assessment_id: int = Field(..., description="风险评估ID")
    scenario_name: str = Field(..., max_length=255, description="场景名称")
    variables: Dict[str, Any] = Field(..., description="调整的变量")
    
    class Config:
        json_schema_extra = {
            "example": {
                "assessment_id": 1,
                "scenario_name": "如果没有转账记录",
                "variables": {
                    "remove_evidence": [123],
                    "add_evidence": []
                }
            }
        }


class CaseSimulationResponse(BaseModel):
    """案件模拟响应模型"""
    id: int
    scenario_name: str
    simulated_probability: Optional[float] = None
    probability_change: Optional[float] = None
    simulated_compensation: Optional[Dict[str, float]] = None
    compensation_change: Optional[float] = None
    created_at: datetime
    
    class Config:
        from_attributes = True
