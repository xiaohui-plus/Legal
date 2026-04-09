"""
检查路由的安全配置
"""

import requests
import json

BASE_URL = "http://localhost:8001"

# 获取OpenAPI schema
response = requests.get(f"{BASE_URL}/openapi.json")

if response.status_code == 200:
    schema = response.json()
    paths = schema.get('paths', {})
    
    # 检查预览接口
    preview_path = paths.get('/api/v1/document/preview', {})
    preview_post = preview_path.get('post', {})
    
    print("预览接口配置:")
    print("=" * 60)
    print(f"Summary: {preview_post.get('summary', 'N/A')}")
    print(f"Tags: {preview_post.get('tags', [])}")
    print(f"Security: {preview_post.get('security', 'N/A')}")
    
    # 检查生成接口（doc-gen）
    generate_path = paths.get('/api/v1/doc-gen/generate', {})
    generate_post = generate_path.get('post', {})
    
    print("\n\ndoc-gen生成接口配置:")
    print("=" * 60)
    print(f"Summary: {generate_post.get('summary', 'N/A')}")
    print(f"Tags: {generate_post.get('tags', [])}")
    print(f"Security: {generate_post.get('security', 'N/A')}")
    
    # 检查直接生成接口
    direct_path = paths.get('/api/v1/document/generate/direct', {})
    direct_post = direct_path.get('post', {})
    
    print("\n\n直接生成接口配置:")
    print("=" * 60)
    print(f"Summary: {direct_post.get('summary', 'N/A')}")
    print(f"Tags: {direct_post.get('tags', [])}")
    print(f"Security: {direct_post.get('security', 'N/A')}")
else:
    print(f"无法获取路由信息: {response.status_code}")
