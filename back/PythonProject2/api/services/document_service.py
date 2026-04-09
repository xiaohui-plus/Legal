"""
文书合同库管理服务
"""

import uuid
import os
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc
from api.models.personal_center import UserDocument, UserDocumentVersion
from config_loader import get_config


class DocumentService:
    """文书合同库服务"""
    
    @staticmethod
    def get_documents(
        db: Session,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        doc_type: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取文书列表
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            page: 页码
            page_size: 每页数量
            doc_type: 文书类型筛选
            keyword: 搜索关键词
            
        Returns:
            分页结果
        """
        # 构建查询
        query = db.query(UserDocument).filter(
            UserDocument.user_id == user_id
        )
        
        # 类型筛选
        if doc_type:
            query = query.filter(UserDocument.type == doc_type)
        
        # 关键词搜索
        if keyword:
            query = query.filter(UserDocument.title.like(f"%{keyword}%"))
        
        # 总数
        total = query.count()
        
        # 分页
        documents = query.order_by(desc(UserDocument.updated_at))\
            .offset((page - 1) * page_size)\
            .limit(page_size)\
            .all()
        
        # 计算总页数
        total_pages = (total + page_size - 1) // page_size
        
        return {
            "list": documents,
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": total_pages
        }
    
    @staticmethod
    def get_document_detail(
        db: Session,
        document_id: str,
        user_id: int
    ) -> Optional[UserDocument]:
        """
        获取文书详情
        
        Args:
            db: 数据库会话
            document_id: 文书ID
            user_id: 用户ID
            
        Returns:
            文书详情
        """
        document = db.query(UserDocument).filter(
            UserDocument.id == document_id,
            UserDocument.user_id == user_id
        ).first()
        
        return document
    
    @staticmethod
    def get_download_url(
        db: Session,
        document_id: str,
        user_id: int,
        version_id: Optional[str] = None
    ) -> Optional[str]:
        """
        获取文书下载URL
        
        Args:
            db: 数据库会话
            document_id: 文书ID
            user_id: 用户ID
            version_id: 版本ID（可选，默认最新版本）
            
        Returns:
            下载URL
        """
        # 验证权限
        document = db.query(UserDocument).filter(
            UserDocument.id == document_id,
            UserDocument.user_id == user_id
        ).first()
        
        if not document:
            return None
        
        # 获取版本
        if version_id:
            version = db.query(UserDocumentVersion).filter(
                UserDocumentVersion.id == version_id,
                UserDocumentVersion.document_id == document_id
            ).first()
        else:
            # 获取最新版本
            version = db.query(UserDocumentVersion).filter(
                UserDocumentVersion.document_id == document_id
            ).order_by(desc(UserDocumentVersion.version_number)).first()
        
        if not version:
            return None
        
        # 生成下载URL
        config = get_config()
        base_url = config.get('api', {}).get('base_url', 'http://localhost:8001')
        download_url = f"{base_url}/api/user/documents/{document_id}/download?version_id={version.id}"
        
        return download_url
    
    @staticmethod
    def create_document(
        db: Session,
        user_id: int,
        title: str,
        doc_type: str,
        file_path: str,
        file_size: int,
        file_format: str
    ) -> UserDocument:
        """
        创建文书记录
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            title: 标题
            doc_type: 文书类型
            file_path: 文件路径
            file_size: 文件大小
            file_format: 文件格式
            
        Returns:
            文书记录
        """
        # 创建文书
        document = UserDocument(
            id=str(uuid.uuid4()),
            user_id=user_id,
            title=title,
            type=doc_type,
            current_version=1,
            file_size=file_size
        )
        
        db.add(document)
        db.flush()
        
        # 创建第一个版本
        version = UserDocumentVersion(
            id=str(uuid.uuid4()),
            document_id=document.id,
            version_number=1,
            file_path=file_path,
            file_size=file_size,
            file_format=file_format
        )
        
        db.add(version)
        db.commit()
        db.refresh(document)
        
        return document
    
    @staticmethod
    def upload_new_version(
        db: Session,
        document_id: str,
        user_id: int,
        file_path: str,
        file_size: int,
        file_format: str,
        notes: Optional[str] = None
    ) -> Optional[UserDocumentVersion]:
        """
        上传新版本
        
        Args:
            db: 数据库会话
            document_id: 文书ID
            user_id: 用户ID
            file_path: 文件路径
            file_size: 文件大小
            file_format: 文件格式
            notes: 版本说明
            
        Returns:
            新版本记录
        """
        # 验证权限
        document = db.query(UserDocument).filter(
            UserDocument.id == document_id,
            UserDocument.user_id == user_id
        ).first()
        
        if not document:
            return None
        
        # 创建新版本
        new_version_number = document.current_version + 1
        
        version = UserDocumentVersion(
            id=str(uuid.uuid4()),
            document_id=document_id,
            version_number=new_version_number,
            file_path=file_path,
            file_size=file_size,
            file_format=file_format,
            notes=notes
        )
        
        db.add(version)
        
        # 更新文书
        document.current_version = new_version_number
        document.file_size = file_size
        document.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(version)
        
        return version
    
    @staticmethod
    def compare_versions(
        db: Session,
        document_id: str,
        user_id: int,
        version1_id: str,
        version2_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        对比两个版本
        
        Args:
            db: 数据库会话
            document_id: 文书ID
            user_id: 用户ID
            version1_id: 版本1 ID
            version2_id: 版本2 ID
            
        Returns:
            对比结果
        """
        # 验证权限
        document = db.query(UserDocument).filter(
            UserDocument.id == document_id,
            UserDocument.user_id == user_id
        ).first()
        
        if not document:
            return None
        
        # 获取两个版本
        version1 = db.query(UserDocumentVersion).filter(
            UserDocumentVersion.id == version1_id,
            UserDocumentVersion.document_id == document_id
        ).first()
        
        version2 = db.query(UserDocumentVersion).filter(
            UserDocumentVersion.id == version2_id,
            UserDocumentVersion.document_id == document_id
        ).first()
        
        if not version1 or not version2:
            return None
        
        # 简单对比（实际应该使用diff库）
        return {
            "version1": {
                "id": version1.id,
                "versionNumber": version1.version_number,
                "fileSize": version1.file_size,
                "createdAt": version1.created_at
            },
            "version2": {
                "id": version2.id,
                "versionNumber": version2.version_number,
                "fileSize": version2.file_size,
                "createdAt": version2.created_at
            },
            "differences": {
                "sizeChange": version2.file_size - version1.file_size,
                "timeGap": (version2.created_at - version1.created_at).total_seconds()
            }
        }
    
    @staticmethod
    def delete_document(
        db: Session,
        document_id: str,
        user_id: int
    ) -> bool:
        """
        删除文书
        
        Args:
            db: 数据库会话
            document_id: 文书ID
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        document = db.query(UserDocument).filter(
            UserDocument.id == document_id,
            UserDocument.user_id == user_id
        ).first()
        
        if not document:
            return False
        
        # 删除文件（可选）
        # TODO: 删除实际文件
        
        # 级联删除会自动删除所有版本
        db.delete(document)
        db.commit()
        
        return True
