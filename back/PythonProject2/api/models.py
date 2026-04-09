"""
数据库模型定义
使用SQLAlchemy ORM定义用户、文书等数据表
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, Float, JSON, DECIMAL
from sqlalchemy.orm import relationship

# 使用database.py中定义的Base，确保所有模型在同一个registry中
from api.database import Base


class User(Base):
    """用户模型"""
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100))
    phone = Column(String(20))
    is_active = Column(Boolean, default=True)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    documents = relationship("Document", back_populates="user", lazy='dynamic')
    qa_history = relationship("QAHistory", back_populates="user", lazy='dynamic')
    feedbacks = relationship("Feedback", back_populates="user", lazy='dynamic')
    evidence_files = relationship("EvidenceFile", back_populates="user", lazy='dynamic')
    evidence_chains = relationship("EvidenceChain", back_populates="user", lazy='dynamic')
    risk_assessments = relationship("RiskAssessment", back_populates="user", lazy='dynamic')
    
    # 个人中心关系 - 暂时注释以避免循环依赖
    # 这些关系可以通过查询直接访问，不影响功能
    # consultations = relationship("Consultation", back_populates="user", lazy='dynamic')
    # user_documents = relationship("UserDocument", back_populates="user", lazy='dynamic')
    # evidence = relationship("Evidence", back_populates="user", lazy='dynamic')
    # favorites = relationship("Favorite", back_populates="user", lazy='dynamic')
    # calculations = relationship("Calculation", back_populates="user", lazy='dynamic')
    # service_requests = relationship("ServiceRequest", back_populates="user", lazy='dynamic')
    # login_devices = relationship("LoginDevice", back_populates="user", lazy='dynamic')
    # data_exports = relationship("DataExport", back_populates="user", lazy='dynamic')
    
    # 设备指纹关系
    device_fingerprints = relationship("DeviceFingerprint", back_populates="user", lazy='dynamic')
    
    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}')>"


class Document(Base):
    """文书模型"""
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    document_type = Column(String(50), nullable=False)  # 文书类型：rental_contract, divorce_agreement等
    title = Column(String(200), nullable=False)
    content = Column(Text)  # JSON格式存储文书字段数据
    file_path = Column(String(500))  # 生成的Word文件路径
    session_id = Column(String(100))  # 生成会话ID
    status = Column(String(20), default="draft")  # draft, in_progress, completed, deleted
    validity_check = Column(Text)  # JSON格式存储法律效力检查结果
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="documents")
    
    def __repr__(self):
        return f"<Document(id={self.id}, type='{self.document_type}', title='{self.title}')>"


class QAHistory(Base):
    """问答历史模型"""
    __tablename__ = "qa_history"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    relevant_laws = Column(Text)  # JSON格式存储相关法条
    session_id = Column(String(100))  # 会话ID，用于关联多轮对话
    rating = Column(Integer)  # 用户评分：1-5
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="qa_history")
    
    def __repr__(self):
        return f"<QAHistory(id={self.id}, user_id={self.user_id})>"


class Feedback(Base):
    """用户反馈模型"""
    __tablename__ = "feedbacks"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    feedback_type = Column(String(50), nullable=False)  # bug, suggestion, complaint, praise
    content = Column(Text, nullable=False)
    related_qa_id = Column(Integer, ForeignKey("qa_history.id"))  # 关联的问答记录
    related_doc_id = Column(Integer, ForeignKey("documents.id"))  # 关联的文书
    status = Column(String(20), default="pending")  # pending, processing, resolved, closed
    admin_reply = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="feedbacks")
    
    def __repr__(self):
        return f"<Feedback(id={self.id}, type='{self.feedback_type}', status='{self.status}')>"


class UploadedFile(Base):
    """上传文件模型"""
    __tablename__ = "uploaded_files"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename = Column(String(255), nullable=False)
    original_filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)  # 文件大小（字节）
    file_type = Column(String(50))  # 文件类型：pdf, docx, image等
    mime_type = Column(String(100))
    purpose = Column(String(50))  # 用途：evidence, template, other
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<UploadedFile(id={self.id}, filename='{self.filename}')>"


class LoginAttempt(Base):
    """登录尝试记录模型"""
    __tablename__ = "login_attempts"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(100), index=True, nullable=False)  # 尝试登录的用户名
    ip_address = Column(String(50), nullable=False)
    user_agent = Column(String(500))
    success = Column(Boolean, default=False)  # 是否成功
    failure_reason = Column(String(100))  # 失败原因
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    def __repr__(self):
        return f"<LoginAttempt(username='{self.username}', success={self.success})>"


class APILog(Base):
    """API调用日志模型"""
    __tablename__ = "api_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    endpoint = Column(String(200), nullable=False)
    method = Column(String(10), nullable=False)
    status_code = Column(Integer)
    response_time = Column(Float)  # 响应时间（秒）
    ip_address = Column(String(50))
    user_agent = Column(String(500))
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<APILog(id={self.id}, endpoint='{self.endpoint}', status={self.status_code})>"



# ==================== 证据链管理模型 ====================

class EvidenceFile(Base):
    """证据文件模型"""
    __tablename__ = "evidence_files"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    case_id = Column(String(50), nullable=False, index=True)  # 案件ID
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(50), nullable=False)  # image/pdf/audio/video
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=False)  # 字节
    upload_time = Column(DateTime, default=datetime.utcnow, index=True)
    status = Column(String(20), default="pending", index=True)  # pending/processing/completed/failed
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="evidence_files")
    analysis = relationship("EvidenceAnalysis", back_populates="evidence", uselist=False, cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<EvidenceFile(id={self.id}, case_id='{self.case_id}', file_name='{self.file_name}')>"


class EvidenceAnalysis(Base):
    """证据分析模型"""
    __tablename__ = "evidence_analysis"
    
    id = Column(Integer, primary_key=True, index=True)
    evidence_id = Column(Integer, ForeignKey("evidence_files.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    case_id = Column(String(50), nullable=False, index=True)
    
    # OCR/语音识别结果
    extracted_text = Column(Text)
    
    # 提取的关键信息（JSON格式）
    extracted_info = Column(JSON)  # {time, person, amount, event}
    
    # 证据类型和性质
    evidence_type = Column(String(50))  # chat/transfer/contract/recording/video
    evidence_nature = Column(String(20))  # original/indirect
    evidence_strength = Column(String(20))  # strong/medium/weak
    
    # 法律效力评估
    legal_validity = Column(Text)
    suggestions = Column(Text)
    
    # 分析时间
    analyzed_at = Column(DateTime, default=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    evidence = relationship("EvidenceFile", back_populates="analysis")
    
    def __repr__(self):
        return f"<EvidenceAnalysis(id={self.id}, evidence_id={self.evidence_id}, type='{self.evidence_type}')>"


class EvidenceChain(Base):
    """证据链模型"""
    __tablename__ = "evidence_chains"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    case_id = Column(String(50), unique=True, nullable=False)  # 案件ID（唯一）
    case_title = Column(String(255), nullable=False)
    
    # 证据链数据（JSON格式）
    chain_data = Column(JSON)  # {nodes: [], edges: []}
    
    # 完整性评估
    completeness_score = Column(DECIMAL(3, 2))  # 0.00-1.00
    weak_points = Column(Text)
    suggestions = Column(Text)
    
    # 创建和更新时间
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, index=True)
    
    # 关系
    user = relationship("User", back_populates="evidence_chains")
    
    def __repr__(self):
        return f"<EvidenceChain(id={self.id}, case_id='{self.case_id}', title='{self.case_title}')>"


class RiskAssessment(Base):
    """风险评估模型"""
    __tablename__ = "risk_assessments"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    case_id = Column(String(50), nullable=False, index=True)
    
    # 案件信息
    case_type = Column(String(50), nullable=False)  # civil/criminal/administrative
    case_category = Column(String(100))  # 具体类别（如：民间借贷）
    claim_amount = Column(DECIMAL(15, 2))  # 诉讼请求金额
    case_description = Column(Text)
    
    # 多维度评估（JSON格式）
    dimensions = Column(JSON)  # {evidence: 85, legal_basis: 90, ...}
    
    # 胜诉概率
    win_probability = Column(DECIMAL(5, 2))  # 0.00-100.00
    confidence_interval = Column(JSON)  # {min: 70, max: 85}
    
    # 赔偿金额预测
    compensation_min = Column(DECIMAL(15, 2))
    compensation_max = Column(DECIMAL(15, 2))
    compensation_likely = Column(DECIMAL(15, 2))
    
    # 影响因素
    key_factors = Column(JSON)
    risk_points = Column(Text)
    
    # 评估时间
    assessed_at = Column(DateTime, default=datetime.utcnow, index=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="risk_assessments")
    simulations = relationship("CaseSimulation", back_populates="assessment", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<RiskAssessment(id={self.id}, case_id='{self.case_id}', win_probability={self.win_probability})>"


class CaseSimulation(Base):
    """案件模拟模型"""
    __tablename__ = "case_simulations"
    
    id = Column(Integer, primary_key=True, index=True)
    assessment_id = Column(Integer, ForeignKey("risk_assessments.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    
    # 模拟场景
    scenario_name = Column(String(255))
    variables = Column(JSON)  # 调整的变量
    
    # 模拟结果
    simulated_probability = Column(DECIMAL(5, 2))
    simulated_compensation = Column(JSON)
    
    # 对比数据
    probability_change = Column(DECIMAL(5, 2))
    compensation_change = Column(DECIMAL(15, 2))
    
    # 创建时间
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # 关系
    assessment = relationship("RiskAssessment", back_populates="simulations")
    
    def __repr__(self):
        return f"<CaseSimulation(id={self.id}, scenario='{self.scenario_name}')>"


class EvidenceEvaluationReport(Base):
    """证据评估报告模型"""
    __tablename__ = "evidence_evaluation_reports"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    evidence_id = Column(String(100), nullable=False, index=True)  # 证据ID
    case_type = Column(String(50), nullable=False)  # 案由类型
    evidence_type = Column(String(50), nullable=False)  # 证据类型
    description = Column(Text)  # 证据描述
    
    # 评估结果数据（JSON格式）
    evaluation_data = Column(JSON, nullable=False)
    
    # 详细评估报告
    detailed_report = Column(Text, nullable=False)
    
    # 创建和更新时间
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f"<EvidenceEvaluationReport(id={self.id}, evidence_id='{self.evidence_id}')>"


class DeviceFingerprint(Base):
    """设备指纹模型"""
    __tablename__ = "device_fingerprints"
    
    id = Column(Integer, primary_key=True, index=True)
    device_fingerprint = Column(String(128), unique=True, index=True, nullable=False)  # SHA-256指纹
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)  # 关联用户（可为空表示游客）
    
    # 设备信息（JSON格式）
    device_info = Column(JSON)  # {user_agent, platform, screen_size, etc.}
    
    # 访问时间
    first_seen_at = Column(DateTime, default=datetime.utcnow)
    last_seen_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 状态
    is_active = Column(Boolean, default=True)
    
    # 创建和更新时间
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # 关系
    user = relationship("User", back_populates="device_fingerprints")
    
    def __repr__(self):
        return f"<DeviceFingerprint(id={self.id}, fingerprint='{self.device_fingerprint[:16]}...', user_id={self.user_id})>"
