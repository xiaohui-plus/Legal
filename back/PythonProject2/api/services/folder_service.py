"""
证据文件夹管理服务
"""

import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import func
from api.models.personal_center import EvidenceFolder, Evidence


class FolderService:
    """文件夹服务"""
    
    @staticmethod
    def create_folder(
        db: Session,
        user_id: int,
        name: str,
        icon: str = "📁"
    ) -> EvidenceFolder:
        """创建文件夹"""
        folder = EvidenceFolder(
            id=str(uuid.uuid4()),
            user_id=user_id,
            name=name,
            icon=icon
        )
        db.add(folder)
        db.commit()
        db.refresh(folder)
        return folder
    
    @staticmethod
    def get_folders(
        db: Session,
        user_id: int
    ) -> List[Dict[str, Any]]:
        """获取文件夹列表（含证据数量）"""
        folders = db.query(
            EvidenceFolder,
            func.count(Evidence.id).label('count')
        ).outerjoin(
            Evidence,
            (Evidence.folder_id == EvidenceFolder.id) & (Evidence.user_id == user_id)
        ).filter(
            EvidenceFolder.user_id == user_id
        ).group_by(
            EvidenceFolder.id
        ).all()
        
        return [
            {
                "id": folder.id,
                "name": folder.name,
                "icon": folder.icon,
                "count": count,
                "created_at": folder.created_at.isoformat(),
                "updated_at": folder.updated_at.isoformat()
            }
            for folder, count in folders
        ]
    
    @staticmethod
    def get_folder_detail(
        db: Session,
        folder_id: str,
        user_id: int
    ) -> Optional[Dict[str, Any]]:
        """获取文件夹详情"""
        folder = db.query(EvidenceFolder).filter(
            EvidenceFolder.id == folder_id,
            EvidenceFolder.user_id == user_id
        ).first()
        
        if not folder:
            return None
        
        # 获取文件夹中的证据
        evidence_list = db.query(Evidence).filter(
            Evidence.folder_id == folder_id,
            Evidence.user_id == user_id
        ).all()
        
        return {
            "folder": {
                "id": folder.id,
                "name": folder.name,
                "icon": folder.icon,
                "count": len(evidence_list),
                "created_at": folder.created_at.isoformat(),
                "updated_at": folder.updated_at.isoformat()
            },
            "evidence_list": evidence_list
        }
    
    @staticmethod
    def update_folder(
        db: Session,
        folder_id: str,
        user_id: int,
        name: Optional[str] = None,
        icon: Optional[str] = None
    ) -> Optional[EvidenceFolder]:
        """更新文件夹"""
        folder = db.query(EvidenceFolder).filter(
            EvidenceFolder.id == folder_id,
            EvidenceFolder.user_id == user_id
        ).first()
        
        if not folder:
            return None
        
        if name is not None:
            folder.name = name
        if icon is not None:
            folder.icon = icon
        
        db.commit()
        db.refresh(folder)
        return folder
    
    @staticmethod
    def delete_folder(
        db: Session,
        folder_id: str,
        user_id: int
    ) -> Optional[int]:
        """删除文件夹（证据移至未分类）"""
        folder = db.query(EvidenceFolder).filter(
            EvidenceFolder.id == folder_id,
            EvidenceFolder.user_id == user_id
        ).first()
        
        if not folder:
            return None
        
        # 将文件夹中的证据移至未分类
        moved_count = db.query(Evidence).filter(
            Evidence.folder_id == folder_id,
            Evidence.user_id == user_id
        ).update({"folder_id": None})
        
        # 删除文件夹
        db.delete(folder)
        db.commit()
        
        return moved_count
