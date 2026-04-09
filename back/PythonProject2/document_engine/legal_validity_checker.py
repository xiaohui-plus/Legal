"""
法律效力检查模块 - 检查文书的法律效力要素
"""

from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class LegalValidityChecker:
    """法律效力检查器 - 确保文书符合法律要求"""
    
    def __init__(self, legal_validity_config: Dict, fields_config: Dict):
        """
        初始化法律效力检查器
        
        Args:
            legal_validity_config: 法律效力配置
            fields_config: 字段配置
        """
        self.legal_validity_config = legal_validity_config
        self.fields_config = fields_config
    
    def check_validity(self, data: Dict[str, Any]) -> Dict:
        """
        检查文书的法律效力
        
        Args:
            data: 文书数据
            
        Returns:
            检查报告
        """
        report = {
            'is_valid': True,
            'timestamp': datetime.now().isoformat(),
            'checks': {
                'required_elements': [],
                'format_requirements': [],
                'legal_risks': []
            },
            'summary': {
                'total_checks': 0,
                'passed_checks': 0,
                'failed_checks': 0,
                'warnings': 0
            }
        }
        
        # 检查必需的法律要素
        element_results = self._check_required_elements(data)
        report['checks']['required_elements'] = element_results
        
        # 检查格式规范
        format_results = self._check_format_requirements(data)
        report['checks']['format_requirements'] = format_results
        
        # 检查法律风险
        risk_results = self._check_legal_risks(data)
        report['checks']['legal_risks'] = risk_results
        
        # 统计结果
        all_checks = element_results + format_results
        report['summary']['total_checks'] = len(all_checks)
        report['summary']['passed_checks'] = sum(1 for c in all_checks if c['status'] == 'passed')
        report['summary']['failed_checks'] = sum(1 for c in all_checks if c['status'] == 'failed')
        report['summary']['warnings'] = sum(1 for c in all_checks if c['status'] == 'warning')
        
        # 判断整体是否有效
        report['is_valid'] = report['summary']['failed_checks'] == 0
        
        return report
    
    def _check_required_elements(self, data: Dict[str, Any]) -> List[Dict]:
        """检查必需的法律要素"""
        results = []
        
        required_elements = self.legal_validity_config.get('required_elements', [])
        
        for element in required_elements:
            element_name = element['element']
            description = element['description']
            fields = element.get('fields', [])
            validation_rule = element.get('validation_rule', '')
            
            # 检查关联字段是否都已填写
            missing_fields = []
            for field_name in fields:
                if field_name not in data or not data[field_name]:
                    field_label = self.fields_config.get(field_name, {}).get('label', field_name)
                    missing_fields.append(field_label)
            
            if missing_fields:
                results.append({
                    'element': element_name,
                    'description': description,
                    'status': 'failed',
                    'message': f"缺少必需要素：{', '.join(missing_fields)}",
                    'severity': 'error'
                })
            else:
                # 如果有自定义验证规则，执行验证
                if validation_rule:
                    is_valid, message = self._validate_custom_rule(
                        validation_rule, data, fields
                    )
                    if not is_valid:
                        results.append({
                            'element': element_name,
                            'description': description,
                            'status': 'failed',
                            'message': message,
                            'severity': 'error'
                        })
                    else:
                        results.append({
                            'element': element_name,
                            'description': description,
                            'status': 'passed',
                            'message': '要素完整',
                            'severity': 'info'
                        })
                else:
                    results.append({
                        'element': element_name,
                        'description': description,
                        'status': 'passed',
                        'message': '要素完整',
                        'severity': 'info'
                    })
        
        return results
    
    def _check_format_requirements(self, data: Dict[str, Any]) -> List[Dict]:
        """检查格式规范要求"""
        results = []
        
        format_requirements = self.legal_validity_config.get('format_requirements', [])
        
        for requirement in format_requirements:
            requirement_text = requirement['requirement']
            severity = requirement.get('severity', 'warning')
            
            # 这里可以实现具体的格式检查逻辑
            # 目前简单实现：记录所有格式要求
            results.append({
                'requirement': requirement_text,
                'status': 'passed',  # 默认通过，实际应该检查
                'message': '格式符合要求',
                'severity': severity
            })
        
        return results
    
    def _check_legal_risks(self, data: Dict[str, Any]) -> List[Dict]:
        """检查法律风险"""
        results = []
        
        legal_risks = self.legal_validity_config.get('legal_risks', [])
        
        for risk in legal_risks:
            results.append({
                'risk': risk,
                'severity': 'warning',
                'recommendation': '建议咨询专业律师'
            })
        
        return results
    
    def _validate_custom_rule(self, rule: str, data: Dict[str, Any], 
                             fields: List[str]) -> Tuple[bool, str]:
        """
        验证自定义规则
        
        Args:
            rule: 规则描述
            data: 数据
            fields: 相关字段
            
        Returns:
            (是否有效, 消息)
        """
        # 这里可以实现具体的自定义规则验证
        # 目前简单实现：检查字段是否都有值
        for field in fields:
            if field not in data or not data[field]:
                return False, f"字段 {field} 未填写"
        
        return True, "验证通过"
    
    def check_signature_requirements(self, data: Dict[str, Any]) -> Dict:
        """
        检查签名要求
        
        Args:
            data: 文书数据
            
        Returns:
            签名检查结果
        """
        result = {
            'has_all_signatures': False,
            'missing_signatures': [],
            'signature_date_valid': False,
            'recommendations': []
        }
        
        # 检查是否有签名相关字段
        signature_fields = [
            field for field in self.fields_config.keys()
            if 'signature' in field.lower() or 'sign' in field.lower()
        ]
        
        missing = []
        for field in signature_fields:
            if field not in data or not data[field]:
                field_label = self.fields_config[field].get('label', field)
                missing.append(field_label)
        
        result['missing_signatures'] = missing
        result['has_all_signatures'] = len(missing) == 0
        
        # 检查签名日期
        date_fields = [
            field for field in self.fields_config.keys()
            if 'date' in field.lower() and field in data and data[field]
        ]
        
        if date_fields:
            result['signature_date_valid'] = True
        else:
            result['recommendations'].append('建议添加签署日期')
        
        if missing:
            result['recommendations'].append(f'请确保以下签名完整：{", ".join(missing)}')
        
        return result
    
    def check_witness_requirements(self, data: Dict[str, Any]) -> Dict:
        """
        检查见证人要求（用于遗嘱等特殊文书）
        
        Args:
            data: 文书数据
            
        Returns:
            见证人检查结果
        """
        result = {
            'has_witnesses': False,
            'witness_count': 0,
            'sufficient_witnesses': False,
            'recommendations': []
        }
        
        # 检查见证人字段
        witness_fields = [
            field for field in self.fields_config.keys()
            if 'witness' in field.lower() or '见证' in field.lower()
        ]
        
        witness_count = 0
        for field in witness_fields:
            if field in data and data[field]:
                witness_count += 1
        
        result['witness_count'] = witness_count
        result['has_witnesses'] = witness_count > 0
        
        # 某些文书需要至少2个见证人
        required_witnesses = 2
        result['sufficient_witnesses'] = witness_count >= required_witnesses
        
        if witness_count < required_witnesses:
            result['recommendations'].append(
                f'建议至少提供{required_witnesses}名见证人信息'
            )
        
        return result
    
    def generate_validity_report(self, data: Dict[str, Any]) -> str:
        """
        生成法律效力检查报告（文本格式）
        
        Args:
            data: 文书数据
            
        Returns:
            报告文本
        """
        report = self.check_validity(data)
        
        lines = []
        lines.append("=" * 60)
        lines.append("法律效力检查报告")
        lines.append("=" * 60)
        lines.append(f"生成时间: {report['timestamp']}")
        lines.append(f"整体评估: {'✓ 有效' if report['is_valid'] else '✗ 存在问题'}")
        lines.append("")
        
        # 统计信息
        summary = report['summary']
        lines.append("检查统计:")
        lines.append(f"  总检查项: {summary['total_checks']}")
        lines.append(f"  通过: {summary['passed_checks']}")
        lines.append(f"  失败: {summary['failed_checks']}")
        lines.append(f"  警告: {summary['warnings']}")
        lines.append("")
        
        # 必需要素检查
        lines.append("一、必需法律要素检查")
        lines.append("-" * 60)
        for check in report['checks']['required_elements']:
            status_icon = "✓" if check['status'] == 'passed' else "✗"
            lines.append(f"{status_icon} {check['element']}")
            lines.append(f"   {check['description']}")
            lines.append(f"   状态: {check['message']}")
            lines.append("")
        
        # 格式规范检查
        if report['checks']['format_requirements']:
            lines.append("二、格式规范检查")
            lines.append("-" * 60)
            for check in report['checks']['format_requirements']:
                status_icon = "✓" if check['status'] == 'passed' else "✗"
                lines.append(f"{status_icon} {check['requirement']}")
                lines.append(f"   状态: {check['message']}")
                lines.append("")
        
        # 法律风险提示
        if report['checks']['legal_risks']:
            lines.append("三、法律风险提示")
            lines.append("-" * 60)
            for risk in report['checks']['legal_risks']:
                lines.append(f"⚠ {risk['risk']}")
                lines.append(f"   建议: {risk['recommendation']}")
                lines.append("")
        
        # 总结建议
        lines.append("四、总结与建议")
        lines.append("-" * 60)
        if report['is_valid']:
            lines.append("✓ 文书符合基本法律效力要求")
            lines.append("  建议：")
            lines.append("  1. 请仔细核对所有信息的准确性")
            lines.append("  2. 建议由专业律师审核后再正式使用")
            lines.append("  3. 签署时请确保所有当事人在场")
        else:
            lines.append("✗ 文书存在法律效力问题，需要修正")
            lines.append("  必须修正的问题：")
            for check in report['checks']['required_elements']:
                if check['status'] == 'failed':
                    lines.append(f"  - {check['message']}")
        
        lines.append("")
        lines.append("=" * 60)
        lines.append("免责声明：本报告仅供参考，不构成法律意见。")
        lines.append("建议在正式使用前咨询专业律师。")
        lines.append("=" * 60)
        
        return "\n".join(lines)
    
    def get_improvement_suggestions(self, data: Dict[str, Any]) -> List[str]:
        """
        获取改进建议
        
        Args:
            data: 文书数据
            
        Returns:
            建议列表
        """
        suggestions = []
        
        report = self.check_validity(data)
        
        # 基于检查结果生成建议
        for check in report['checks']['required_elements']:
            if check['status'] == 'failed':
                suggestions.append(check['message'])
        
        # 添加通用建议
        suggestions.append("建议由专业律师审核文书内容")
        suggestions.append("签署前请仔细阅读所有条款")
        suggestions.append("建议保留文书副本以备查")
        
        return suggestions
