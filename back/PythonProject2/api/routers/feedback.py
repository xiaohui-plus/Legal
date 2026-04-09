"""
用户反馈API路由
支持用户提交反馈、查看反馈历史和管理反馈
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
from pathlib import Path
import sys

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from api.database import get_db
from api.models import Feedback
from api.schemas import FeedbackCreate, FeedbackResponse, ResponseModel
from api.services.auth_service import AuthService
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/v1/feedback",
    tags=["用户反馈"]
)


@router.post("", response_model=ResponseModel, status_code=status.HTTP_201_CREATED)
async def submit_feedback(
    feedback: FeedbackCreate,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    提交反馈
    
    Args:
        feedback: 反馈内容
            - feedback_type: 反馈类型（bug, suggestion, complaint, praise）
            - content: 反馈内容（10-2000字）
            - related_qa_id: 关联的问答记录ID（可选）
            - related_doc_id: 关联的文书ID（可选）
    """
    try:
        user_id = current_user['user_id']
        
        # 创建反馈记录
        new_feedback = Feedback(
            user_id=user_id,
            feedback_type=feedback.feedback_type,
            content=feedback.content,
            related_qa_id=feedback.related_qa_id,
            related_doc_id=feedback.related_doc_id,
            status='pending'
        )
        
        db.add(new_feedback)
        db.commit()
        db.refresh(new_feedback)
        
        logger.info(f"用户 {user_id} 提交反馈: {feedback.feedback_type}")
        
        return {
            "code": 201,
            "message": "提交成功，感谢您的反馈",
            "data": {
                "feedback_id": new_feedback.id,
                "feedback_type": new_feedback.feedback_type,
                "status": new_feedback.status,
                "created_at": new_feedback.created_at.isoformat()
            }
        }
    except Exception as e:
        logger.error(f"提交反馈失败: {e}", exc_info=True)
        if db:
            db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"提交反馈失败: {str(e)}"
        )


@router.get("/list", response_model=ResponseModel)
async def list_feedbacks(
    page: int = 1,
    page_size: int = 20,
    feedback_type: Optional[str] = None,
    status_filter: Optional[str] = None,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户的反馈列表
    
    Args:
        page: 页码（从1开始）
        page_size: 每页数量（最多100）
        feedback_type: 反馈类型过滤（可选）
        status_filter: 状态过滤（可选：pending, processing, resolved, closed）
    """
    try:
        user_id = current_user['user_id']
        
        # 限制每页数量
        page_size = min(page_size, 100)
        
        # 构建查询
        query = db.query(Feedback).filter(Feedback.user_id == user_id)
        
        # 按类型过滤
        if feedback_type:
            query = query.filter(Feedback.feedback_type == feedback_type)
        
        # 按状态过滤
        if status_filter:
            query = query.filter(Feedback.status == status_filter)
        
        # 获取总数
        total = query.count()
        
        # 分页查询
        feedbacks = query.order_by(
            Feedback.created_at.desc()
        ).offset(
            (page - 1) * page_size
        ).limit(page_size).all()
        
        # 格式化结果
        feedback_list = []
        for f in feedbacks:
            feedback_list.append({
                'id': f.id,
                'feedback_type': f.feedback_type,
                'content': f.content,
                'status': f.status,
                'admin_reply': f.admin_reply,
                'related_qa_id': f.related_qa_id,
                'related_doc_id': f.related_doc_id,
                'created_at': f.created_at.isoformat(),
                'updated_at': f.updated_at.isoformat() if f.updated_at else None
            })
        
        return {
            "code": 200,
            "message": "获取反馈列表成功",
            "data": {
                "feedbacks": feedback_list,
                "total": total,
                "page": page,
                "page_size": page_size,
                "total_pages": (total + page_size - 1) // page_size
            }
        }
    except Exception as e:
        logger.error(f"获取反馈列表失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取反馈列表失败: {str(e)}"
        )


@router.get("/{feedback_id}", response_model=ResponseModel)
async def get_feedback(
    feedback_id: int,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取反馈详情
    
    Args:
        feedback_id: 反馈ID
    """
    try:
        user_id = current_user['user_id']
        
        # 查询反馈
        feedback = db.query(Feedback).filter(
            Feedback.id == feedback_id,
            Feedback.user_id == user_id
        ).first()
        
        if not feedback:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="反馈不存在或无权访问"
            )
        
        return {
            "code": 200,
            "message": "获取反馈详情成功",
            "data": {
                'id': feedback.id,
                'feedback_type': feedback.feedback_type,
                'content': feedback.content,
                'status': feedback.status,
                'admin_reply': feedback.admin_reply,
                'related_qa_id': feedback.related_qa_id,
                'related_doc_id': feedback.related_doc_id,
                'created_at': feedback.created_at.isoformat(),
                'updated_at': feedback.updated_at.isoformat() if feedback.updated_at else None
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取反馈详情失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取反馈详情失败: {str(e)}"
        )


@router.delete("/{feedback_id}", response_model=ResponseModel)
async def delete_feedback(
    feedback_id: int,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除反馈
    
    Args:
        feedback_id: 反馈ID
    
    注意：只能删除pending状态的反馈
    """
    try:
        user_id = current_user['user_id']
        
        # 查询反馈
        feedback = db.query(Feedback).filter(
            Feedback.id == feedback_id,
            Feedback.user_id == user_id
        ).first()
        
        if not feedback:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="反馈不存在或无权访问"
            )
        
        # 检查状态
        if feedback.status != 'pending':
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="只能删除待处理的反馈"
            )
        
        # 删除反馈
        db.delete(feedback)
        db.commit()
        
        logger.info(f"用户 {user_id} 删除反馈: {feedback_id}")
        
        return {
            "code": 200,
            "message": "删除成功",
            "data": None
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除反馈失败: {e}", exc_info=True)
        if db:
            db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"删除反馈失败: {str(e)}"
        )


@router.get("/stats/summary", response_model=ResponseModel)
async def get_feedback_stats(
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取用户的反馈统计信息
    """
    try:
        user_id = current_user['user_id']
        
        # 统计各类型反馈数量
        total = db.query(Feedback).filter(Feedback.user_id == user_id).count()
        
        bug_count = db.query(Feedback).filter(
            Feedback.user_id == user_id,
            Feedback.feedback_type == 'bug'
        ).count()
        
        suggestion_count = db.query(Feedback).filter(
            Feedback.user_id == user_id,
            Feedback.feedback_type == 'suggestion'
        ).count()
        
        complaint_count = db.query(Feedback).filter(
            Feedback.user_id == user_id,
            Feedback.feedback_type == 'complaint'
        ).count()
        
        praise_count = db.query(Feedback).filter(
            Feedback.user_id == user_id,
            Feedback.feedback_type == 'praise'
        ).count()
        
        # 统计各状态反馈数量
        pending_count = db.query(Feedback).filter(
            Feedback.user_id == user_id,
            Feedback.status == 'pending'
        ).count()
        
        processing_count = db.query(Feedback).filter(
            Feedback.user_id == user_id,
            Feedback.status == 'processing'
        ).count()
        
        resolved_count = db.query(Feedback).filter(
            Feedback.user_id == user_id,
            Feedback.status == 'resolved'
        ).count()
        
        closed_count = db.query(Feedback).filter(
            Feedback.user_id == user_id,
            Feedback.status == 'closed'
        ).count()
        
        return {
            "code": 200,
            "message": "获取统计信息成功",
            "data": {
                "total": total,
                "by_type": {
                    "bug": bug_count,
                    "suggestion": suggestion_count,
                    "complaint": complaint_count,
                    "praise": praise_count
                },
                "by_status": {
                    "pending": pending_count,
                    "processing": processing_count,
                    "resolved": resolved_count,
                    "closed": closed_count
                }
            }
        }
    except Exception as e:
        logger.error(f"获取反馈统计失败: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取反馈统计失败: {str(e)}"
        )
