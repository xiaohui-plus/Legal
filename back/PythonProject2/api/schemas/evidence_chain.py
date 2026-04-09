"""
证据链闭环管理系统 - Pydantic数据模型
用于API接口的数据验证和序列化
"""

from datetime import datetime
from typing import Optional, List, Dict, Any, Tuple
from pydantic import BaseModel, Field, validator
from decimal import Decimal


# ==================== 微信OCR相关模型 ====================

class WeChatMessage(BaseModel):
    """微信消息"""
    sender: str = Field(..., description="发送方")
    receiver: str = Field(..., description="接收方")
    timestamp: datetime = Field(..., description="时间戳")
    content: str = Field(..., description="消息内容")
    message_type: str = Field(..., description="消息类型：text/transfer/red_packet/voice")
    amount: Optional[float] = Field(None, description="金额（如果是转账/红包）")
    bbox: Dict[str, int] = Field(..., description="位置坐标")
    
    @validator('message_type')
    def validate_message_type(cls, v):
        allowed_types = ['text', 'transfer', 'red_packet', 'voice', 'image', 'video']
        if v not in allowed_types:
            raise ValueError(f'消息类型必须是以下之一: {", ".join(allowed_types)}')
        return v


class WeChatOCRResult(BaseModel):
    """微信OCR识别结果"""
    image_id: str = Field(..., description="图片ID")
    chat_type: str = Field(..., description="聊天类型：personal/group")
    participants: List[Dict[str, str]] = Field(..., description="参与者列表")
    messages: List[WeChatMessage] = Field(..., description="消息列表")
    extracted_info: Dict[str, Any] = Field(default_factory=dict, description="提取的关键信息")
    confidence: float = Field(..., ge=0, le=1, description="整体置信度")
    
    @validator('chat_type')
    def validate_chat_type(cls, v):
        if v not in ['personal', 'group']:
            raise ValueError('聊天类型必须是 personal 或 group')
        return v


# ==================== ASR相关模型 ====================

class SpeakerSegment(BaseModel):
    """说话人片段"""
    speaker_id: str = Field(..., description="说话人ID")
    speaker_role: Optional[str] = Field(None, description="角色：原告/被告/证人")
    start_time: float = Field(..., ge=0, description="开始时间（秒）")
    end_time: float = Field(..., ge=0, description="结束时间（秒）")
    text: str = Field(..., description="文本内容")
    confidence: float = Field(..., ge=0, le=1, description="置信度")


class ASRResult(BaseModel):
    """ASR识别结果"""
    audio_id: str = Field(..., description="音频ID")
    duration: float = Field(..., ge=0, description="音频时长（秒）")
    speakers: List[Dict[str, str]] = Field(..., description="说话人列表")
    transcript: List[SpeakerSegment] = Field(..., description="转写文本（带时间戳）")
    keywords: List[str] = Field(default_factory=list, description="提取的关键词")
    confidence: float = Field(..., ge=0, le=1, description="平均置信度")


# ==================== 隐私脱敏相关模型 ====================

class MaskedItem(BaseModel):
    """脱敏项"""
    type: str = Field(..., description="类型：id_card/phone/bank_card/name/address")
    original: str = Field(..., description="原始值")
    masked: str = Field(..., description="脱敏值")
    position: Tuple[int, int] = Field(..., description="位置（起始，结束）")
    
    @validator('type')
    def validate_type(cls, v):
        allowed_types = ['id_card', 'phone', 'bank_card', 'name', 'address']
        if v not in allowed_types:
            raise ValueError(f'脱敏类型必须是以下之一: {", ".join(allowed_types)}')
        return v


class PrivacyMaskResult(BaseModel):
    """隐私脱敏结果"""
    original_text: str = Field(..., description="原始文本")
    masked_text: str = Field(..., description="脱敏后文本")
    masked_items: List[MaskedItem] = Field(..., description="脱敏项列表")
    mask_count: int = Field(..., ge=0, description="脱敏数量")


# ==================== 5W1H相关模型 ====================

class WhoEntity(BaseModel):
    """人物实体"""
    name: str = Field(..., description="姓名")
    role: str = Field(..., description="角色：原告/被告/证人/第三方")
    identity: Optional[str] = Field(None, description="身份：律师/法官/当事人")
    contact: Optional[str] = Field(None, description="联系方式")
    mentions: List[int] = Field(default_factory=list, description="出现位置")


class WhatEntity(BaseModel):
    """事件实体"""
    event_type: str = Field(..., description="事件类型：借款/转账/承诺/违约")
    description: str = Field(..., description="事件描述")
    amount: Optional[float] = Field(None, description="金额")
    object: Optional[str] = Field(None, description="标的物")
    mentions: List[int] = Field(default_factory=list, description="出现位置")


class WhenEntity(BaseModel):
    """时间实体"""
    original_text: str = Field(..., description="原始文本")
    normalized_time: datetime = Field(..., description="标准化时间")
    time_type: str = Field(..., description="时间类型：absolute/relative")
    mentions: List[int] = Field(default_factory=list, description="出现位置")


class WhereEntity(BaseModel):
    """地点实体"""
    location: str = Field(..., description="地点名称")
    province: Optional[str] = Field(None, description="省份")
    city: Optional[str] = Field(None, description="城市")
    district: Optional[str] = Field(None, description="区县")
    detail: Optional[str] = Field(None, description="详细地址")
    mentions: List[int] = Field(default_factory=list, description="出现位置")


class WhyEntity(BaseModel):
    """原因实体"""
    reason_type: str = Field(..., description="原因类型")
    description: str = Field(..., description="原因描述")
    mentions: List[int] = Field(default_factory=list, description="出现位置")


class HowEntity(BaseModel):
    """方式实体"""
    method_type: str = Field(..., description="方式类型")
    description: str = Field(..., description="方式描述")
    mentions: List[int] = Field(default_factory=list, description="出现位置")


class FiveW1HResult(BaseModel):
    """5W1H提取结果"""
    evidence_id: int = Field(..., description="证据ID")
    who: List[WhoEntity] = Field(default_factory=list, description="人物列表")
    what: List[WhatEntity] = Field(default_factory=list, description="事件列表")
    when: List[WhenEntity] = Field(default_factory=list, description="时间列表")
    where: List[WhereEntity] = Field(default_factory=list, description="地点列表")
    why: List[WhyEntity] = Field(default_factory=list, description="原因列表")
    how: List[HowEntity] = Field(default_factory=list, description="方式列表")
    confidence: float = Field(..., ge=0, le=1, description="整体置信度")


# ==================== 证据位相关模型 ====================

class EvidencePositionCreate(BaseModel):
    """证据位创建请求"""
    evidence_id: int = Field(..., description="证据ID")
    case_id: str = Field(..., description="案件ID")
    case_type: str = Field(..., description="案由类型")
    legal_element: str = Field(..., description="法律要件")
    proof_strength: float = Field(..., ge=0, le=1, description="证明强度")
    is_required: bool = Field(..., description="是否必备要件")
    legal_basis: Optional[str] = Field(None, description="法律依据")
    description: Optional[str] = Field(None, description="证明内容描述")


class EvidencePositionResponse(BaseModel):
    """证据位响应"""
    id: int
    evidence_id: int
    case_id: str
    case_type: str
    legal_element: str
    proof_strength: float
    is_required: bool
    legal_basis: Optional[str] = None
    description: Optional[str] = None
    created_at: datetime
    
    class Config:
        from_attributes = True


class EvidencePositionAnnotateRequest(BaseModel):
    """证据位标注请求"""
    evidence_id: int = Field(..., description="证据ID")
    case_type: str = Field(..., description="案由类型")
    auto_annotate: bool = Field(True, description="是否自动标注")


class EvidencePositionDistribution(BaseModel):
    """证据位分布"""
    legal_element: str = Field(..., description="法律要件")
    is_required: bool = Field(..., description="是否必备要件")
    evidence_count: int = Field(..., description="证据数量")
    avg_proof_strength: float = Field(..., description="平均证明强度")
    evidence_list: List[Dict[str, Any]] = Field(..., description="证据列表")


class EvidencePositionCoverage(BaseModel):
    """法律要件覆盖情况"""
    case_type: str = Field(..., description="案由类型")
    total_elements: int = Field(..., description="总要件数")
    required_elements: int = Field(..., description="必备要件数")
    covered_elements: int = Field(..., description="已覆盖要件数")
    coverage_rate: float = Field(..., ge=0, le=1, description="覆盖率")
    missing_elements: List[str] = Field(..., description="缺失要件列表")
    weak_elements: List[Dict[str, Any]] = Field(..., description="薄弱要件列表")


# ==================== 案由知识库相关模型 ====================

class LegalElement(BaseModel):
    """法律要件"""
    name: str = Field(..., description="要件名称")
    is_required: bool = Field(..., description="是否必备")
    description: str = Field(..., description="要件描述")
    keywords: List[str] = Field(..., description="关键词列表")
    evidence_types: List[str] = Field(..., description="证据类型列表")
    proof_strength_ranking: List[str] = Field(..., description="证明力排序")


class CaseTypeKnowledgeResponse(BaseModel):
    """案由知识库响应"""
    id: int
    case_type: str
    case_category: str
    legal_provisions: List[str]
    legal_elements: List[LegalElement]
    burden_of_proof: Dict[str, Any]
    typical_defenses: List[str]
    evidence_requirements: Dict[str, Any]
    created_at: datetime
    
    class Config:
        from_attributes = True


class CaseTypeIdentifyRequest(BaseModel):
    """案由识别请求"""
    case_description: str = Field(..., min_length=10, description="案件描述")
    top_k: int = Field(3, ge=1, le=10, description="返回前K个案由")


class CaseTypeIdentifyResponse(BaseModel):
    """案由识别响应"""
    case_types: List[Dict[str, Any]] = Field(..., description="案由列表")
    confidence: float = Field(..., ge=0, le=1, description="置信度")


# ==================== 标准证据目录相关模型 ====================

class EvidenceCatalogItem(BaseModel):
    """证据目录项"""
    serial_number: int = Field(..., description="序号")
    evidence_name: str = Field(..., description="证据名称")
    evidence_type: str = Field(..., description="证据类型")
    pages: int = Field(..., description="页数/份数")
    proof_purpose: str = Field(..., description="证明目的")
    source: str = Field(..., description="证据来源")
    remarks: Optional[str] = Field(None, description="备注")


class StandardEvidenceCatalogRequest(BaseModel):
    """标准证据目录生成请求"""
    case_id: str = Field(..., description="案件ID")
    case_type: str = Field(..., description="案由类型")
    court_format: str = Field("standard", description="法院格式：standard/beijing/shanghai")
    include_proof_purpose: bool = Field(True, description="是否包含证明目的")
    output_format: str = Field("docx", description="输出格式：docx/pdf")


class StandardEvidenceCatalogResponse(BaseModel):
    """标准证据目录响应"""
    catalog_id: int = Field(..., description="目录ID")
    case_id: str = Field(..., description="案件ID")
    items: List[EvidenceCatalogItem] = Field(..., description="证据目录项列表")
    total_count: int = Field(..., description="证据总数")
    file_path: Optional[str] = Field(None, description="文件路径")
    created_at: datetime = Field(..., description="创建时间")


# ==================== 证据链分析相关模型 ====================

class EvidenceRelation(BaseModel):
    """证据关系"""
    from_evidence_id: int = Field(..., description="起始证据ID")
    to_evidence_id: int = Field(..., description="目标证据ID")
    relation_type: str = Field(..., description="关系类型：temporal/causal/contradictory")
    strength: float = Field(..., ge=0, le=1, description="关系强度")
    description: Optional[str] = Field(None, description="关系描述")


class EvidenceChainBuildRequest(BaseModel):
    """证据链构建请求"""
    case_id: str = Field(..., description="案件ID")
    include_weak_relations: bool = Field(False, description="是否包含弱关系")
    min_strength: float = Field(0.5, ge=0, le=1, description="最小关系强度")


class EvidenceChainNode(BaseModel):
    """证据链节点"""
    id: str = Field(..., description="节点ID")
    evidence_id: int = Field(..., description="证据ID")
    evidence_name: str = Field(..., description="证据名称")
    evidence_type: str = Field(..., description="证据类型")
    time: Optional[str] = Field(None, description="时间")
    event: Optional[str] = Field(None, description="事件")
    strength: str = Field(..., description="证据强度：strong/medium/weak")
    position: Optional[Dict[str, float]] = Field(None, description="图谱位置")


class EvidenceChainEdge(BaseModel):
    """证据链边"""
    from_node: str = Field(..., alias="from", description="起始节点ID")
    to_node: str = Field(..., alias="to", description="目标节点ID")
    relation_type: str = Field(..., description="关系类型")
    strength: float = Field(..., description="关系强度")
    
    class Config:
        populate_by_name = True


class EvidenceChainGraph(BaseModel):
    """证据链图谱"""
    nodes: List[EvidenceChainNode] = Field(..., description="节点列表")
    edges: List[EvidenceChainEdge] = Field(..., description="边列表")


class EvidenceChainCompletenessAnalysis(BaseModel):
    """证据链完整性分析"""
    completeness_score: float = Field(..., ge=0, le=1, description="完整性评分")
    time_continuity: float = Field(..., ge=0, le=1, description="时间连续性")
    logic_consistency: float = Field(..., ge=0, le=1, description="逻辑一致性")
    weak_points: List[Dict[str, Any]] = Field(..., description="薄弱环节")
    missing_links: List[str] = Field(..., description="缺失环节")
    suggestions: List[str] = Field(..., description="补强建议")


class EvidenceChainTimelineEvent(BaseModel):
    """证据链时序事件"""
    time: datetime = Field(..., description="时间")
    event: str = Field(..., description="事件")
    evidence_id: int = Field(..., description="证据ID")
    evidence_name: str = Field(..., description="证据名称")
    participants: List[str] = Field(..., description="参与人")
    description: Optional[str] = Field(None, description="详细描述")


class EvidenceChainTimelineResponse(BaseModel):
    """证据链时序图响应"""
    case_id: str = Field(..., description="案件ID")
    events: List[EvidenceChainTimelineEvent] = Field(..., description="事件列表")
    start_time: datetime = Field(..., description="起始时间")
    end_time: datetime = Field(..., description="结束时间")
    duration_days: int = Field(..., description="持续天数")


# ==================== AI分析接口相关模型 ====================

class OCRRequest(BaseModel):
    """OCR识别请求"""
    image_path: str = Field(..., description="图片路径")
    ocr_type: str = Field("general", description="OCR类型：general/wechat")
    language: str = Field("ch", description="语言：ch/en")


class ASRRequest(BaseModel):
    """ASR转写请求"""
    audio_path: str = Field(..., description="音频路径")
    enable_speaker_separation: bool = Field(True, description="是否启用说话人分离")
    speaker_count: int = Field(2, ge=1, le=5, description="说话人数量")


class ExtractEntitiesRequest(BaseModel):
    """法律实体提取请求"""
    text: str = Field(..., min_length=1, description="文本内容")
    extract_5w1h: bool = Field(True, description="是否提取5W1H")
    extract_privacy: bool = Field(True, description="是否识别隐私信息")


class EvaluateEffectivenessRequest(BaseModel):
    """证据效力评估请求"""
    evidence_id: int = Field(..., description="证据ID")
    case_type: str = Field(..., description="案由类型")


class EvaluateEffectivenessResponse(BaseModel):
    """证据效力评估响应"""
    evidence_id: int
    evidence_type: str
    evidence_nature: str
    evidence_strength: str
    legal_validity: str
    admissibility: Dict[str, Any]
    probative_value: Dict[str, Any]
    suggestions: List[str]
