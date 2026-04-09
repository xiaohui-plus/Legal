"""
统一日志模块
提供控制台和文件双输出，支持日志轮转
"""

import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from typing import Optional
from config_loader import get_config


class LoggerManager:
    """日志管理器"""
    
    _loggers = {}
    
    @classmethod
    def get_logger(cls, name: str = "legal_ai") -> logging.Logger:
        """
        获取日志记录器（单例模式）
        
        Args:
            name: 日志记录器名称
            
        Returns:
            logging.Logger实例
        """
        if name in cls._loggers:
            return cls._loggers[name]
        
        logger = cls._create_logger(name)
        cls._loggers[name] = logger
        return logger
    
    @classmethod
    def _create_logger(cls, name: str) -> logging.Logger:
        """创建日志记录器"""
        logger = logging.Logger(name)
        
        # 获取配置
        log_config = get_config('logging', {})
        level = log_config.get('level', 'INFO')
        log_format = log_config.get('format', 
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # 设置日志级别
        logger.setLevel(getattr(logging, level))
        
        # 创建格式化器
        formatter = logging.Formatter(log_format)
        
        # 1. 控制台处理器
        console_config = log_config.get('console', {})
        if console_config.get('enabled', True):
            console_handler = logging.StreamHandler(sys.stdout)
            console_level = console_config.get('level', 'INFO')
            console_handler.setLevel(getattr(logging, console_level))
            console_handler.setFormatter(formatter)
            logger.addHandler(console_handler)
        
        # 2. 文件处理器（按大小轮转）
        file_config = log_config.get('file', {})
        if file_config.get('enabled', True):
            log_file = Path(file_config.get('path', './logs/app.log'))
            log_file.parent.mkdir(parents=True, exist_ok=True)
            
            file_handler = RotatingFileHandler(
                filename=str(log_file),
                maxBytes=file_config.get('max_bytes', 10485760),  # 10MB
                backupCount=file_config.get('backup_count', 5),
                encoding='utf-8'
            )
            file_level = file_config.get('level', 'DEBUG')
            file_handler.setLevel(getattr(logging, file_level))
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        
        # 3. 按时间轮转的处理器（暂时禁用避免文件锁定问题）
        rotating_config = log_config.get('rotating', {})
        if rotating_config.get('enabled', False) and False:  # 暂时禁用
            log_dir = Path(get_config('paths.logs', './logs'))
            log_dir.mkdir(parents=True, exist_ok=True)
            
            rotating_handler = TimedRotatingFileHandler(
                filename=str(log_dir / 'app_daily.log'),
                when=rotating_config.get('when', 'midnight'),
                interval=rotating_config.get('interval', 1),
                backupCount=rotating_config.get('backup_count', 30),
                encoding='utf-8'
            )
            rotating_handler.setFormatter(formatter)
            logger.addHandler(rotating_handler)
            logger.addHandler(rotating_handler)
        
        return logger


# 全局日志实例
logger = LoggerManager.get_logger()


# 便捷函数
def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    获取日志记录器的便捷函数
    
    Args:
        name: 日志记录器名称，如果为None则返回默认logger
        
    Returns:
        logging.Logger实例
        
    Examples:
        >>> from logger import get_logger
        >>> logger = get_logger('my_module')
        >>> logger.info('这是一条信息')
        >>> logger.error('这是一条错误')
    """
    if name:
        return LoggerManager.get_logger(name)
    return logger


def log_function_call(func):
    """
    装饰器：记录函数调用
    
    Examples:
        >>> @log_function_call
        >>> def my_function(a, b):
        >>>     return a + b
    """
    def wrapper(*args, **kwargs):
        func_logger = get_logger(func.__module__)
        func_logger.debug(f"调用函数: {func.__name__}")
        try:
            result = func(*args, **kwargs)
            func_logger.debug(f"函数 {func.__name__} 执行成功")
            return result
        except Exception as e:
            func_logger.error(f"函数 {func.__name__} 执行失败: {e}", exc_info=True)
            raise
    return wrapper


def log_exception(exc_type, exc_value, exc_traceback):
    """
    全局异常处理器
    
    使用方法：
        import sys
        sys.excepthook = log_exception
    """
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return
    
    logger.critical(
        "未捕获的异常",
        exc_info=(exc_type, exc_value, exc_traceback)
    )


if __name__ == "__main__":
    # 测试日志功能
    print("🔧 测试日志功能...")
    
    test_logger = get_logger('test')
    
    test_logger.debug("这是一条调试信息")
    test_logger.info("这是一条普通信息")
    test_logger.warning("这是一条警告信息")
    test_logger.error("这是一条错误信息")
    
    # 测试装饰器
    @log_function_call
    def test_function(x, y):
        return x + y
    
    result = test_function(1, 2)
    print(f"\n✅ 日志功能测试完成！结果: {result}")
    print(f"✅ 日志文件位置: {get_config('logging.file.path', './logs/app.log')}")
