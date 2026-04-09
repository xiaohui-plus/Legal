"""检查文件夹相关路由"""
import sys
from pathlib import Path

# 添加项目根目录到路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

try:
    from api.routers.personal_center import router
    
    print("=" * 60)
    print("个人中心路由检查")
    print("=" * 60)
    
    # 获取所有路由
    all_routes = []
    for route in router.routes:
        if hasattr(route, 'path') and hasattr(route, 'methods'):
            all_routes.append({
                'path': route.path,
                'methods': list(route.methods),
                'name': route.name
            })
    
    print(f"\n总路由数: {len(all_routes)}")
    
    # 筛选文件夹相关路由
    folder_routes = [r for r in all_routes if 'folder' in r['path'].lower()]
    
    print(f"\n文件夹相关路由数: {len(folder_routes)}")
    print("\n文件夹路由列表:")
    print("-" * 60)
    
    for i, route in enumerate(folder_routes, 1):
        methods = ', '.join(route['methods'])
        print(f"{i}. [{methods:10}] {route['path']}")
    
    # 检查特定路由
    target_route = "/api/user/evidence/folders"
    found = any(r['path'] == target_route for r in all_routes)
    
    print("\n" + "=" * 60)
    print(f"目标路由: {target_route}")
    print(f"是否存在: {'✅ 是' if found else '❌ 否'}")
    print("=" * 60)
    
    if found:
        matching_routes = [r for r in all_routes if r['path'] == target_route]
        for route in matching_routes:
            print(f"方法: {', '.join(route['methods'])}")
            print(f"名称: {route['name']}")
    
except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()
