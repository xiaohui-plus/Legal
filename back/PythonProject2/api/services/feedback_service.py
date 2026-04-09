"""
意见反馈服务
"""

import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc
from api.models.personal_center import UserFeedback as FeedbackModel, Message


class FeedbackService:
    """反馈服务"""
    
    @staticmethod
    def create_feedback(
        db: Session,
        user_id: int,
        message_id: str,
        error_type: str,
        description: str
    ) -> FeedbackModel:
        """
        创建反馈
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            message_id: 消息ID
            error_type: 错误类型
            description: 描述
            
        Returns:
            反馈记录
        """
        # 验证消息存在
        message = db.query(Message).filter(Message.id == message_id).first()
        
        # 创建反馈
        feedback = FeedbackModel(
            id=str(uuid.uuid4()),
            user_id=user_id,
            message_id=message_id if message else None,
            error_type=error_type,
            description=description,
            status="pending"
        )
        
        db.add(feedback)
        
        # 标记消息已反馈
        if message:
            message.has_feedback = True
        
        db.commit()
        db.refresh(feedback)
        
        return feedback
    
    @staticmethod
    def get_feedback_history(
        db: Session,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取反馈历史
        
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
        query = db.query(FeedbackModel).filter(
            FeedbackModel.user_id == user_id
        )
        
        # 状态筛选
        if status:
            query = query.filter(FeedbackModel.status == status)
        
        # 总数
        total = query.count()
        
        # 分页
        feedbacks = query.order_by(desc(FeedbackModel.created_at))\
            .offset((page - 1) * page_size)\
            .limit(page_size)\
            .all()
        
        # 计算总页数
        total_pages = (total + page_size - 1) // page_size
        
        return {
            "list": feedbacks,
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": total_pages
        }
    
    @staticmethod
    def update_feedback_status(
        db: Session,
        feedback_id: str,
        status: str,
        admin_response: Optional[str] = None
    ) -> Optional[FeedbackModel]:
        """
        更新反馈状态（管理员使用）
        
        Args:
            db: 数据库会话
            feedback_id: 反馈ID
            status: 状态
            admin_response: 管理员回复
            
        Returns:
            更新后的反馈记录
        """
        feedback = db.query(FeedbackModel).filter(
            FeedbackModel.id == feedback_id
        ).first()
        
        if not feedback:
            return None
        
        # 更新字段
        feedback.status = status
        if admin_response:
            feedback.admin_response = admin_response
        
        if status == "resolved":
            feedback.resolved_at = datetime.utcnow()
        
        db.commit()
        db.refresh(feedback)
        
        return feedback
