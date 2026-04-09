"""
增强搜索服务
当向量搜索没有找到包含关键词的结果时，进行补充的关键词搜索
"""

from typing import List, Dict, Any, Optional
from logger import get_logger
from api.services.keyword_matcher import KeywordMatcher

logger = get_logger(__name__)


class EnhancedSearchService:
    """增强搜索服务"""
    
    def __init__(self, search_service):
        """
        初始化增强搜索服务
        
        Args:
            search_service: ChromaDB搜索服务实例
        """
        self.search_service = search_service
    
    def search_with_keyword_fallback(
        self,
        query: str,
        top_k: int = 50,
        min_similarity: float = 0.1,
        enable_keyword_boost: bool = True
    ) -> List[Dict[str, Any]]:
        """
        带关键词回退的搜索
        
        1. 首先进行向量搜索
        2. 如果结果中没有关键词匹配，进行补充的关键词搜索
        3. 合并两种搜索的结果
        
        Args:
            query: 搜索查询
            top_k: 最多返回的结果数量
            min_similarity: 最小相似度阈值
            enable_keyword_boost: 是否启用关键词加权
        
        Returns:
            搜索结果列表
        """
        # 第一步：进行向量搜索
        vector_results = self.search_service.search_similar_documents(
            query=query,
            top_k=top_k,
            min_similarity=min_similarity,
            enable_keyword_boost=enable_keyword_boost
        )
        
        # 检查是否有关键词匹配的结果
        keywords = KeywordMatcher.extract_keywords(query)
        has_keyword_match = any(r.get('keyword_match_count', 0) > 0 for r in vector_results)
        
        logger.info(f"向量搜索返回 {len(vector_results)} 条结果")
        logger.info(f"是否有关键词匹配: {has_keyword_match}")
        
        # 如果没有关键词匹配，进行补充搜索
        if not has_keyword_match and keywords:
            logger.info(f"未找到关键词匹配的结果，进行补充搜索...")
            supplementary_results = self._keyword_search(keywords, top_k)
            
            if supplementary_results:
                logger.info(f"补充搜索返回 {len(supplementary_results)} 条结果")
                # 合并结果（补充结果优先）
                vector_results = supplementary_results + vector_results
                # 去重
                seen_ids = set()
                unique_results = []
                for result in vector_results:
                    result_id = result.get('id')
                    if result_id not in seen_ids:
                        seen_ids.add(result_id)
                        unique_results.append(result)
                vector_results = unique_results[:top_k]
        
        return vector_results
    
    def _keyword_search(self, keywords: List[str], limit: int = 20) -> List[Dict[str, Any]]:
        """
        基于关键词的补充搜索
        
        Args:
            keywords: 关键词列表
            limit: 返回结果数量限制
        
        Returns:
            搜索结果列表
        """
        results = []
        
        # 尝试按法律名称搜索
        for keyword in keywords[:3]:  # 只用前3个关键词
            try:
                # 尝试按法律名称搜索
                metadata_results = self.search_service.search_by_metadata(
                    filters={"source": keyword},
                    limit=limit
                )
                
                if metadata_results:
                    logger.info(f"按法律名称搜索 '{keyword}' 返回 {len(metadata_results)} 条结果")
                    results.extend(metadata_results)
            except Exception as e:
                logger.debug(f"按法律名称搜索失败: {e}")
        
        # 去重
        seen_ids = set()
        unique_results = []
        for result in results:
            result_id = result.get('id')
            if result_id not in seen_ids:
                seen_ids.add(result_id)
                unique_results.append(result)
        
        return unique_results[:limit]


def get_enhanced_search_service(search_service):
    """获取增强搜索服务实例"""
    return EnhancedSearchService(search_service)
