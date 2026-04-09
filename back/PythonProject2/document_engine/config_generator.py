"""
配置生成器 - 辅助生成新的文书配置
"""

import yaml
from typing import Dict, List, Optional
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ConfigGenerator:
    """配置生成器 - 快速生成文书配置模板"""
    
    def generate_basic_config(self, document_type: str, document_name: str,
                             category: str = "合同类") -> Dict:
        """
        生成基础配置模板
        
        Args:
            document_type: 文书类型（kebab-case）
            document_name: 文书中文名称
            category: 文书分类
            
        Returns:
            配置字典
        """
        return {
            'document_type': document_type,
            'document_name': document_name,
            'version': '1.0.0',
            'category': category,
            'description': f'{document_name}配置',
            'template_file': f'{document_type}.docx',
            'fields': {},
            'legal_validity': {
                'required_elements': [],
                'format_requirements': [],
                'legal_risks': []
            },
            'workflow': {
                'steps': [],
                'completion_message': '所有信息已填写完成，可以生成文书了'
            },
            'metadata': {
                'author': '系统生成',
                'created_at': datetime.now().isoformat(),
                'tags': []
            }
        }
    
    def add_field(self, config: Dict, field_name: str, label: str,
                 field_type: str = 'text', required: bool = False,
                 **kwargs) -> Dict:
        """
        添加字段到配置
        
        Args:
            config: 配置字典
            field_name: 字段名
            label: 字段标签
            field_type: 字段类型
            required: 是否必填
            **kwargs: 其他字段属性
            
        Returns:
            更新后的配置
        """
        field_config = {
            'label': label,
            'type': field_type,
            'required': required
        }
        
        # 添加其他属性
        if 'placeholder' in kwargs:
            field_config['placeholder'] = kwargs['placeholder']
        if 'description' in kwargs:
            field_config['description'] = kwargs['description']
        if 'example' in kwargs:
            field_config['example'] = kwargs['example']
        if 'validation' in kwargs:
            field_config['validation'] = kwargs['validation']
        if 'depends_on' in kwargs:
            field_config['depends_on'] = kwargs['depends_on']
        if 'conditional' in kwargs:
            field_config['conditional'] = kwargs['conditional']
        
        config['fields'][field_name] = field_config
        return config
    
    def add_party_fields(self, config: Dict, party_prefix: str, party_label: str) -> Dict:
        """
        添加当事人字段（姓名、身份证、电话、地址）
        
        Args:
            config: 配置字典
            party_prefix: 字段前缀（如party_a, party_b）
            party_label: 当事人标签（如甲方、乙方）
            
        Returns:
            更新后的配置
        """
        self.add_field(
            config,
            f'{party_prefix}_name',
            f'{party_label}姓名',
            'text',
            required=True,
            placeholder=f'请输入{party_label}姓名',
            example='张三'
        )
        
        self.add_field(
            config,
            f'{party_prefix}_id',
            f'{party_label}身份证号',
            'id_card',
            required=True,
            placeholder=f'请输入{party_label}身份证号',
            example='110101199001011234'
        )
        
        self.add_field(
            config,
            f'{party_prefix}_phone',
            f'{party_label}联系电话',
            'phone',
            required=False,
            placeholder=f'请输入{party_label}联系电话',
            example='13800138000'
        )
        
        self.add_field(
            config,
            f'{party_prefix}_address',
            f'{party_label}地址',
            'address',
            required=False,
            placeholder=f'请输入{party_label}地址',
            example='北京市朝阳区XX路XX号'
        )
        
        return config
    
    def add_legal_element(self, config: Dict, element: str, description: str,
                         fields: List[str], validation_rule: str = '') -> Dict:
        """
        添加法律效力要素
        
        Args:
            config: 配置字典
            element: 要素名称
            description: 要素描述
            fields: 关联字段列表
            validation_rule: 验证规则
            
        Returns:
            更新后的配置
        """
        element_config = {
            'element': element,
            'description': description,
            'fields': fields
        }
        
        if validation_rule:
            element_config['validation_rule'] = validation_rule
        
        config['legal_validity']['required_elements'].append(element_config)
        return config
    
    def add_workflow_step(self, config: Dict, step_id: str, title: str,
                         fields: List[str], description: str = '',
                         skip_if: Optional[Dict] = None) -> Dict:
        """
        添加工作流步骤
        
        Args:
            config: 配置字典
            step_id: 步骤ID
            title: 步骤标题
            fields: 步骤涉及的字段
            description: 步骤描述
            skip_if: 跳过条件
            
        Returns:
            更新后的配置
        """
        step_config = {
            'step_id': step_id,
            'title': title,
            'fields': fields
        }
        
        if description:
            step_config['description'] = description
        if skip_if:
            step_config['skip_if'] = skip_if
        
        config['workflow']['steps'].append(step_config)
        return config
    
    def generate_contract_template(self, document_type: str, document_name: str,
                                   party_a_label: str = '甲方',
                                   party_b_label: str = '乙方') -> Dict:
        """
        生成合同类文书模板
        
        Args:
            document_type: 文书类型
            document_name: 文书名称
            party_a_label: 甲方标签
            party_b_label: 乙方标签
            
        Returns:
            配置字典
        """
        config = self.generate_basic_config(document_type, document_name, '合同类')
        
        # 添加当事人信息
        self.add_party_fields(config, 'party_a', party_a_label)
        self.add_party_fields(config, 'party_b', party_b_label)
        
        # 添加合同基本信息
        self.add_field(
            config,
            'contract_subject',
            '合同标的',
            'multiline',
            required=True,
            description='合同的主要内容和标的物',
            placeholder='请描述合同的主要内容'
        )
        
        self.add_field(
            config,
            'contract_amount',
            '合同金额',
            'money',
            required=True,
            placeholder='请输入合同金额',
            example='10000.00',
            validation={'min': 0}
        )
        
        self.add_field(
            config,
            'start_date',
            '合同开始日期',
            'date',
            required=True,
            placeholder='请选择开始日期',
            example='2024-01-01'
        )
        
        self.add_field(
            config,
            'end_date',
            '合同结束日期',
            'date',
            required=True,
            placeholder='请选择结束日期',
            example='2024-12-31'
        )
        
        # 添加法律效力要素
        self.add_legal_element(
            config,
            '当事人信息',
            '必须包含双方当事人的完整信息',
            ['party_a_name', 'party_a_id', 'party_b_name', 'party_b_id']
        )
        
        self.add_legal_element(
            config,
            '合同标的',
            '必须明确合同的标的物或服务内容',
            ['contract_subject']
        )
        
        self.add_legal_element(
            config,
            '合同期限',
            '必须明确合同的起止时间',
            ['start_date', 'end_date']
        )
        
        # 添加工作流
        self.add_workflow_step(
            config,
            'parties',
            '当事人信息',
            ['party_a_name', 'party_a_id', 'party_b_name', 'party_b_id'],
            '请提供合同双方的基本信息'
        )
        
        self.add_workflow_step(
            config,
            'contract_details',
            '合同详情',
            ['contract_subject', 'contract_amount'],
            '请提供合同的主要内容和金额'
        )
        
        self.add_workflow_step(
            config,
            'contract_period',
            '合同期限',
            ['start_date', 'end_date'],
            '请提供合同的起止日期'
        )
        
        return config
    
    def save_config(self, config: Dict, output_file: str) -> bool:
        """
        保存配置到文件
        
        Args:
            config: 配置字典
            output_file: 输出文件路径
            
        Returns:
            是否成功
        """
        try:
            with open(output_file, 'w', encoding='utf-8') as f:
                yaml.dump(config, f, allow_unicode=True, sort_keys=False)
            logger.info(f"配置已保存到: {output_file}")
            return True
        except Exception as e:
            logger.error(f"保存配置失败: {e}")
            return False
    
    def generate_example_configs(self, output_dir: str = "document_configs"):
        """
        生成示例配置文件
        
        Args:
            output_dir: 输出目录
        """
        from pathlib import Path
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        # 生成租赁合同示例
        rental_config = self.generate_contract_template(
            'rental-contract',
            '房屋租赁合同',
            '出租方（甲方）',
            '承租方（乙方）'
        )
        
        # 添加租赁特有字段
        self.add_field(
            rental_config,
            'property_address',
            '房屋地址',
            'address',
            required=True,
            description='出租房屋的详细地址',
            placeholder='请输入房屋地址',
            example='北京市朝阳区XX路XX号XX室'
        )
        
        self.add_field(
            rental_config,
            'rent_amount',
            '月租金',
            'money',
            required=True,
            placeholder='请输入月租金',
            example='5000.00',
            validation={'min': 0}
        )
        
        self.save_config(
            rental_config,
            str(output_path / 'rental_contract_example.yaml')
        )
        
        logger.info("示例配置已生成")
