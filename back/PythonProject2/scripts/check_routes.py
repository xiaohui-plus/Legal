"""
检查所有注册的路由
"""

import requests

BASE_URL = "http://localhost:8001"

# 获取OpenAPI schema
response = requests.get(f"{BASE_URL}/openapi.json")

if response.status_code == 200:
    schema = response.json()
    paths = schema.get('paths', {})
    
    print("所有注册的路由:")
    print("=" * 60)
    
    # 查找文书相关的路由
    document_routes = []
    for path, methods in paths.items():
        if 'document' in path.lower():
            for method, details in methods.items():
                if method != 'parameters':
                    document_routes.append(f"{method.upper()} {path}")
    
    document_routes.sort()
    for route in document_routes:
        print(route)
    
    print("\n" + "=" * 60)
    print(f"总共 {len(document_routes)} 个文书相关路由")
    
    # 检查特定路由
    print("\n检查特定路由:")
    check_paths = [
        "/api/v1/document/preview",
        "/api/v1/document/generate/direct",
        "/api/v1/doc-gen/generate"
    ]
    
    for path in check_paths:
        if path in paths:
            print(f"✅ {path} - 已注册")
        else:
            print(f"❌ {path} - 未注册")
else:
    print(f"无法获取路由信息: {response.status_code}")
