"""
个人中心数据模型
"""

from sqlalchemy import Column, Integer, String, Text, Boolean, TIMESTAMP, BigInteger, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from api.database import Base

# 延迟导入User以避免循环依赖
# 在定义关系时使用字符串 "User" 而不是直接引用类
# SQLAlchemy会在运行时解析这个字符串

class Consultation(Base):
    """咨询记录模型"""
    __tablename__ = "consultations"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    category = Column(String(100), nullable=False)
    title = Column(String(255))
    message_count = Column(Integer, default=0)
    is_encrypted = Column(Boolean, default=False)
    is_hidden = Column(Boolean, default=False)
    burn_after_reading = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 关系
    messages = relationship("Message", back_populates="consultation", cascade="all, delete-orphan")
    user = relationship("User")  # 单向关系，不使用back_populates


class Message(Base):
    """消息模型"""
    __tablename__ = "messages"
    
    id = Column(String(36), primary_key=True)
    consultation_id = Column(String(36), ForeignKey("consultations.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(20), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    has_feedback = Column(Boolean, default=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    # 关系
    consultation = relationship("Consultation", back_populates="messages")


class UserDocument(Base):
    """文书模型（个人中心）"""
    __tablename__ = "user_documents"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    type = Column(String(100), nullable=False)
    current_version = Column(Integer, default=1)
    file_size = Column(BigInteger)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 关系
    versions = relationship("UserDocumentVersion", back_populates="document", cascade="all, delete-orphan")
    user = relationship("User")  # 单向关系


class UserDocumentVersion(Base):
    """文书版本模型（个人中心）"""
    __tablename__ = "user_document_versions"
    
    id = Column(String(36), primary_key=True)
    document_id = Column(String(36), ForeignKey("user_documents.id", ondelete="CASCADE"), nullable=False)
    version_number = Column(Integer, nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(BigInteger, nullable=False)
    file_format = Column(String(20), nullable=False)
    notes = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    # 关系
    document = relationship("UserDocument", back_populates="versions")


class Evidence(Base):
    """证据模型"""
    __tablename__ = "evidence"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    case_id = Column(String(100))
    case_name = Column(String(255))
    file_name = Column(String(255), nullable=False)
    file_type = Column(String(100), nullable=False)  # 增加到100以容纳长MIME类型
    file_size = Column(BigInteger, nullable=False)
    file_path = Column(String(500), nullable=False)
    encrypted_key = Column(Text, nullable=False)
    encryption_nonce = Column(String(255), nullable=False)
    folder_id = Column(String(36), ForeignKey("evidence_folders.id", ondelete="SET NULL"))  # 文件夹ID
    tags = Column(JSON)
    notes = Column(Text)
    thumbnail_url = Column(String(500))
    ocr_status = Column(String(20), default="uploaded", nullable=True)  # OCR识别状态: uploaded, processing, completed, failed
    uploaded_at = Column(TIMESTAMP, server_default=func.now())
    device_fingerprint = Column(String(128), nullable=True, index=True)  # 设备指纹（游客模式使用）
    
    # 关系
    user = relationship("User")  # 单向关系
    folder = relationship("EvidenceFolder", back_populates="evidence_list")  # 文件夹关系


class EvidenceFolder(Base):
    """证据文件夹模型"""
    __tablename__ = "evidence_folders"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    icon = Column(String(10), default="📁")
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 关系
    user = relationship("User")
    evidence_list = relationship("Evidence", back_populates="folder", cascade="all")


class DownloadTask(Base):
    """下载任务模型"""
    __tablename__ = "download_tasks"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    task_type = Column(String(20), nullable=False)  # batch, folder
    status = Column(String(20), default="pending")  # pending, processing, completed, failed, expired
    progress = Column(Integer, default=0)
    total_count = Column(Integer, default=0)
    completed_count = Column(Integer, default=0)
    file_path = Column(String(500))
    expires_at = Column(TIMESTAMP)
    created_at = Column(TIMESTAMP, server_default=func.now())
    completed_at = Column(TIMESTAMP)
    
    # 关系
    user = relationship("User")


class Favorite(Base):
    """收藏模型"""
    __tablename__ = "favorites"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    type = Column(String(50), nullable=False)  # law, case, interpretation
    content_id = Column(String(255))
    title = Column(String(500), nullable=False)
    content = Column(Text, nullable=False)
    url = Column(String(500))
    notes = Column(Text)
    tags = Column(JSON)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    
    # 关系
    user = relationship("User")  # 单向关系


class Calculation(Base):
    """计算历史模型"""
    __tablename__ = "calculations"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    tool_type = Column(String(100), nullable=False)
    tool_name = Column(String(100), nullable=False)
    input_data = Column(JSON, nullable=False)
    result_data = Column(JSON, nullable=False)
    created_at = Column(TIMESTAMP, server_default=func.now())
    
    # 关系
    user = relationship("User")  # 单向关系


class ServiceRequest(Base):
    """人工服务请求模型"""
    __tablename__ = "service_requests"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    consultation_id = Column(String(36), ForeignKey("consultations.id", ondelete="SET NULL"))
    urgency = Column(String(20), nullable=False)  # normal, urgent
    description = Column(Text, nullable=False)
    status = Column(String(50), nullable=False, default="pending")
    lawyer_name = Column(String(100))
    lawyer_phone = Column(String(20))
    lawyer_firm = Column(String(200))
    summary = Column(Text)
    progress = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.now())
    updated_at = Column(TIMESTAMP, server_default=func.now(), onupdate=func.now())
    completed_at = Column(TIMESTAMP)
    
    # 关系
    user = relationship("User")  # 单向关系


class UserFeedback(Base):
    """反馈模型（个人中心）"""
    __tablename__ = "feedback"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    message_id = Column(String(36), ForeignKey("messages.id", ondelete="SET NULL"))
    error_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=False)
    status = Column(String(50), default="pending")
    admin_response = Column(Text)
    created_at = Column(TIMESTAMP, server_default=func.now())
    resolved_at = Column(TIMESTAMP)
    
    # 关系
    user = relationship("User")  # 单向关系


class LoginDevice(Base):
    """登录设备模型"""
    __tablename__ = "login_devices"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    device_name = Column(String(255), nullable=False)
    device_type = Column(String(50), nullable=False)  # desktop, mobile, tablet
    browser = Column(String(100))
    os = Column(String(100))
    ip_address = Column(String(45))
    location = Column(String(100))
    last_active_at = Column(TIMESTAMP, server_default=func.now())
    created_at = Column(TIMESTAMP, server_default=func.now())
    is_current = Column(Boolean, default=False)
    
    # 关系
    user = relationship("User")  # 单向关系


class DataExport(Base):
    """数据导出模型"""
    __tablename__ = "data_exports"
    
    id = Column(String(36), primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(50), nullable=False, default="processing")
    file_path = Column(String(500))
    file_size = Column(BigInteger)
    expires_at = Column(TIMESTAMP)
    created_at = Column(TIMESTAMP, server_default=func.now())
    completed_at = Column(TIMESTAMP)
    
    # 关系
    user = relationship("User")  # 单向关系
