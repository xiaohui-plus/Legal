"""
Redis缓存服务

提供缓存管理功能，用于提升系统性能
"""

import logging
import json
import hashlib
from typing import Any, Optional, Union
from datetime import timedelta

try:
    import redis
    from redis import Redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    logging.warning("Redis not available. Install with: pip install redis")


logger = logging.getLogger(__name__)


class CacheService:
    """Redis缓存服务"""
    
    def __init__(self, host='localhost', port=6379, db=0, password=None, 
                 default_ttl=3600, enabled=True):
        """
        初始化缓存服务
        
        Args:
            host: Redis主机地址
            port: Redis端口
            db: Redis数据库编号
            password: Redis密码
            default_ttl: 默认过期时间（秒）
            enabled: 是否启用缓存
        """
        self.enabled = enabled and REDIS_AVAILABLE
        self.default_ttl = default_ttl
        self.redis_client: Optional[Redis] = None
        
        if not REDIS_AVAILABLE:
            logger.warning("Redis库未安装，缓存功能不可用")
            self.enabled = False
            return
        
        if not self.enabled:
            logger.info("缓存功能已禁用")
            return
        
        try:
            # 连接Redis
            self.redis_client = redis.Redis(
                host=host,
                port=port,
                db=db,
                password=password,
                decode_responses=True,  # 自动解码为字符串
                socket_connect_timeout=5,
                socket_timeout=5
            )
            
            # 测试连接
            self.redis_client.ping()
            logger.info(f"Redis缓存服务初始化成功 ({host}:{port}/{db})")
            
        except Exception as e:
            logger.warning(f"Redis连接失败，缓存功能不可用: {str(e)}")
            self.enabled = False
            self.redis_client = None
    
    def _generate_key(self, prefix: str, *args, **kwargs) -> str:
        """
        生成缓存键
        
        Args:
            prefix: 键前缀
            *args: 位置参数
            **kwargs: 关键字参数
            
        Returns:
            缓存键
        """
        # 将参数转换为字符串
        key_parts = [prefix]
        
        for arg in args:
            key_parts.append(str(arg))
        
        for k, v in sorted(kwargs.items()):
            key_parts.append(f"{k}={v}")
        
        # 生成键
        key_str = ":".join(key_parts)
        
        # 如果键太长，使用哈希
        if len(key_str) > 200:
            hash_str = hashlib.md5(key_str.encode()).hexdigest()
            return f"{prefix}:hash:{hash_str}"
        
        return key_str
    
    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值
        
        Args:
            key: 缓存键
            
        Returns:
            缓存值，不存在返回None
        """
        if not self.enabled or not self.redis_client:
            return None
        
        try:
            value = self.redis_client.get(key)
            if value is None:
                return None
            
            # 尝试解析JSON
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
                
        except Exception as e:
            logger.error(f"获取缓存失败 ({key}): {str(e)}")
            return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> bool:
        """
        设置缓存值
        
        Args:
            key: 缓存键
            value: 缓存值
            ttl: 过期时间（秒），None使用默认值
            
        Returns:
            是否成功
        """
        if not self.enabled or not self.redis_client:
            return False
        
        try:
            # 序列化值
            if isinstance(value, (dict, list, tuple)):
                value_str = json.dumps(value, ensure_ascii=False)
            else:
                value_str = str(value)
            
            # 设置缓存
            ttl = ttl or self.default_ttl
            self.redis_client.setex(key, ttl, value_str)
            return True
            
        except Exception as e:
            logger.error(f"设置缓存失败 ({key}): {str(e)}")
            return False
    
    def delete(self, key: str) -> bool:
        """
        删除缓存
        
        Args:
            key: 缓存键
            
        Returns:
            是否成功
        """
        if not self.enabled or not self.redis_client:
            return False
        
        try:
            self.redis_client.delete(key)
            return True
        except Exception as e:
            logger.error(f"删除缓存失败 ({key}): {str(e)}")
            return False
    
    def exists(self, key: str) -> bool:
        """
        检查缓存是否存在
        
        Args:
            key: 缓存键
            
        Returns:
            是否存在
        """
        if not self.enabled or not self.redis_client:
            return False
        
        try:
            return bool(self.redis_client.exists(key))
        except Exception as e:
            logger.error(f"检查缓存失败 ({key}): {str(e)}")
            return False
    
    def clear_pattern(self, pattern: str) -> int:
        """
        清除匹配模式的所有缓存
        
        Args:
            pattern: 键模式（支持通配符*）
            
        Returns:
            删除的键数量
        """
        if not self.enabled or not self.redis_client:
            return 0
        
        try:
            keys = self.redis_client.keys(pattern)
            if keys:
                return self.redis_client.delete(*keys)
            return 0
        except Exception as e:
            logger.error(f"清除缓存失败 ({pattern}): {str(e)}")
            return 0
    
    def get_ttl(self, key: str) -> int:
        """
        获取缓存剩余过期时间
        
        Args:
            key: 缓存键
            
        Returns:
            剩余秒数，-1表示永不过期，-2表示不存在
        """
        if not self.enabled or not self.redis_client:
            return -2
        
        try:
            return self.redis_client.ttl(key)
        except Exception as e:
            logger.error(f"获取TTL失败 ({key}): {str(e)}")
            return -2
    
    def increment(self, key: str, amount: int = 1) -> Optional[int]:
        """
        增加计数器
        
        Args:
            key: 缓存键
            amount: 增加量
            
        Returns:
            新值
        """
        if not self.enabled or not self.redis_client:
            return None
        
        try:
            return self.redis_client.incrby(key, amount)
        except Exception as e:
            logger.error(f"增加计数器失败 ({key}): {str(e)}")
            return None
    
    def cache_qa_answer(self, question: str, answer: str, ttl: int = 3600) -> bool:
        """
        缓存问答结果
        
        Args:
            question: 问题
            answer: 答案
            ttl: 过期时间（秒）
            
        Returns:
            是否成功
        """
        key = self._generate_key("qa", question=question)
        return self.set(key, answer, ttl)
    
    def get_cached_qa_answer(self, question: str) -> Optional[str]:
        """
        获取缓存的问答结果
        
        Args:
            question: 问题
            
        Returns:
            答案，不存在返回None
        """
        key = self._generate_key("qa", question=question)
        return self.get(key)
    
    def cache_user_token(self, user_id: int, token_data: dict, ttl: int = 3600) -> bool:
        """
        缓存用户Token验证结果
        
        Args:
            user_id: 用户ID
            token_data: Token数据
            ttl: 过期时间（秒）
            
        Returns:
            是否成功
        """
        key = self._generate_key("token", user_id=user_id)
        return self.set(key, token_data, ttl)
    
    def get_cached_user_token(self, user_id: int) -> Optional[dict]:
        """
        获取缓存的用户Token
        
        Args:
            user_id: 用户ID
            
        Returns:
            Token数据，不存在返回None
        """
        key = self._generate_key("token", user_id=user_id)
        return self.get(key)
    
    def cache_document_template(self, template_id: str, template_data: dict, ttl: int = 7200) -> bool:
        """
        缓存文书模板配置
        
        Args:
            template_id: 模板ID
            template_data: 模板数据
            ttl: 过期时间（秒）
            
        Returns:
            是否成功
        """
        key = self._generate_key("template", template_id=template_id)
        return self.set(key, template_data, ttl)
    
    def get_cached_document_template(self, template_id: str) -> Optional[dict]:
        """
        获取缓存的文书模板
        
        Args:
            template_id: 模板ID
            
        Returns:
            模板数据，不存在返回None
        """
        key = self._generate_key("template", template_id=template_id)
        return self.get(key)
    
    def get_stats(self) -> dict:
        """
        获取缓存统计信息
        
        Returns:
            统计信息字典
        """
        if not self.enabled or not self.redis_client:
            return {
                "enabled": False,
                "message": "缓存服务不可用"
            }
        
        try:
            info = self.redis_client.info()
            return {
                "enabled": True,
                "connected_clients": info.get("connected_clients", 0),
                "used_memory": info.get("used_memory_human", "0"),
                "total_keys": self.redis_client.dbsize(),
                "uptime_days": info.get("uptime_in_days", 0)
            }
        except Exception as e:
            logger.error(f"获取统计信息失败: {str(e)}")
            return {
                "enabled": False,
                "error": str(e)
            }


# 创建全局实例
# 从配置文件读取Redis配置
try:
    from config_loader import get_config
    
    redis_config = {
        "host": get_config("redis.host", "localhost"),
        "port": get_config("redis.port", 6379),
        "db": get_config("redis.db", 0),
        "password": get_config("redis.password", None),
        "default_ttl": get_config("redis.default_ttl", 3600),
        "enabled": get_config("redis.enabled", False)  # 默认禁用，需要手动启用
    }
    
    cache_service = CacheService(**redis_config)
except Exception as e:
    logger.warning(f"缓存服务初始化失败: {str(e)}")
    cache_service = CacheService(enabled=False)
