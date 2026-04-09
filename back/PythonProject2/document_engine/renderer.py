"""
模板渲染引擎 - 负责将数据填充到Word模板中
支持国家政务公文标准格式
"""

from typing import Dict, Any, Optional
from pathlib import Path
import logging
from docx import Document
from docx.shared import Pt, RGBColor, Cm, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

logger = logging.getLogger(__name__)


class TemplateRenderer:
    """模板渲染引擎 - 将数据渲染到Word模板，支持国家政务公文标准"""
    
    def __init__(self, template_dir: str = "templates"):
        """
        初始化渲染引擎
        
        Args:
            template_dir: 模板文件目录
        """
        self.template_dir = Path(template_dir)
        if not self.template_dir.exists():
            self.template_dir.mkdir(parents=True, exist_ok=True)
    
    def apply_government_standards(self, doc: Document, page_settings: Dict, 
                                   font_settings: Dict, paragraph_settings: Dict):
        """
        应用国家政务公文标准格式
        
        Args:
            doc: Word文档对象
            page_settings: 页面设置
            font_settings: 字体设置
            paragraph_settings: 段落设置
        """
        # 设置页面边距
        sections = doc.sections
        for section in sections:
            # 页边距（厘米转换为EMU单位）
            section.top_margin = Cm(page_settings.get('margins', {}).get('top', 3.7))
            section.bottom_margin = Cm(page_settings.get('margins', {}).get('bottom', 3.5))
            section.left_margin = Cm(page_settings.get('margins', {}).get('left', 2.8))
            section.right_margin = Cm(page_settings.get('margins', {}).get('right', 2.6))
            
            # 页眉页脚距离
            section.header_distance = Cm(page_settings.get('header', 1.5))
            section.footer_distance = Cm(page_settings.get('footer', 2.5))
            
            # 纸张大小 A4
            section.page_width = Cm(21.0)
            section.page_height = Cm(29.7)
            
            # 页码设置
            if page_settings.get('page_number', {}).get('different_odd_even', False):
                section.different_first_page_header_footer = False
                # 奇偶页不同需要在页脚中设置
        
        # 应用字体和段落格式到所有段落
        for paragraph in doc.paragraphs:
            self._apply_paragraph_format(paragraph, font_settings, paragraph_settings)
        
        # 应用到表格中的段落
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        self._apply_paragraph_format(paragraph, font_settings, paragraph_settings)
    
    def _apply_paragraph_format(self, paragraph, font_settings: Dict, paragraph_settings: Dict):
        """
        应用段落格式
        
        Args:
            paragraph: 段落对象
            font_settings: 字体设置
            paragraph_settings: 段落设置
        """
        # 段落对齐方式
        alignment = paragraph_settings.get('alignment', 'justify')
        if alignment == 'justify':
            paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        elif alignment == 'left':
            paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
        elif alignment == 'center':
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        elif alignment == 'right':
            paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        
        # 段落格式
        paragraph_format = paragraph.paragraph_format
        
        # 首行缩进（字符数转换为磅）
        first_line_indent = paragraph_settings.get('first_line_indent', 2)
        if first_line_indent > 0:
            # 1个字符 = 字号磅数，三号字15磅，所以2字符 = 30磅
            char_width = font_settings.get('default_size', 15)
            paragraph_format.first_line_indent = Pt(first_line_indent * char_width)
        
        # 段前段后间距
        paragraph_format.space_before = Pt(paragraph_settings.get('space_before', 0))
        paragraph_format.space_after = Pt(paragraph_settings.get('space_after', 0))
        
        # 行距（固定值）
        line_spacing = paragraph_settings.get('line_spacing', 28)
        paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        paragraph_format.line_spacing = Pt(line_spacing)
        
        # 字体设置
        for run in paragraph.runs:
            font = run.font
            
            # 判断是否为标题
            if paragraph.style.name.startswith('Heading') or '标题' in paragraph.text[:10]:
                font.name = font_settings.get('title_font', '黑体')
                font.size = Pt(font_settings.get('title_size', 15))
                font.bold = True
            else:
                # 默认字体：仿宋_GB2312
                font.name = font_settings.get('default_font', '仿宋_GB2312')
                font.size = Pt(font_settings.get('default_size', 15))
            
            # 设置中文字体
            font.element.rPr.rFonts.set(qn('w:eastAsia'), font.name)
            
            # 数字和英文使用Times New Roman
            # 这需要在运行时根据内容判断，这里设置默认
            if any(char.isdigit() or char.isalpha() for char in run.text):
                # 为数字和英文设置西文字体
                font.element.rPr.rFonts.set(qn('w:ascii'), 
                                           font_settings.get('number_font', 'Times New Roman'))
                font.element.rPr.rFonts.set(qn('w:hAnsi'), 
                                           font_settings.get('number_font', 'Times New Roman'))
    
    def create_document_from_config(self, config: Dict, data: Dict[str, Any], 
                                   output_file: str) -> bool:
        """
        根据配置创建符合政务标准的文档
        
        Args:
            config: 文档配置（包含page_settings, font_settings, paragraph_settings）
            data: 数据
            output_file: 输出文件路径
            
        Returns:
            是否成功
        """
        try:
            # 创建新文档
            doc = Document()
            
            # 应用政务标准格式
            page_settings = config.get('page_settings', {})
            font_settings = config.get('font_settings', {})
            paragraph_settings = config.get('paragraph_settings', {})
            
            self.apply_government_standards(doc, page_settings, font_settings, paragraph_settings)
            
            # 添加标题
            title = config.get('document_name', '文书')
            title_paragraph = doc.add_paragraph(title)
            title_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in title_paragraph.runs:
                run.font.name = font_settings.get('title_font', '黑体')
                run.font.size = Pt(font_settings.get('title_size', 15))
                run.font.bold = True
                run.font.element.rPr.rFonts.set(qn('w:eastAsia'), run.font.name)
            
            # 根据字段配置生成内容
            fields = config.get('fields', [])
            self._generate_content_from_fields(doc, fields, data, font_settings, paragraph_settings)
            
            # 保存文档
            doc.save(output_file)
            logger.info(f"成功生成政务标准文书: {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"创建文档失败: {e}")
            return False
    
    def _generate_content_from_fields(self, doc: Document, fields: list, data: Dict,
                                     font_settings: Dict, paragraph_settings: Dict):
        """
        根据字段配置生成文档内容
        
        Args:
            doc: 文档对象
            fields: 字段配置列表
            data: 数据
            font_settings: 字体设置
            paragraph_settings: 段落设置
        """
        for field in fields:
            field_name = field.get('name')
            field_label = field.get('label')
            field_type = field.get('type')
            field_value = data.get(field_name, '')
            
            # 检查条件显示
            show_when = field.get('show_when')
            if show_when and not self._evaluate_condition(show_when, data):
                continue
            
            # 根据字段类型生成内容
            if field_type == 'array':
                # 数组类型（如仲裁请求、子女信息等）
                self._add_array_field(doc, field, data, font_settings, paragraph_settings)
            elif field_type == 'textarea':
                # 多行文本
                self._add_textarea_field(doc, field_label, field_value, font_settings, paragraph_settings)
            else:
                # 普通字段
                self._add_simple_field(doc, field_label, field_value, font_settings, paragraph_settings)
    
    def _add_simple_field(self, doc: Document, label: str, value: Any,
                         font_settings: Dict, paragraph_settings: Dict):
        """添加简单字段"""
        if value:
            paragraph = doc.add_paragraph()
            run = paragraph.add_run(f"{label}：{value}")
            self._apply_run_format(run, font_settings)
            self._apply_paragraph_format(paragraph, font_settings, paragraph_settings)
    
    def _add_textarea_field(self, doc: Document, label: str, value: str,
                           font_settings: Dict, paragraph_settings: Dict):
        """添加多行文本字段"""
        if value:
            # 添加标签
            label_paragraph = doc.add_paragraph()
            label_run = label_paragraph.add_run(f"{label}：")
            self._apply_run_format(label_run, font_settings)
            self._apply_paragraph_format(label_paragraph, font_settings, paragraph_settings)
            
            # 添加内容
            content_paragraph = doc.add_paragraph(value)
            self._apply_paragraph_format(content_paragraph, font_settings, paragraph_settings)
    
    def _add_array_field(self, doc: Document, field: Dict, data: Dict,
                        font_settings: Dict, paragraph_settings: Dict):
        """添加数组字段"""
        field_name = field.get('name')
        field_label = field.get('label')
        items = data.get(field_name, [])
        
        if items:
            # 添加标题
            title_paragraph = doc.add_paragraph()
            title_run = title_paragraph.add_run(f"{field_label}：")
            self._apply_run_format(title_run, font_settings)
            title_run.font.bold = True
            self._apply_paragraph_format(title_paragraph, font_settings, paragraph_settings)
            
            # 添加每一项
            for i, item in enumerate(items, 1):
                item_paragraph = doc.add_paragraph()
                item_text = f"{i}. "
                
                # 根据item_schema生成内容
                item_schema = field.get('item_schema', [])
                item_parts = []
                for schema_field in item_schema:
                    schema_name = schema_field.get('name')
                    schema_label = schema_field.get('label')
                    item_value = item.get(schema_name, '')
                    if item_value:
                        item_parts.append(f"{schema_label}：{item_value}")
                
                item_text += "；".join(item_parts)
                item_run = item_paragraph.add_run(item_text)
                self._apply_run_format(item_run, font_settings)
                self._apply_paragraph_format(item_paragraph, font_settings, paragraph_settings)
    
    def _apply_run_format(self, run, font_settings: Dict):
        """应用文本格式"""
        font = run.font
        font.name = font_settings.get('default_font', '仿宋_GB2312')
        font.size = Pt(font_settings.get('default_size', 15))
        font.element.rPr.rFonts.set(qn('w:eastAsia'), font.name)
        font.element.rPr.rFonts.set(qn('w:ascii'), 
                                   font_settings.get('number_font', 'Times New Roman'))
        font.element.rPr.rFonts.set(qn('w:hAnsi'), 
                                   font_settings.get('number_font', 'Times New Roman'))
    
    def _evaluate_condition(self, condition: str, data: Dict) -> bool:
        """
        评估条件表达式
        
        Args:
            condition: 条件字符串，如 "applicant_type == 'individual'"
            data: 数据字典
            
        Returns:
            条件是否满足
        """
        try:
            # 简单的条件评估
            # 支持 ==, !=, in 等操作符
            if '==' in condition:
                field, value = condition.split('==')
                field = field.strip()
                value = value.strip().strip('"').strip("'")
                return str(data.get(field, '')) == value
            elif '!=' in condition:
                field, value = condition.split('!=')
                field = field.strip()
                value = value.strip().strip('"').strip("'")
                return str(data.get(field, '')) != value
            elif ' in ' in condition:
                field, values = condition.split(' in ')
                field = field.strip()
                return data.get(field) in values
            else:
                # 简单的布尔检查
                return bool(data.get(condition.strip()))
        except:
            return False
    
    def render(self, template_file: str, data: Dict[str, Any], 
               output_file: str, fields_config: Optional[Dict] = None) -> bool:
        """
        渲染模板
        
        Args:
            template_file: 模板文件名
            data: 要填充的数据
            output_file: 输出文件路径
            fields_config: 字段配置（用于条件渲染）
            
        Returns:
            是否成功
        """
        try:
            template_path = self.template_dir / template_file
            if not template_path.exists():
                logger.error(f"模板文件不存在: {template_path}")
                return False
            
            # 加载模板
            doc = Document(str(template_path))
            
            # 替换文档中的占位符
            self._replace_placeholders_in_paragraphs(doc, data, fields_config)
            self._replace_placeholders_in_tables(doc, data, fields_config)
            
            # 保存文档
            doc.save(output_file)
            logger.info(f"成功生成文书: {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"渲染模板失败: {e}")
            return False
    
    def _replace_placeholders_in_paragraphs(self, doc: Document, data: Dict[str, Any], 
                                           fields_config: Optional[Dict] = None):
        """替换段落中的占位符"""
        for paragraph in doc.paragraphs:
            self._replace_text_in_paragraph(paragraph, data, fields_config)
    
    def _replace_placeholders_in_tables(self, doc: Document, data: Dict[str, Any],
                                       fields_config: Optional[Dict] = None):
        """替换表格中的占位符"""
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for paragraph in cell.paragraphs:
                        self._replace_text_in_paragraph(paragraph, data, fields_config)
    
    def _replace_text_in_paragraph(self, paragraph, data: Dict[str, Any],
                                  fields_config: Optional[Dict] = None):
        """
        替换段落中的文本
        
        占位符格式：
        - {{field_name}} - 简单替换
        - {{field_name|default:默认值}} - 带默认值
        - {{#if field_name}}...{{/if}} - 条件渲染
        """
        text = paragraph.text
        
        # 处理条件渲染
        text = self._process_conditionals(text, data)
        
        # 处理简单占位符
        for field_name, value in data.items():
            # 简单替换
            placeholder = f"{{{{{field_name}}}}}"
            if placeholder in text:
                text = text.replace(placeholder, str(value) if value is not None else '')
            
            # 带默认值的替换
            import re
            pattern = r"{{" + field_name + r"\|default:([^}]+)}}"
            matches = re.finditer(pattern, text)
            for match in matches:
                default_value = match.group(1)
                replacement = str(value) if value is not None and value != '' else default_value
                text = text.replace(match.group(0), replacement)
        
        # 清理未替换的占位符
        import re
        text = re.sub(r'\{\{[^}]+\}\}', '', text)
        
        # 更新段落文本
        if text != paragraph.text:
            paragraph.text = text
    
    def _process_conditionals(self, text: str, data: Dict[str, Any]) -> str:
        """
        处理条件渲染
        
        格式：{{#if field_name}}内容{{/if}}
        """
        import re
        
        # 匹配 {{#if field_name}}...{{/if}}
        pattern = r'\{\{#if\s+(\w+)\}\}(.*?)\{\{/if\}\}'
        
        def replace_conditional(match):
            field_name = match.group(1)
            content = match.group(2)
            
            # 如果字段存在且有值，保留内容；否则删除
            if field_name in data and data[field_name]:
                return content
            return ''
        
        text = re.sub(pattern, replace_conditional, text, flags=re.DOTALL)
        
        # 匹配 {{#unless field_name}}...{{/unless}}
        pattern = r'\{\{#unless\s+(\w+)\}\}(.*?)\{\{/unless\}\}'
        
        def replace_unless(match):
            field_name = match.group(1)
            content = match.group(2)
            
            # 如果字段不存在或无值，保留内容；否则删除
            if field_name not in data or not data[field_name]:
                return content
            return ''
        
        text = re.sub(pattern, replace_unless, text, flags=re.DOTALL)
        
        return text
    
    def preview_text(self, template_file: str, data: Dict[str, Any]) -> Optional[str]:
        """
        生成文本预览（不生成Word文件）
        
        Args:
            template_file: 模板文件名
            data: 数据
            
        Returns:
            预览文本
        """
        try:
            template_path = self.template_dir / template_file
            if not template_path.exists():
                return None
            
            doc = Document(str(template_path))
            
            # 提取所有文本
            full_text = []
            for paragraph in doc.paragraphs:
                text = paragraph.text
                # 简单替换占位符
                for field_name, value in data.items():
                    placeholder = f"{{{{{field_name}}}}}"
                    text = text.replace(placeholder, str(value) if value is not None else '')
                full_text.append(text)
            
            return '\n'.join(full_text)
            
        except Exception as e:
            logger.error(f"生成预览失败: {e}")
            return None
    
    def get_template_fields(self, template_file: str) -> list:
        """
        从模板中提取所有占位符字段
        
        Args:
            template_file: 模板文件名
            
        Returns:
            字段名列表
        """
        try:
            template_path = self.template_dir / template_file
            if not template_path.exists():
                return []
            
            doc = Document(str(template_path))
            
            import re
            fields = set()
            
            # 从段落中提取
            for paragraph in doc.paragraphs:
                matches = re.findall(r'\{\{(\w+)(?:\|[^}]+)?\}\}', paragraph.text)
                fields.update(matches)
            
            # 从表格中提取
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for paragraph in cell.paragraphs:
                            matches = re.findall(r'\{\{(\w+)(?:\|[^}]+)?\}\}', paragraph.text)
                            fields.update(matches)
            
            return list(fields)
            
        except Exception as e:
            logger.error(f"提取模板字段失败: {e}")
            return []
