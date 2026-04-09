import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config_loader import get_config

print("当前工作目录:", os.getcwd())
print("配置文件路径:", get_config('database.vector_db.path'))
print("集合名称:", get_config('database.vector_db.collection_name'))
