"""
文书生成服务 - 简化版
支持一次性表单填写和多格式导出
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from datetime import datetime
import json
import re

logger = logging.getLogger(__name__)


class DocumentGeneratorService:
    """简化的文书生成服务"""
    
    def __init__(self):
        """初始化服务"""
        self.config_dir = Path("document_configs")
        self.output_dir = Path("outputs")
        self.output_dir.mkdir(exist_ok=True)
        
        # 加载所有配置
        self.templates = self._load_all_templates()
    
    def _load_all_templates(self) -> Dict:
        """加载所有文书模板配置"""
        templates = {}
        
        if not self.config_dir.exists():
            logger.warning(f"配置目录不存在: {self.config_dir}")
            return templates
        
        import yaml
        
        for config_file in self.config_dir.glob("*.yaml"):
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    config = yaml.safe_load(f)
                    
                document_type = config.get('document_type')
                if document_type:
                    templates[document_type] = config
                    logger.info(f"加载模板: {document_type}")
            except Exception as e:
                logger.error(f"加载配置失败 {config_file}: {e}")
        
        return templates
    
    def list_templates(self) -> List[Dict]:
        """
        获取所有可用模板
        
        Returns:
            模板列表
        """
        result = []
        
        for doc_type, config in self.templates.items():
            result.append({
                'document_type': doc_type,
                'document_name': config.get('document_name', doc_type),
                'category': config.get('category', '其他'),
                'description': config.get('description', ''),
                'version': config.get('version', '1.0')
            })
        
        return result
    
    def get_template_form(self, document_type: str) -> Optional[Dict]:
        """
        获取模板表单结构
        
        Args:
            document_type: 文书类型
            
        Returns:
            表单结构，包含所有字段定义
        """
        if document_type not in self.templates:
            return None
        
        config = self.templates[document_type]
        fields = config.get('fields', {})
        
        # 分类字段
        required_fields = []
        optional_fields = []
        
        for field_name, field_config in fields.items():
            field_info = {
                'field_name': field_name,
                'label': field_config.get('label', field_name),
                'type': field_config.get('type', 'string'),
                'required': field_config.get('required', False),
                'description': field_config.get('description', ''),
                'placeholder': field_config.get('placeholder', ''),
                'example': field_config.get('example', ''),
                'validation': field_config.get('validation', {}),
                'options': field_config.get('options', []),
                'default': field_config.get('default', ''),
                'unit': field_config.get('unit', ''),
            }
            
            if field_info['required']:
                required_fields.append(field_info)
            else:
                optional_fields.append(field_info)
        
        return {
            'document_type': document_type,
            'document_name': config.get('document_name'),
            'description': config.get('description', ''),
            'category': config.get('category', '其他'),
            'required_fields': required_fields,
            'optional_fields': optional_fields,
            'total_fields': len(fields),
            'required_count': len(required_fields),
            'optional_count': len(optional_fields)
        }
    
    def validate_data(self, document_type: str, data: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """
        验证数据
        
        Args:
            document_type: 文书类型
            data: 用户填写的数据
            
        Returns:
            (是否有效, 错误列表)
        """
        if document_type not in self.templates:
            return False, [f"未找到文书类型: {document_type}"]
        
        config = self.templates[document_type]
        fields = config.get('fields', {})
        errors = []
        
        # 检查必填字段
        for field_name, field_config in fields.items():
            if field_config.get('required', False):
                if field_name not in data or not data[field_name]:
                    label = field_config.get('label', field_name)
                    errors.append(f"必填字段缺失: {label}")
        
        # 验证字段格式
        for field_name, value in data.items():
            if field_name not in fields:
                continue
            
            field_config = fields[field_name]
            validation = field_config.get('validation', {})
            
            # 验证正则表达式
            if 'pattern' in validation and value:
                pattern = validation['pattern']
                if not re.match(pattern, str(value)):
                    label = field_config.get('label', field_name)
                    errors.append(f"{label} 格式不正确")
            
            # 验证数值范围
            if field_config.get('type') == 'number' and value:
                try:
                    num_value = float(value)
                    if 'min' in validation and num_value < validation['min']:
                        label = field_config.get('label', field_name)
                        errors.append(f"{label} 不能小于 {validation['min']}")
                    if 'max' in validation and num_value > validation['max']:
                        label = field_config.get('label', field_name)
                        errors.append(f"{label} 不能大于 {validation['max']}")
                except ValueError:
                    label = field_config.get('label', field_name)
                    errors.append(f"{label} 必须是数字")
        
        return len(errors) == 0, errors
    
    def generate_document(self, document_type: str, data: Dict[str, Any], 
                         user_id: Optional[int] = None) -> Tuple[bool, str, Optional[str]]:
        """
        生成文书
        
        Args:
            document_type: 文书类型
            data: 用户填写的数据
            user_id: 用户ID（可选）
            
        Returns:
            (是否成功, 消息, 文件路径)
        """
        try:
            # 验证数据
            is_valid, errors = self.validate_data(document_type, data)
            if not is_valid:
                return False, f"数据验证失败: {'; '.join(errors)}", None
            
            # 生成文书内容
            content = self._generate_content(document_type, data)
            
            # 保存文件
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            filename = f"{document_type}_{timestamp}.txt"
            
            if user_id:
                user_dir = self.output_dir / str(user_id)
                user_dir.mkdir(exist_ok=True)
                file_path = user_dir / filename
            else:
                file_path = self.output_dir / filename
            
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            logger.info(f"文书生成成功: {file_path}")
            return True, "文书生成成功", str(file_path)
            
        except Exception as e:
            logger.error(f"文书生成失败: {e}", exc_info=True)
            return False, f"文书生成失败: {str(e)}", None
    
    def _generate_content(self, document_type: str, data: Dict[str, Any]) -> str:
        """
        生成文书内容
        
        Args:
            document_type: 文书类型
            data: 数据
            
        Returns:
            文书内容
        """
        config = self.templates[document_type]
        document_name = config.get('document_name', document_type)
        
        # 构建文书内容
        lines = []
        lines.append(f"{document_name}")
        lines.append("=" * 60)
        lines.append("")
        
        # 根据文书类型生成不同的内容
        if document_type == "rental_contract":
            lines.extend(self._generate_rental_contract(data))
        elif document_type == "labor_contract":
            lines.extend(self._generate_labor_contract(data))
        elif document_type == "divorce_agreement":
            lines.extend(self._generate_divorce_agreement(data))
        elif document_type == "will":
            lines.extend(self._generate_will(data))
        else:
            # 通用格式
            lines.extend(self._generate_generic_document(data, config))
        
        # 添加签署部分
        lines.append("")
        lines.append("=" * 60)
        lines.append("")
        
        if 'contract_date' in data:
            lines.append(f"签订日期：{data['contract_date']}")
        
        if 'signing_location' in data:
            lines.append(f"签订地点：{data['signing_location']}")
        
        lines.append("")
        lines.append("甲方（签字/盖章）：__________________")
        lines.append("")
        lines.append("乙方（签字/盖章）：__________________")
        lines.append("")
        
        return "\n".join(lines)
    
    def _generate_rental_contract(self, data: Dict) -> List[str]:
        """生成租赁合同内容"""
        lines = []
        
        # 合同双方
        lines.append("出租方（甲方）：")
        lines.append(f"  姓名/名称：{data.get('lessor_name', '')}")
        lines.append(f"  身份证号/统一社会信用代码：{data.get('lessor_id', '')}")
        lines.append(f"  联系地址：{data.get('lessor_address', '')}")
        lines.append(f"  联系电话：{data.get('lessor_phone', '')}")
        lines.append("")
        
        lines.append("承租方（乙方）：")
        lines.append(f"  姓名/名称：{data.get('lessee_name', '')}")
        lines.append(f"  身份证号/统一社会信用代码：{data.get('lessee_id', '')}")
        lines.append(f"  联系地址：{data.get('lessee_address', '')}")
        lines.append(f"  联系电话：{data.get('lessee_phone', '')}")
        lines.append("")
        
        # 房屋信息
        lines.append("第一条 房屋基本情况")
        lines.append(f"1.1 房屋地址：{data.get('property_address', '')}")
        lines.append(f"1.2 房屋面积：{data.get('property_area', '')} 平方米")
        lines.append(f"1.3 房屋用途：{data.get('property_type', '')}")
        if data.get('property_structure'):
            lines.append(f"1.4 房屋结构：{data.get('property_structure')}")
        if data.get('property_facilities'):
            lines.append(f"1.5 房屋设施：{data.get('property_facilities')}")
        lines.append("")
        
        # 租赁期限
        lines.append("第二条 租赁期限")
        lines.append(f"2.1 租赁期限：{data.get('lease_duration', '')}")
        lines.append(f"2.2 起始日期：{data.get('lease_start_date', '')}")
        lines.append(f"2.3 终止日期：{data.get('lease_end_date', '')}")
        lines.append("")
        
        # 租金条款
        lines.append("第三条 租金及支付方式")
        lines.append(f"3.1 租金金额：每月人民币 {data.get('rent_amount', '')} 元")
        lines.append(f"3.2 支付方式：{data.get('rent_payment_method', '')}")
        lines.append(f"3.3 支付时间：{data.get('rent_payment_date', '')}")
        lines.append(f"3.4 押金金额：人民币 {data.get('deposit_amount', '')} 元")
        lines.append("")
        
        # 其他条款
        lines.append("第四条 其他约定")
        lines.append(f"4.1 水电费承担：{data.get('utilities_responsibility', '')}")
        lines.append(f"4.2 物业费承担：{data.get('property_tax_responsibility', '')}")
        if data.get('maintenance_responsibility'):
            lines.append(f"4.3 维修责任：{data.get('maintenance_responsibility')}")
        lines.append(f"4.4 转租约定：{data.get('sublease_allowed', '')}")
        if data.get('breach_penalty'):
            lines.append(f"4.5 违约责任：{data.get('breach_penalty')}")
        if data.get('special_agreement'):
            lines.append(f"4.6 特殊约定：{data.get('special_agreement')}")
        
        return lines
    
    def _generate_labor_contract(self, data: Dict) -> List[str]:
        """生成劳动合同内容"""
        lines = []
        lines.append("（劳动合同内容待完善）")
        return lines
    
    def _generate_divorce_agreement(self, data: Dict) -> List[str]:
        """生成离婚协议内容"""
        lines = []
        lines.append("（离婚协议内容待完善）")
        return lines
    
    def _generate_will(self, data: Dict) -> List[str]:
        """生成遗嘱内容"""
        lines = []
        lines.append("（遗嘱内容待完善）")
        return lines
    
    def _generate_generic_document(self, data: Dict, config: Dict) -> List[str]:
        """生成通用文书内容"""
        lines = []
        
        fields = config.get('fields', {})
        for field_name, field_config in fields.items():
            if field_name in data and data[field_name]:
                label = field_config.get('label', field_name)
                value = data[field_name]
                lines.append(f"{label}：{value}")
        
        return lines
    
    def convert_to_docx(self, txt_path: str) -> Optional[str]:
        """
        将TXT转换为DOCX
        
        Args:
            txt_path: TXT文件路径
            
        Returns:
            DOCX文件路径
        """
        try:
            from docx import Document
            from docx.shared import Pt, RGBColor
            from docx.enum.text import WD_ALIGN_PARAGRAPH
            
            # 读取TXT内容
            with open(txt_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 创建Word文档
            doc = Document()
            
            # 设置默认字体
            style = doc.styles['Normal']
            style.font.name = '宋体'
            style.font.size = Pt(12)
            
            # 添加内容
            for line in content.split('\n'):
                if line.strip():
                    if '=' in line and len(set(line)) == 1:  # 分隔线
                        continue
                    
                    p = doc.add_paragraph(line)
                    
                    # 标题居中
                    if line and not line.startswith(' ') and ':' not in line and '：' not in line:
                        if len(line) < 30:
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            p.runs[0].font.bold = True
                            p.runs[0].font.size = Pt(16)
                else:
                    doc.add_paragraph()
            
            # 保存DOCX
            docx_path = txt_path.replace('.txt', '.docx')
            doc.save(docx_path)
            
            logger.info(f"转换为DOCX成功: {docx_path}")
            return docx_path
            
        except Exception as e:
            logger.error(f"转换为DOCX失败: {e}", exc_info=True)
            return None
    
    def convert_to_pdf(self, txt_path: str) -> Optional[str]:
        """
        将TXT转换为PDF
        
        Args:
            txt_path: TXT文件路径
            
        Returns:
            PDF文件路径
        """
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.pdfgen import canvas
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont
            from reportlab.lib.units import cm
            
            # 注册中文字体（使用系统字体）
            try:
                pdfmetrics.registerFont(TTFont('SimSun', 'C:/Windows/Fonts/simsun.ttc'))
                font_name = 'SimSun'
            except:
                font_name = 'Helvetica'
            
            # 读取TXT内容
            with open(txt_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 创建PDF
            pdf_path = txt_path.replace('.txt', '.pdf')
            c = canvas.Canvas(pdf_path, pagesize=A4)
            width, height = A4
            
            # 设置字体
            c.setFont(font_name, 12)
            
            # 写入内容
            y = height - 2 * cm
            for line in content.split('\n'):
                if y < 2 * cm:  # 换页
                    c.showPage()
                    c.setFont(font_name, 12)
                    y = height - 2 * cm
                
                if line.strip():
                    c.drawString(2 * cm, y, line)
                
                y -= 0.6 * cm
            
            c.save()
            
            logger.info(f"转换为PDF成功: {pdf_path}")
            return pdf_path
            
        except Exception as e:
            logger.error(f"转换为PDF失败: {e}", exc_info=True)
            return None


# 创建全局实例
document_generator_service = DocumentGeneratorService()
