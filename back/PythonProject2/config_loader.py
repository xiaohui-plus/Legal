"""
统一配置加载模块
支持从 config.yaml 和环境变量加载配置
"""

import os
import yaml
from pathlib import Path
from typing import Any, Dict, Optional
from dotenv import load_dotenv


class ConfigLoader:
    """配置加载器"""
    
    _instance = None
    _config: Dict[str, Any] = {}
    
    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        """初始化配置加载器"""
        if not self._config:  # 只加载一次
            self._load_config()
    
    def _load_config(self):
        """加载配置文件"""
        # 1. 加载环境变量（支持从不同目录运行）
        env_paths = [
            Path(".env"),  # 当前目录
            Path("../.env"),  # 上级目录
            Path(__file__).parent / ".env",  # 脚本所在目录
        ]
        
        for env_path in env_paths:
            if env_path.exists():
                load_dotenv(env_path)
                break
        else:
            load_dotenv()  # 尝试默认加载
        
        # 2. 查找 config.yaml（支持从不同目录运行）
        config_paths = [
            Path("config.yaml"),  # 当前目录
            Path("../config.yaml"),  # 上级目录
            Path(__file__).parent / "config.yaml",  # 脚本所在目录
        ]
        
        config_path = None
        for path in config_paths:
            if path.exists():
                config_path = path
                break
        
        if not config_path:
            raise FileNotFoundError(
                "配置文件 config.yaml 不存在！请先创建配置文件。"
            )
        
        with open(config_path, 'r', encoding='utf-8') as f:
            self._config = yaml.safe_load(f)
        
        # 3. 用环境变量覆盖配置
        self._override_with_env()
        
        # 4. 验证必要配置
        self._validate_config()
        
        # 5. 创建必要的目录
        self._create_directories()
    
    def _override_with_env(self):
        """用环境变量覆盖配置中的占位符"""
        # API密钥
        if 'api' in self._config:
            if 'zhipu' in self._config['api']:
                # 优先从ZHIPU_API_KEY读取，如果没有则尝试从XiaoZhiai-api-key读取
                api_key = os.getenv('ZHIPU_API_KEY') or os.getenv('XiaoZhiai-api-key')
                if api_key:
                    self._config['api']['zhipu']['api_key'] = api_key
            
            if 'qwen' in self._config['api']:
                api_key = os.getenv('DASHSCOPE_API_KEY')
                if api_key:
                    self._config['api']['qwen']['api_key'] = api_key
            
            if 'tencent_yuanqi' in self._config['api']:
                api_key = os.getenv('TENCENT_YUANQI_API_KEY')
                if api_key:
                    self._config['api']['tencent_yuanqi']['api_key'] = api_key
                
                assistant_id = os.getenv('TENCENT_YUANQI_ASSISTANT_ID')
                if assistant_id:
                    self._config['api']['tencent_yuanqi']['assistant_id'] = assistant_id
            
            # 讯飞ASR配置
            if 'xfyun_asr' in self._config['api']:
                xfyun_appid = os.getenv('XFYUN_APPID')
                if xfyun_appid:
                    self._config['api']['xfyun_asr']['appid'] = xfyun_appid
                
                xfyun_api_key = os.getenv('XFYUN_API_KEY')
                if xfyun_api_key:
                    self._config['api']['xfyun_asr']['api_key'] = xfyun_api_key
                
                xfyun_api_secret = os.getenv('XFYUN_API_SECRET')
                if xfyun_api_secret:
                    self._config['api']['xfyun_asr']['api_secret'] = xfyun_api_secret
            
            # 讯飞OCR配置
            if 'image_analysis' in self._config['api'] and 'xfyun_ocr' in self._config['api']['image_analysis']:
                xfyun_appid = os.getenv('XFYUN_APPID')
                if xfyun_appid:
                    self._config['api']['image_analysis']['xfyun_ocr']['appid'] = xfyun_appid
                
                xfyun_api_key = os.getenv('XFYUN_API_KEY')
                if xfyun_api_key:
                    self._config['api']['image_analysis']['xfyun_ocr']['api_key'] = xfyun_api_key
                
                xfyun_api_secret = os.getenv('XFYUN_API_SECRET')
                if xfyun_api_secret:
                    self._config['api']['image_analysis']['xfyun_ocr']['api_secret'] = xfyun_api_secret
        
        # JWT密钥
        if 'server' in self._config and 'jwt' in self._config['server']:
            jwt_key = os.getenv('JWT_SECRET_KEY')
            if jwt_key:
                self._config['server']['jwt']['secret_key'] = jwt_key
        
        # MySQL数据库配置
        if 'database' in self._config and 'mysql' in self._config['database']:
            mysql_config = self._config['database']['mysql']
            
            # 覆盖MySQL配置
            mysql_host = os.getenv('MYSQL_HOST')
            if mysql_host:
                mysql_config['host'] = mysql_host
            
            mysql_port = os.getenv('MYSQL_PORT')
            if mysql_port:
                mysql_config['port'] = int(mysql_port)
            
            mysql_user = os.getenv('MYSQL_USER')
            if mysql_user:
                mysql_config['user'] = mysql_user
            
            mysql_password = os.getenv('MYSQL_PASSWORD')
            if mysql_password:
                mysql_config['password'] = mysql_password
            
            mysql_database = os.getenv('MYSQL_DATABASE')
            if mysql_database:
                mysql_config['database'] = mysql_database
            
            # 连接池配置
            mysql_pool_size = os.getenv('MYSQL_POOL_SIZE')
            if mysql_pool_size:
                mysql_config['pool_size'] = int(mysql_pool_size)
            
            mysql_max_overflow = os.getenv('MYSQL_MAX_OVERFLOW')
            if mysql_max_overflow:
                mysql_config['max_overflow'] = int(mysql_max_overflow)
            
            mysql_pool_recycle = os.getenv('MYSQL_POOL_RECYCLE')
            if mysql_pool_recycle:
                mysql_config['pool_recycle'] = int(mysql_pool_recycle)
        
        # 环境类型
        env = os.getenv('ENVIRONMENT')
        if env:
            self._config['environment'] = env
        
        # 服务器端口
        port = os.getenv('SERVER_PORT')
        if port:
            self._config['server']['port'] = int(port)
        
        # 调试模式
        debug = os.getenv('DEBUG')
        if debug:
            self._config['server']['debug'] = debug.lower() == 'true'
    
    def _validate_config(self):
        """验证必要的配置项"""
        errors = []
        
        # 检查智谱AI密钥
        zhipu_key = self.get('api.zhipu.api_key')
        if not zhipu_key or '${' in str(zhipu_key):
            errors.append(
                "智谱AI API Key未配置！请在 .env 文件中设置 ZHIPU_API_KEY"
            )
        
        # 检查JWT密钥
        jwt_key = self.get('server.jwt.secret_key')
        if not jwt_key or '${' in str(jwt_key):
            errors.append(
                "JWT密钥未配置！请在 .env 文件中设置 JWT_SECRET_KEY"
            )
        
        if errors:
            error_msg = "\n".join(f"  - {err}" for err in errors)
            raise ValueError(
                f"配置验证失败：\n{error_msg}\n\n"
                f"请参考 .env.example 文件创建 .env 文件并填入必要的配置。"
            )
    
    def _create_directories(self):
        """创建必要的目录"""
        paths = self.get('paths', {})
        for key, path in paths.items():
            if isinstance(path, str) and not path.endswith(('.json', '.jsonl', '.db')):
                Path(path).mkdir(parents=True, exist_ok=True)
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置项（支持点号分隔的嵌套键）
        
        Args:
            key: 配置键，支持 "api.zhipu.api_key" 这样的嵌套格式
            default: 默认值
            
        Returns:
            配置值
            
        Examples:
            >>> config = ConfigLoader()
            >>> config.get('api.zhipu.api_key')
            'your_api_key'
            >>> config.get('server.port', 8000)
            8000
        """
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default
        
        return value
    
    def get_all(self) -> Dict[str, Any]:
        """获取所有配置"""
        return self._config.copy()
    
    def is_production(self) -> bool:
        """是否为生产环境"""
        return self.get('environment', 'development') == 'production'
    
    def is_development(self) -> bool:
        """是否为开发环境"""
        return not self.is_production()


# 全局配置实例
config = ConfigLoader()


# 便捷函数
def get_config(key: str, default: Any = None) -> Any:
    """获取配置项的便捷函数"""
    return config.get(key, default)


def get_all_config() -> Dict[str, Any]:
    """获取所有配置的便捷函数"""
    return config.get_all()


if __name__ == "__main__":
    # 测试配置加载
    try:
        print("🔧 测试配置加载...")
        print(f"✅ 智谱AI Key: {get_config('api.zhipu.api_key')[:10]}...")
        print(f"✅ 向量数据库路径: {get_config('database.vector_db.path')}")
        print(f"✅ 服务器端口: {get_config('server.port')}")
        print(f"✅ 环境类型: {get_config('environment')}")
        print(f"✅ 日志级别: {get_config('logging.level')}")
        print("\n✅ 配置加载成功！")
    except Exception as e:
        print(f"\n❌ 配置加载失败: {e}")
