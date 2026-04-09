#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Fix encoding issues in personal_center.py"""

import re

# Read the file
with open('api/routers/personal_center.py', 'r', encoding='utf-8', errors='replace') as f:
    content = f.read()

# Fix common corrupted strings
replacements = {
    r'不存[^\)]*\?\)': '不存在")',
    r'诉讼[^\?]*\?': '诉讼费',
    r'计算[^\?]*\?': '计算器',
    r'律师[^\?]*\?': '律师服务',
    r'反馈[^\?]*\?': '反馈记录',
    r'设备[^\?]*\?': '设备信息',
    r'数据[^\?]*\?': '数据导出',
    r'账号[^\?]*\?': '账号删除',
    r'认证[^\?]*\?': '认证信息',
    r'服务[^\?]*\?': '服务请求',
    r'帮助[^\?]*\?': '帮助文档',
}

for pattern, replacement in replacements.items():
    content = re.sub(pattern, replacement, content)

# Remove any remaining invalid characters
content = content.replace('\ufffd', '')

# Write back
with open('api/routers/personal_center.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Fixed encoding issues in personal_center.py")
