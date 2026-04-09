"""
短文本优化的嵌入模型服务
针对法律领域短文本（如"一夫一妻"、"工伤赔偿"等）的向量表征优化
"""

from typing import List, Dict, Any, Optional
import numpy as np
from logger import get_logger

logger = get_logger(__name__)


class ShortTextEmbeddingService:
    """短文本嵌入服务"""
    
    def __init__(self, model_name: str = "text2vec-base-chinese"):
        """
        初始化短文本嵌入服务
        
        Args:
            model_name: 嵌入模型名称
                - text2vec-base-chinese: 中文短文本首选
                - m3e-small: 轻量且适配小文本
                - ernie-3.0-mini: 百度，关键词捕捉强
        """
        self.model_name = model_name
        self.embedding_model = None
        self.initialize()
    
    def initialize(self):
        """初始化嵌入模型"""
        try:
            from langchain.embeddings import HuggingFaceEmbeddings
            
            logger.info(f"加载短文本嵌入模型: {self.model_name}")
            
            self.embedding_model = HuggingFaceEmbeddings(
                model_name=f"shibing624/{self.model_name}",
                model_kwargs={'device': 'cpu'},
                encode_kwargs={'normalize_embeddings': True}
            )
            
            logger.info(f"✅ 短文本嵌入模型加载成功")
            
        except Exception as e:
            logger.error(f"❌ 加载嵌入模型失败: {e}")
            logger.info("将使用默认的Zhipu嵌入模型")
    
    def expand_short_text(self, text: str) -> str:
        """
        短文本语义扩充
        给短查询/短片段补充上下文，让模型捕捉更多特征
        
        Args:
            text: 原始短文本
        
        Returns:
            扩充后的文本
        """
        # 法律领域关键词映射表
        expand_map = {
            # 劳动法相关
            "工伤赔偿": "工伤赔偿 工伤保险条例 工伤认定 劳动能力鉴定 用人单位赔偿责任 医疗费 伤残补助金",
            "劳动合同纠纷": "劳动合同纠纷 解除劳动合同 经济补偿金 劳动仲裁 民法典 劳动合同法 违法解除",
            "劳动合同": "劳动合同 订立 履行 变更 解除 终止 劳动关系 用人单位 劳动者",
            
            # 婚姻法相关
            "一夫一妻": "一夫一妻 婚姻制度 婚姻自由 男女平等 婚姻家庭 民法典 婚姻法",
            "离婚": "离婚 婚姻解除 财产分割 子女抚养 离婚协议 离婚诉讼 民法典",
            "财产分割": "财产分割 夫妻共同财产 个人财产 离婚 婚姻关系 民法典",
            
            # 公司法相关
            "股东权利": "股东权利 公司法 知情权 分红权 表决权 股东诉讼 股东大会",
            "公司法": "公司法 公司治理 股东 董事 监事 公司章程 股权",
            
            # 民法相关
            "民事权利": "民事权利 民法典 民事主体 民事行为 民事责任 民事诉讼",
            "合同": "合同 合同法 订立 履行 变更 解除 违约 赔偿",
        }
        
        # 如果有精确匹配，使用预定义的扩充
        if text in expand_map:
            expanded = expand_map[text]
            logger.info(f"短文本扩充: '{text}' -> '{expanded}'")
            return expanded
        
        # 否则使用通用扩充模板
        expanded = f"{text} 相关法律规定 法律条款 司法案例 法律解释"
        logger.info(f"短文本通用扩充: '{text}' -> '{expanded}'")
        return expanded
    
    def embed_query(self, query: str, expand: bool = True) -> List[float]:
        """
        嵌入查询文本
        
        Args:
            query: 查询文本
            expand: 是否进行语义扩充
        
        Returns:
            向量表示
        """
        # 如果启用扩充，先扩充文本
        if expand:
            query = self.expand_short_text(query)
        
        if self.embedding_model:
            return self.embedding_model.embed_query(query)
        else:
            # 降级到Zhipu API
            from api_client import get_qwen_client
            client = get_qwen_client()
            return client.create_embedding(query)
    
    def embed_documents(self, documents: List[str], expand: bool = False) -> List[List[float]]:
        """
        嵌入文档列表
        
        Args:
            documents: 文档列表
            expand: 是否进行语义扩充
        
        Returns:
            向量列表
        """
        # 如果启用扩充，先扩充文本
        if expand:
            documents = [self.expand_short_text(doc) for doc in documents]
        
        if self.embedding_model:
            return self.embedding_model.embed_documents(documents)
        else:
            # 降级到Zhipu API
            from api_client import get_qwen_client
            client = get_qwen_client()
            return [client.create_embedding(doc) for doc in documents]
    
    def calculate_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """
        计算两个向量的余弦相似度
        
        Args:
            vec1: 向量1
            vec2: 向量2
        
        Returns:
            相似度 (0-1)
        """
        from sklearn.metrics.pairwise import cosine_similarity
        
        vec1 = np.array(vec1).reshape(1, -1)
        vec2 = np.array(vec2).reshape(1, -1)
        
        similarity = cosine_similarity(vec1, vec2)[0][0]
        return float(similarity)


# 全局实例
_short_text_embedding_service = None


def get_short_text_embedding_service() -> ShortTextEmbeddingService:
    """获取短文本嵌入服务实例"""
    global _short_text_embedding_service
    if _short_text_embedding_service is None:
        _short_text_embedding_service = ShortTextEmbeddingService()
    return _short_text_embedding_service


if __name__ == "__main__":
    # 测试短文本嵌入
    print("=" * 80)
    print("短文本嵌入服务测试")
    print("=" * 80)
    
    service = ShortTextEmbeddingService()
    
    # 测试查询
    test_queries = [
        "一夫一妻",
        "工伤赔偿",
        "劳动合同纠纷",
        "股东权利"
    ]
    
    print(f"\n短文本扩充测试:")
    print("-" * 80)
    
    for query in test_queries:
        expanded = service.expand_short_text(query)
        print(f"\n原始: {query}")
        print(f"扩充: {expanded}")
    
    # 测试相似度计算
    print(f"\n\n相似度计算测试:")
    print("-" * 80)
    
    text1 = "一夫一妻"
    text2 = "实行婚姻自由、一夫一妻、男女平等的婚姻制度"
    
    print(f"\n文本1: {text1}")
    print(f"文本2: {text2}")
    
    try:
        vec1 = service.embed_query(text1, expand=True)
        vec2 = service.embed_documents([text2])[0]
        
        similarity = service.calculate_similarity(vec1, vec2)
        print(f"\n相似度: {similarity:.4f}")
    except Exception as e:
        print(f"计算失败: {e}")
    
    print("\n✅ 短文本嵌入服务测试完成")
