"""
认证相关API路由
包括用户注册、登录、Token刷新等
"""

from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import Dict, Any

from api.database import get_db
from api.schemas import UserCreate, UserLogin, UserResponse, TokenResponse
from api.services.auth_service import AuthService, AuthError
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["认证"]
)


def get_client_info(request: Request) -> tuple:
    """获取客户端信息"""
    ip_address = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "unknown")
    return ip_address, user_agent


@router.post("/register", response_model=Dict[str, Any], status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    用户注册
    
    - **username**: 用户名（3-50字符，唯一）
    - **email**: 邮箱（唯一）
    - **password**: 密码（至少6字符，需包含大写字母、小写字母、数字中的至少两种）
    - **full_name**: 全名（可选）
    - **phone**: 手机号（可选）
    
    错误代码：
    - USERNAME_EXISTS: 用户名已存在
    - EMAIL_EXISTS: 邮箱已存在
    - WEAK_PASSWORD: 密码强度不足
    """
    try:
        auth_service = AuthService(db)
        user = auth_service.register_user(user_data)
        
        ip_address, _ = get_client_info(request)
        logger.info(f"用户注册成功: {user.username} from {ip_address}")
        
        return {
            "code": 201,
            "message": "注册成功",
            "data": {
                "user_id": user.id,
                "username": user.username,
                "email": user.email,
                "created_at": user.created_at.isoformat()
            }
        }
        
    except ValueError as e:
        error_code = str(e)
        error_messages = {
            AuthError.USERNAME_EXISTS: "用户名已存在",
            AuthError.EMAIL_EXISTS: "邮箱已存在",
            AuthError.WEAK_PASSWORD: "密码强度不足，需包含大写字母、小写字母、数字中的至少两种"
        }
        
        logger.warning(f"注册失败: {error_code}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": error_code,
                "message": error_messages.get(error_code, str(e))
            }
        )
    except Exception as e:
        logger.error(f"注册异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "INTERNAL_ERROR",
                "message": "注册失败，请稍后重试"
            }
        )


@router.post("/login", response_model=Dict[str, Any])
async def login(
    credentials: UserLogin,
    request: Request,
    db: Session = Depends(get_db)
):
    """
    用户登录
    
    - **username**: 用户名或邮箱
    - **password**: 密码
    
    返回JWT Token，有效期24小时
    
    错误代码：
    - INVALID_CREDENTIALS: 用户名或密码错误
    - ACCOUNT_DISABLED: 账号已被禁用
    - TOO_MANY_ATTEMPTS: 登录尝试次数过多，账号已被临时锁定
    - USER_NOT_FOUND: 用户不存在
    
    安全特性：
    - 登录失败5次后，账号将被锁定15分钟
    - 所有登录尝试都会被记录
    """
    try:
        ip_address, user_agent = get_client_info(request)
        
        auth_service = AuthService(db)
        token_data = auth_service.login(
            credentials.username, 
            credentials.password,
            ip_address,
            user_agent
        )
        
        logger.info(f"用户登录成功: {credentials.username} from {ip_address}")
        
        return {
            "code": 200,
            "message": "登录成功",
            "data": token_data
        }
        
    except ValueError as e:
        error_code = str(e)
        error_messages = {
            AuthError.INVALID_CREDENTIALS: "用户名或密码错误",
            AuthError.USER_NOT_FOUND: "用户不存在",
            AuthError.ACCOUNT_DISABLED: "账号已被禁用，请联系管理员",
            AuthError.ACCOUNT_LOCKED: "账号已被锁定",
            AuthError.TOO_MANY_ATTEMPTS: "登录尝试次数过多，账号已被临时锁定15分钟，请稍后再试"
        }
        
        ip_address, _ = get_client_info(request)
        logger.warning(f"登录失败: {credentials.username} from {ip_address}, 原因: {error_code}")
        
        # 根据错误类型返回不同的HTTP状态码
        status_code = status.HTTP_429_TOO_MANY_REQUESTS if error_code == AuthError.TOO_MANY_ATTEMPTS else status.HTTP_401_UNAUTHORIZED
        
        raise HTTPException(
            status_code=status_code,
            detail={
                "code": error_code,
                "message": error_messages.get(error_code, "登录失败")
            }
        )
    except Exception as e:
        logger.error(f"登录异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "INTERNAL_ERROR",
                "message": "登录失败，请稍后重试"
            }
        )


@router.post("/refresh", response_model=Dict[str, Any])
async def refresh_token(
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    刷新Token
    
    需要在请求头中携带有效的Token：
    Authorization: Bearer <token>
    
    返回新的Token
    """
    try:
        auth_service = AuthService(db)
        new_token = auth_service.refresh_token(current_user["user_id"])
        
        logger.info(f"Token刷新成功: user_id={current_user['user_id']}")
        
        return {
            "code": 200,
            "message": "Token刷新成功",
            "data": new_token
        }
        
    except ValueError as e:
        error_code = str(e)
        error_messages = {
            AuthError.USER_NOT_FOUND: "用户不存在",
            AuthError.ACCOUNT_DISABLED: "账号已被禁用"
        }
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={
                "code": error_code,
                "message": error_messages.get(error_code, "Token刷新失败")
            }
        )
    except Exception as e:
        logger.error(f"Token刷新异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "INTERNAL_ERROR",
                "message": "Token刷新失败"
            }
        )


@router.get("/me", response_model=Dict[str, Any])
async def get_current_user_info(
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取当前用户信息
    
    需要在请求头中携带有效的Token
    """
    try:
        auth_service = AuthService(db)
        user = auth_service.get_user_by_id(current_user["user_id"])
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "code": "USER_NOT_FOUND",
                    "message": "用户不存在"
                }
            )
        
        return {
            "code": 200,
            "message": "成功",
            "data": {
                "user_id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name,
                "phone": user.phone,
                "is_active": user.is_active,
                "created_at": user.created_at.isoformat()
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取用户信息异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "INTERNAL_ERROR",
                "message": "获取用户信息失败"
            }
        )


@router.get("/login-history", response_model=Dict[str, Any])
async def get_login_history(
    current_user: Dict = Depends(AuthService.get_current_user),
    db: Session = Depends(get_db)
):
    """
    获取当前用户的登录历史记录
    
    需要在请求头中携带有效的Token
    返回最近10次登录尝试记录
    """
    try:
        auth_service = AuthService(db)
        user = auth_service.get_user_by_id(current_user["user_id"])
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={
                    "code": "USER_NOT_FOUND",
                    "message": "用户不存在"
                }
            )
        
        # 获取登录历史
        attempts = auth_service.get_login_attempts(user.username, limit=10)
        
        history = [
            {
                "ip_address": attempt.ip_address,
                "success": attempt.success,
                "failure_reason": attempt.failure_reason,
                "created_at": attempt.created_at.isoformat()
            }
            for attempt in attempts
        ]
        
        return {
            "code": 200,
            "message": "成功",
            "data": {
                "username": user.username,
                "login_history": history
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取登录历史异常: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail={
                "code": "INTERNAL_ERROR",
                "message": "获取登录历史失败"
            }
        )
