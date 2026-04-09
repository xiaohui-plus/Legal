"""
法律问答API路由
包括提交问题、获取答案、对话历史等
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import Dict, Any, Optional
import json

from api.database import get_db
from api.schemas import LegalQuestionRequest, QARatingRequest
from api.services.auth_service import AuthService
from api.services.qa_service import QAService
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/qa",  # 修改为 /api/qa 以匹配前端请求
    tags=["法律问答"]
)


@router.post("/ask-guest", response_model=Dict[str, Any])
async def ask_question_guest(
    request: LegalQuestionRequest,
    db: Session = Depends(get_db)
):
    """
    游客问答接口（无需登录）
    
    专门为未登录用户提供的问答接口，不保存历史记录
    
    - **question**: 法律问题（5-2000字符）
    - **session_id**: 会话ID（可选，用于多轮对话）
    - **top_k**: 检索法条数量（1-10，默认3）
    - **include_similar_cases**: 是否包含相似案例（默认true）
    
    返回结构化的法律分析，包含：
    - 推理过程（Chain of Thought）
    - 核心结论
    - 法律依据
    - 行动建议
    """
    try:
        qa_service = QAService(db)
        result = qa_service.ask_question(request, user_id=None)
        
        logger.info(f"游客提问成功，问题: {request.question[:50]}..., 响应时间: {result.get('response_time', 0)}秒")
        
        return {
            "code": 200,
            "message": "问答成功",
            "data": result,
            "skip_history": True,  # 游客模式标记
            "guest_mode": True
        }
        
    except ValueError as e:
        logger.warning(f"游客问答请求失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"游客问答处理异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="问答处理失败，请稍后重试"
        )


@router.post("/ask", response_model=Dict[str, Any])
async def ask_question(
    request: LegalQuestionRequest,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    提交法律问题（普通响应）
    
    **无需登录即可使用**，登录后可保存历史记录
    
    - **question**: 法律问题（5-2000字符）
    - **session_id**: 会话ID（可选，用于多轮对话）
    - **top_k**: 检索法条数量（1-10，默认3）
    - **include_similar_cases**: 是否包含相似案例（默认true）
    
    返回结构化的法律分析，包含：
    - 推理过程（Chain of Thought）
    - 核心结论
    - 法律依据
    - 行动建议
    """
    try:
        # 获取用户ID（如果已登录）
        user_id = current_user["user_id"] if current_user else None
        is_guest = user_id is None or user_id == 0
        
        qa_service = QAService(db)
        result = qa_service.ask_question(request, user_id)
        
        if current_user:
            logger.info(f"用户 {current_user['username']} 提问成功，响应时间: {result['response_time']}秒")
        else:
            logger.info(f"游客提问成功，响应时间: {result['response_time']}秒")
        
        return {
            "code": 200,
            "message": "问答成功",
            "data": result,
            "skip_history": True,  # 游客模式标记
            "guest_mode": is_guest
        }
        
    except ValueError as e:
        logger.warning(f"问答请求失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"问答处理异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="问答处理失败，请稍后重试"
        )


@router.post("/ask-stream")
async def ask_question_stream(
    request: LegalQuestionRequest,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    提交法律问题（流式响应）
    
    **无需登录即可使用**，登录后可保存历史记录
    
    使用Server-Sent Events实时返回生成内容
    
    响应格式：
    - type: "start" - 开始处理
    - type: "status" - 处理状态更新
    - type: "chunk" - 内容片段
    - type: "end" - 处理完成
    - type: "error" - 处理错误
    """
    try:
        # 获取用户ID（如果已登录）
        user_id = current_user["user_id"] if current_user else None
        is_guest = user_id is None or user_id == 0
        
        qa_service = QAService(db)
        
        def generate_response():
            try:
                for chunk in qa_service.ask_question_stream(request, user_id):
                    # 在end事件中添加skip_history标记
                    if chunk.get("type") == "end":
                        chunk["skip_history"] = True
                        chunk["guest_mode"] = is_guest
                    yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
            except Exception as e:
                logger.error(f"流式问答异常: {e}", exc_info=True)
                error_chunk = {
                    "type": "error",
                    "message": f"处理失败: {str(e)}"
                }
                yield f"data: {json.dumps(error_chunk, ensure_ascii=False)}\n\n"
        
        if current_user:
            logger.info(f"用户 {current_user['username']} 开始流式问答")
        else:
            logger.info("游客开始流式问答")
        
        return StreamingResponse(
            generate_response(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Headers": "*"
            }
        )
        
    except Exception as e:
        logger.error(f"流式问答启动异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="流式问答启动失败"
        )


@router.get("/conversations/{session_id}", response_model=Dict[str, Any])
async def get_conversation_history(
    session_id: str,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    获取对话历史（支持游客模式）
    
    - **session_id**: 会话ID
    
    返回该会话的所有问答记录
    
    **游客模式：** 返回空列表（游客对话不保存）
    """
    user_id = current_user["user_id"] if current_user else None
    is_guest = user_id is None or user_id == 0
    
    # 游客模式：返回空列表
    if is_guest:
        return {
            "code": 200,
            "message": "获取成功",
            "data": [],
            "skip_history": True,
            "guest_mode": True
        }
    
    try:
        qa_service = QAService(db)
        result = qa_service.get_conversation_history(session_id, user_id)
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": result,
            "skip_history": False,
            "guest_mode": False
        }
        
    except ValueError as e:
        logger.warning(f"获取对话历史失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"获取对话历史异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取对话历史失败"
        )


@router.get("/history", response_model=Dict[str, Any])
async def get_qa_history(
    skip: int = 0,
    limit: int = 20,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    获取用户问答历史（优化版）⚡（支持游客模式）
    
    - **skip**: 跳过的记录数（分页）
    - **limit**: 返回的记录数（最大50）
    
    返回用户的历史问答记录列表（只返回摘要，不返回完整答案）
    
    **游客模式：** 返回空列表（游客问答不保存）
    
    性能优化：
    - 使用数据库索引加速查询
    - 只返回答案摘要（前150字）
    - 限制最大返回数量（50条）
    - 支持缓存（5分钟）
    """
    user_id = current_user["user_id"] if current_user else None
    is_guest = user_id is None or user_id == 0
    
    # 游客模式：返回空列表
    if is_guest:
        return {
            "code": 200,
            "message": "获取成功",
            "data": [],
            "skip_history": True,
            "guest_mode": True
        }
    
    try:
        # 限制每页最大数量（优化：从100降到50）
        limit = min(limit, 50)
        
        # 使用优化版服务
        from api.services.qa_service_optimized import QAServiceOptimized
        qa_service_opt = QAServiceOptimized(db)
        result = qa_service_opt.get_user_qa_history_optimized(user_id, skip, limit)
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": result,
            "skip_history": False,
            "guest_mode": False
        }
        
    except Exception as e:
        logger.error(f"获取问答历史异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取问答历史失败"
        )


@router.get("/detail/{qa_id}", response_model=Dict[str, Any])
async def get_qa_detail(
    qa_id: int,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional),
    db: Session = Depends(get_db)
):
    """
    获取问答详情（包含完整答案）⚡（支持游客模式）
    
    - **qa_id**: 问答记录ID
    
    用于用户点击历史记录查看详情时调用
    
    返回完整的问答内容，包括：
    - 完整问题
    - 完整答案
    - 相关法条
    - 评分信息
    
    **游客模式：** 无需登录即可查看，但不保存查看记录
    """
    user_id = current_user["user_id"] if current_user else None
    is_guest = user_id is None or user_id == 0
    
    try:
        from api.services.qa_service_optimized import QAServiceOptimized
        qa_service_opt = QAServiceOptimized(db)
        result = qa_service_opt.get_qa_detail(qa_id, user_id)
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": result,
            "skip_history": True,
            "guest_mode": is_guest
        }
        
    except ValueError as e:
        logger.warning(f"获取问答详情失败: {e}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        logger.error(f"获取问答详情异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="获取问答详情失败"
        )


@router.post("/rate", response_model=Dict[str, Any])
async def rate_qa(
    request: QARatingRequest,
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    为问答记录评分
    
    - **qa_id**: 问答记录ID
    - **rating**: 评分（1-5分）
    
    用于收集用户反馈，改进问答质量
    """
    try:
        qa_service = QAService(db)
        success = qa_service.rate_qa(request.qa_id, current_user["user_id"], request.rating)
        
        if success:
            return {
                "code": 200,
                "message": "评分成功",
                "data": {"qa_id": request.qa_id, "rating": request.rating}
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="评分失败，请检查问答记录是否存在"
            )
            
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"评分异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="评分失败"
        )


@router.post("/sync-guest-history", response_model=Dict[str, Any])
async def sync_guest_history(
    request: Dict[str, Any],
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    同步游客历史记录到账号
    
    - **history**: 游客历史记录列表
    
    将游客模式下的历史记录批量保存到当前登录账号
    
    使用场景：
    - 用户从游客模式切换到已登录账号时
    - 前端询问用户是否同步游客历史
    - 用户选择"是"后调用此接口
    """
    try:
        import uuid
        from api.models import QAHistory
        from datetime import datetime
        
        history = request.get("history", [])
        user_id = current_user["user_id"]
        
        if not history:
            return {
                "code": 200,
                "message": "没有需要同步的记录",
                "data": {"synced_count": 0}
            }
        
        # 批量保存
        synced_count = 0
        failed_count = 0
        
        for item in history:
            try:
                # 解析创建时间
                created_at = item.get("created_at")
                if created_at:
                    try:
                        created_at = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                    except:
                        created_at = datetime.now()
                else:
                    created_at = datetime.now()
                
                qa_record = QAHistory(
                    user_id=user_id,
                    question=item.get("question", ""),
                    answer=item.get("answer", ""),
                    session_id=str(uuid.uuid4()),  # 生成新的session_id
                    created_at=created_at  # 保留原始时间
                )
                db.add(qa_record)
                synced_count += 1
            except Exception as e:
                logger.error(f"同步单条记录失败: {e}")
                failed_count += 1
                continue
        
        db.commit()
        
        logger.info(f"用户 {current_user['username']} 同步了 {synced_count} 条游客记录（失败 {failed_count} 条）")
        
        return {
            "code": 200,
            "message": "同步成功",
            "data": {
                "synced_count": synced_count,
                "failed_count": failed_count,
                "total_count": len(history)
            }
        }
        
    except Exception as e:
        logger.error(f"同步游客历史异常: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="同步失败"
        )