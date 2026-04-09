"""
个人中心Pydantic Schema
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


# ==================== 通用Schema ====================

class PaginationParams(BaseModel):
    """分页参数"""
    page: int = Field(1, ge=1, description="页码，从1开始")
    pageSize: int = Field(20, ge=1, le=100, description="每页数量")


class PaginatedResponse(BaseModel):
    """分页响应"""
    total: int
    page: int
    pageSize: int
    totalPages: int


# ==================== 咨询历史Schema ====================

class ConsultationListQuery(PaginationParams):
    """咨询历史列表查询参数"""
    category: Optional[str] = None
    startDate: Optional[str] = None
    endDate: Optional[str] = None
    keyword: Optional[str] = None


class MessageResponse(BaseModel):
    """消息响应"""
    id: str
    role: str
    content: str
    createdAt: datetime
    hasFeedback: bool = False
    
    class Config:
        from_attributes = True


class ConsultationListItem(BaseModel):
    """咨询历史列表项"""
    id: str
    category: str
    title: Optional[str]
    messageCount: int
    createdAt: datetime
    updatedAt: datetime
    isEncrypted: bool
    isHidden: bool
    
    class Config:
        from_attributes = True


class ConsultationDetail(BaseModel):
    """咨询详情"""
    id: str
    category: str
    title: Optional[str]
    createdAt: datetime
    messages: List[MessageResponse]
    
    class Config:
        from_attributes = True


class ConsultationSearchRequest(PaginationParams):
    """咨询搜索请求"""
    keyword: str
    filters: Optional[Dict[str, Any]] = None


# ==================== 文书合同库Schema ====================

class DocumentListQuery(PaginationParams):
    """文书列表查询参数"""
    type: Optional[str] = None
    keyword: Optional[str] = None


class DocumentListItem(BaseModel):
    """文书列表项"""
    id: str
    title: str
    type: str
    currentVersion: int
    fileSize: Optional[int]
    createdAt: datetime
    updatedAt: datetime
    
    class Config:
        from_attributes = True


class DocumentVersionResponse(BaseModel):
    """文书版本响应"""
    id: str
    versionNumber: int
    fileSize: int
    fileFormat: str
    createdAt: datetime
    downloadUrl: Optional[str] = None
    
    class Config:
        from_attributes = True


class DocumentDetail(BaseModel):
    """文书详情"""
    id: str
    title: str
    type: str
    currentVersion: DocumentVersionResponse
    versions: List[DocumentVersionResponse]
    
    class Config:
        from_attributes = True


class DocumentVersionUploadRequest(BaseModel):
    """文书版本上传请求"""
    notes: Optional[str] = None


# ==================== 证据清单Schema ====================

class EvidenceUploadRequest(BaseModel):
    """证据上传请求"""
    caseId: Optional[str] = None
    caseName: Optional[str] = None
    tags: Optional[List[str]] = None
    notes: Optional[str] = None


class EvidenceListQuery(PaginationParams):
    """证据列表查询参数"""
    caseId: Optional[str] = None
    tags: Optional[List[str]] = None
    keyword: Optional[str] = None


class EvidenceListItem(BaseModel):
    """证据列表项"""
    id: str
    fileName: str
    fileType: str
    fileSize: int
    caseId: Optional[str]
    caseName: Optional[str]
    tags: Optional[List[str]]
    notes: Optional[str]
    uploadedAt: datetime
    thumbnailUrl: Optional[str]
    ocrStatus: Optional[str] = "uploaded"  # OCR识别状态: uploaded, processing, completed, failed
    
    class Config:
        from_attributes = True


class EvidenceDetail(BaseModel):
    """证据详情"""
    id: str
    fileName: str
    fileType: str
    fileSize: int
    caseId: Optional[str]
    caseName: Optional[str]
    tags: Optional[List[str]]
    notes: Optional[str]
    uploadedAt: datetime
    downloadUrl: str
    
    class Config:
        from_attributes = True


class EvidenceUpdateRequest(BaseModel):
    """证据更新请求"""
    caseId: Optional[str] = None
    caseName: Optional[str] = None
    tags: Optional[List[str]] = None
    notes: Optional[str] = None


# ==================== 收藏夹Schema ====================

class FavoriteCreateRequest(BaseModel):
    """收藏创建请求"""
    type: str = Field(..., description="law, case, interpretation")
    contentId: str
    title: str
    content: str
    url: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


class FavoriteListQuery(PaginationParams):
    """收藏列表查询参数"""
    type: Optional[str] = None
    tags: Optional[List[str]] = None
    keyword: Optional[str] = None


class FavoriteListItem(BaseModel):
    """收藏列表项"""
    id: str
    type: str
    contentId: str
    title: str
    content: str
    url: Optional[str]
    notes: Optional[str]
    tags: Optional[List[str]]
    createdAt: datetime
    updatedAt: datetime
    
    class Config:
        from_attributes = True


class FavoriteUpdateRequest(BaseModel):
    """收藏更新请求"""
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


# ==================== 法律工具箱Schema ====================

class LitigationFeeRequest(BaseModel):
    """诉讼费计算请求"""
    claimAmount: float = Field(..., description="诉讼标的额（元）")
    caseType: str = Field(..., description="案件类型")


class LitigationFeeResponse(BaseModel):
    """诉讼费计算响应"""
    totalFee: float
    breakdown: Dict[str, float]
    calculationDetails: str


class InjuryCompensationRequest(BaseModel):
    """工伤赔偿计算请求"""
    disabilityLevel: int = Field(..., ge=1, le=10, description="伤残等级")
    monthlyWage: float = Field(..., description="月工资（元）")
    province: str = Field(..., description="省份")
    age: int = Field(..., description="年龄")


class InjuryCompensationResponse(BaseModel):
    """工伤赔偿计算响应"""
    totalCompensation: float
    breakdown: Dict[str, float]
    calculationDetails: str


class TaxCalculatorRequest(BaseModel):
    """个税计算请求"""
    monthlyIncome: float = Field(..., description="月收入（元）")
    socialInsurance: float = Field(0, description="社保公积金扣除（元）")
    specialDeductions: float = Field(0, description="专项附加扣除（元）")
    otherDeductions: float = Field(0, description="其他扣除（元）")


class TaxCalculatorResponse(BaseModel):
    """个税计算响应"""
    taxableIncome: float
    taxAmount: float
    afterTaxIncome: float
    calculationDetails: str


class CompensationCalculatorRequest(BaseModel):
    """赔偿金计算请求"""
    type: str = Field(..., description="经济补偿金、赔偿金")
    monthlyWage: float = Field(..., description="月工资（元）")
    workYears: float = Field(..., description="工作年限")
    reason: str = Field(..., description="解除原因")


class CompensationCalculatorResponse(BaseModel):
    """赔偿金计算响应"""
    totalAmount: float
    calculationDetails: str


class CalculationSaveRequest(BaseModel):
    """计算结果保存请求"""
    toolType: str
    input: Dict[str, Any]
    result: Dict[str, Any]


class CalculationListQuery(PaginationParams):
    """计算历史查询参数"""
    toolType: Optional[str] = None


class CalculationListItem(BaseModel):
    """计算历史列表项"""
    id: str
    toolType: str
    toolName: str
    input: Dict[str, Any]
    result: Dict[str, Any]
    createdAt: datetime
    
    class Config:
        from_attributes = True


# ==================== 安全与隐私Schema ====================

class PrivacyModeRequest(BaseModel):
    """隐私模式请求"""
    enabled: bool
    mode: str = Field(..., description="burn-after-reading, encryption-lock")


class DeviceResponse(BaseModel):
    """设备响应"""
    id: str
    deviceName: str
    deviceType: str
    browser: Optional[str]
    os: Optional[str]
    ipAddress: Optional[str]
    location: Optional[str]
    lastActiveAt: datetime
    isCurrent: bool
    
    class Config:
        from_attributes = True


class ChangePasswordRequest(BaseModel):
    """修改密码请求"""
    currentPassword: str
    newPassword: str


class ExportDataResponse(BaseModel):
    """导出数据响应"""
    exportId: str
    status: str
    message: str


class ExportStatusResponse(BaseModel):
    """导出状态响应"""
    exportId: str
    status: str
    downloadUrl: Optional[str] = None
    fileSize: Optional[int] = None
    expiresAt: Optional[datetime] = None
    createdAt: datetime
    completedAt: Optional[datetime] = None


class DeleteAccountRequest(BaseModel):
    """注销账号请求"""
    password: str
    confirmation: str


class RealNameAuthRequest(BaseModel):
    """实名认证请求"""
    realName: str
    idCardNumber: str


class RealNameAuthResponse(BaseModel):
    """实名认证响应"""
    verified: bool
    message: str


# ==================== 人工服务Schema ====================

class CallLawyerRequest(BaseModel):
    """呼叫律师请求"""
    consultationId: Optional[str] = None
    urgency: str = Field("normal", description="normal, urgent")
    description: str


class CallLawyerResponse(BaseModel):
    """呼叫律师响应"""
    serviceRequestId: str
    status: str
    estimatedWaitTime: int
    message: str


class ServiceHistoryQuery(PaginationParams):
    """服务历史查询参数"""
    status: Optional[str] = None


class LawyerInfo(BaseModel):
    """律师信息"""
    name: str
    phone: str
    firm: str


class ServiceHistoryItem(BaseModel):
    """服务历史列表项"""
    id: str
    consultationId: Optional[str]
    urgency: str
    description: str
    status: str
    lawyerInfo: Optional[LawyerInfo]
    summary: Optional[str]
    createdAt: datetime
    completedAt: Optional[datetime]
    
    class Config:
        from_attributes = True


class ServiceStatusResponse(BaseModel):
    """服务状态响应"""
    id: str
    status: str
    lawyerInfo: Optional[LawyerInfo]
    progress: Optional[str]
    createdAt: datetime
    updatedAt: datetime


# ==================== 意见反馈Schema ====================

class FeedbackCreateRequest(BaseModel):
    """反馈创建请求"""
    messageId: str
    errorType: str = Field(..., description="法律错误、事实错误、逻辑错误、其他问题")
    description: str


class FeedbackListQuery(PaginationParams):
    """反馈列表查询参数"""
    status: Optional[str] = None


class FeedbackListItem(BaseModel):
    """反馈列表项"""
    id: str
    messageId: str
    errorType: str
    description: str
    status: str
    adminResponse: Optional[str]
    createdAt: datetime
    resolvedAt: Optional[datetime]
    
    class Config:
        from_attributes = True


# ==================== 帮助中心Schema ====================

class HelpDocumentQuery(BaseModel):
    """帮助文档查询参数"""
    category: Optional[str] = None
    keyword: Optional[str] = None


class HelpDocumentItem(BaseModel):
    """帮助文档列表项"""
    id: str
    title: str
    summary: str
    views: int


class HelpCategoryResponse(BaseModel):
    """帮助分类响应"""
    name: str
    documents: List[HelpDocumentItem]


class HelpDocumentDetail(BaseModel):
    """帮助文档详情"""
    id: str
    title: str
    category: str
    content: str
    relatedDocs: List[HelpDocumentItem]
    views: int
    updatedAt: datetime


class HelpSearchQuery(PaginationParams):
    """帮助搜索查询参数"""
    keyword: str


class HelpSearchResult(BaseModel):
    """帮助搜索结果"""
    id: str
    title: str
    category: str
    summary: str
    matchedContent: str
