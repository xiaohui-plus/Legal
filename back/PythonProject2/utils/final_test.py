#!/usr/bin/env python3
"""
最终测试：验证搜索逻辑改进效果
"""

import sys
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from chroma_search_service import get_search_service


def test_search_improvement():
    """测试搜索改进效果"""
    print("=" * 70)
    print("搜索逻辑改进测试")
    print("=" * 70)
    
    service = get_search_service()
    
    # 测试搜索"劳动法"
    print("\n1. 测试搜索'劳动法'...")
    query = "劳动法"
    results = service.search_similar_documents(query, top_k=20)
    
    print(f"搜索关键词: '{query}'")
    print(f"返回结果数: {len(results)}")
    print("\n详细结果:")
    
    for i, result in enumerate(results[:10], 1):
        law_name = result['metadata'].get('law_name', '')
        article_id = result['metadata'].get('article_id', '')
        similarity = result.get('similarity', 0)
        search_type = result.get('search_type', 'unknown')
        
        print(f"{i}. 相似度: {similarity:.4f} | 类型: {search_type}")
        print(f"   法律: {law_name}")
        print(f"   条文: {article_id}")
        print(f"   内容: {result['pure_text'][:100]}...")
        print()
    
    # 统计劳动法相关法条
    print("\n2. 统计劳动法相关法条数量...")
    
    labor_law_names = [
        "中华人民共和国劳动法",
        "中华人民共和国劳动合同法",
        "中华人民共和国劳动合同法实施条例",
        "社会保险法"
    ]
    
    total_labor_laws = 0
    
    for law_name in labor_law_names:
        results = service.search_by_metadata({"source": law_name}, limit=1000)
        count = len(results)
        total_labor_laws += count
        print(f"  - {law_name}: {count} 条")
    
    print(f"\n劳动法相关法条总计: {total_labor_laws} 条")
    
    # 测试搜索"劳动合同"
    print("\n3. 测试搜索'劳动合同'...")
    query = "劳动合同"
    results = service.search_similar_documents(query, top_k=10)
    
    print(f"搜索关键词: '{query}'")
    print(f"返回结果数: {len(results)}")
    
    # 统计搜索类型分布
    search_type_counts = {}
    for result in results:
        search_type = result.get('search_type', 'unknown')
        search_type_counts[search_type] = search_type_counts.get(search_type, 0) + 1
    
    print("\n搜索类型分布:")
    for search_type, count in search_type_counts.items():
        print(f"  - {search_type}: {count} 条")


if __name__ == "__main__":
    test_search_improvement()
