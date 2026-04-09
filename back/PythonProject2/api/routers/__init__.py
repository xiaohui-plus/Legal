"""
API路由模块
包含所有API endpoint的路由定义
"""

from .auth import router as auth_router
from .qa import router as qa_router
from .document import router as document_router
from .upload import router as upload_router
from .feedback import router as feedback_router
from .law_search import router as law_search_router
from .chat import router as chat_router
from .document_ai import router as document_ai_router

__all__ = [
    "auth_router",
    "qa_router",
    "document_router",
    "upload_router",
    "feedback_router",
    "law_search_router",
    "chat_router",
    "document_ai_router"
]
