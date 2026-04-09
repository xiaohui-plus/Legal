"""
文书注册器 - 负责动态加载和管理文书配置
"""

import os
import json
import yaml
from typing import Dict, List, Optional
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


class DocumentRegistry:
    """文书注册器 - 管理所有文书类型的配置"""
    
    def __init__(self, config_dir: str = "document_configs"):
        """
        初始化文书注册器
        
        Args:
            config_dir: 配置文件目录路径
        """
        self.config_dir = Path(config_dir)
        self.documents: Dict[str, dict] = {}
        self._load_all_configs()
    
    def _load_all_configs(self):
        """加载所有文书配置文件"""
        if not self.config_dir.exists():
            logger.warning(f"配置目录不存在: {self.config_dir}")
            self.config_dir.mkdir(parents=True, exist_ok=True)
            return
        
        # 支持 .yaml 和 .json 格式
        config_files = list(self.config_dir.glob("*.yaml")) + \
                      list(self.config_dir.glob("*.yml")) + \
                      list(self.config_dir.glob("*.json"))
        
        for config_file in config_files:
            try:
                self._load_config(config_file)
            except Exception as e:
                logger.error(f"加载配置文件失败 {config_file}: {e}")
    
    def _load_config(self, config_path: Path):
        """
        加载单个配置文件
        
        Args:
            config_path: 配置文件路径
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                if config_path.suffix in ['.yaml', '.yml']:
                    config = yaml.safe_load(f)
                else:
                    config = json.load(f)
            
            # 验证必需字段
            required_fields = ['document_type', 'document_name', 'version', 'fields']
            for field in required_fields:
                if field not in config:
                    raise ValueError(f"配置缺少必需字段: {field}")
            
            document_type = config['document_type']
            self.documents[document_type] = config
            logger.info(f"成功加载文书配置: {document_type} ({config['document_name']})")
            
        except Exception as e:
            logger.error(f"解析配置文件失败 {config_path}: {e}")
            raise
    
    def get_document(self, document_type: str) -> Optional[dict]:
        """
        获取指定类型的文书配置
        
        Args:
            document_type: 文书类型标识符
            
        Returns:
            文书配置字典，如果不存在则返回None
        """
        return self.documents.get(document_type)
    
    def list_documents(self) -> List[dict]:
        """
        列出所有已注册的文书类型
        
        Returns:
            文书信息列表
        """
        return [
            {
                'document_type': doc_type,
                'document_name': config['document_name'],
                'version': config['version'],
                'category': config.get('category', '其他'),
                'description': config.get('description', '')
            }
            for doc_type, config in self.documents.items()
        ]
    
    def get_fields(self, document_type: str) -> Optional[Dict]:
        """
        获取指定文书的字段定义
        
        Args:
            document_type: 文书类型标识符
            
        Returns:
            字段定义字典
        """
        config = self.get_document(document_type)
        return config['fields'] if config else None
    
    def get_workflow(self, document_type: str) -> Optional[Dict]:
        """
        获取指定文书的工作流配置
        
        Args:
            document_type: 文书类型标识符
            
        Returns:
            工作流配置字典
        """
        config = self.get_document(document_type)
        return config.get('workflow') if config else None
    
    def get_legal_validity(self, document_type: str) -> Optional[Dict]:
        """
        获取指定文书的法律效力要素
        
        Args:
            document_type: 文书类型标识符
            
        Returns:
            法律效力配置字典
        """
        config = self.get_document(document_type)
        return config.get('legal_validity') if config else None
    
    def reload_config(self, document_type: str):
        """
        重新加载指定文书的配置
        
        Args:
            document_type: 文书类型标识符
        """
        config_file = self.config_dir / f"{document_type}.yaml"
        if not config_file.exists():
            config_file = self.config_dir / f"{document_type}.json"
        
        if config_file.exists():
            self._load_config(config_file)
        else:
            raise FileNotFoundError(f"配置文件不存在: {document_type}")
    
    def register_document(self, config: dict):
        """
        动态注册新的文书配置
        
        Args:
            config: 文书配置字典
        """
        document_type = config.get('document_type')
        if not document_type:
            raise ValueError("配置缺少 document_type 字段")
        
        self.documents[document_type] = config
        logger.info(f"动态注册文书: {document_type}")
