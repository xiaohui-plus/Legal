"""
文书生成引擎 - 核心引擎，整合所有组件
"""

from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
import logging
from datetime import datetime

from .registry import DocumentRegistry
from .validator import FieldValidator
from .interactive import InteractiveGuide
from .renderer import TemplateRenderer
from .legal_validity_checker import LegalValidityChecker
from .smart_guide import SmartGuide

logger = logging.getLogger(__name__)


class DocumentEngine:
    """文书生成引擎 - 统一的文书生成接口"""
    
    def __init__(self, config_dir: str = "document_configs", 
                 template_dir: str = "templates",
                 output_dir: str = "outputs"):
        """
        初始化文书引擎
        
        Args:
            config_dir: 配置文件目录
            template_dir: 模板文件目录
            output_dir: 输出文件目录
        """
        self.registry = DocumentRegistry(config_dir)
        self.renderer = TemplateRenderer(template_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # 会话管理（用于交互式生成）
        self.sessions: Dict[str, Dict] = {}
    
    def list_document_types(self) -> List[Dict]:
        """
        列出所有可用的文书类型
        
        Returns:
            文书类型列表
        """
        return self.registry.list_documents()
    
    def get_document_info(self, document_type: str) -> Optional[Dict]:
        """
        获取文书详细信息
        
        Args:
            document_type: 文书类型
            
        Returns:
            文书信息
        """
        config = self.registry.get_document(document_type)
        if not config:
            return None
        
        return {
            'document_type': config['document_type'],
            'document_name': config['document_name'],
            'version': config['version'],
            'category': config.get('category', '其他'),
            'description': config.get('description', ''),
            'fields': config['fields'],
            'has_workflow': 'workflow' in config,
            'legal_validity': config.get('legal_validity', {})
        }
    
    def start_interactive_session(self, document_type: str, 
                                  initial_data: Optional[Dict] = None) -> Tuple[bool, str, Optional[Dict]]:
        """
        开始交互式文书生成会话
        
        Args:
            document_type: 文书类型
            initial_data: 初始数据（可选）
            
        Returns:
            (是否成功, 会话ID或错误信息, 第一个问题)
        """
        config = self.registry.get_document(document_type)
        if not config:
            return False, f"未找到文书类型: {document_type}", None
        
        # 创建会话
        session_id = f"{document_type}_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        self.sessions[session_id] = {
            'document_type': document_type,
            'data': initial_data or {},
            'created_at': datetime.now(),
            'status': 'in_progress'
        }
        
        # 创建交互式引导
        guide = InteractiveGuide(
            config['fields'],
            config.get('workflow')
        )
        
        # 获取第一个问题
        first_question = guide.get_next_question(self.sessions[session_id]['data'])
        
        return True, session_id, first_question
    
    def answer_question(self, session_id: str, field_name: str, 
                       value: Any) -> Tuple[bool, Optional[str], Optional[Dict]]:
        """
        回答问题并获取下一个问题
        
        Args:
            session_id: 会话ID
            field_name: 字段名
            value: 字段值
            
        Returns:
            (是否成功, 错误信息, 下一个问题)
        """
        if session_id not in self.sessions:
            return False, "会话不存在", None
        
        session = self.sessions[session_id]
        document_type = session['document_type']
        config = self.registry.get_document(document_type)
        
        # 验证字段值
        validator = FieldValidator(config['fields'])
        is_valid, error = validator.validate_field(field_name, value)
        
        if not is_valid:
            return False, error, None
        
        # 保存数据
        session['data'][field_name] = value
        
        # 获取下一个问题
        guide = InteractiveGuide(config['fields'], config.get('workflow'))
        next_question = guide.get_next_question(session['data'])
        
        return True, None, next_question
    
    def get_session_progress(self, session_id: str) -> Optional[Dict]:
        """
        获取会话进度
        
        Args:
            session_id: 会话ID
            
        Returns:
            进度信息
        """
        if session_id not in self.sessions:
            return None
        
        session = self.sessions[session_id]
        config = self.registry.get_document(session['document_type'])
        
        guide = InteractiveGuide(config['fields'], config.get('workflow'))
        progress = guide.get_completion_progress(session['data'])
        
        return progress
    
    def generate_document(self, document_type: str, data: Dict[str, Any],
                         output_filename: Optional[str] = None,
                         validate: bool = True) -> Tuple[bool, str, Optional[str]]:
        """
        生成文书（支持政务标准格式）
        
        Args:
            document_type: 文书类型
            data: 文书数据
            output_filename: 输出文件名（可选）
            validate: 是否验证数据
            
        Returns:
            (是否成功, 消息, 输出文件路径)
        """
        config = self.registry.get_document(document_type)
        if not config:
            return False, f"未找到文书类型: {document_type}", None
        
        # 验证数据
        if validate:
            validator = FieldValidator(config['fields'])
            is_valid, errors = validator.validate_all(data)
            if not is_valid:
                return False, "数据验证失败:\n" + "\n".join(errors), None
        
        # 生成输出文件名
        if not output_filename:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_filename = f"{document_type}_{timestamp}.docx"
        
        output_path = self.output_dir / output_filename
        
        # 检查是否为政务标准文书（有page_settings配置）
        if 'page_settings' in config:
            # 使用新的政务标准渲染方法
            success = self.renderer.create_document_from_config(
                config,
                data,
                str(output_path)
            )
            
            if success:
                return True, f"文书生成成功（符合国家政务公文标准）", str(output_path)
            else:
                return False, "文书生成失败", None
        else:
            # 使用传统模板渲染方法
            template_file = config.get('template_file')
            if not template_file:
                return False, "配置中未指定模板文件", None
            
            success = self.renderer.render(
                template_file,
                data,
                str(output_path),
                config['fields']
            )
            
            if success:
                return True, f"文书生成成功", str(output_path)
            else:
                return False, "模板渲染失败", None
    
    def generate_from_session(self, session_id: str,
                             output_filename: Optional[str] = None) -> Tuple[bool, str, Optional[str]]:
        """
        从会话生成文书
        
        Args:
            session_id: 会话ID
            output_filename: 输出文件名（可选）
            
        Returns:
            (是否成功, 消息, 输出文件路径)
        """
        if session_id not in self.sessions:
            return False, "会话不存在", None
        
        session = self.sessions[session_id]
        document_type = session['document_type']
        data = session['data']
        
        success, message, output_path = self.generate_document(
            document_type,
            data,
            output_filename
        )
        
        if success:
            session['status'] = 'completed'
            session['output_file'] = output_path
        
        return success, message, output_path
    
    def preview_document(self, document_type: str, data: Dict[str, Any]) -> Optional[str]:
        """
        预览文书内容（文本格式）
        
        Args:
            document_type: 文书类型
            data: 文书数据
            
        Returns:
            预览文本
        """
        config = self.registry.get_document(document_type)
        if not config:
            return None
        
        template_file = config.get('template_file')
        if not template_file:
            return None
        
        return self.renderer.preview_text(template_file, data)
    
    def validate_document_data(self, document_type: str, 
                              data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        验证文书数据
        
        Args:
            document_type: 文书类型
            data: 文书数据
            
        Returns:
            (是否有效, 错误列表)
        """
        config = self.registry.get_document(document_type)
        if not config:
            return False, [f"未找到文书类型: {document_type}"]
        
        validator = FieldValidator(config['fields'])
        return validator.validate_all(data)
    
    def get_missing_fields(self, document_type: str, 
                          data: Dict[str, Any]) -> List[str]:
        """
        获取缺失的必填字段
        
        Args:
            document_type: 文书类型
            data: 当前数据
            
        Returns:
            缺失字段列表
        """
        config = self.registry.get_document(document_type)
        if not config:
            return []
        
        validator = FieldValidator(config['fields'])
        return validator.get_missing_required_fields(data)
    
    def close_session(self, session_id: str):
        """
        关闭会话
        
        Args:
            session_id: 会话ID
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
    
    def get_field_suggestions(self, document_type: str, field_name: str) -> List[str]:
        """
        获取字段填写建议
        
        Args:
            document_type: 文书类型
            field_name: 字段名
            
        Returns:
            建议列表
        """
        config = self.registry.get_document(document_type)
        if not config:
            return []
        
        guide = InteractiveGuide(config['fields'], config.get('workflow'))
        return guide.generate_field_suggestions(field_name)
    
    def check_legal_validity(self, document_type: str, data: Dict[str, Any]) -> Optional[Dict]:
        """
        检查文书的法律效力
        
        Args:
            document_type: 文书类型
            data: 文书数据
            
        Returns:
            法律效力检查报告
        """
        config = self.registry.get_document(document_type)
        if not config:
            return None
        
        legal_validity_config = config.get('legal_validity', {})
        if not legal_validity_config:
            return {
                'is_valid': True,
                'message': '该文书类型未配置法律效力检查'
            }
        
        checker = LegalValidityChecker(legal_validity_config, config['fields'])
        return checker.check_validity(data)
    
    def generate_validity_report(self, document_type: str, data: Dict[str, Any]) -> Optional[str]:
        """
        生成法律效力检查报告（文本格式）
        
        Args:
            document_type: 文书类型
            data: 文书数据
            
        Returns:
            报告文本
        """
        config = self.registry.get_document(document_type)
        if not config:
            return None
        
        legal_validity_config = config.get('legal_validity', {})
        if not legal_validity_config:
            return "该文书类型未配置法律效力检查"
        
        checker = LegalValidityChecker(legal_validity_config, config['fields'])
        return checker.generate_validity_report(data)
    
    def analyze_natural_input(self, document_type: str, user_input: str) -> Optional[Dict]:
        """
        分析用户的自然语言输入
        
        Args:
            document_type: 文书类型
            user_input: 用户输入
            
        Returns:
            分析结果
        """
        config = self.registry.get_document(document_type)
        if not config:
            return None
        
        guide = SmartGuide(config['fields'], config.get('legal_validity'))
        return guide.analyze_user_input(user_input)
    
    def get_contextual_help(self, document_type: str, field_name: str, 
                           current_data: Dict[str, Any]) -> Optional[Dict]:
        """
        获取上下文相关的帮助信息
        
        Args:
            document_type: 文书类型
            field_name: 字段名
            current_data: 当前数据
            
        Returns:
            帮助信息
        """
        config = self.registry.get_document(document_type)
        if not config:
            return None
        
        guide = SmartGuide(config['fields'], config.get('legal_validity'))
        return guide.generate_contextual_help(field_name, current_data)
    
    def get_next_step_suggestions(self, document_type: str, 
                                  current_data: Dict[str, Any]) -> Optional[List[Dict]]:
        """
        获取下一步建议
        
        Args:
            document_type: 文书类型
            current_data: 当前数据
            
        Returns:
            建议列表
        """
        config = self.registry.get_document(document_type)
        if not config:
            return None
        
        guide = SmartGuide(config['fields'], config.get('legal_validity'))
        return guide.suggest_next_steps(current_data)
    
    def get_completion_summary(self, document_type: str, 
                              current_data: Dict[str, Any]) -> Optional[Dict]:
        """
        获取完成度总结
        
        Args:
            document_type: 文书类型
            current_data: 当前数据
            
        Returns:
            总结信息
        """
        config = self.registry.get_document(document_type)
        if not config:
            return None
        
        guide = SmartGuide(config['fields'], config.get('legal_validity'))
        return guide.generate_completion_summary(current_data)
