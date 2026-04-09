"""
统一API客户端模块
支持智谱AI和通义千问API调用
"""

import json
import time
import requests
from typing import List, Dict, Any, Optional
from config_loader import get_config
from logger import get_logger

logger = get_logger(__name__)


class ZhipuClient:
    """智谱AI客户端"""
    
    def __init__(self):
        self.api_key = get_config('api.zhipu.api_key')
        self.base_url = get_config('api.zhipu.base_url')
        self.chat_model = get_config('api.zhipu.models.chat', 'glm-4')
        self.embedding_model = get_config('api.zhipu.models.embedding', 'embedding-2')
        self.timeout = get_config('api.zhipu.timeout', 60)
        self.max_retries = get_config('api.zhipu.max_retries', 3)
        
        if not self.api_key:
            raise ValueError("智谱AI API Key未配置！请在配置文件中设置 api.zhipu.api_key")
    
    def _make_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """发送API请求"""
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"发送请求到 {url}，尝试 {attempt + 1}/{self.max_retries}")
                response = requests.post(
                    url, 
                    headers=headers, 
                    json=data, 
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"请求失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt == self.max_retries - 1:
                    raise
                time.sleep(2 ** attempt)  # 指数退避
    
    def create_chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """创建聊天完成"""
        data = {
            'model': kwargs.get('model', self.chat_model),
            'messages': messages,
            'temperature': kwargs.get('temperature', 0.7),
            'max_tokens': kwargs.get('max_tokens', 2000),
            'stream': False
        }
        
        try:
            response = self._make_request('chat/completions', data)
            return response['choices'][0]['message']['content']
        except Exception as e:
            logger.error(f"聊天完成请求失败: {e}")
            raise
    
    def create_embedding(self, text: str, **kwargs) -> List[float]:
        """创建文本向量"""
        data = {
            'model': kwargs.get('model', self.embedding_model),
            'input': text
        }
        
        try:
            response = self._make_request('embeddings', data)
            return response['data'][0]['embedding']
        except Exception as e:
            logger.error(f"向量化请求失败: {e}")
            raise


class QwenClient:
    """通义千问客户端"""
    
    def __init__(self):
        self.api_key = get_config('api.qwen.api_key')
        self.base_url = get_config('api.qwen.base_url')
        self.model = get_config('api.qwen.model', 'qwen-plus')
        self.timeout = get_config('api.qwen.timeout', 60)
        self.max_retries = get_config('api.qwen.max_retries', 3)
        
        if not self.api_key:
            logger.warning("通义千问API Key未配置，将无法使用通义千问服务")
    
    def _make_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """发送API请求"""
        if not self.api_key:
            raise ValueError("通义千问API Key未配置！")
        
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"发送请求到 {url}，尝试 {attempt + 1}/{self.max_retries}")
                response = requests.post(
                    url, 
                    headers=headers, 
                    json=data, 
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"请求失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt == self.max_retries - 1:
                    raise
                time.sleep(2 ** attempt)
    
    def create_chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """创建聊天完成"""
        data = {
            'model': kwargs.get('model', self.model),
            'messages': messages,
            'temperature': kwargs.get('temperature', 0.7),
            'max_tokens': kwargs.get('max_tokens', 2000),
            'stream': False
        }
        
        try:
            response = self._make_request('chat/completions', data)
            return response['choices'][0]['message']['content']
        except Exception as e:
            logger.error(f"聊天完成请求失败: {e}")
            raise


# 全局客户端实例
_zhipu_client = None
_qwen_client = None


def get_zhipu_client() -> ZhipuClient:
    """获取智谱AI客户端实例"""
    global _zhipu_client
    if _zhipu_client is None:
        _zhipu_client = ZhipuClient()
    return _zhipu_client


def get_qwen_client() -> QwenClient:
    """获取通义千问客户端实例"""
    global _qwen_client
    if _qwen_client is None:
        _qwen_client = QwenClient()
    return _qwen_client


def get_default_client():
    """获取默认客户端（优先智谱AI）"""
    try:
        return get_zhipu_client()
    except ValueError:
        logger.warning("智谱AI客户端初始化失败，尝试使用通义千问")
        return get_qwen_client()


if __name__ == "__main__":
    # 测试API客户端
    print("🔧 测试API客户端...")
    
    try:
        client = get_zhipu_client()
        print("✅ 智谱AI客户端初始化成功")
        
        # 测试向量化
        test_text = "这是一个测试文本"
        embedding = client.create_embedding(test_text)
        print(f"✅ 向量化测试成功，维度: {len(embedding)}")
        
    except Exception as e:
        print(f"❌ 客户端测试失败: {e}")