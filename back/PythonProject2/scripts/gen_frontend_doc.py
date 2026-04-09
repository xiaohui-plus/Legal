# -*- coding: utf-8 -*-
"""生成前端对接文档"""
import yaml
from pathlib import Path

# 读取三个配置文件
configs = {
    "labor_arbitration": "document_configs/labor_arbitration_application.yaml",
    "divorce": "document_configs/divorce_agreement_standard.yaml",
    "rental": "document_configs/rental_contract_standard.yaml"
}

doc_content = """# 法律文书字段 - 前端对接文档

##  文档说明

本文档详细列出了三种政务标准文书的所有字段信息，供前端开发人员实现用户填写界面。

**文书类型**：
1. 劳动人事争议仲裁申请书
2. 离婚协议书
3. 房屋租赁合同

**更新日期**：2026-02-09  
**版本**：v2.0

---

"""

# 字段类型说明
doc_content += """##  字段类型说明

| 类型 | 说明 | 前端组件建议 |
|------|------|-------------|
| text | 单行文本 | `<input type="text">` |
| textarea | 多行文本 | `<textarea>` |
| number | 数字 | `<input type="number">` |
| date | 日期 | `<input type="date">` 或日期选择器 |
| select | 单选下拉 | `<select>` 或单选按钮组 |
| array | 数组（可添加多项） | 动态表单列表 |

---

"""

print("正在生成文档...")
with open("前端对接_文书字段完整文档.md", "w", encoding="utf-8") as f:
    f.write(doc_content)
    
print("文档已生成: 前端对接_文书字段完整文档.md")
