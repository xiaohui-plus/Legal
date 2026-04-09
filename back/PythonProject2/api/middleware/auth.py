"""
JWT认证中间件
处理Token验证和用户认证
"""

from fastapi import Request, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from logger import get_logger

logger = get_logger(__name__)

# HTTP Bearer认证方案
security = HTTPBearer(auto_error=False)


class JWTMiddleware:
    """JWT认证中间件类"""
    
    def __init__(self):
        self.logger = logger
    
    async def __call__(self, request: Request, call_next):
        """中间件处理函数"""
        # 所有路由都允许访问（无需认证）
        # 这是一个无操作中间件，仅用于兼容性
        response = await call_next(request)
        return response


# 创建中间件实例
jwt_middleware = JWTMiddleware()