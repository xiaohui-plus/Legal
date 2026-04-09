"""
修复 upload.py 中的 current_user['id'] 为 current_user['user_id']
"""

from pathlib import Path

file_path = Path("api/routers/upload.py")

# 读取文件内容
content = file_path.read_text(encoding='utf-8')

# 替换所有 current_user['id'] 为 current_user['user_id']
content = content.replace("current_user['id']", "current_user['user_id']")

# 写回文件
file_path.write_text(content, encoding='utf-8')

print("✅ 修复完成！")
print(f"文件: {file_path}")
