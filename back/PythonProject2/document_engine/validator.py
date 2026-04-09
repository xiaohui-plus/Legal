"""
字段验证器 - 负责验证用户输入的字段值
"""

import re
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class FieldValidator:
    """字段验证器 - 验证字段值是否符合规则"""
    
    # 预定义的验证模式
    PATTERNS = {
        'phone': r'^1[3-9]\d{9}$',
        'id_card': r'^\d{17}[\dXx]$',
        'email': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
        'money': r'^\d+(\.\d{1,2})?$',
    }
    
    def __init__(self, fields_config: Dict):
        """
        初始化验证器
        
        Args:
            fields_config: 字段配置字典
        """
        self.fields_config = fields_config
    
    def validate_field(self, field_name: str, value: Any) -> Tuple[bool, Optional[str]]:
        """
        验证单个字段
        
        Args:
            field_name: 字段名
            value: 字段值
            
        Returns:
            (是否有效, 错误信息)
        """
        if field_name not in self.fields_config:
            return False, f"未知字段: {field_name}"
        
        field_config = self.fields_config[field_name]
        
        # 检查必填项
        if field_config.get('required', False):
            if value is None or value == '':
                return False, f"{field_config['label']}为必填项"
        
        # 如果值为空且非必填，则通过验证
        if value is None or value == '':
            return True, None
        
        # 类型验证
        field_type = field_config['type']
        is_valid, error = self._validate_type(field_type, value, field_config)
        if not is_valid:
            return False, error
        
        # 自定义验证规则
        validation = field_config.get('validation', {})
        if validation:
            is_valid, error = self._validate_rules(value, validation, field_config['label'])
            if not is_valid:
                return False, error
        
        return True, None
    
    def _validate_type(self, field_type: str, value: Any, field_config: dict) -> Tuple[bool, Optional[str]]:
        """验证字段类型"""
        label = field_config['label']
        
        if field_type == 'number':
            try:
                float(value)
                return True, None
            except (ValueError, TypeError):
                return False, f"{label}必须是数字"
        
        elif field_type == 'date':
            try:
                if isinstance(value, str):
                    datetime.strptime(value, '%Y-%m-%d')
                return True, None
            except ValueError:
                return False, f"{label}格式错误，应为YYYY-MM-DD"
        
        elif field_type == 'phone':
            if not re.match(self.PATTERNS['phone'], str(value)):
                return False, f"{label}格式错误，应为11位手机号"
        
        elif field_type == 'id_card':
            if not re.match(self.PATTERNS['id_card'], str(value)):
                return False, f"{label}格式错误，应为18位身份证号"
        
        elif field_type == 'money':
            if not re.match(self.PATTERNS['money'], str(value)):
                return False, f"{label}格式错误，应为数字（最多两位小数）"
        
        elif field_type == 'select':
            options = field_config.get('validation', {}).get('options', [])
            if options and value not in options:
                return False, f"{label}必须是以下选项之一: {', '.join(options)}"
        
        return True, None
    
    def _validate_rules(self, value: Any, validation: dict, label: str) -> Tuple[bool, Optional[str]]:
        """验证自定义规则"""
        
        # 正则表达式验证
        if 'pattern' in validation:
            pattern = validation['pattern']
            if not re.match(pattern, str(value)):
                return False, f"{label}格式不正确"
        
        # 最小值/最小长度
        if 'min' in validation:
            min_val = validation['min']
            if isinstance(value, (int, float)):
                if value < min_val:
                    return False, f"{label}不能小于{min_val}"
            elif isinstance(value, str):
                if len(value) < min_val:
                    return False, f"{label}长度不能少于{min_val}个字符"
        
        # 最大值/最大长度
        if 'max' in validation:
            max_val = validation['max']
            if isinstance(value, (int, float)):
                if value > max_val:
                    return False, f"{label}不能大于{max_val}"
            elif isinstance(value, str):
                if len(value) > max_val:
                    return False, f"{label}长度不能超过{max_val}个字符"
        
        # 选项验证
        if 'options' in validation:
            options = validation['options']
            if value not in options:
                return False, f"{label}必须是以下选项之一: {', '.join(map(str, options))}"
        
        return True, None
    
    def validate_all(self, data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        验证所有字段
        
        Args:
            data: 字段数据字典
            
        Returns:
            (是否全部有效, 错误信息列表)
        """
        errors = []
        
        for field_name, field_config in self.fields_config.items():
            value = data.get(field_name)
            is_valid, error = self.validate_field(field_name, value)
            if not is_valid:
                errors.append(error)
        
        return len(errors) == 0, errors
    
    def get_missing_required_fields(self, data: Dict[str, Any]) -> List[str]:
        """
        获取缺失的必填字段
        
        Args:
            data: 已有的字段数据
            
        Returns:
            缺失的必填字段名列表
        """
        missing = []
        
        for field_name, field_config in self.fields_config.items():
            if field_config.get('required', False):
                value = data.get(field_name)
                if value is None or value == '':
                    missing.append(field_name)
        
        return missing
    
    def check_dependencies(self, field_name: str, data: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        检查字段依赖关系
        
        Args:
            field_name: 字段名
            data: 当前数据
            
        Returns:
            (依赖是否满足, 错误信息)
        """
        if field_name not in self.fields_config:
            return True, None
        
        field_config = self.fields_config[field_name]
        depends_on = field_config.get('depends_on', [])
        
        for dep_field in depends_on:
            if dep_field not in data or data[dep_field] is None or data[dep_field] == '':
                dep_label = self.fields_config.get(dep_field, {}).get('label', dep_field)
                return False, f"请先填写{dep_label}"
        
        return True, None
    
    def check_conditional(self, field_name: str, data: Dict[str, Any]) -> bool:
        """
        检查字段是否应该显示（条件显示）
        
        Args:
            field_name: 字段名
            data: 当前数据
            
        Returns:
            是否应该显示该字段
        """
        if field_name not in self.fields_config:
            return True
        
        field_config = self.fields_config[field_name]
        conditional = field_config.get('conditional')
        
        if not conditional:
            return True
        
        dep_field = conditional.get('field')
        operator = conditional.get('operator')
        expected_value = conditional.get('value')
        
        if dep_field not in data:
            return False
        
        actual_value = data[dep_field]
        
        if operator == 'equals':
            return actual_value == expected_value
        elif operator == 'not_equals':
            return actual_value != expected_value
        elif operator == 'contains':
            return expected_value in str(actual_value)
        elif operator == 'greater_than':
            return actual_value > expected_value
        elif operator == 'less_than':
            return actual_value < expected_value
        
        return True
