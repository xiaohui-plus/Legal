import yaml
import json
from pathlib import Path

# 读取所有文书配置
configs_dir = Path("document_configs")
documents = {}

for yaml_file in configs_dir.glob("*_standard.yaml"):
    with open(yaml_file, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
        doc_type = config.get('document_type')
        documents[doc_type] = config

# 生成前端文档
output = """# 文书字段前端对接文档

##  文档说明

本文档详细列出所有政务标准文书所需的字段信息，供前端开发人员实现用户填写界面。

**更新日期**：2026-02-09  
**版本**：v2.0

---

##  文书类型概览

| 文书类型 | 配置文件 | 字段数量 | 主要用途 |
|---------|---------|---------|---------|
| 劳动仲裁申请书 | labor_arbitration_application.yaml | 30+ | 劳动仲裁委员会窗口递交 |
| 离婚协议书 | divorce_agreement_standard.yaml | 40+ | 婚姻登记处窗口递交 |
| 房屋租赁合同 | rental_contract_standard.yaml | 50+ | 租赁备案窗口递交 |

---

"""

# 为每个文书生成详细字段说明
for doc_type, config in documents.items():
    doc_name = config.get('document_name', doc_type)
    fields = config.get('fields', [])
    
    output += f"## {doc_name}\n\n"
    output += f"**文书类型**：`{doc_type}`  \n"
    output += f"**配置文件**：`{config.get('document_type')}.yaml`  \n"
    output += f"**标准**：{config.get('standard', '国家政务公文标准')}  \n"
    output += f"**字段总数**：{len(fields)} 个\n\n"
    
    output += "### 字段列表\n\n"
    output += "| 字段名 | 标签 | 类型 | 必填 | 说明 |\n"
    output += "|-------|------|------|------|------|\n"
    
    for field in fields:
        name = field.get('name', '')
        label = field.get('label', '')
        field_type = field.get('type', 'text')
        required = '' if field.get('required', False) else ''
        
        # 生成说明
        desc_parts = []
        if field.get('placeholder'):
            desc_parts.append(f"提示：{field['placeholder']}")
        if field.get('default'):
            desc_parts.append(f"默认：{field['default']}")
        if field.get('show_when'):
            desc_parts.append(f"条件显示：{field['show_when']}")
        if field.get('options'):
            options = [opt['label'] for opt in field['options']]
            desc_parts.append(f"选项：{', '.join(options[:3])}")
        
        description = '；'.join(desc_parts) if desc_parts else '-'
        
        output += f"| `{name}` | {label} | {field_type} | {required} | {description} |\n"
    
    output += "\n---\n\n"

# 保存文档
with open('文书字段_前端对接文档.md', 'w', encoding='utf-8') as f:
    f.write(output)

print(" 前端对接文档已生成: 文书字段_前端对接文档.md")
