"""
交互式问答引擎 - 负责引导用户填写缺失字段
"""

from typing import Dict, List, Optional, Any
import logging

logger = logging.getLogger(__name__)


class InteractiveGuide:
    """交互式引导系统 - 自动识别缺失字段并生成问题"""
    
    def __init__(self, fields_config: Dict, workflow_config: Optional[Dict] = None):
        """
        初始化交互式引导
        
        Args:
            fields_config: 字段配置
            workflow_config: 工作流配置（可选）
        """
        self.fields_config = fields_config
        self.workflow_config = workflow_config or {}
        self.current_step = 0
    
    def analyze_input(self, user_input: str, current_data: Dict[str, Any]) -> Dict:
        """
        分析用户输入，识别已填写和缺失的字段
        
        Args:
            user_input: 用户的自然语言输入
            current_data: 当前已有的数据
            
        Returns:
            分析结果，包含已识别字段和缺失字段
        """
        # TODO: 这里可以集成NLP来从自然语言中提取字段
        # 目前简单实现：返回缺失的必填字段
        
        missing_required = []
        missing_optional = []
        filled_fields = []
        
        for field_name, field_config in self.fields_config.items():
            if field_name in current_data and current_data[field_name]:
                filled_fields.append({
                    'field': field_name,
                    'label': field_config['label'],
                    'value': current_data[field_name]
                })
            else:
                if field_config.get('required', False):
                    missing_required.append(field_name)
                else:
                    missing_optional.append(field_name)
        
        return {
            'filled_fields': filled_fields,
            'missing_required': missing_required,
            'missing_optional': missing_optional,
            'completion_rate': len(filled_fields) / len(self.fields_config) * 100
        }
    
    def get_next_question(self, current_data: Dict[str, Any]) -> Optional[Dict]:
        """
        获取下一个需要询问的问题
        
        Args:
            current_data: 当前已有的数据
            
        Returns:
            问题信息字典，如果没有更多问题则返回None
        """
        # 如果有工作流配置，按工作流顺序询问
        if self.workflow_config and 'steps' in self.workflow_config:
            return self._get_next_question_by_workflow(current_data)
        
        # 否则按字段定义顺序询问
        return self._get_next_question_by_fields(current_data)
    
    def _get_next_question_by_workflow(self, current_data: Dict[str, Any]) -> Optional[Dict]:
        """按工作流顺序获取下一个问题"""
        steps = self.workflow_config.get('steps', [])
        
        for step in steps:
            # 检查是否应该跳过此步骤
            skip_if = step.get('skip_if')
            if skip_if and self._check_skip_condition(skip_if, current_data):
                continue
            
            # 检查此步骤的字段是否都已填写
            fields = step.get('fields', [])
            for field_name in fields:
                if field_name not in current_data or not current_data[field_name]:
                    return self._generate_question(field_name, step)
        
        return None
    
    def _get_next_question_by_fields(self, current_data: Dict[str, Any]) -> Optional[Dict]:
        """按字段顺序获取下一个问题"""
        # 先询问必填字段
        for field_name, field_config in self.fields_config.items():
            if field_config.get('required', False):
                if field_name not in current_data or not current_data[field_name]:
                    # 检查依赖关系
                    depends_on = field_config.get('depends_on', [])
                    if all(dep in current_data and current_data[dep] for dep in depends_on):
                        return self._generate_question(field_name)
        
        # 再询问可选字段
        for field_name, field_config in self.fields_config.items():
            if not field_config.get('required', False):
                if field_name not in current_data or not current_data[field_name]:
                    depends_on = field_config.get('depends_on', [])
                    if all(dep in current_data and current_data[dep] for dep in depends_on):
                        return self._generate_question(field_name)
        
        return None
    
    def _generate_question(self, field_name: str, step: Optional[Dict] = None) -> Dict:
        """
        生成问题
        
        Args:
            field_name: 字段名
            step: 工作流步骤信息（可选）
            
        Returns:
            问题信息字典
        """
        field_config = self.fields_config[field_name]
        
        question = {
            'field': field_name,
            'label': field_config['label'],
            'type': field_config['type'],
            'required': field_config.get('required', False),
            'description': field_config.get('description', ''),
            'placeholder': field_config.get('placeholder', ''),
            'example': field_config.get('example', ''),
        }
        
        # 添加验证规则信息
        validation = field_config.get('validation', {})
        if validation:
            question['validation'] = validation
        
        # 添加步骤信息
        if step:
            question['step_title'] = step.get('title', '')
            question['step_description'] = step.get('description', '')
        
        # 生成问题文本
        question_text = f"请提供{field_config['label']}"
        if field_config.get('description'):
            question_text += f"（{field_config['description']}）"
        if field_config.get('example'):
            question_text += f"\n示例：{field_config['example']}"
        
        question['question_text'] = question_text
        
        return question
    
    def _check_skip_condition(self, skip_if: Dict, current_data: Dict[str, Any]) -> bool:
        """检查是否应该跳过某个步骤"""
        field = skip_if.get('field')
        operator = skip_if.get('operator')
        value = skip_if.get('value')
        
        if field not in current_data:
            return False
        
        actual_value = current_data[field]
        
        if operator == 'equals':
            return actual_value == value
        elif operator == 'not_equals':
            return actual_value != value
        elif operator == 'contains':
            return value in str(actual_value)
        elif operator == 'greater_than':
            return actual_value > value
        elif operator == 'less_than':
            return actual_value < value
        
        return False
    
    def get_completion_progress(self, current_data: Dict[str, Any]) -> Dict:
        """
        获取完成进度
        
        Args:
            current_data: 当前数据
            
        Returns:
            进度信息
        """
        total_fields = len(self.fields_config)
        filled_fields = sum(1 for field in self.fields_config.keys() 
                          if field in current_data and current_data[field])
        
        required_fields = [name for name, config in self.fields_config.items() 
                          if config.get('required', False)]
        filled_required = sum(1 for field in required_fields 
                            if field in current_data and current_data[field])
        
        return {
            'total_fields': total_fields,
            'filled_fields': filled_fields,
            'completion_rate': filled_fields / total_fields * 100 if total_fields > 0 else 0,
            'required_fields': len(required_fields),
            'filled_required': filled_required,
            'required_completion_rate': filled_required / len(required_fields) * 100 if required_fields else 100,
            'is_complete': filled_required == len(required_fields)
        }
    
    def generate_field_suggestions(self, field_name: str) -> List[str]:
        """
        为字段生成填写建议
        
        Args:
            field_name: 字段名
            
        Returns:
            建议列表
        """
        if field_name not in self.fields_config:
            return []
        
        field_config = self.fields_config[field_name]
        suggestions = []
        
        # 添加示例
        if field_config.get('example'):
            suggestions.append(f"示例：{field_config['example']}")
        
        # 添加格式说明
        field_type = field_config['type']
        if field_type == 'date':
            suggestions.append("格式：YYYY-MM-DD，如 2024-01-01")
        elif field_type == 'phone':
            suggestions.append("格式：11位手机号，如 13800138000")
        elif field_type == 'id_card':
            suggestions.append("格式：18位身份证号")
        elif field_type == 'money':
            suggestions.append("格式：数字，最多两位小数，如 10000.00")
        
        # 添加选项
        validation = field_config.get('validation', {})
        if 'options' in validation:
            options = validation['options']
            suggestions.append(f"可选项：{', '.join(map(str, options))}")
        
        # 添加范围限制
        if 'min' in validation and 'max' in validation:
            suggestions.append(f"范围：{validation['min']} - {validation['max']}")
        elif 'min' in validation:
            suggestions.append(f"最小值：{validation['min']}")
        elif 'max' in validation:
            suggestions.append(f"最大值：{validation['max']}")
        
        return suggestions
