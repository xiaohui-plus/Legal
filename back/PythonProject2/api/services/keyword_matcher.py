"""
关键词匹配服务
用于检测搜索结果中是否包含查询关键词，并进行加权处理
"""

import re
import sys
from pathlib import Path
from typing import List, Dict, Any, Tuple

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

try:
    from logger import get_logger
except ImportError:
    # 如果logger不可用，创建一个简单的替代
    class SimpleLogger:
        def info(self, msg): print(f"[INFO] {msg}")
        def error(self, msg): print(f"[ERROR] {msg}")
    get_logger = lambda x: SimpleLogger()

logger = get_logger(__name__)


class KeywordMatcher:
    """关键词匹配器"""
    
    def __init__(self):
        """初始化关键词匹配器"""
        pass
    
    @staticmethod
    def extract_keywords(query: str) -> List[str]:
        """
        从查询字符串中提取关键词
        
        Args:
            query: 查询字符串
        
        Returns:
            关键词列表
        """
        # 移除标点符号
        query = re.sub(r'[，。！？；：""''（）【】《》、]', '', query)
        
        keywords = []
        
        # 方法1: 提取完整查询词
        if query and len(query) >= 2:
            keywords.append(query)
        
        # 方法2: 按常见词长提取（优先级：4字 > 3字 > 2字）
        for length in [4, 3, 2]:
            for i in range(len(query) - length + 1):
                word = query[i:i+length]
                if len(word) >= 2 and word not in keywords:
                    keywords.append(word)
        
        # 去重并排序（按长度降序，然后按出现位置）
        keywords = list(dict.fromkeys(keywords))  # 保持顺序的去重
        keywords.sort(key=lambda x: (-len(x), query.find(x)))
        
        return keywords[:15]  # 最多15个关键词
    
    @staticmethod
    def match_keywords(text: str, keywords: List[str]) -> Tuple[int, List[str]]:
        """
        检查文本中是否包含关键词
        支持多种匹配方式：完全匹配、部分匹配、模糊匹配
        
        Args:
            text: 要检查的文本
            keywords: 关键词列表
        
        Returns:
            (匹配数量, 匹配的关键词列表)
        """
        matched_keywords = []
        text_lower = text.lower()
        
        for keyword in keywords:
            keyword_lower = keyword.lower()
            
            # 方法1: 完全匹配（最优先）
            if keyword_lower in text_lower:
                matched_keywords.append(keyword)
            # 方法2: 部分匹配（如果关键词长度>2，检查是否包含其子串）
            elif len(keyword) > 2:
                # 检查关键词的任何2字子串是否在文本中
                for i in range(len(keyword) - 1):
                    subword = keyword[i:i+2]
                    if subword.lower() in text_lower:
                        matched_keywords.append(keyword)
                        break
        
        # 去重
        matched_keywords = list(dict.fromkeys(matched_keywords))
        
        return len(matched_keywords), matched_keywords
    
    @staticmethod
    def calculate_keyword_boost(match_count: int, total_keywords: int) -> float:
        """
        根据关键词匹配数量计算加权系数
        
        Args:
            match_count: 匹配的关键词数量
            total_keywords: 总关键词数量
        
        Returns:
            加权系数 (0.0 - 1.0)
        """
        if total_keywords == 0:
            return 0.0
        
        # 匹配比例
        match_ratio = match_count / total_keywords
        
        # 加权系数：匹配比例越高，系数越大
        # 0% 匹配 -> 0.0
        # 50% 匹配 -> 0.5
        # 100% 匹配 -> 1.0
        return match_ratio
    
    @staticmethod
    def boost_similarity(similarity: float, keyword_boost: float, boost_weight: float = 0.5) -> float:
        """
        根据关键词匹配情况提升相似度
        
        Args:
            similarity: 原始相似度
            keyword_boost: 关键词加权系数 (0.0 - 1.0)
            boost_weight: 加权权重 (0.0 - 1.0)，默认0.5
        
        Returns:
            提升后的相似度
        """
        if keyword_boost == 0:
            # 没有关键词匹配，保持原相似度
            return similarity
        
        # 加权公式：新相似度 = 原相似度 + (1 - 原相似度) * 加权系数 * 权重
        # 这样可以让有关键词的结果更容易超过无关键词的结果
        boosted = similarity + (1 - similarity) * keyword_boost * boost_weight
        
        # 确保相似度不超过1.0
        return min(1.0, boosted)


def process_search_results_with_keywords(
    results: List[Dict[str, Any]],
    query: str,
    boost_weight: float = 0.5,
    keyword_priority: bool = True
) -> List[Dict[str, Any]]:
    """
    使用关键词匹配处理搜索结果
    
    Args:
        results: 搜索结果列表
        query: 查询字符串
        boost_weight: 加权权重
        keyword_priority: 是否优先显示有关键词匹配的结果
    
    Returns:
        处理后的搜索结果（已按关键词匹配加权）
    """
    # 提取查询关键词
    keywords = KeywordMatcher.extract_keywords(query)
    
    if not keywords:
        return results
    
    logger.info(f"提取的关键词: {keywords}")
    
    # 分离有匹配和无匹配的结果
    matched_results = []
    unmatched_results = []
    
    # 处理每个结果
    for result in results:
        # 获取文本内容
        text = result.get('content', '') or result.get('pure_text', '')
        
        # 匹配关键词
        match_count, matched_keywords = KeywordMatcher.match_keywords(text, keywords)
        
        # 计算加权系数
        keyword_boost = KeywordMatcher.calculate_keyword_boost(match_count, len(keywords))
        
        # 提升相似度
        original_similarity = result.get('similarity', 0)
        boosted_similarity = KeywordMatcher.boost_similarity(
            original_similarity,
            keyword_boost,
            boost_weight
        )
        
        # 更新结果
        result['keyword_match_count'] = match_count
        result['matched_keywords'] = matched_keywords
        result['keyword_boost'] = round(keyword_boost, 4)
        result['original_similarity'] = round(original_similarity, 4)
        result['similarity'] = round(boosted_similarity, 4)
        
        # 分类
        if match_count > 0:
            matched_results.append(result)
        else:
            unmatched_results.append(result)
    
    # 按相似度排序
    matched_results.sort(key=lambda x: x['similarity'], reverse=True)
    unmatched_results.sort(key=lambda x: x['similarity'], reverse=True)
    
    # 如果启用关键词优先，将有匹配的结果放在前面
    if keyword_priority:
        final_results = matched_results + unmatched_results
    else:
        final_results = matched_results + unmatched_results
        final_results.sort(key=lambda x: x['similarity'], reverse=True)
    
    logger.info(f"关键词匹配: {len(matched_results)} 条有匹配, {len(unmatched_results)} 条无匹配")
    
    return final_results


if __name__ == "__main__":
    # 测试关键词匹配
    print("=" * 80)
    print("关键词匹配测试")
    print("=" * 80)
    
    # 测试查询
    test_query = "劳动合同纠纷"
    
    # 提取关键词
    keywords = KeywordMatcher.extract_keywords(test_query)
    print(f"\n查询: {test_query}")
    print(f"提取的关键词: {keywords}")
    
    # 测试文本
    test_texts = [
        "劳动合同是劳动者与用人单位确立劳动关系的协议。",
        "劳动纠纷的处理方式包括协商、调解、仲裁和诉讼。",
        "合同法规定了合同的订立、履行和终止。",
        "劳动合同纠纷是常见的民事纠纷类型。",
        "用人单位应当与劳动者订立书面劳动合同。"
    ]
    
    print(f"\n{'文本':<50} {'匹配数':<8} {'匹配关键词':<20}")
    print("-" * 80)
    
    for text in test_texts:
        match_count, matched = KeywordMatcher.match_keywords(text, keywords)
        matched_str = ','.join(matched) if matched else "无"
        print(f"{text:<50} {match_count:<8} {matched_str:<20}")
    
    # 测试相似度提升
    print("\n" + "=" * 80)
    print("相似度提升测试")
    print("=" * 80)
    
    test_results = [
        {
            'content': '劳动合同是劳动者与用人单位确立劳动关系的协议。',
            'similarity': 0.85
        },
        {
            'content': '劳动纠纷的处理方式包括协商、调解、仲裁和诉讼。',
            'similarity': 0.75
        },
        {
            'content': '合同法规定了合同的订立、履行和终止。',
            'similarity': 0.65
        },
        {
            'content': '劳动合同纠纷是常见的民事纠纷类型。',
            'similarity': 0.80
        },
        {
            'content': '用人单位应当与劳动者订立书面劳动合同。',
            'similarity': 0.70
        }
    ]
    
    # 处理结果
    processed = process_search_results_with_keywords(test_results, test_query, boost_weight=0.3)
    
    print(f"\n{'原始相似度':<15} {'关键词匹配':<15} {'加权系数':<12} {'提升后相似度':<15} {'文本':<40}")
    print("-" * 100)
    
    for result in processed:
        print(f"{result['original_similarity']:<15.4f} "
              f"{result['keyword_match_count']:<15} "
              f"{result['keyword_boost']:<12.4f} "
              f"{result['similarity']:<15.4f} "
              f"{result['content'][:40]:<40}")
    
    print("\n✅ 关键词匹配测试完成")
