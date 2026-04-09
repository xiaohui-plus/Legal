"""
咨询历史管理服务
"""

import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, desc, func
from api.models.personal_center import Consultation, Message


class ConsultationService:
    """咨询历史服务"""
    
    @staticmethod
    def get_consultations(
        db: Session,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        category: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取咨询历史列表
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            page: 页码
            page_size: 每页数量
            category: 案由筛选
            start_date: 开始日期
            end_date: 结束日期
            keyword: 搜索关键词
            
        Returns:
            分页结果
        """
        # 构建查询
        query = db.query(Consultation).filter(
            Consultation.user_id == user_id,
            Consultation.is_hidden == False,
            Consultation.burn_after_reading == False
        )
        
        # 案由筛选
        if category:
            query = query.filter(Consultation.category == category)
        
        # 日期筛选
        if start_date:
            query = query.filter(Consultation.created_at >= start_date)
        if end_date:
            query = query.filter(Consultation.created_at <= end_date)
        
        # 关键词搜索（标题）
        if keyword:
            query = query.filter(Consultation.title.like(f"%{keyword}%"))
        
        # 总数
        total = query.count()
        
        # 分页
        consultations = query.order_by(desc(Consultation.created_at))\
            .offset((page - 1) * page_size)\
            .limit(page_size)\
            .all()
        
        # 计算总页数
        total_pages = (total + page_size - 1) // page_size
        
        return {
            "list": consultations,
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": total_pages
        }
    
    @staticmethod
    def get_consultation_detail(
        db: Session,
        consultation_id: str,
        user_id: int
    ) -> Optional[Consultation]:
        """
        获取单条咨询详情
        
        Args:
            db: 数据库会话
            consultation_id: 咨询ID
            user_id: 用户ID
            
        Returns:
            咨询详情
        """
        consultation = db.query(Consultation).filter(
            Consultation.id == consultation_id,
            Consultation.user_id == user_id
        ).first()
        
        return consultation
    
    @staticmethod
    def search_consultations(
        db: Session,
        user_id: int,
        keyword: str,
        filters: Optional[Dict[str, Any]] = None,
        page: int = 1,
        page_size: int = 20
    ) -> Dict[str, Any]:
        """
        全文搜索咨询
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            keyword: 搜索关键词
            filters: 筛选条件
            page: 页码
            page_size: 每页数量
            
        Returns:
            搜索结果
        """
        # 基础查询
        query = db.query(Consultation).filter(
            Consultation.user_id == user_id,
            Consultation.is_hidden == False,
            Consultation.burn_after_reading == False
        )
        
        # 应用筛选条件
        if filters:
            if filters.get('category'):
                query = query.filter(Consultation.category == filters['category'])
            
            if filters.get('dateRange'):
                start_date, end_date = filters['dateRange']
                query = query.filter(
                    Consultation.created_at >= start_date,
                    Consultation.created_at <= end_date
                )
        
        # 搜索标题和消息内容
        # 先搜索标题
        title_matches = query.filter(
            Consultation.title.like(f"%{keyword}%")
        ).all()
        
        # 搜索消息内容
        message_consultation_ids = db.query(Message.consultation_id).filter(
            Message.content.like(f"%{keyword}%")
        ).distinct().all()
        
        message_consultation_ids = [id[0] for id in message_consultation_ids]
        
        # 合并结果
        if message_consultation_ids:
            content_matches = query.filter(
                Consultation.id.in_(message_consultation_ids)
            ).all()
        else:
            content_matches = []
        
        # 去重合并
        all_consultations = {c.id: c for c in title_matches + content_matches}
        consultations = list(all_consultations.values())
        
        # 按创建时间倒序排序
        consultations.sort(key=lambda x: x.created_at, reverse=True)
        
        # 分页
        total = len(consultations)
        start = (page - 1) * page_size
        end = start + page_size
        paginated_consultations = consultations[start:end]
        
        total_pages = (total + page_size - 1) // page_size
        
        return {
            "list": paginated_consultations,
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": total_pages
        }
    
    @staticmethod
    def delete_consultation(
        db: Session,
        consultation_id: str,
        user_id: int
    ) -> bool:
        """
        删除咨询记录
        
        Args:
            db: 数据库会话
            consultation_id: 咨询ID
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        consultation = db.query(Consultation).filter(
            Consultation.id == consultation_id,
            Consultation.user_id == user_id
        ).first()
        
        if not consultation:
            return False
        
        # 级联删除会自动删除关联的消息和反馈
        db.delete(consultation)
        db.commit()
        
        return True
    
    @staticmethod
    def create_consultation(
        db: Session,
        user_id: int,
        category: str,
        title: Optional[str] = None
    ) -> Consultation:
        """
        创建咨询记录
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            category: 案由
            title: 标题
            
        Returns:
            咨询记录
        """
        consultation = Consultation(
            id=str(uuid.uuid4()),
            user_id=user_id,
            category=category,
            title=title or f"{category}咨询",
            message_count=0
        )
        
        db.add(consultation)
        db.commit()
        db.refresh(consultation)
        
        return consultation
    
    @staticmethod
    def add_message(
        db: Session,
        consultation_id: str,
        role: str,
        content: str
    ) -> Message:
        """
        添加消息
        
        Args:
            db: 数据库会话
            consultation_id: 咨询ID
            role: 角色（user/assistant）
            content: 内容
            
        Returns:
            消息记录
        """
        message = Message(
            id=str(uuid.uuid4()),
            consultation_id=consultation_id,
            role=role,
            content=content
        )
        
        db.add(message)
        
        # 更新消息数量
        consultation = db.query(Consultation).filter(
            Consultation.id == consultation_id
        ).first()
        
        if consultation:
            consultation.message_count += 1
            consultation.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(message)
        
        return message
