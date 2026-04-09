# -*- coding: utf-8 -*-
"""
构建完整的合同审查服务文件
"""

# 读取备份文件（原始版本）
with open('api/services/contract_review_service_backup_20260206.py', 'r', encoding='utf-8') as f:
    original_content = f.read()

# 读取新方法文件
with open('api/services/contract_review_service_new_methods.py', 'r', encoding='utf-8') as f:
    new_methods_content = f.read()

# 移除新方法文件的注释头
new_methods_lines = new_methods_content.split('\n')[2:]  # 跳过前2行注释
new_methods_text = '\n'.join(new_methods_lines)

# 在原始内容中找到插入位置（check_essential_elements 方法之后）
# 查找 "return missing_elements" 后面的位置
insert_marker = "        return missing_elements"
insert_pos = original_content.find(insert_marker)

if insert_pos == -1:
    print("错误：找不到插入标记")
    exit(1)

# 找到这一行的结束位置
insert_pos = original_content.find('\n', insert_pos) + 1

# 找到下一个方法定义的位置
next_method_pos = original_content.find('\n    def ', insert_pos)

# 构建新内容
new_content = (
    original_content[:insert_pos] +
    '\n' +
    new_methods_text +
    '\n' +
    original_content[next_method_pos:]
)

# 写入新文件
with open('api/services/contract_review_service.py', 'w', encoding='utf-8') as f:
    f.write(new_content)

print("✅ 完整的服务文件已生成")
print(f"   原始文件大小: {len(original_content)} 字节")
print(f"   新文件大小: {len(new_content)} 字节")
print(f"   新增内容: {len(new_content) - len(original_content)} 字节")
