"""
人工服务接驳服务
"""

import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc
from api.models.personal_center import ServiceRequest


class LawyerService:
    """律师服务"""
    
    @staticmethod
    def call_lawyer(
        db: Session,
        user_id: int,
        consultation_id: Optional[str],
        urgency: str,
        description: str
    ) -> Dict[str, Any]:
        """
        呼叫律师
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            consultation_id: 咨询ID
            urgency: 紧急程度（normal, urgent）
            description: 描述
            
        Returns:
            服务请求结果
        """
        # 创建服务请求
        service_request = ServiceRequest(
            id=str(uuid.uuid4()),
            user_id=user_id,
            consultation_id=consultation_id,
            urgency=urgency,
            description=description,
            status="pending"
        )
        
        db.add(service_request)
        db.commit()
        db.refresh(service_request)
        
        # 估算等待时间
        estimated_wait_time = 30 if urgency == "urgent" else 120  # 分钟
        
        return {
            "serviceRequestId": service_request.id,
            "status": "pending",
            "estimatedWaitTime": estimated_wait_time,
            "message": "您的请求已提交，律师将尽快与您联系"
        }
    
    @staticmethod
    def get_service_history(
        db: Session,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取服务历史
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            page: 页码
            page_size: 每页数量
            status: 状态筛选
            
        Returns:
            分页结果
        """
        # 构建查询
        query = db.query(ServiceRequest).filter(
            ServiceRequest.user_id == user_id
        )
        
        # 状态筛选
        if status:
            query = query.filter(ServiceRequest.status == status)
        
        # 总数
        total = query.count()
        
        # 分页
        service_requests = query.order_by(desc(ServiceRequest.created_at))\
            .offset((page - 1) * page_size)\
            .limit(page_size)\
            .all()
        
        # 计算总页数
        total_pages = (total + page_size - 1) // page_size
        
        return {
            "list": service_requests,
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": total_pages
        }
    
    @staticmethod
    def get_service_status(
        db: Session,
        service_request_id: str,
        user_id: int
    ) -> Optional[ServiceRequest]:
        """
        获取服务状态
        
        Args:
            db: 数据库会话
            service_request_id: 服务请求ID
            user_id: 用户ID
            
        Returns:
            服务请求详情
        """
        service_request = db.query(ServiceRequest).filter(
            ServiceRequest.id == service_request_id,
            ServiceRequest.user_id == user_id
        ).first()
        
        return service_request
    
    @staticmethod
    def update_service_status(
        db: Session,
        service_request_id: str,
        status: str,
        lawyer_name: Optional[str] = None,
        lawyer_phone: Optional[str] = None,
        lawyer_firm: Optional[str] = None,
        summary: Optional[str] = None,
        progress: Optional[str] = None
    ) -> Optional[ServiceRequest]:
        """
        更新服务状态（管理员使用）
        
        Args:
            db: 数据库会话
            service_request_id: 服务请求ID
            status: 状态
            lawyer_name: 律师姓名
            lawyer_phone: 律师电话
            lawyer_firm: 律师事务所
            summary: 总结
            progress: 进度
            
        Returns:
            更新后的服务请求
        """
        service_request = db.query(ServiceRequest).filter(
            ServiceRequest.id == service_request_id
        ).first()
        
        if not service_request:
            return None
        
        # 更新字段
        service_request.status = status
        if lawyer_name:
            service_request.lawyer_name = lawyer_name
        if lawyer_phone:
            service_request.lawyer_phone = lawyer_phone
        if lawyer_firm:
            service_request.lawyer_firm = lawyer_firm
        if summary:
            service_request.summary = summary
        if progress:
            service_request.progress = progress
        
        service_request.updated_at = datetime.utcnow()
        
        if status == "completed":
            service_request.completed_at = datetime.utcnow()
        
        db.commit()
        db.refresh(service_request)
        
        return service_request
