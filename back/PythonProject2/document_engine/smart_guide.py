"""
智能补全和引导系统 - 提供更智能的用户引导体验
"""

from typing import Dict, List, Any, Optional
import re
import logging

logger = logging.getLogger(__name__)


class SmartGuide:
    """智能引导系统 - 提供智能补全、建议和法律提示"""
    
    def __init__(self, fields_config: Dict, legal_validity_config: Optional[Dict] = None):
        """
        初始化智能引导系统
        
        Args:
            fields_config: 字段配置
            legal_validity_config: 法律效力配置（可选）
        """
        self.fields_config = fields_config
        self.legal_validity_config = legal_validity_config or {}
    
    def analyze_user_input(self, user_input: str) -> Dict:
        """
        分析用户的自然语言输入，提取可能的字段值
        
        Args:
            user_input: 用户输入的文本
            
        Returns:
            提取的字段信息
        """
        extracted_fields = {}
        suggestions = []
        
        # 提取姓名
        name_patterns = [
            r'(?:我叫|我是|姓名是?|名字是?)([^\s，。,\.]+)',
            r'([^\s]+)(?:与|和)([^\s]+)(?:签订|签署)',
        ]
        for pattern in name_patterns:
            matches = re.findall(pattern, user_input)
            if matches:
                if isinstance(matches[0], tuple):
                    extracted_fields['party_a_name'] = matches[0][0]
                    extracted_fields['party_b_name'] = matches[0][1]
                else:
                    extracted_fields['name'] = matches[0]
        
        # 提取日期
        date_patterns = [
            r'(\d{4})[年\-/](\d{1,2})[月\-/](\d{1,2})[日]?',
            r'(\d{4})\.(\d{1,2})\.(\d{1,2})',
        ]
        for pattern in date_patterns:
            matches = re.findall(pattern, user_input)
            if matches:
                year, month, day = matches[0]
                extracted_fields['date'] = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
        
        # 提取金额
        money_patterns = [
            r'(\d+(?:\.\d{1,2})?)\s*(?:元|块)',
            r'(?:金额|租金|价格|费用)(?:为|是)?(\d+(?:\.\d{1,2})?)',
        ]
        for pattern in money_patterns:
            matches = re.findall(pattern, user_input)
            if matches:
                extracted_fields['amount'] = matches[0]
        
        # 提取地址
        address_patterns = [
            r'(?:位于|地址是?|房屋在)([^\s，。,\.]+(?:市|区|县|路|街|号|室)[^\s，。,\.]*)',
        ]
        for pattern in address_patterns:
            matches = re.findall(pattern, user_input)
            if matches:
                extracted_fields['address'] = matches[0]
        
        # 提取电话
        phone_patterns = [
            r'1[3-9]\d{9}',
        ]
        for pattern in phone_patterns:
            matches = re.findall(pattern, user_input)
            if matches:
                extracted_fields['phone'] = matches[0]
        
        # 提取身份证号
        id_card_patterns = [
            r'\d{17}[\dXx]',
        ]
        for pattern in id_card_patterns:
            matches = re.findall(pattern, user_input)
            if matches:
                extracted_fields['id_card'] = matches[0]
        
        # 生成建议
        if extracted_fields:
            suggestions.append("我从您的输入中识别到以下信息：")
            for field, value in extracted_fields.items():
                suggestions.append(f"  - {field}: {value}")
            suggestions.append("请确认这些信息是否正确")
        else:
            suggestions.append("未能从输入中提取到结构化信息")
            suggestions.append("建议使用更明确的表述，例如：")
            suggestions.append("  - '我叫张三，电话是13800138000'")
            suggestions.append("  - '房屋位于北京市朝阳区XX路XX号'")
        
        return {
            'extracted_fields': extracted_fields,
            'suggestions': suggestions,
            'confidence': len(extracted_fields) / max(len(self.fields_config), 1)
        }
    
    def generate_contextual_help(self, field_name: str, current_data: Dict[str, Any]) -> Dict:
        """
        生成上下文相关的帮助信息
        
        Args:
            field_name: 字段名
            current_data: 当前已填写的数据
            
        Returns:
            帮助信息
        """
        if field_name not in self.fields_config:
            return {'error': '未知字段'}
        
        field_config = self.fields_config[field_name]
        help_info = {
            'field': field_name,
            'label': field_config['label'],
            'type': field_config['type'],
            'tips': [],
            'examples': [],
            'legal_notes': [],
            'related_fields': []
        }
        
        # 基本提示
        if field_config.get('description'):
            help_info['tips'].append(field_config['description'])
        
        # 示例
        if field_config.get('example'):
            help_info['examples'].append(field_config['example'])
        
        # 根据字段类型提供特定建议
        field_type = field_config['type']
        if field_type == 'money':
            help_info['tips'].append("请输入数字金额，最多两位小数")
            help_info['examples'].append("5000.00")
            help_info['legal_notes'].append("建议使用大写金额以避免篡改")
        
        elif field_type == 'date':
            help_info['tips'].append("请使用YYYY-MM-DD格式")
            help_info['examples'].append("2024-01-15")
            help_info['legal_notes'].append("日期应准确，避免使用模糊表述")
        
        elif field_type == 'id_card':
            help_info['tips'].append("请输入18位身份证号")
            help_info['legal_notes'].append("请确保身份证号准确无误")
            help_info['legal_notes'].append("建议核对身份证原件")
        
        elif field_type == 'phone':
            help_info['tips'].append("请输入11位手机号")
            help_info['examples'].append("13800138000")
        
        # 检查依赖关系
        depends_on = field_config.get('depends_on', [])
        if depends_on:
            missing_deps = [dep for dep in depends_on if dep not in current_data]
            if missing_deps:
                dep_labels = [self.fields_config[dep]['label'] for dep in missing_deps]
                help_info['tips'].append(f"需要先填写：{', '.join(dep_labels)}")
        
        # 查找相关字段
        for other_field, other_config in self.fields_config.items():
            if other_field == field_name:
                continue
            # 如果其他字段依赖当前字段
            if field_name in other_config.get('depends_on', []):
                help_info['related_fields'].append({
                    'field': other_field,
                    'label': other_config['label'],
                    'relationship': '依赖当前字段'
                })
        
        # 添加法律效力相关提示
        if self.legal_validity_config:
            required_elements = self.legal_validity_config.get('required_elements', [])
            for element in required_elements:
                if field_name in element.get('fields', []):
                    help_info['legal_notes'].append(
                        f"此字段是'{element['element']}'的必需要素"
                    )
                    help_info['legal_notes'].append(element['description'])
        
        return help_info
    
    def suggest_next_steps(self, current_data: Dict[str, Any]) -> List[Dict]:
        """
        建议下一步操作
        
        Args:
            current_data: 当前数据
            
        Returns:
            建议列表
        """
        suggestions = []
        
        # 统计完成情况
        total_fields = len(self.fields_config)
        filled_fields = sum(1 for field in self.fields_config.keys() 
                          if field in current_data and current_data[field])
        
        required_fields = [name for name, config in self.fields_config.items() 
                          if config.get('required', False)]
        filled_required = sum(1 for field in required_fields 
                            if field in current_data and current_data[field])
        
        # 如果还有必填字段未填写
        if filled_required < len(required_fields):
            missing_required = [
                self.fields_config[field]['label']
                for field in required_fields
                if field not in current_data or not current_data[field]
            ]
            suggestions.append({
                'priority': 'high',
                'action': 'fill_required',
                'message': f"还有{len(missing_required)}个必填字段需要填写",
                'details': missing_required[:3]  # 只显示前3个
            })
        
        # 如果必填字段都填写了，建议填写可选字段
        elif filled_fields < total_fields:
            suggestions.append({
                'priority': 'medium',
                'action': 'fill_optional',
                'message': "必填字段已完成，可以继续填写可选字段以完善文书",
                'details': []
            })
        
        # 如果所有字段都填写了，建议检查和生成
        else:
            suggestions.append({
                'priority': 'low',
                'action': 'review',
                'message': "所有字段已填写完成，建议检查后生成文书",
                'details': ['检查法律效力', '预览文书内容', '生成最终文书']
            })
        
        return suggestions
    
    def provide_legal_guidance(self, field_name: str, value: Any) -> List[str]:
        """
        提供法律指导
        
        Args:
            field_name: 字段名
            value: 字段值
            
        Returns:
            法律指导列表
        """
        guidance = []
        
        if field_name not in self.fields_config:
            return guidance
        
        field_config = self.fields_config[field_name]
        field_type = field_config['type']
        
        # 根据字段类型提供法律指导
        if field_type == 'money' and value:
            try:
                amount = float(value)
                if amount > 100000:
                    guidance.append("大额交易建议采用银行转账方式")
                    guidance.append("建议保留转账凭证")
                
                # 检查利率（如果是借款相关）
                if 'rate' in field_name.lower() or '利率' in field_config['label']:
                    if amount > 24:  # 假设是年利率百分比
                        guidance.append("注意：年利率超过24%的部分可能不受法律保护")
            except:
                pass
        
        elif field_type == 'date' and value:
            # 检查日期合理性
            from datetime import datetime
            try:
                date_obj = datetime.strptime(value, '%Y-%m-%d')
                if date_obj < datetime.now():
                    if 'start' in field_name.lower() or '开始' in field_config['label']:
                        guidance.append("起始日期早于当前日期，请确认是否正确")
            except:
                pass
        
        elif field_type == 'id_card' and value:
            guidance.append("建议核对身份证原件")
            guidance.append("身份证信息错误可能导致合同无效")
        
        # 添加通用法律提示
        if field_config.get('required', False):
            guidance.append("此为必填项，缺失可能影响文书法律效力")
        
        return guidance
    
    def generate_completion_summary(self, current_data: Dict[str, Any]) -> Dict:
        """
        生成完成度总结
        
        Args:
            current_data: 当前数据
            
        Returns:
            总结信息
        """
        total_fields = len(self.fields_config)
        filled_fields = sum(1 for field in self.fields_config.keys() 
                          if field in current_data and current_data[field])
        
        required_fields = [name for name, config in self.fields_config.items() 
                          if config.get('required', False)]
        filled_required = sum(1 for field in required_fields 
                            if field in current_data and current_data[field])
        
        missing_required = [
            self.fields_config[field]['label']
            for field in required_fields
            if field not in current_data or not current_data[field]
        ]
        
        return {
            'overall_completion': filled_fields / total_fields * 100 if total_fields > 0 else 0,
            'required_completion': filled_required / len(required_fields) * 100 if required_fields else 100,
            'total_fields': total_fields,
            'filled_fields': filled_fields,
            'required_fields': len(required_fields),
            'filled_required': filled_required,
            'missing_required': missing_required,
            'is_ready': len(missing_required) == 0,
            'next_action': '生成文书' if len(missing_required) == 0 else '继续填写必填字段'
        }
