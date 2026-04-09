"""
ChromaDB向量搜索服务
基于ChromaDB进行相似度搜索
"""

import chromadb
from pathlib import Path
from typing import List, Dict, Any, Optional
from logger import get_logger
from api_client import get_zhipu_client
from config_loader import get_config

logger = get_logger(__name__)


class ChromaSearchService:
    """ChromaDB搜索服务"""
    
    def __init__(self):
        self.db_path = Path(get_config('database.vector_db.path', './legal_vector_db'))
        self.collection_name = get_config('database.vector_db.collection_name', 'legal_knowledge')
        self.client = None
        self.collection = None
        self.api_client = None
        self.initialize()
    
    def initialize(self):
        """初始化ChromaDB连接"""
        try:
            if not self.db_path.exists():
                logger.error(f"ChromaDB数据库路径不存在: {self.db_path}")
                return False
            
            # 初始化ChromaDB客户端
            self.client = chromadb.PersistentClient(path=str(self.db_path))
            
            # 获取集合
            try:
                self.collection = self.client.get_collection(name=self.collection_name)
                count = self.collection.count()
                logger.info(f"✅ ChromaDB连接成功")
                logger.info(f"  集合名称: {self.collection_name}")
                logger.info(f"  记录数量: {count}")
                return True
            except Exception as e:
                logger.error(f"❌ 获取集合失败: {e}")
                return False
                
        except Exception as e:
            logger.error(f"❌ ChromaDB初始化失败: {e}")
            return False
    
    def get_api_client(self):
        """获取API客户端"""
        if self.api_client is None:
            self.api_client = get_zhipu_client()
        return self.api_client
    
    def search_similar_documents(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """搜索相似文档"""
        if not self.collection:
            logger.error("ChromaDB集合未初始化")
            return []
        
        try:
            # 1. 将查询转换为向量
            api_client = self.get_api_client()
            query_embedding = api_client.create_embedding(query)
            
            # 2. 使用ChromaDB进行向量搜索
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                include=['documents', 'metadatas', 'distances']
            )
            
            # 3. 格式化结果
            formatted_results = []
            
            if results['ids'] and len(results['ids']) > 0:
                ids = results['ids'][0]
                documents = results['documents'][0]
                metadatas = results['metadatas'][0]
                distances = results['distances'][0]
                
                for i in range(len(ids)):
                    # 将距离转换为相似度 (距离越小，相似度越高)
                    similarity = max(0, 1 - distances[i])
                    
                    metadata = metadatas[i] or {}
                    
                    result = {
                        'id': ids[i],
                        'content': documents[i],
                        'pure_text': metadata.get('text_content', documents[i]),
                        'metadata': {
                            'law_name': metadata.get('source', ''),
                            'article_id': metadata.get('article', ''),
                            'chapter': metadata.get('chapter', ''),
                            'part': metadata.get('part', ''),
                            'section': metadata.get('section', '')
                        },
                        'similarity': round(similarity, 4),
                        'distance': round(distances[i], 4)
                    }
                    formatted_results.append(result)
            
            logger.info(f"✅ 搜索完成，返回 {len(formatted_results)} 条结果")
            return formatted_results
            
        except Exception as e:
            logger.error(f"❌ 向量搜索失败: {e}")
            return []
    
    def get_database_info(self) -> Dict[str, Any]:
        """获取数据库信息"""
        if not self.collection:
            return {"error": "数据库未连接"}
        
        try:
            count = self.collection.count()
            return {
                "database_type": "ChromaDB",
                "collection_name": self.collection_name,
                "total_records": count,
                "database_path": str(self.db_path),
                "database_connected": True
            }
        except Exception as e:
            logger.error(f"获取数据库信息失败: {e}")
            return {"error": str(e)}
    
    def search_by_metadata(self, filters: Dict[str, str], limit: int = 10) -> List[Dict[str, Any]]:
        """根据元数据筛选搜索"""
        if not self.collection:
            logger.error("ChromaDB集合未初始化")
            return []
        
        try:
            # 构建where条件
            where_conditions = {}
            for key, value in filters.items():
                if value:  # 只添加非空值
                    where_conditions[key] = value
            
            if not where_conditions:
                logger.warning("没有有效的筛选条件")
                return []
            
            # 执行查询
            results = self.collection.get(
                where=where_conditions,
                limit=limit,
                include=['documents', 'metadatas']
            )
            
            # 格式化结果
            formatted_results = []
            
            if results['ids']:
                ids = results['ids']
                documents = results['documents']
                metadatas = results['metadatas']
                
                for i in range(len(ids)):
                    metadata = metadatas[i] or {}
                    
                    result = {
                        'id': ids[i],
                        'content': documents[i],
                        'pure_text': metadata.get('text_content', documents[i]),
                        'metadata': {
                            'law_name': metadata.get('source', ''),
                            'article_id': metadata.get('article', ''),
                            'chapter': metadata.get('chapter', ''),
                            'part': metadata.get('part', ''),
                            'section': metadata.get('section', '')
                        }
                    }
                    formatted_results.append(result)
            
            logger.info(f"✅ 元数据搜索完成，返回 {len(formatted_results)} 条结果")
            return formatted_results
            
        except Exception as e:
            logger.error(f"❌ 元数据搜索失败: {e}")
            return []


# 全局实例
_search_service = None


def get_search_service() -> ChromaSearchService:
    """获取搜索服务实例"""
    global _search_service
    if _search_service is None:
        _search_service = ChromaSearchService()
    return _search_service


if __name__ == "__main__":
    # 测试搜索服务
    print("🔧 测试ChromaDB搜索服务...")
    
    service = ChromaSearchService()
    
    # 获取数据库信息
    info = service.get_database_info()
    print(f"\n📊 数据库信息:")
    for key, value in info.items():
        print(f"  {key}: {value}")
    
    # 测试向量搜索
    test_query = "民事权利能力"
    results = service.search_similar_documents(test_query, top_k=3)
    
    print(f"\n🔍 向量搜索查询: {test_query}")
    print(f"📊 搜索结果: {len(results)} 条")
    
    for i, result in enumerate(results, 1):
        print(f"\n{i}. 相似度: {result['similarity']} (距离: {result['distance']})")
        print(f"   条文: {result['pure_text'][:100]}...")
        print(f"   法律: {result['metadata'].get('law_name', '')}")
        print(f"   章节: {result['metadata'].get('chapter', '')}")
    
    # 测试元数据搜索
    print(f"\n🔍 元数据搜索测试...")
    metadata_results = service.search_by_metadata({"source": "中华人民共和国民法典"}, limit=3)
    print(f"📊 元数据搜索结果: {len(metadata_results)} 条")
    
    for i, result in enumerate(metadata_results, 1):
        print(f"\n{i}. 条文: {result['pure_text'][:100]}...")
        print(f"   章节: {result['metadata'].get('chapter', '')}")
    
    print("\n✅ ChromaDB搜索服务测试完成")