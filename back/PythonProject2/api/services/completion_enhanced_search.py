"""
补全法增强搜索服务
使用文本补全提升短文本的向量表征质量
"""

from typing import List, Dict, Any, Optional
from logger import get_logger
from api.services.text_completion_service import get_text_completion_service
from api.services.short_text_embedding import get_short_text_embedding_service

logger = get_logger(__name__)


class CompletionEnhancedSearchService:
    """补全法增强搜索服务"""
    
    def __init__(self, vector_search_service):
        """
        初始化补全法增强搜索服务
        
        Args:
            vector_search_service: 向量搜索服务
        """
        self.vector_search = vector_search_service
        self.completion_service = get_text_completion_service()
        self.embedding_service = get_short_text_embedding_service()
    
    def search_with_completion(
        self,
        query: str,
        top_k: int = 50,
        min_similarity: float = 0.1,
        enable_completion: bool = True,
        completion_type: str = "legal_concept"
    ) -> List[Dict[str, Any]]:
        """
        使用补全法进行搜索
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            min_similarity: 最小相似度阈值
            enable_completion: 是否启用补全
            completion_type: 补全类型
        
        Returns:
            搜索结果
        """
        logger.info(f"执行补全法搜索: query='{query}', enable_completion={enable_completion}")
        
        # 第一步：补全查询文本
        if enable_completion:
            completed_query = self.completion_service.complete_text(
                query,
                prompt_type=completion_type
            )
            logger.info(f"查询补全: '{query}' -> '{completed_query[:100]}...'")
        else:
            completed_query = query
        
        # 第二步：使用补全后的查询进行向量搜索
        results = self.vector_search.search_similar_documents(
            query=completed_query,
            top_k=top_k,
            min_similarity=min_similarity,
            enable_keyword_boost=True
        )
        
        # 第三步：为每个结果添加补全信息
        for result in results:
            result['original_query'] = query
            result['completed_query'] = completed_query
            result['completion_method'] = 'text_completion'
        
        logger.info(f"补全法搜索返回 {len(results)} 条结果")
        
        return results
    
    def search_with_multi_completion(
        self,
        query: str,
        top_k: int = 50,
        min_similarity: float = 0.1
    ) -> List[Dict[str, Any]]:
        """
        使用多种补全方法进行搜索，然后合并结果
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            min_similarity: 最小相似度阈值
        
        Returns:
            合并后的搜索结果
        """
        logger.info(f"执行多补全法搜索: query='{query}'")
        
        # 获取多种补全建议
        completion_suggestions = self.completion_service.get_completion_suggestions(query)
        
        # 使用不同的补全进行搜索
        all_results = {}
        
        for completion_type, completed_query in completion_suggestions.items():
            logger.info(f"使用 {completion_type} 补全进行搜索")
            
            results = self.vector_search.search_similar_documents(
                query=completed_query,
                top_k=top_k,
                min_similarity=min_similarity,
                enable_keyword_boost=True
            )
            
            # 收集结果
            for result in results:
                result_id = result.get('id')
                if result_id not in all_results:
                    all_results[result_id] = {
                        'result': result,
                        'completion_scores': {}
                    }
                
                # 记录该补全方法的相似度
                all_results[result_id]['completion_scores'][completion_type] = result.get('similarity', 0)
        
        # 计算综合分数
        merged_results = []
        for result_id, data in all_results.items():
            result = data['result']
            scores = data['completion_scores']
            
            # 综合分数 = 所有补全方法的平均相似度
            avg_score = sum(scores.values()) / len(scores) if scores else 0
            
            result['multi_completion_score'] = avg_score
            result['completion_scores'] = scores
            result['completion_methods'] = list(scores.keys())
            
            merged_results.append(result)
        
        # 按综合分数排序
        merged_results.sort(key=lambda x: x['multi_completion_score'], reverse=True)
        
        logger.info(f"多补全法搜索返回 {len(merged_results)} 条结果")
        
        return merged_results[:top_k]
    
    def search_with_iterative_completion(
        self,
        query: str,
        top_k: int = 50,
        min_similarity: float = 0.1,
        iterations: int = 2
    ) -> List[Dict[str, Any]]:
        """
        迭代补全搜索
        多次补全和搜索，逐步优化结果
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            min_similarity: 最小相似度阈值
            iterations: 迭代次数
        
        Returns:
            搜索结果
        """
        logger.info(f"执行迭代补全搜索: query='{query}', iterations={iterations}")
        
        current_query = query
        all_results = {}
        
        for i in range(iterations):
            logger.info(f"迭代 {i+1}/{iterations}: 补全查询 '{current_query[:50]}...'")
            
            # 补全当前查询
            completed_query = self.completion_service.complete_text(
                current_query,
                prompt_type="legal_concept"
            )
            
            # 搜索
            results = self.vector_search.search_similar_documents(
                query=completed_query,
                top_k=top_k,
                min_similarity=min_similarity,
                enable_keyword_boost=True
            )
            
            # 收集结果
            for result in results:
                result_id = result.get('id')
                if result_id not in all_results:
                    all_results[result_id] = {
                        'result': result,
                        'iteration_scores': []
                    }
                
                all_results[result_id]['iteration_scores'].append(result.get('similarity', 0))
            
            # 使用最相关的结果作为下一次迭代的查询
            if results:
                current_query = results[0].get('content', current_query)[:100]
        
        # 计算迭代综合分数
        merged_results = []
        for result_id, data in all_results.items():
            result = data['result']
            scores = data['iteration_scores']
            
            # 综合分数 = 所有迭代的平均相似度
            avg_score = sum(scores) / len(scores) if scores else 0
            
            result['iterative_completion_score'] = avg_score
            result['iteration_scores'] = scores
            
            merged_results.append(result)
        
        # 按综合分数排序
        merged_results.sort(key=lambda x: x['iterative_completion_score'], reverse=True)
        
        logger.info(f"迭代补全搜索返回 {len(merged_results)} 条结果")
        
        return merged_results[:top_k]


def get_completion_enhanced_search_service(vector_search_service):
    """获取补全法增强搜索服务实例"""
    return CompletionEnhancedSearchService(vector_search_service)
