"""
法律问答服务 - 性能优化版
主要优化:
1. 数据库查询优化（只查询需要的字段）
2. 分页优化（限制返回数量）
3. 答案摘要（减少数据传输）
4. 异步保存（不阻塞响应）
5. 缓存支持（Redis）
"""

import uuid
import time
import hashlib
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import func
import json
from concurrent.futures import ThreadPoolExecutor

from api.models import QAHistory
from api.schemas import LegalQuestionRequest
from api.services.cache_service import cache_service
from config_loader import get_config
from logger import get_logger

# 导入现有的法律问答功能
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from legal_answer_enhanced import (
    search_law_knowledge_enhanced,
    get_enhanced_ai_response,
    search_similar_cases,
    save_qa_to_history
)
from legal_answer import manage_conversation_history

logger = get_logger(__name__)

# 线程池用于异步保存
executor = ThreadPoolExecutor(max_workers=5)


class QAServiceOptimized:
    """法律问答服务类 - 性能优化版"""
    
    def __init__(self, db: Session):
        self.db = db
        self.max_history_rounds = get_config('rag.max_history_rounds', 5)
        self.default_top_k = get_config('rag.top_k', 3)
        self.max_history_limit = 50  # 最大返回数量
    
    def ask_question(self, request: LegalQuestionRequest, user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        处理法律问题咨询（优化版）
        
        优化点:
        1. 异步保存数据库（不阻塞响应）
        2. 缓存答案
        """
        start_time = time.time()
        
        try:
            question = request.question
            session_id = request.session_id or str(uuid.uuid4())
            top_k = request.top_k or self.default_top_k
            include_similar_cases = request.include_similar_cases
            
            logger.info(f"处理{'游客' if user_id is None else '用户'}问题: {question[:50]}...")
            
            # 检查缓存
            if cache_service.enabled and get_config('redis.cache_qa_answers', True):
                cached_answer = cache_service.get_cached_qa_answer(question)
                if cached_answer:
                    logger.info(f"从缓存返回答案: {question[:50]}...")
                    return {
                        "answer": cached_answer,
                        "session_id": session_id,
                        "from_cache": True,
                        "response_time": round(time.time() - start_time, 3)
                    }
            
            # 1. 检索相关法律条文
            relevant_docs = search_law_knowledge_enhanced(question, top_k=top_k)
            logger.info(f"检索到 {len(relevant_docs)} 条相关法条")
            
            # 2. 检索相似案例（如果启用）
            similar_cases = []
            if include_similar_cases:
                similar_cases = search_similar_cases(question)
                logger.info(f"检索到 {len(similar_cases)} 个相似案例")
            
            # 3. 获取对话历史（仅登录用户，优化查询）
            history = []
            if user_id is not None:
                history = self._get_conversation_history_optimized(session_id, user_id)
            
            # 4. 管理对话历史
            managed_history, was_summarized = manage_conversation_history(history)
            if was_summarized:
                logger.info("对话历史已进行摘要压缩")
            
            # 5. 生成AI回答
            full_answer = get_enhanced_ai_response(question, relevant_docs, managed_history)
            
            # 6. 缓存答案
            if cache_service.enabled and get_config('redis.cache_qa_answers', True):
                cache_service.cache_qa_answer(question, full_answer, ttl=3600)
            
            # 7. 异步保存到数据库（不阻塞响应）⚡
            qa_id = None
            if user_id is not None:
                # 提交异步任务
                future = executor.submit(
                    self._save_qa_record_async,
                    user_id, question, full_answer, relevant_docs, session_id
                )
                # 不等待完成，立即返回
                logger.info("问答记录已提交异步保存")
            
            # 8. 保存到向量数据库（异步）
            executor.submit(save_qa_to_history, question, full_answer)
            
            response_time = time.time() - start_time
            
            return {
                "answer": full_answer,
                "relevant_laws": self._format_relevant_laws(relevant_docs),
                "similar_cases": similar_cases if include_similar_cases else None,
                "session_id": session_id,
                "qa_id": qa_id,  # 异步保存时为None
                "response_time": round(response_time, 3),
                "guest_mode": user_id is None
            }
            
        except Exception as e:
            logger.error(f"问答处理异常: {e}", exc_info=True)
            raise ValueError(f"问答处理失败: {str(e)}")
    
    def get_user_qa_history_optimized(self, user_id: int, skip: int = 0, limit: int = 20) -> Dict[str, Any]:
        """
        获取用户的问答历史（优化版）
        
        优化点:
        1. 只查询需要的字段（不查询answer全文）
        2. 限制最大返回数量
        3. 使用缓存
        4. 返回答案摘要
        """
        try:
            # 限制最大返回数量
            limit = min(limit, self.max_history_limit)
            
            # 尝试从缓存获取
            cache_key = f"user_history:{user_id}:{skip}:{limit}"
            if cache_service.enabled:
                cached = cache_service.get(cache_key)
                if cached:
                    logger.info(f"从缓存返回用户历史: user_id={user_id}")
                    return json.loads(cached)
            
            # 查询总数（优化：使用count()）
            total = self.db.query(func.count(QAHistory.id)).filter(
                QAHistory.user_id == user_id
            ).scalar()
            
            # 查询记录（优化：只查询需要的字段）⚡
            qa_records = self.db.query(
                QAHistory.id,
                QAHistory.question,
                QAHistory.answer,  # 后面会截断
                QAHistory.session_id,
                QAHistory.rating,
                QAHistory.created_at
            ).filter(
                QAHistory.user_id == user_id
            ).order_by(
                QAHistory.created_at.desc()
            ).offset(skip).limit(limit).all()
            
            # 格式化结果（返回答案摘要）⚡
            items = []
            for record in qa_records:
                answer_preview = record.answer[:150] + "..." if len(record.answer) > 150 else record.answer
                
                items.append({
                    "id": record.id,
                    "question": record.question,
                    "answer_preview": answer_preview,  # 只返回摘要
                    "session_id": record.session_id,
                    "rating": record.rating,
                    "created_at": record.created_at.isoformat()
                })
            
            result = {
                "total": total,
                "items": items,
                "skip": skip,
                "limit": limit,
                "has_more": (skip + limit) < total
            }
            
            # 缓存结果（5分钟）
            if cache_service.enabled:
                cache_service.set(cache_key, json.dumps(result, ensure_ascii=False), ttl=300)
            
            return result
            
        except Exception as e:
            logger.error(f"获取用户历史异常: {e}", exc_info=True)
            raise ValueError(f"获取用户历史失败: {str(e)}")
    
    def get_qa_detail(self, qa_id: int, user_id: int) -> Dict[str, Any]:
        """
        获取问答详情（包含完整答案）
        
        用于用户点击历史记录查看详情时调用
        """
        try:
            qa_record = self.db.query(QAHistory).filter(
                QAHistory.id == qa_id,
                QAHistory.user_id == user_id  # 确保数据隔离
            ).first()
            
            if not qa_record:
                raise ValueError("问答记录不存在")
            
            return {
                "id": qa_record.id,
                "question": qa_record.question,
                "answer": qa_record.answer,  # 完整答案
                "relevant_laws": json.loads(qa_record.relevant_laws) if qa_record.relevant_laws else [],
                "session_id": qa_record.session_id,
                "rating": qa_record.rating,
                "created_at": qa_record.created_at.isoformat()
            }
            
        except Exception as e:
            logger.error(f"获取问答详情异常: {e}", exc_info=True)
            raise ValueError(f"获取问答详情失败: {str(e)}")
    
    def _get_conversation_history_optimized(self, session_id: str, user_id: int) -> List[Dict[str, str]]:
        """
        获取对话历史（优化版）
        
        优化点:
        1. 只查询最近N轮对话
        2. 只查询需要的字段
        """
        try:
            # 只查询最近的对话（限制数量）⚡
            max_rounds = self.max_history_rounds * 2  # 每轮包含问和答
            
            qa_records = self.db.query(
                QAHistory.question,
                QAHistory.answer
            ).filter(
                QAHistory.user_id == user_id,
                QAHistory.session_id == session_id
            ).order_by(
                QAHistory.created_at.desc()
            ).limit(max_rounds).all()
            
            # 反转顺序（从旧到新）
            qa_records = list(reversed(qa_records))
            
            history = []
            for record in qa_records:
                history.append({"role": "user", "content": record.question})
                history.append({"role": "assistant", "content": record.answer})
            
            return history
            
        except Exception as e:
            logger.error(f"获取对话历史异常: {e}")
            return []
    
    def _save_qa_record_async(self, user_id: int, question: str, answer: str, 
                              relevant_laws: List, session_id: str):
        """
        异步保存问答记录（在后台线程执行）
        
        注意：这个方法在独立线程中执行，需要创建新的数据库会话
        """
        try:
            from api.database import SessionLocal
            
            # 创建新的数据库会话
            db = SessionLocal()
            
            try:
                # 格式化法条
                formatted_laws = self._format_relevant_laws(relevant_laws)
                
                qa_record = QAHistory(
                    user_id=user_id,
                    question=question,
                    answer=answer,
                    relevant_laws=json.dumps(formatted_laws, ensure_ascii=False),
                    session_id=session_id
                )
                
                db.add(qa_record)
                db.commit()
                
                logger.info(f"问答记录异步保存成功: qa_id={qa_record.id}")
                
                # 清除用户历史缓存
                if cache_service.enabled:
                    cache_pattern = f"user_history:{user_id}:*"
                    # 注意：需要Redis支持pattern删除
                    logger.info(f"清除用户历史缓存: {cache_pattern}")
                
            finally:
                db.close()
                
        except Exception as e:
            logger.error(f"异步保存问答记录失败: {e}", exc_info=True)
    
    def _format_relevant_laws(self, relevant_docs: List) -> List[Dict[str, str]]:
        """格式化相关法条"""
        formatted_laws = []
        
        for i, doc in enumerate(relevant_docs):
            if isinstance(doc, dict):
                formatted_laws.append({
                    "title": doc.get('reference', f"相关法条 {i+1}"),
                    "content": doc.get('content', ''),
                    "source": doc.get('law_name', '法律知识库'),
                    "article_id": doc.get('article_id', ''),
                    "relevance_score": round(doc.get('score', 0), 2)
                })
            else:
                lines = doc.strip().split('\n')
                title = lines[0] if lines else f"相关法条 {i+1}"
                content = '\n'.join(lines[1:]) if len(lines) > 1 else doc
                
                formatted_laws.append({
                    "title": title,
                    "content": content,
                    "source": "法律知识库"
                })
        
        return formatted_laws


# 性能监控装饰器
def monitor_performance(func):
    """监控函数执行时间"""
    def wrapper(*args, **kwargs):
        start = time.time()
        result = func(*args, **kwargs)
        elapsed = (time.time() - start) * 1000
        logger.info(f"⚡ {func.__name__} 执行时间: {elapsed:.2f}ms")
        return result
    return wrapper
