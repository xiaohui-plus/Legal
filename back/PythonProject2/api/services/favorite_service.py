"""
收藏夹管理服务
"""

import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_
from api.models.personal_center import Favorite


class FavoriteService:
    """收藏夹服务"""
    
    @staticmethod
    def add_favorite(
        db: Session,
        user_id: int,
        fav_type: str,
        content_id: str,
        title: str,
        content: str,
        url: Optional[str] = None,
        notes: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Favorite:
        """
        添加收藏
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            fav_type: 收藏类型（law, case, interpretation）
            content_id: 内容ID
            title: 标题
            content: 内容
            url: URL
            notes: 备注
            tags: 标签
            
        Returns:
            收藏记录
        """
        favorite = Favorite(
            id=str(uuid.uuid4()),
            user_id=user_id,
            type=fav_type,
            content_id=content_id,
            title=title,
            content=content,
            url=url,
            notes=notes,
            tags=tags
        )
        
        db.add(favorite)
        db.commit()
        db.refresh(favorite)
        
        return favorite
    
    @staticmethod
    def get_favorites(
        db: Session,
        user_id: int,
        page: int = 1,
        page_size: int = 20,
        fav_type: Optional[str] = None,
        tags: Optional[List[str]] = None,
        keyword: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取收藏列表
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            page: 页码
            page_size: 每页数量
            fav_type: 类型筛选
            tags: 标签筛选
            keyword: 搜索关键词
            
        Returns:
            分页结果
        """
        # 构建查询
        query = db.query(Favorite).filter(
            Favorite.user_id == user_id
        )
        
        # 类型筛选
        if fav_type:
            query = query.filter(Favorite.type == fav_type)
        
        # 标签筛选
        if tags:
            for tag in tags:
                query = query.filter(Favorite.tags.contains([tag]))
        
        # 关键词搜索
        if keyword:
            query = query.filter(
                or_(
                    Favorite.title.like(f"%{keyword}%"),
                    Favorite.content.like(f"%{keyword}%"),
                    Favorite.notes.like(f"%{keyword}%")
                )
            )
        
        # 总数
        total = query.count()
        
        # 分页
        favorites = query.order_by(desc(Favorite.created_at))\
            .offset((page - 1) * page_size)\
            .limit(page_size)\
            .all()
        
        # 计算总页数
        total_pages = (total + page_size - 1) // page_size
        
        return {
            "list": favorites,
            "total": total,
            "page": page,
            "pageSize": page_size,
            "totalPages": total_pages
        }
    
    @staticmethod
    def update_favorite(
        db: Session,
        favorite_id: str,
        user_id: int,
        notes: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Optional[Favorite]:
        """
        更新收藏
        
        Args:
            db: 数据库会话
            favorite_id: 收藏ID
            user_id: 用户ID
            notes: 备注
            tags: 标签
            
        Returns:
            更新后的收藏记录
        """
        favorite = db.query(Favorite).filter(
            Favorite.id == favorite_id,
            Favorite.user_id == user_id
        ).first()
        
        if not favorite:
            return None
        
        # 更新字段
        if notes is not None:
            favorite.notes = notes
        if tags is not None:
            favorite.tags = tags
        
        favorite.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(favorite)
        
        return favorite
    
    @staticmethod
    def delete_favorite(
        db: Session,
        favorite_id: str,
        user_id: int
    ) -> bool:
        """
        删除收藏
        
        Args:
            db: 数据库会话
            favorite_id: 收藏ID
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        favorite = db.query(Favorite).filter(
            Favorite.id == favorite_id,
            Favorite.user_id == user_id
        ).first()
        
        if not favorite:
            return False
        
        db.delete(favorite)
        db.commit()
        
        return True
    
    @staticmethod
    def check_favorite_exists(
        db: Session,
        user_id: int,
        content_id: str
    ) -> bool:
        """
        检查是否已收藏
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            content_id: 内容ID
            
        Returns:
            是否已收藏
        """
        favorite = db.query(Favorite).filter(
            Favorite.user_id == user_id,
            Favorite.content_id == content_id
        ).first()
        
        return favorite is not None
