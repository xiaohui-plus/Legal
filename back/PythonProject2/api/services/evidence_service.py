"""
证据清单管理服务
"""

import uuid
import os
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_
from api.models.personal_center import Evidence
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


class EvidenceService:
    """证据清单服务"""
    
    @staticmethod
    def _derive_encryption_key(user_id: int, salt: bytes) -> bytes:
        """派生加密密钥"""
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = kdf.derive(f"evidence_key_{user_id}".encode())
        return key
    
    @staticmethod
    def _encrypt_file(file_content: bytes, user_id: int) -> tuple:
        """加密文件"""
        # 生成盐值
        salt = os.urandom(16)
        
        # 派生密钥
        key = EvidenceService._derive_encryption_key(user_id, salt)
        
        # 加密
        aesgcm = AESGCM(key)
        nonce = os.urandom(12)
        encrypted_content = aesgcm.encrypt(nonce, file_content, None)
        
        return encrypted_content, nonce.hex(), salt.hex()
    
    @staticmethod
    def _decrypt_file(encrypted_content: bytes, nonce_hex: str, salt_hex: str, user_id: int) -> bytes:
        """解密文件"""
        # 恢复盐值和nonce
        salt = bytes.fromhex(salt_hex)
        nonce = bytes.fromhex(nonce_hex)
        
        # 派生密钥
        key = EvidenceService._derive_encryption_key(user_id, salt)
        
        # 解密
        aesgcm = AESGCM(key)
        decrypted_content = aesgcm.decrypt(nonce, encrypted_content, None)
        
        return decrypted_content
    
    @staticmethod
    async def upload_evidence(
        db: Session,
        user_id: Optional[int],
        file: "UploadFile",  # 接收UploadFile对象
        case_id: Optional[str] = None,
        case_name: Optional[str] = None,
        tags: Optional[str] = None,
        notes: Optional[str] = None,
        folder_id: Optional[str] = None,
        device_fingerprint: Optional[str] = None,
        is_guest: bool = False
    ) -> Evidence:
        """
        上传证据
        
        Args:
            db: 数据库会话
            user_id: 用户ID（游客模式下为None）
            file: 上传的文件对象
            case_id: 案件ID
            case_name: 案件名称
            tags: 标签（逗号分隔的字符串）
            notes: 备注
            folder_id: 文件夹ID
            device_fingerprint: 设备指纹（游客模式使用）
            is_guest: 是否为游客模式
            
        Returns:
            证据记录
        """
        # 读取文件内容
        file_content = await file.read()
        
        # 确保file_content是bytes类型
        if not isinstance(file_content, bytes):
            raise TypeError(f"file_content must be bytes, got {type(file_content)}")
        
        # 生成文件路径
        upload_dir = "uploads/evidence"
        os.makedirs(upload_dir, exist_ok=True)
        file_path = os.path.join(upload_dir, f"{uuid.uuid4()}_{file.filename}")
        
        # 保存原始文件
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        # 加密文件 - 游客模式使用默认user_id=1
        encrypted_content, nonce, salt = EvidenceService._encrypt_file(file_content, user_id or 1)
        
        # 保存加密文件
        encrypted_path = file_path + ".enc"
        with open(encrypted_path, 'wb') as f:
            f.write(encrypted_content)
        
        # 解析标签
        tags_list = [t.strip() for t in tags.split(',')] if tags else []
        
        # 创建证据记录
        evidence = Evidence(
            id=str(uuid.uuid4()),
            user_id=user_id,
            case_id=case_id,
            case_name=case_name,
            file_name=file.filename,
            file_type=file.content_type or "application/octet-stream",
            file_size=len(file_content),
            file_path=encrypted_path,
            encrypted_key=salt,  # 存储盐值
            encryption_nonce=nonce,
            folder_id=folder_id,
            tags=tags_list,
            notes=notes,
            device_fingerprint=device_fingerprint
        )
        
        db.add(evidence)
        db.commit()
        db.refresh(evidence)
        
        return evidence
    
    @staticmethod
    def get_evidence_list(
        db: Session,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        case_id: Optional[str] = None,
        tags: Optional[str] = None,  # 改为字符串类型
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取证据列表
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            page: 页码
            page_size: 每页数量
            case_id: 案件ID筛选
            tags: 标签筛选（逗号分隔的字符串）
            keyword: 搜索关键词
            
        Returns:
            分页结果
        """
        try:
            # 构建查询
            query = db.query(Evidence).filter(
                Evidence.user_id == user_id
            )
            
            # 案件筛选
            if case_id:
                query = query.filter(Evidence.case_id == case_id)
            
            # 标签筛选（JSON数组查询）
            if tags:
                # 将字符串转换为列表
                tags_list = [t.strip() for t in tags.split(',') if t.strip()]
                for tag in tags_list:
                    query = query.filter(Evidence.tags.contains([tag]))
            
            # 关键词搜索
            if keyword:
                query = query.filter(
                    or_(
                        Evidence.file_name.like(f"%{keyword}%"),
                        Evidence.case_name.like(f"%{keyword}%"),
                        Evidence.notes.like(f"%{keyword}%")
                    )
                )
            
            # 总数
            total = query.count()
            
            # 分页
            evidence_list = query.order_by(desc(Evidence.uploaded_at))\
                .offset((page - 1) * page_size)\
                .limit(page_size)\
                .all()
            
            # 计算总页数
            total_pages = (total + page_size - 1) // page_size
            
            return {
                "list": evidence_list,
                "total": total,
                "page": page,
                "pageSize": page_size,
                "totalPages": total_pages
            }
        except Exception as e:
            # 记录错误并返回空结果
            print(f"获取证据列表失败: {e}")
            import traceback
            traceback.print_exc()
            return {
                "list": [],
                "total": 0,
                "page": page,
                "pageSize": page_size,
                "totalPages": 0
            }
    
    @staticmethod
    def get_evidence_detail(
        db: Session,
        evidence_id: str,
        user_id: int
    ) -> Optional[Evidence]:
        """
        获取证据详情
        
        Args:
            db: 数据库会话
            evidence_id: 证据ID
            user_id: 用户ID
            
        Returns:
            证据详情
        """
        evidence = db.query(Evidence).filter(
            Evidence.id == evidence_id,
            Evidence.user_id == user_id
        ).first()
        
        return evidence
    
    @staticmethod
    def update_evidence(
        db: Session,
        evidence_id: str,
        user_id: int,
        case_id: Optional[str] = None,
        case_name: Optional[str] = None,
        tags: Optional[List[str]] = None,
        notes: Optional[str] = None
    ) -> Optional[Evidence]:
        """
        更新证据元数据
        
        Args:
            db: 数据库会话
            evidence_id: 证据ID
            user_id: 用户ID
            case_id: 案件ID
            case_name: 案件名称
            tags: 标签
            notes: 备注
            
        Returns:
            更新后的证据记录
        """
        evidence = db.query(Evidence).filter(
            Evidence.id == evidence_id,
            Evidence.user_id == user_id
        ).first()
        
        if not evidence:
            return None
        
        # 更新字段
        if case_id is not None:
            evidence.case_id = case_id
        if case_name is not None:
            evidence.case_name = case_name
        if tags is not None:
            evidence.tags = tags
        if notes is not None:
            evidence.notes = notes
        
        db.commit()
        db.refresh(evidence)
        
        return evidence
    
    @staticmethod
    def delete_evidence(
        db: Session,
        evidence_id: str,
        user_id: int
    ) -> bool:
        """
        删除证据
        
        Args:
            db: 数据库会话
            evidence_id: 证据ID
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        evidence = db.query(Evidence).filter(
            Evidence.id == evidence_id,
            Evidence.user_id == user_id
        ).first()
        
        if not evidence:
            return False
        
        # 删除加密文件
        if os.path.exists(evidence.file_path):
            os.remove(evidence.file_path)
        
        # 删除记录
        db.delete(evidence)
        db.commit()
        
        return True
    
    @staticmethod
    def download_evidence(
        db: Session,
        evidence_id: str,
        user_id: Optional[int] = None,
        device_fingerprint: Optional[str] = None
    ) -> Optional[tuple]:
        """
        下载证据（解密）
        
        Args:
            db: 数据库会话
            evidence_id: 证据ID
            user_id: 用户ID（登录用户使用）
            device_fingerprint: 设备指纹（游客模式使用）
            
        Returns:
            (文件内容, 文件名, 文件类型)
        """
        # 根据参数类型选择查询方式
        if user_id is not None:
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.user_id == user_id
            ).first()
        elif device_fingerprint is not None:
            evidence = db.query(Evidence).filter(
                Evidence.id == evidence_id,
                Evidence.device_fingerprint == device_fingerprint
            ).first()
        else:
            return None
        
        if not evidence:
            return None
        
        # 读取加密文件
        if not os.path.exists(evidence.file_path):
            return None
        
        with open(evidence.file_path, 'rb') as f:
            encrypted_content = f.read()
        
        # 解密 - 使用evidence.user_id或默认值1
        try:
            decrypted_content = EvidenceService._decrypt_file(
                encrypted_content,
                evidence.encryption_nonce,
                evidence.encrypted_key,
                evidence.user_id or 1
            )
            
            return decrypted_content, evidence.file_name, evidence.file_type
        except Exception as e:
            print(f"解密失败: {e}")
            return None
