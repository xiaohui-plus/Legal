"""
批量操作服务
"""

import uuid
import os
import zipfile
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from api.models.personal_center import Evidence, DownloadTask
from api.services.evidence_service import EvidenceService


class BatchService:
    """批量操作服务"""
    
    @staticmethod
    def batch_move(
        db: Session,
        evidence_ids: List[str],
        user_id: int,
        target_folder_id: Optional[str]
    ) -> int:
        """批量移动证据到文件夹"""
        moved_count = db.query(Evidence).filter(
            Evidence.id.in_(evidence_ids),
            Evidence.user_id == user_id
        ).update(
            {"folder_id": target_folder_id},
            synchronize_session=False
        )
        
        db.commit()
        return moved_count
    
    @staticmethod
    def batch_delete(
        db: Session,
        evidence_ids: List[str],
        user_id: int
    ) -> Dict[str, Any]:
        """批量删除证据"""
        deleted_ids = []
        failed_ids = []
        
        for evidence_id in evidence_ids:
            try:
                success = EvidenceService.delete_evidence(db, evidence_id, user_id)
                if success:
                    deleted_ids.append(evidence_id)
                else:
                    failed_ids.append(evidence_id)
            except Exception:
                failed_ids.append(evidence_id)
        
        return {
            "deleted_count": len(deleted_ids),
            "failed_count": len(failed_ids),
            "deleted_ids": deleted_ids,
            "failed_ids": failed_ids
        }
    
    @staticmethod
    async def create_zip_task(
        db: Session,
        user_id: int,
        evidence_ids: List[str],
        task_type: str = "batch"
    ) -> DownloadTask:
        """创建打包任务"""
        task = DownloadTask(
            id=str(uuid.uuid4()),
            user_id=user_id,
            task_type=task_type,
            status="pending",
            total_count=len(evidence_ids),
            expires_at=datetime.now() + timedelta(hours=24)
        )
        
        db.add(task)
        db.commit()
        db.refresh(task)
        
        # 异步处理打包任务
        # TODO: 使用Celery或后台任务队列
        
        return task
    
    @staticmethod
    async def create_zip_file(
        db: Session,
        task_id: str,
        evidence_ids: List[str],
        user_id: int
    ) -> str:
        """创建ZIP文件"""
        # 创建临时目录
        temp_dir = f"temp/downloads/{task_id}"
        os.makedirs(temp_dir, exist_ok=True)
        
        zip_path = f"{temp_dir}/evidence_{task_id}.zip"
        
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for evidence_id in evidence_ids:
                # 下载并解密文件
                result = EvidenceService.download_evidence(db, evidence_id, user_id)
                if result:
                    file_content, file_name, _ = result
                    zipf.writestr(file_name, file_content)
        
        # 更新任务状态
        task = db.query(DownloadTask).filter(
            DownloadTask.id == task_id
        ).first()
        
        if task:
            task.status = "completed"
            task.file_path = zip_path
            task.completed_at = datetime.now()
            task.completed_count = len(evidence_ids)
            task.progress = 100
            db.commit()
        
        return zip_path
