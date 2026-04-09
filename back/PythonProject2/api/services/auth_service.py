"""
认证服务
处理用户注册、登录、Token验证等业务逻辑
"""

from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from sqlalchemy import func
from jose import JWTError, jwt
import bcrypt

from api.database import get_db
from api.models import User, LoginAttempt
from api.schemas import UserCreate
from config_loader import get_config
from logger import get_logger

logger = get_logger(__name__)

# HTTP Bearer认证
security = HTTPBearer()


class AuthError:
    """认证错误代码"""
    INVALID_CREDENTIALS = "INVALID_CREDENTIALS"
    USER_NOT_FOUND = "USER_NOT_FOUND"
    ACCOUNT_DISABLED = "ACCOUNT_DISABLED"
    ACCOUNT_LOCKED = "ACCOUNT_LOCKED"
    TOO_MANY_ATTEMPTS = "TOO_MANY_ATTEMPTS"
    WEAK_PASSWORD = "WEAK_PASSWORD"
    USERNAME_EXISTS = "USERNAME_EXISTS"
    EMAIL_EXISTS = "EMAIL_EXISTS"
    INVALID_TOKEN = "INVALID_TOKEN"
    TOKEN_EXPIRED = "TOKEN_EXPIRED"


class AuthService:
    """认证服务类"""
    
    # 登录限流配置
    MAX_LOGIN_ATTEMPTS = 5  # 最大尝试次数
    LOCKOUT_DURATION = 15  # 锁定时长（分钟）
    ATTEMPT_WINDOW = 15  # 统计窗口（分钟）
    
    def __init__(self, db: Session):
        self.db = db
        self.secret_key = get_config('server.jwt.secret_key', 'your-secret-key-here')
        self.algorithm = get_config('server.jwt.algorithm', 'HS256')
        self.access_token_expire_minutes = get_config('server.jwt.access_token_expire_minutes', 1440)
    
    @staticmethod
    def hash_password(password: str) -> str:
        """密码加密"""
        # 使用bcrypt直接加密，避免passlib的问题
        password_bytes = password.encode('utf-8')
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(password_bytes, salt)
        return hashed.decode('utf-8')
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """验证密码"""
        password_bytes = plain_password.encode('utf-8')
        hashed_bytes = hashed_password.encode('utf-8')
        return bcrypt.checkpw(password_bytes, hashed_bytes)
    
    def create_access_token(self, data: dict) -> str:
        """创建JWT Token"""
        to_encode = data.copy()
        expire = datetime.utcnow() + timedelta(minutes=self.access_token_expire_minutes)
        to_encode.update({"exp": expire, "iat": datetime.utcnow()})
        
        encoded_jwt = jwt.encode(to_encode, self.secret_key, algorithm=self.algorithm)
        return encoded_jwt
    
    def decode_token(self, token: str) -> Dict:
        """解码JWT Token"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=[self.algorithm])
            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Token已过期")
            raise ValueError(AuthError.TOKEN_EXPIRED)
        except JWTError as e:
            logger.warning(f"Token解码失败: {e}")
            raise ValueError(AuthError.INVALID_TOKEN)
    
    def check_rate_limit(self, username: str, ip_address: str) -> Tuple[bool, Optional[str]]:
        """
        检查登录速率限制
        
        Returns:
            (is_allowed, error_code): 是否允许登录，错误代码
        """
        # 获取时间窗口内的失败尝试次数
        window_start = datetime.utcnow() - timedelta(minutes=self.ATTEMPT_WINDOW)
        
        failed_attempts = self.db.query(LoginAttempt).filter(
            LoginAttempt.username == username,
            LoginAttempt.success == False,
            LoginAttempt.created_at >= window_start
        ).count()
        
        if failed_attempts >= self.MAX_LOGIN_ATTEMPTS:
            # 检查最后一次失败是否在锁定期内
            last_attempt = self.db.query(LoginAttempt).filter(
                LoginAttempt.username == username,
                LoginAttempt.success == False
            ).order_by(LoginAttempt.created_at.desc()).first()
            
            if last_attempt:
                lockout_end = last_attempt.created_at + timedelta(minutes=self.LOCKOUT_DURATION)
                if datetime.utcnow() < lockout_end:
                    remaining_minutes = int((lockout_end - datetime.utcnow()).total_seconds() / 60)
                    logger.warning(f"用户 {username} 登录尝试过多，已锁定。剩余时间: {remaining_minutes}分钟")
                    return False, AuthError.TOO_MANY_ATTEMPTS
        
        return True, None
    
    def record_login_attempt(
        self, 
        username: str, 
        ip_address: str, 
        user_agent: str,
        success: bool,
        failure_reason: Optional[str] = None
    ):
        """记录登录尝试"""
        try:
            attempt = LoginAttempt(
                username=username,
                ip_address=ip_address,
                user_agent=user_agent[:500] if user_agent else None,
                success=success,
                failure_reason=failure_reason
            )
            self.db.add(attempt)
            self.db.commit()
        except Exception as e:
            logger.error(f"记录登录尝试失败: {e}")
            self.db.rollback()
    
    def register_user(self, user_data: UserCreate) -> User:
        """
        用户注册
        
        Args:
            user_data: 用户注册数据
            
        Returns:
            User: 创建的用户对象
            
        Raises:
            ValueError: 用户名或邮箱已存在
        """
        # 检查用户名是否已存在
        existing_user = self.db.query(User).filter(
            User.username == user_data.username
        ).first()
        
        if existing_user:
            raise ValueError(AuthError.USERNAME_EXISTS)
        
        # 检查邮箱是否已存在
        existing_email = self.db.query(User).filter(
            User.email == user_data.email
        ).first()
        
        if existing_email:
            raise ValueError(AuthError.EMAIL_EXISTS)
        
        # 创建新用户（确保密码不超过72字节）
        password = user_data.password
        if len(password.encode('utf-8')) > 72:
            password = password[:50]  # 保守截断
            
        hashed_password = self.hash_password(password)
        new_user = User(
            username=user_data.username,
            email=user_data.email,
            hashed_password=hashed_password,
            full_name=user_data.full_name,
            phone=user_data.phone
        )
        
        self.db.add(new_user)
        self.db.commit()
        self.db.refresh(new_user)
        
        logger.info(f"新用户注册成功: {new_user.username}")
        return new_user
    
    def login(
        self, 
        username: str, 
        password: str,
        ip_address: str = "unknown",
        user_agent: str = "unknown"
    ) -> Dict:
        """
        用户登录
        
        Args:
            username: 用户名或邮箱
            password: 密码
            ip_address: IP地址
            user_agent: 用户代理
            
        Returns:
            Dict: Token信息
            
        Raises:
            ValueError: 登录失败，包含错误代码
        """
        # 检查速率限制
        is_allowed, error_code = self.check_rate_limit(username, ip_address)
        if not is_allowed:
            self.record_login_attempt(username, ip_address, user_agent, False, error_code)
            raise ValueError(error_code)
        
        # 查找用户（支持用户名或邮箱登录）
        user = self.db.query(User).filter(
            (User.username == username) | (User.email == username)
        ).first()
        
        if not user:
            self.record_login_attempt(username, ip_address, user_agent, False, AuthError.USER_NOT_FOUND)
            raise ValueError(AuthError.INVALID_CREDENTIALS)
        
        # 验证密码
        if not self.verify_password(password, user.hashed_password):
            self.record_login_attempt(username, ip_address, user_agent, False, AuthError.INVALID_CREDENTIALS)
            raise ValueError(AuthError.INVALID_CREDENTIALS)
        
        # 检查用户是否激活
        if not user.is_active:
            self.record_login_attempt(username, ip_address, user_agent, False, AuthError.ACCOUNT_DISABLED)
            raise ValueError(AuthError.ACCOUNT_DISABLED)
        
        # 登录成功，记录
        self.record_login_attempt(username, ip_address, user_agent, True)
        
        # 生成Token
        access_token = self.create_access_token(
            data={"sub": str(user.id), "username": user.username}
        )
        
        logger.info(f"用户登录成功: {user.username} from {ip_address}")
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": self.access_token_expire_minutes * 60,
            "user": {
                "user_id": user.id,
                "username": user.username,
                "email": user.email,
                "full_name": user.full_name
            }
        }
    
    def refresh_token(self, user_id: int) -> Dict:
        """
        刷新Token
        
        Args:
            user_id: 用户ID
            
        Returns:
            Dict: 新的Token信息
        """
        user = self.get_user_by_id(user_id)
        if not user:
            raise ValueError(AuthError.USER_NOT_FOUND)
        
        if not user.is_active:
            raise ValueError(AuthError.ACCOUNT_DISABLED)
        
        # 生成新Token
        access_token = self.create_access_token(
            data={"sub": str(user.id), "username": user.username}
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": self.access_token_expire_minutes * 60
        }
    
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        """根据ID获取用户"""
        return self.db.query(User).filter(User.id == user_id).first()
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        """根据用户名获取用户"""
        return self.db.query(User).filter(User.username == username).first()
    
    def get_login_attempts(self, username: str, limit: int = 10) -> list:
        """获取用户的登录尝试记录"""
        return self.db.query(LoginAttempt).filter(
            LoginAttempt.username == username
        ).order_by(LoginAttempt.created_at.desc()).limit(limit).all()
    
    @staticmethod
    async def get_current_user(
        credentials: HTTPAuthorizationCredentials = Depends(security),
        db: Session = Depends(get_db)
    ) -> Dict:
        """
        获取当前用户（依赖注入）- 游客模式（无需登录）
        
        用于需要认证的API endpoint
        现在总是返回一个虚拟游客用户，无需真实登录
        
        使用方法：
            @router.get("/protected")
            async def protected_route(
                current_user: Dict = Depends(AuthService.get_current_user)
            ):
                return {"user_id": current_user["user_id"]}
        """
        # 游客模式：总是返回虚拟用户，无需验证Token
        logger.debug("使用游客模式访问受保护资源")
        return {
            "user_id": 0,  # 虚拟用户ID
            "username": "guest",  # 虚拟用户名
            "is_guest": True  # 标记为游客
        }
    
    @staticmethod
    async def get_current_user_optional(
        credentials: Optional[HTTPAuthorizationCredentials] = Depends(HTTPBearer(auto_error=False)),
        db: Session = Depends(get_db)
    ) -> Optional[Dict]:
        """
        获取当前用户（可选认证）- 游客模式
        
        总是返回虚拟游客用户，无需Token
        用于可选认证的API endpoint
        
        使用方法：
            @router.get("/optional-auth")
            async def optional_route(
                current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional)
            ):
                if current_user:
                    return {"user_id": current_user["user_id"], "logged_in": True}
                else:
                    return {"user_id": None, "logged_in": False}
        """
        # 游客模式：总是返回虚拟游客用户
        logger.debug("使用游客模式访问可选认证资源")
        return {
            "user_id": 0,  # 虚拟用户ID
            "username": "guest",  # 虚拟用户名
            "is_guest": True  # 标记为游客
        }
