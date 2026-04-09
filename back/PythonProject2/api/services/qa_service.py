"""
法律问答服务
集成现有的legal_answer.py功能，提供API接口
"""

import uuid
import time
import hashlib
from typing import Dict, List, Any, Optional
from sqlalchemy.orm import Session
import json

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


class QAService:
    """法律问答服务类"""
    
    def __init__(self, db: Session):
        self.db = db
        self.max_history_rounds = get_config('rag.max_history_rounds', 5)
        self.default_top_k = get_config('rag.top_k', 3)
    
    def ask_question(self, request: LegalQuestionRequest, user_id: Optional[int] = None) -> Dict[str, Any]:
        """
        处理法律问题咨询
        
        Args:
            request: 问题请求
            user_id: 用户ID（可选，None表示游客模式）
            
        Returns:
            Dict: 包含答案、法条引用、会话ID等信息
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
                        "response_time": time.time() - start_time
                    }
            
            # 1. 检索相关法律条文（使用增强版混合检索）
            relevant_docs = search_law_knowledge_enhanced(question, top_k=top_k)
            logger.info(f"检索到 {len(relevant_docs)} 条相关法条（混合检索+重排序）")
            
            # 2. 检索相似案例（如果启用）
            similar_cases = []
            if include_similar_cases:
                similar_cases = search_similar_cases(question)
                logger.info(f"检索到 {len(similar_cases)} 个相似案例")
            
            # 3. 获取对话历史（仅真实登录用户，user_id > 0）
            history = []
            if user_id is not None and user_id > 0:
                history = self._get_conversation_history(session_id, user_id)
            
            # 4. 管理对话历史（摘要压缩）
            managed_history, was_summarized = manage_conversation_history(history)
            if was_summarized:
                logger.info("对话历史已进行摘要压缩")
            
            # 5. 生成AI回答（使用增强版，包含深度分析）
            model = getattr(request, 'model', 'tencent')  # 获取模型选择，默认腾讯元器
            full_answer = get_enhanced_ai_response(question, relevant_docs, managed_history, model)
            
            # 注意：增强版直接返回完整答案，不是流式响应
            
            # 6. 缓存答案
            if cache_service.enabled and get_config('redis.cache_qa_answers', True):
                cache_service.cache_qa_answer(question, full_answer, ttl=3600)
                logger.info(f"答案已缓存: {question[:50]}...")
            
            # 7. 保存问答记录到数据库（仅真实登录用户，user_id > 0）
            qa_id = None
            if user_id is not None and user_id > 0:
                qa_record = self._save_qa_record(
                    user_id=user_id,
                    question=question,
                    answer=full_answer,
                    relevant_laws=relevant_docs,
                    session_id=session_id
                )
                qa_id = qa_record.id
            
            # 8. 保存到向量数据库（用于相似案例检索）
            save_qa_to_history(question, full_answer)
            
            response_time = time.time() - start_time
            
            return {
                "answer": full_answer,
                "relevant_laws": self._format_relevant_laws(relevant_docs),
                "similar_cases": similar_cases if include_similar_cases else None,
                "session_id": session_id,
                "qa_id": qa_id,
                "response_time": round(response_time, 2),
                "guest_mode": user_id is None
            }
            
        except Exception as e:
            logger.error(f"问答处理异常: {e}", exc_info=True)
            raise ValueError(f"问答处理失败: {str(e)}")
    
    def ask_question_stream(self, request: LegalQuestionRequest, user_id: Optional[int] = None):
        """
        处理法律问题咨询（流式响应）
        
        Args:
            request: 问题请求
            user_id: 用户ID（可选，None表示游客模式）
            
        Yields:
            Dict: 流式响应数据
        """
        start_time = time.time()
        
        try:
            question = request.question
            session_id = request.session_id or str(uuid.uuid4())
            top_k = request.top_k or self.default_top_k
            include_similar_cases = request.include_similar_cases
            
            logger.info(f"处理流式问答: {question[:50]}... (游客模式: {user_id is None})")
            
            # 发送开始信号
            yield {
                "type": "start",
                "session_id": session_id,
                "message": "开始处理您的问题...",
                "guest_mode": user_id is None
            }
            
            # 1. 检索相关法律条文（使用增强版混合检索）
            yield {"type": "status", "message": "正在检索相关法条..."}
            relevant_docs = search_law_knowledge_enhanced(question, top_k=top_k)
            
            # 2. 检索相似案例
            similar_cases = []
            if include_similar_cases:
                yield {"type": "status", "message": "正在检索相似案例..."}
                similar_cases = search_similar_cases(question)
            
            # 3. 获取对话历史（仅真实登录用户，user_id > 0）
            history = []
            if user_id is not None and user_id > 0:
                history = self._get_conversation_history(session_id, user_id)
            managed_history, was_summarized = manage_conversation_history(history)
            if was_summarized:
                logger.info("对话历史已进行摘要压缩")
            
            # 4. 开始生成回答
            yield {"type": "status", "message": "正在生成回答..."}
            model = getattr(request, 'model', 'tencent')  # 获取模型选择，默认腾讯元器
            full_answer = get_enhanced_ai_response(question, relevant_docs, managed_history, model)
            
            # 模拟流式输出（将完整答案分块发送）
            chunk_size = 50  # 每次发送50个字符
            for i in range(0, len(full_answer), chunk_size):
                chunk = full_answer[i:i+chunk_size]
                yield {
                    "type": "chunk",
                    "content": chunk
                }
                # 可选：添加小延迟以模拟真实流式效果
                # import time
                # time.sleep(0.05)
            
            # 5. 保存问答记录（仅真实登录用户，user_id > 0）
            qa_id = None
            if user_id is not None and user_id > 0:
                qa_record = self._save_qa_record(
                    user_id=user_id,
                    question=question,
                    answer=full_answer,
                    relevant_laws=relevant_docs,
                    session_id=session_id
                )
                qa_id = qa_record.id
            
            # 6. 保存到向量数据库
            save_qa_to_history(question, full_answer)
            
            response_time = time.time() - start_time
            
            # 发送结束信号
            yield {
                "type": "end",
                "session_id": session_id,
                "qa_id": qa_id,
                "relevant_laws": self._format_relevant_laws(relevant_docs),
                "similar_cases": similar_cases if include_similar_cases else None,
                "response_time": round(response_time, 2),
                "guest_mode": user_id is None
            }
            
        except Exception as e:
            logger.error(f"流式问答异常: {e}", exc_info=True)
            yield {
                "type": "error",
                "message": f"处理失败: {str(e)}"
            }
    
    def get_conversation_history(self, session_id: str, user_id: int) -> Dict[str, Any]:
        """
        获取对话历史
        
        Args:
            session_id: 会话ID
            user_id: 用户ID
            
        Returns:
            Dict: 对话历史数据
        """
        try:
            # 从数据库获取对话历史
            qa_records = self.db.query(QAHistory).filter(
                QAHistory.user_id == user_id,
                QAHistory.session_id == session_id
            ).order_by(QAHistory.created_at.asc()).all()
            
            messages = []
            for record in qa_records:
                messages.append({
                    "id": record.id,
                    "question": record.question,
                    "answer": record.answer,
                    "relevant_laws": json.loads(record.relevant_laws) if record.relevant_laws else [],
                    "rating": record.rating,
                    "created_at": record.created_at.isoformat()
                })
            
            return {
                "session_id": session_id,
                "messages": messages,
                "total": len(messages)
            }
            
        except Exception as e:
            logger.error(f"获取对话历史异常: {e}", exc_info=True)
            raise ValueError(f"获取对话历史失败: {str(e)}")
    
    def get_user_qa_history(self, user_id: int, skip: int = 0, limit: int = 20) -> Dict[str, Any]:
        """
        获取用户的问答历史
        
        Args:
            user_id: 用户ID
            skip: 跳过的记录数
            limit: 返回的记录数
            
        Returns:
            Dict: 问答历史数据
        """
        try:
            # 查询总数
            total = self.db.query(QAHistory).filter(
                QAHistory.user_id == user_id
            ).count()
            
            # 查询记录
            qa_records = self.db.query(QAHistory).filter(
                QAHistory.user_id == user_id
            ).order_by(QAHistory.created_at.desc()).offset(skip).limit(limit).all()
            
            items = []
            for record in qa_records:
                items.append({
                    "id": record.id,
                    "question": record.question,
                    "answer": record.answer[:200] + "..." if len(record.answer) > 200 else record.answer,
                    "session_id": record.session_id,
                    "rating": record.rating,
                    "created_at": record.created_at.isoformat()
                })
            
            return {
                "total": total,
                "items": items,
                "skip": skip,
                "limit": limit
            }
            
        except Exception as e:
            logger.error(f"获取用户历史异常: {e}", exc_info=True)
            raise ValueError(f"获取用户历史失败: {str(e)}")
    
    def rate_qa(self, qa_id: int, user_id: int, rating: int) -> bool:
        """
        为问答记录评分
        
        Args:
            qa_id: 问答记录ID
            user_id: 用户ID
            rating: 评分（1-5）
            
        Returns:
            bool: 是否成功
        """
        try:
            qa_record = self.db.query(QAHistory).filter(
                QAHistory.id == qa_id,
                QAHistory.user_id == user_id
            ).first()
            
            if not qa_record:
                raise ValueError("问答记录不存在")
            
            qa_record.rating = rating
            self.db.commit()
            
            logger.info(f"用户 {user_id} 为问答 {qa_id} 评分: {rating}")
            return True
            
        except Exception as e:
            logger.error(f"评分异常: {e}", exc_info=True)
            self.db.rollback()
            return False
    
    def _get_conversation_history(self, session_id: str, user_id: int) -> List[Dict[str, str]]:
        """获取对话历史（内部格式）"""
        try:
            qa_records = self.db.query(QAHistory).filter(
                QAHistory.user_id == user_id,
                QAHistory.session_id == session_id
            ).order_by(QAHistory.created_at.asc()).limit(self.max_history_rounds * 2).all()
            
            history = []
            for record in qa_records:
                history.append({"role": "user", "content": record.question})
                history.append({"role": "assistant", "content": record.answer})
            
            return history
            
        except Exception as e:
            logger.error(f"获取对话历史异常: {e}")
            return []
    
    def _save_qa_record(self, user_id: int, question: str, answer: str, 
                       relevant_laws: List, session_id: str) -> QAHistory:
        """保存问答记录到数据库"""
        try:
            # 格式化法条用于存储
            formatted_laws = self._format_relevant_laws(relevant_laws)
            
            qa_record = QAHistory(
                user_id=user_id,
                question=question,
                answer=answer,
                relevant_laws=json.dumps(formatted_laws, ensure_ascii=False),
                session_id=session_id
            )
            
            self.db.add(qa_record)
            self.db.commit()
            self.db.refresh(qa_record)
            
            return qa_record
            
        except Exception as e:
            logger.error(f"保存问答记录异常: {e}", exc_info=True)
            self.db.rollback()
            raise
    
    def _format_relevant_laws(self, relevant_docs: List) -> List[Dict[str, str]]:
        """格式化相关法条"""
        formatted_laws = []
        
        for i, doc in enumerate(relevant_docs):
            # 检查是否是增强版返回的字典格式
            if isinstance(doc, dict):
                formatted_laws.append({
                    "title": doc.get('reference', f"相关法条 {i+1}"),
                    "content": doc.get('content', ''),
                    "source": doc.get('law_name', '法律知识库'),
                    "article_id": doc.get('article_id', ''),
                    "relevance_score": round(doc.get('score', 0), 2)
                })
            else:
                # 兼容旧格式（字符串）
                lines = doc.strip().split('\n')
                title = lines[0] if lines else f"相关法条 {i+1}"
                content = '\n'.join(lines[1:]) if len(lines) > 1 else doc
                
                formatted_laws.append({
                    "title": title,
                    "content": content,
                    "source": "法律知识库"
                })
        
        return formatted_laws