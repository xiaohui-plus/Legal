"""
工具函数模块
提供通用的辅助函数
"""

from typing import Any, Dict, Optional
from datetime import datetime, timedelta
from passlib.context import CryptContext
from jose import JWTError, jwt
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from config_loader import get_config
from logger import get_logger

logger = get_logger(__name__)

# 密码加密上下文
# 使用pbkdf2_sha256作为主要方案（更稳定，无bcrypt版本兼容问题）
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")


# ==================== 密码处理 ====================

def hash_password(password: str) -> str:
    """
    对密码进行哈希加密
    
    Args:
        password: 明文密码
        
    Returns:
        加密后的密码
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码
    
    Args:
        plain_password: 明文密码
        hashed_password: 加密后的密码
        
    Returns:
        是否匹配
    """
    return pwd_context.verify(plain_password, hashed_password)


# ==================== JWT Token处理 ====================

def create_access_token(data: Dict[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """
    创建访问令牌
    
    Args:
        data: 要编码的数据（通常包含user_id, username等）
        expires_delta: 过期时间增量
        
    Returns:
        JWT token字符串
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        # 从配置读取默认过期时间
        minutes = get_config('server.jwt.access_token_expire_minutes', 1440)
        expire = datetime.utcnow() + timedelta(minutes=minutes)
    
    to_encode.update({"exp": expire})
    
    secret_key = get_config('server.jwt.secret_key')
    algorithm = get_config('server.jwt.algorithm', 'HS256')
    
    encoded_jwt = jwt.encode(to_encode, secret_key, algorithm=algorithm)
    return encoded_jwt


def create_refresh_token(data: Dict[str, Any]) -> str:
    """
    创建刷新令牌
    
    Args:
        data: 要编码的数据
        
    Returns:
        JWT refresh token字符串
    """
    to_encode = data.copy()
    
    # 从配置读取刷新令牌过期时间
    days = get_config('server.jwt.refresh_token_expire_days', 30)
    expire = datetime.utcnow() + timedelta(days=days)
    
    to_encode.update({"exp": expire, "type": "refresh"})
    
    secret_key = get_config('server.jwt.secret_key')
    algorithm = get_config('server.jwt.algorithm', 'HS256')
    
    encoded_jwt = jwt.encode(to_encode, secret_key, algorithm=algorithm)
    return encoded_jwt


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    """
    解码JWT token
    
    Args:
        token: JWT token字符串
        
    Returns:
        解码后的数据，失败返回None
    """
    try:
        secret_key = get_config('server.jwt.secret_key')
        algorithm = get_config('server.jwt.algorithm', 'HS256')
        
        payload = jwt.decode(token, secret_key, algorithms=[algorithm])
        return payload
        
    except JWTError as e:
        logger.warning(f"Token解码失败: {e}")
        return None


# ==================== 响应格式化 ====================

def success_response(data: Any = None, message: str = "success", code: int = 200) -> Dict[str, Any]:
    """
    成功响应格式化
    
    Args:
        data: 响应数据
        message: 响应消息
        code: 状态码
        
    Returns:
        格式化的响应字典
    """
    return {
        "code": code,
        "message": message,
        "data": data
    }


def error_response(message: str, code: int = 400, error: Optional[str] = None) -> Dict[str, Any]:
    """
    错误响应格式化
    
    Args:
        message: 错误消息
        code: 错误码
        error: 详细错误信息（仅调试模式）
        
    Returns:
        格式化的错误响应字典
    """
    response = {
        "code": code,
        "message": message,
        "data": None
    }
    
    if error and get_config('server.debug', False):
        response["error"] = error
    
    return response


# ==================== 文件处理 ====================

def generate_unique_filename(original_filename: str) -> str:
    """
    生成唯一的文件名
    
    Args:
        original_filename: 原始文件名
        
    Returns:
        唯一文件名
    """
    import uuid
    from pathlib import Path
    
    # 获取文件扩展名
    ext = Path(original_filename).suffix
    
    # 生成UUID
    unique_id = uuid.uuid4().hex
    
    # 添加时间戳
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    return f"{timestamp}_{unique_id}{ext}"


def get_file_size_mb(file_size_bytes: int) -> float:
    """
    将文件大小从字节转换为MB
    
    Args:
        file_size_bytes: 文件大小（字节）
        
    Returns:
        文件大小（MB）
    """
    return round(file_size_bytes / (1024 * 1024), 2)


def validate_file_extension(filename: str, allowed_extensions: Optional[list] = None) -> bool:
    """
    验证文件扩展名
    
    Args:
        filename: 文件名
        allowed_extensions: 允许的扩展名列表
        
    Returns:
        是否合法
    """
    if allowed_extensions is None:
        allowed_extensions = get_config('server.upload.allowed_extensions', [])
    
    ext = Path(filename).suffix.lower()
    return ext in allowed_extensions


# ==================== 数据验证 ====================

def validate_phone(phone: str) -> bool:
    """
    验证手机号格式（简单验证）
    
    Args:
        phone: 手机号
        
    Returns:
        是否合法
    """
    import re
    pattern = r'^1[3-9]\d{9}$'
    return bool(re.match(pattern, phone))


def mask_sensitive_data(data: str, mask_char: str = "*", keep_start: int = 3, keep_end: int = 4) -> str:
    """
    脱敏处理敏感数据
    
    Args:
        data: 原始数据
        mask_char: 掩码字符
        keep_start: 保留开头字符数
        keep_end: 保留结尾字符数
        
    Returns:
        脱敏后的数据
    """
    if len(data) <= keep_start + keep_end:
        return mask_char * len(data)
    
    return data[:keep_start] + mask_char * (len(data) - keep_start - keep_end) + data[-keep_end:]


# ==================== 分页处理 ====================

def calculate_pagination(total: int, page: int, page_size: int) -> Dict[str, Any]:
    """
    计算分页信息
    
    Args:
        total: 总记录数
        page: 当前页码
        page_size: 每页大小
        
    Returns:
        分页信息字典
    """
    total_pages = (total + page_size - 1) // page_size
    
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "has_next": page < total_pages,
        "has_prev": page > 1
    }


if __name__ == "__main__":
    # 测试工具函数
    print("🔧 测试工具函数...")
    
    # 测试密码加密
    password = "test123456"
    hashed = hash_password(password)
    print(f"✅ 密码加密: {hashed[:20]}...")
    print(f"✅ 密码验证: {verify_password(password, hashed)}")
    
    # 测试JWT
    token_data = {"user_id": 1, "username": "test"}
    access_token = create_access_token(token_data)
    print(f"✅ Access Token: {access_token[:30]}...")
    
    decoded = decode_token(access_token)
    print(f"✅ Token解码: {decoded}")
    
    # 测试响应格式化
    success = success_response({"id": 1, "name": "test"})
    print(f"✅ 成功响应: {success}")
    
    error = error_response("测试错误", code=400)
    print(f"✅ 错误响应: {error}")
    
    # 测试文件名生成
    unique_name = generate_unique_filename("test.pdf")
    print(f"✅ 唯一文件名: {unique_name}")
    
    # 测试脱敏
    phone = "13812345678"
    masked = mask_sensitive_data(phone)
    print(f"✅ 手机号脱敏: {phone} -> {masked}")
