"""
自动添加新方法到 contract_review_service.py
"""

# 读取原文件
with open('api/services/contract_review_service.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

# 找到 check_essential_elements 方法结束的位置
insert_position = None
for i, line in enumerate(lines):
    if 'return missing_elements' in line and i > 400:  # 确保是在 check_essential_elements 方法中
        # 找到这个方法后的空行
        for j in range(i+1, len(lines)):
            if lines[j].strip() == '' or lines[j].strip().startswith('def '):
                insert_position = j
                break
        break

if insert_position is None:
    print("❌ 无法找到插入位置")
    exit(1)

print(f"✅ 找到插入位置：第 {insert_position} 行")

# 读取新方法
with open('api/services/contract_review_service_new_methods.py', 'r', encoding='utf-8') as f:
    new_methods_content = f.read()

# 移除文件开头的注释
new_methods_lines = new_methods_content.split('\n')[3:]  # 跳过前3行注释

# 添加适当的缩进（4个空格）
indented_new_methods = []
for line in new_methods_lines:
    if line.strip():  # 非空行
        indented_new_methods.append('    ' + line + '\n')
    else:
        indented_new_methods.append('\n')

# 插入新方法
new_content = lines[:insert_position] + ['\n'] + indented_new_methods + ['\n'] + lines[insert_position:]

# 写入新文件
with open('api/services/contract_review_service.py', 'w', encoding='utf-8') as f:
    f.writelines(new_content)

print("✅ 新方法已成功添加到文件中")
print(f"   共添加了 {len(indented_new_methods)} 行代码")
