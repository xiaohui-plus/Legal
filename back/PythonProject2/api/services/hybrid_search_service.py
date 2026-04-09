"""
混合检索服务
结合向量搜索和关键词搜索，提升短文本匹配精度
"""

from typing import List, Dict, Any, Tuple
from logger import get_logger
from api.services.keyword_matcher import KeywordMatcher

logger = get_logger(__name__)


class HybridSearchService:
    """混合检索服务"""
    
    def __init__(self, vector_search_service, keyword_search_service=None):
        """
        初始化混合检索服务
        
        Args:
            vector_search_service: 向量搜索服务
            keyword_search_service: 关键词搜索服务（可选）
        """
        self.vector_search = vector_search_service
        self.keyword_search = keyword_search_service
    
    def hybrid_search(
        self,
        query: str,
        top_k: int = 50,
        min_similarity: float = 0.1,
        vector_weight: float = 0.6,
        keyword_weight: float = 0.4,
        enable_short_text_optimization: bool = True
    ) -> List[Dict[str, Any]]:
        """
        混合检索：向量搜索 + 关键词搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            min_similarity: 最小相似度阈值
            vector_weight: 向量搜索权重
            keyword_weight: 关键词搜索权重
            enable_short_text_optimization: 是否启用短文本优化
        
        Returns:
            混合搜索结果
        """
        logger.info(f"执行混合检索: query='{query}', vector_weight={vector_weight}, keyword_weight={keyword_weight}")
        
        # 第一步：向量搜索
        vector_results = self.vector_search.search_similar_documents(
            query=query,
            top_k=top_k * 2,  # 先获取更多结果
            min_similarity=min_similarity * 0.8,  # 降低阈值
            enable_keyword_boost=True
        )
        
        logger.info(f"向量搜索返回 {len(vector_results)} 条结果")
        
        # 第二步：关键词搜索（如果可用）
        keyword_results = []
        if self.keyword_search:
            try:
                keyword_results = self._keyword_search(query, top_k)
                logger.info(f"关键词搜索返回 {len(keyword_results)} 条结果")
            except Exception as e:
                logger.warning(f"关键词搜索失败: {e}")
        
        # 第三步：合并和重排
        merged_results = self._merge_and_rerank(
            vector_results,
            keyword_results,
            vector_weight,
            keyword_weight,
            top_k
        )
        
        logger.info(f"混合检索最终返回 {len(merged_results)} 条结果")
        
        return merged_results
    
    def _keyword_search(self, query: str, top_k: int) -> List[Dict[str, Any]]:
        """
        关键词搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
        
        Returns:
            关键词搜索结果
        """
        # 提取查询关键词
        keywords = KeywordMatcher.extract_keywords(query)
        
        if not keywords:
            return []
        
        logger.info(f"提取的关键词: {keywords[:5]}")
        
        # 这里可以集成BM25或ElasticSearch等关键词搜索引擎
        # 目前返回空列表，实际应用中需要实现
        return []
    
    def _merge_and_rerank(
        self,
        vector_results: List[Dict[str, Any]],
        keyword_results: List[Dict[str, Any]],
        vector_weight: float,
        keyword_weight: float,
        top_k: int
    ) -> List[Dict[str, Any]]:
        """
        合并向量搜索和关键词搜索结果，并重新排序
        
        Args:
            vector_results: 向量搜索结果
            keyword_results: 关键词搜索结果
            vector_weight: 向量权重
            keyword_weight: 关键词权重
            top_k: 返回结果数量
        
        Returns:
            合并后的结果
        """
        # 创建结果映射
        result_map = {}
        
        # 添加向量搜索结果
        for i, result in enumerate(vector_results):
            result_id = result.get('id')
            if result_id not in result_map:
                result_map[result_id] = {
                    'result': result,
                    'vector_score': result.get('similarity', 0),
                    'vector_rank': i,
                    'keyword_score': 0,
                    'keyword_rank': float('inf')
                }
        
        # 添加关键词搜索结果
        for i, result in enumerate(keyword_results):
            result_id = result.get('id')
            if result_id in result_map:
                result_map[result_id]['keyword_score'] = result.get('similarity', 0)
                result_map[result_id]['keyword_rank'] = i
            else:
                result_map[result_id] = {
                    'result': result,
                    'vector_score': 0,
                    'vector_rank': float('inf'),
                    'keyword_score': result.get('similarity', 0),
                    'keyword_rank': i
                }
        
        # 计算混合分数
        merged_results = []
        for result_id, scores in result_map.items():
            # 归一化分数
            vector_score = scores['vector_score'] * vector_weight
            keyword_score = scores['keyword_score'] * keyword_weight
            
            # 混合分数
            hybrid_score = vector_score + keyword_score
            
            # 更新结果
            result = scores['result']
            result['hybrid_score'] = hybrid_score
            result['vector_score'] = scores['vector_score']
            result['keyword_score'] = scores['keyword_score']
            
            merged_results.append(result)
        
        # 按混合分数排序
        merged_results.sort(key=lambda x: x['hybrid_score'], reverse=True)
        
        # 返回top_k结果
        return merged_results[:top_k]


def get_hybrid_search_service(vector_search_service, keyword_search_service=None):
    """获取混合检索服务实例"""
    return HybridSearchService(vector_search_service, keyword_search_service)
