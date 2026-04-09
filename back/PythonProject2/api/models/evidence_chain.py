"""
证据链闭环管理系统 - SQLAlchemy ORM模型
定义数据库表结构
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, Float, JSON, DECIMAL, Index
from sqlalchemy.orm import relationship

# 使用database.py中定义的Base
from api.database import Base


class EvidencePosition(Base):
    """证据位表 - 记录证据在法律要件体系中的位置"""
    __tablename__ = "evidence_positions"
    
    id = Column(Integer, primary_key=True, index=True)
    evidence_id = Column(Integer, ForeignKey("evidence_files.id", ondelete="CASCADE"), nullable=False, index=True)
    case_id = Column(String(50), nullable=False, index=True)
    case_type = Column(String(100), nullable=False, index=True)  # 案由类型
    
    # 法律要件信息
    legal_element = Column(String(100), nullable=False, index=True)  # 法律要件名称
    proof_strength = Column(DECIMAL(3, 2), nullable=False)  # 证明强度 0.00-1.00
    is_required = Column(Boolean, default=True)  # 是否必备要件
    legal_basis = Column(Text)  # 法律依据
    description = Column(Text)  # 证明内容描述
    
    # 自动标注信息
    auto_annotated = Column(Boolean, default=False)  # 是否自动标注
    annotation_confidence = Column(DECIMAL(3, 2))  # 标注置信度
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 索引
    __table_args__ = (
        Index('idx_case_element', 'case_id', 'legal_element'),
        Index('idx_evidence_case', 'evidence_id', 'case_id'),
    )
    
    def __repr__(self):
        return f"<EvidencePosition(id={self.id}, case_id='{self.case_id}', legal_element='{self.legal_element}')>"


class CaseTypeKnowledge(Base):
    """案由知识库表 - 存储各类案由的法律要件和证据要求"""
    __tablename__ = "case_type_knowledge"
    
    id = Column(Integer, primary_key=True, index=True)
    case_type = Column(String(100), unique=True, nullable=False, index=True)  # 案由类型（唯一）
    case_category = Column(String(200), nullable=False)  # 案由分类路径
    
    # 法律依据
    legal_provisions = Column(JSON, nullable=False)  # 法律条文列表
    
    # 法律要件
    legal_elements = Column(JSON, nullable=False)  # 法律要件列表（结构化）
    
    # 举证责任
    burden_of_proof = Column(JSON)  # 举证责任分配
    
    # 典型抗辩
    typical_defenses = Column(JSON)  # 典型抗辩理由列表
    
    # 证据要求
    evidence_requirements = Column(JSON)  # 证据要求（按要件分类）
    
    # 元数据
    version = Column(String(20), default="1.0")  # 知识库版本
    source = Column(String(200))  # 数据来源
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<CaseTypeKnowledge(id={self.id}, case_type='{self.case_type}')>"


class StandardEvidenceCatalog(Base):
    """标准证据目录表 - 存储生成的证据目录"""
    __tablename__ = "standard_evidence_catalog"
    
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(50), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    case_type = Column(String(100), nullable=False)
    
    # 目录内容
    catalog_data = Column(JSON, nullable=False)  # 证据目录项列表
    total_count = Column(Integer, nullable=False)  # 证据总数
    
    # 格式设置
    court_format = Column(String(50), default="standard")  # 法院格式
    include_proof_purpose = Column(Boolean, default=True)  # 是否包含证明目的
    output_format = Column(String(10), default="docx")  # 输出格式
    
    # 文件信息
    file_path = Column(String(500))  # 生成的文件路径
    file_size = Column(Integer)  # 文件大小（字节）
    
    # 状态
    status = Column(String(20), default="draft")  # draft/generated/downloaded
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 索引
    __table_args__ = (
        Index('idx_user_case', 'user_id', 'case_id'),
    )
    
    def __repr__(self):
        return f"<StandardEvidenceCatalog(id={self.id}, case_id='{self.case_id}', total_count={self.total_count})>"


class LegalEntity(Base):
    """法律实体表 - 存储从证据中提取的法律实体（5W1H）"""
    __tablename__ = "legal_entities"
    
    id = Column(Integer, primary_key=True, index=True)
    evidence_id = Column(Integer, ForeignKey("evidence_files.id", ondelete="CASCADE"), nullable=False, index=True)
    case_id = Column(String(50), nullable=False, index=True)
    
    # 实体类型
    entity_type = Column(String(20), nullable=False, index=True)  # who/what/when/where/why/how
    
    # 实体内容（JSON格式，根据类型不同结构不同）
    entity_data = Column(JSON, nullable=False)
    
    # 提取信息
    original_text = Column(Text)  # 原始文本
    normalized_value = Column(String(500))  # 标准化值（用于查询）
    confidence = Column(DECIMAL(3, 2))  # 置信度
    
    # 位置信息
    mentions = Column(JSON)  # 出现位置列表
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 索引
    __table_args__ = (
        Index('idx_case_entity_type', 'case_id', 'entity_type'),
        Index('idx_evidence_entity', 'evidence_id', 'entity_type'),
    )
    
    def __repr__(self):
        return f"<LegalEntity(id={self.id}, entity_type='{self.entity_type}', case_id='{self.case_id}')>"


class EvidenceRelation(Base):
    """证据关系表 - 存储证据之间的关系"""
    __tablename__ = "evidence_relations"
    
    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(50), nullable=False, index=True)
    
    # 关系两端
    from_evidence_id = Column(Integer, ForeignKey("evidence_files.id", ondelete="CASCADE"), nullable=False, index=True)
    to_evidence_id = Column(Integer, ForeignKey("evidence_files.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # 关系类型
    relation_type = Column(String(50), nullable=False, index=True)  # temporal/causal/contradictory/supportive
    
    # 关系强度
    strength = Column(DECIMAL(3, 2), nullable=False)  # 0.00-1.00
    
    # 关系描述
    description = Column(Text)
    
    # 自动识别信息
    auto_detected = Column(Boolean, default=False)
    detection_confidence = Column(DECIMAL(3, 2))
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 索引
    __table_args__ = (
        Index('idx_case_relation', 'case_id', 'relation_type'),
        Index('idx_from_to', 'from_evidence_id', 'to_evidence_id'),
    )
    
    def __repr__(self):
        return f"<EvidenceRelation(id={self.id}, type='{self.relation_type}', from={self.from_evidence_id}, to={self.to_evidence_id})>"


class WeChatOCRCache(Base):
    """微信OCR缓存表 - 缓存微信截图识别结果"""
    __tablename__ = "wechat_ocr_cache"
    
    id = Column(Integer, primary_key=True, index=True)
    evidence_id = Column(Integer, ForeignKey("evidence_files.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    
    # 识别结果
    chat_type = Column(String(20))  # personal/group
    participants = Column(JSON)  # 参与者列表
    messages = Column(JSON)  # 消息列表
    extracted_info = Column(JSON)  # 提取的关键信息
    confidence = Column(DECIMAL(3, 2))
    
    # 缓存信息
    cache_hit_count = Column(Integer, default=0)  # 缓存命中次数
    last_accessed = Column(DateTime, default=datetime.utcnow)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<WeChatOCRCache(id={self.id}, evidence_id={self.evidence_id})>"


class ASRCache(Base):
    """ASR缓存表 - 缓存语音转写结果"""
    __tablename__ = "asr_cache"
    
    id = Column(Integer, primary_key=True, index=True)
    evidence_id = Column(Integer, ForeignKey("evidence_files.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    
    # 识别结果
    duration = Column(Float)  # 音频时长（秒）
    speakers = Column(JSON)  # 说话人列表
    transcript = Column(JSON)  # 转写文本（带时间戳）
    keywords = Column(JSON)  # 关键词列表
    confidence = Column(DECIMAL(3, 2))
    
    # 处理信息
    processing_time = Column(Float)  # 处理时长（秒）
    asr_provider = Column(String(50))  # ASR服务提供商
    
    # 缓存信息
    cache_hit_count = Column(Integer, default=0)
    last_accessed = Column(DateTime, default=datetime.utcnow)
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<ASRCache(id={self.id}, evidence_id={self.evidence_id})>"


class PrivacyMaskLog(Base):
    """隐私脱敏日志表 - 记录脱敏操作"""
    __tablename__ = "privacy_mask_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    evidence_id = Column(Integer, ForeignKey("evidence_files.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # 脱敏信息
    masked_items = Column(JSON)  # 脱敏项列表
    mask_count = Column(Integer)  # 脱敏数量
    
    # 操作信息
    operation_type = Column(String(20))  # auto/manual
    
    # 时间戳
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # 索引
    __table_args__ = (
        Index('idx_evidence_user', 'evidence_id', 'user_id'),
    )
    
    def __repr__(self):
        return f"<PrivacyMaskLog(id={self.id}, evidence_id={self.evidence_id}, mask_count={self.mask_count})>"
