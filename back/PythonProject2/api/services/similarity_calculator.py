"""
相似度计算服务
支持多种相似度计算方法：余弦相似度、指数函数、加权相似度、分段相似度
"""

import math
from typing import Dict, List, Any, Optional
from enum import Enum


class SimilarityMethod(Enum):
    """相似度计算方法枚举"""
    LINEAR = "linear"  # 线性: 1 - distance
    SQRT = "sqrt"  # 平方根: (1 - distance) ^ 0.5
    CBRT = "cbrt"  # 立方根: (1 - distance) ^ (1/3)
    EXPONENTIAL = "exponential"  # 指数: (e^x - 1) / (e - 1)
    COSINE = "cosine"  # 余弦相似度: 1 - distance (针对余弦距离)
    WEIGHTED = "weighted"  # 加权相似度: 结合多个因素
    SEGMENTED = "segmented"  # 分段相似度: 不同范围不同权重


class SimilarityCalculator:
    """相似度计算器"""
    
    def __init__(self, method: SimilarityMethod = SimilarityMethod.EXPONENTIAL):
        """
        初始化相似度计算器
        
        Args:
            method: 相似度计算方法
        """
        self.method = method
    
    def calculate(self, distance: float, metadata: Optional[Dict[str, Any]] = None) -> float:
        """
        计算相似度
        
        Args:
            distance: ChromaDB返回的距离值
            metadata: 元数据（用于加权和分段计算）
        
        Returns:
            相似度分数 (0-1)
        """
        if self.method == SimilarityMethod.LINEAR:
            return self._linear(distance)
        elif self.method == SimilarityMethod.SQRT:
            return self._sqrt(distance)
        elif self.method == SimilarityMethod.CBRT:
            return self._cbrt(distance)
        elif self.method == SimilarityMethod.EXPONENTIAL:
            return self._exponential(distance)
        elif self.method == SimilarityMethod.COSINE:
            return self._cosine(distance)
        elif self.method == SimilarityMethod.WEIGHTED:
            return self._weighted(distance, metadata)
        elif self.method == SimilarityMethod.SEGMENTED:
            return self._segmented(distance)
        else:
            return self._linear(distance)
    
    @staticmethod
    def _linear(distance: float) -> float:
        """线性方法: 1 - distance"""
        return max(0, min(1, 1 - distance))
    
    @staticmethod
    def _sqrt(distance: float) -> float:
        """平方根方法: (1 - distance) ^ 0.5"""
        raw = max(0, 1 - distance)
        return raw ** 0.5
    
    @staticmethod
    def _cbrt(distance: float) -> float:
        """立方根方法: (1 - distance) ^ (1/3)"""
        raw = max(0, 1 - distance)
        return raw ** (1/3)
    
    @staticmethod
    def _exponential(distance: float) -> float:
        """
        指数方法: (e^x - 1) / (e - 1)
        高相似度更突出，低相似度被压低
        """
        raw = max(0, 1 - distance)
        try:
            return (math.exp(raw) - 1) / (math.e - 1)
        except:
            return raw
    
    @staticmethod
    def _cosine(distance: float) -> float:
        """
        余弦相似度方法
        对于余弦距离，直接转换为相似度
        """
        # 余弦距离范围: 0-2, 转换为相似度: 1-0
        # 或者如果已经是余弦相似度: 直接使用
        return max(0, min(1, 1 - distance / 2))
    
    @staticmethod
    def _weighted(distance: float, metadata: Optional[Dict[str, Any]] = None) -> float:
        """
        加权相似度方法
        结合多个因素：距离、文本长度、关键词匹配等
        """
        # 基础相似度 (60%)
        base_similarity = max(0, 1 - distance)
        base_score = base_similarity * 0.6
        
        if not metadata:
            return base_score
        
        # 文本长度因子 (20%)
        # 较长的文本通常更有价值
        text_length = metadata.get('text_length', 0)
        length_factor = min(1.0, text_length / 500)  # 500字为满分
        length_score = length_factor * 0.2
        
        # 关键词匹配因子 (20%)
        # 如果有关键词匹配信息
        keyword_match = metadata.get('keyword_match', 0)
        keyword_score = keyword_match * 0.2
        
        total_score = base_score + length_score + keyword_score
        return min(1.0, total_score)
    
    @staticmethod
    def _segmented(distance: float) -> float:
        """
        分段相似度方法
        不同相似度范围使用不同的权重
        """
        raw = max(0, 1 - distance)
        
        # 分段定义
        if raw >= 0.9:  # 非常高相似度 (90-100%)
            # 保持高分，略微放大
            return min(1.0, raw * 1.05)
        elif raw >= 0.7:  # 高相似度 (70-90%)
            # 适度放大
            return min(1.0, raw * 1.1)
        elif raw >= 0.5:  # 中等相似度 (50-70%)
            # 中等放大
            return min(1.0, raw * 1.15)
        elif raw >= 0.3:  # 低相似度 (30-50%)
            # 较大放大
            return min(1.0, raw * 1.2)
        else:  # 非常低相似度 (<30%)
            # 保持原值或略微放大
            return raw * 1.1
    
    @staticmethod
    def compare_methods(distance: float, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, float]:
        """
        比较所有方法的结果
        
        Args:
            distance: 距离值
            metadata: 元数据
        
        Returns:
            各方法的相似度分数
        """
        results = {}
        
        for method in SimilarityMethod:
            calculator = SimilarityCalculator(method)
            results[method.value] = calculator.calculate(distance, metadata)
        
        return results


def get_similarity_calculator(method: str = "exponential") -> SimilarityCalculator:
    """
    获取相似度计算器
    
    Args:
        method: 方法名称
    
    Returns:
        相似度计算器实例
    """
    try:
        method_enum = SimilarityMethod[method.upper()]
    except KeyError:
        method_enum = SimilarityMethod.EXPONENTIAL
    
    return SimilarityCalculator(method_enum)


if __name__ == "__main__":
    # 测试所有方法
    print("=" * 80)
    print("相似度计算方法对比")
    print("=" * 80)
    
    test_distances = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
    
    print(f"\n{'距离':<8} {'线性':<10} {'平方根':<10} {'立方根':<10} {'指数':<10} {'余弦':<10} {'分段':<10}")
    print("-" * 80)
    
    for distance in test_distances:
        results = SimilarityCalculator.compare_methods(distance)
        
        print(f"{distance:<8.1f} "
              f"{results['linear']:<10.4f} "
              f"{results['sqrt']:<10.4f} "
              f"{results['cbrt']:<10.4f} "
              f"{results['exponential']:<10.4f} "
              f"{results['cosine']:<10.4f} "
              f"{results['segmented']:<10.4f}")
    
    # 测试加权相似度
    print("\n" + "=" * 80)
    print("加权相似度测试（结合文本长度和关键词匹配）")
    print("=" * 80)
    
    metadata_examples = [
        {"text_length": 100, "keyword_match": 0.0},
        {"text_length": 300, "keyword_match": 0.5},
        {"text_length": 500, "keyword_match": 1.0},
        {"text_length": 800, "keyword_match": 1.0},
    ]
    
    print(f"\n{'距离':<8} {'基础':<10} {'加权(100)':<12} {'加权(300)':<12} {'加权(500)':<12} {'加权(800)':<12}")
    print("-" * 80)
    
    for distance in [0.1, 0.3, 0.5, 0.7, 0.9]:
        base = SimilarityCalculator.compare_methods(distance)['linear']
        
        weighted_scores = []
        for metadata in metadata_examples:
            calc = SimilarityCalculator(SimilarityMethod.WEIGHTED)
            score = calc.calculate(distance, metadata)
            weighted_scores.append(score)
        
        print(f"{distance:<8.1f} {base:<10.4f} "
              f"{weighted_scores[0]:<12.4f} "
              f"{weighted_scores[1]:<12.4f} "
              f"{weighted_scores[2]:<12.4f} "
              f"{weighted_scores[3]:<12.4f}")
    
    print("\n✅ 相似度计算方法测试完成")
