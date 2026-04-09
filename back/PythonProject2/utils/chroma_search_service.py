"""
ChromaDB向量搜索服务
基于ChromaDB进行相似度搜索
"""

import chromadb
import math
from pathlib import Path
from typing import List, Dict, Any, Optional
from logger import get_logger
from config_loader import get_config
from api.services.similarity_calculator import get_similarity_calculator
from api.services.keyword_matcher import process_search_results_with_keywords

logger = get_logger(__name__)


class ChromaSearchService:
    """ChromaDB搜索服务"""
    
    def __init__(self):
        self.db_path = Path(get_config('database.vector_db.path', './legal_vector_db'))
        self.collection_name = get_config('database.vector_db.collection_name', 'legal_knowledge')
        self.client = None
        self.collection = None
        self.embedding_model = None
        self.initialize()
    
    def initialize(self):
        """初始化ChromaDB连接"""
        try:
            if not self.db_path.exists():
                logger.error(f"ChromaDB数据库路径不存在: {self.db_path}")
                return False
            
            # 初始化ChromaDB客户端
            self.client = chromadb.PersistentClient(path=str(self.db_path))
            
            # 直接使用ChromaDB的默认嵌入功能（不指定嵌入函数）
            try:
                # 获取集合
                self.collection = self.client.get_collection(
                    name=self.collection_name
                    # 不指定embedding_function，使用ChromaDB默认的
                )
                
                count = self.collection.count()
                logger.info(f"✅ ChromaDB连接成功")
                logger.info(f"  集合名称: {self.collection_name}")
                logger.info(f"  记录数量: {count}")
                logger.info(f"  使用模型: ChromaDB默认嵌入")
                
                return True
            except Exception as e:
                logger.error(f"❌ 获取集合失败: {e}")
                return False
                
        except Exception as e:
            logger.error(f"❌ ChromaDB初始化失败: {e}")
            return False
    
    def create_embedding(self, text: str) -> List[float]:
        """创建文本向量"""
        if self.embedding_model:
            try:
                embedding = self.embedding_model.encode(text).tolist()
                return embedding
            except Exception as e:
                logger.error(f"本地向量化失败: {e}")
                # 回退到ChromaDB默认向量化
        
        # 使用ChromaDB的默认向量化
        try:
            # ChromaDB会自动处理向量化
            return None
        except Exception as e:
            logger.error(f"向量化失败: {e}")
            return [0.0] * 384
    
    def search_similar_documents(self, query: str, top_k: int = 20, min_similarity: float = 0.3, enable_keyword_boost: bool = True) -> List[Dict[str, Any]]:
        """
        搜索相似文档

        Args:
            query: 搜索查询
            top_k: 最多返回的结果数量（默认20）
            min_similarity: 最小相似度阈值（默认0.3，即30%）
            enable_keyword_boost: 是否启用关键词匹配加权（默认True）

        Returns:
            按相似度降序排列的结果列表
        """
        if not self.collection:
            logger.error("ChromaDB集合未初始化")
            return []

        try:
            logger.debug(f"执行搜索: query={query}, top_k={top_k}, min_similarity={min_similarity}")
            
            query_lower = query.lower().strip()
            
            # 存储所有搜索结果
            all_results = []
            
            # ========== 第1步：关键词内容匹配（最高优先级）==========
            logger.info(f"第1步：关键词内容匹配 - 查询: {query}")
            
            # 获取所有文档进行关键词匹配
            keyword_search_results = self.search_by_metadata({}, limit=500)  # 获取更多结果
            keyword_results = []
            
            # 提取查询关键词（支持空格分隔）
            keywords = [k.strip() for k in query.split() if k.strip()]
            if not keywords:
                keywords = [query]
            
            logger.debug(f"提取的关键词: {keywords}")
            
            for result in keyword_search_results:
                content = result['pure_text'].lower()
                metadata = result['metadata']
                law_name = metadata.get('law_name', '').lower()
                
                # 计算匹配分数
                match_score = 0
                matched_keywords = []
                
                for keyword in keywords:
                    keyword_lower = keyword.lower()
                    # 在内容中匹配
                    if keyword_lower in content:
                        match_score += 2  # 内容匹配权重更高
                        matched_keywords.append(keyword)
                    # 在法律名称中匹配
                    elif keyword_lower in law_name:
                        match_score += 1
                        matched_keywords.append(f"{keyword}(法律名称)")
                
                # 如果有关键词匹配
                if match_score > 0:
                    # 根据匹配分数计算相似度（0.7-0.95之间）
                    similarity = min(0.7 + (match_score / len(keywords)) * 0.25, 0.95)
                    result['similarity'] = round(similarity, 4)
                    result['distance'] = round(1 - similarity, 4)
                    result['matched_keywords'] = matched_keywords
                    result['search_type'] = 'keyword_match'
                    keyword_results.append(result)
            
            all_results.extend(keyword_results)
            
            # ========== 第2步：法律名称直接匹配 ==========
            logger.info(f"第2步：法律名称直接匹配")
            
            # 构建可能的法律名称列表
            possible_law_names = []
            
            # 处理特殊情况：合同法、婚姻法等已纳入民法典的法律
            law_name_mapping = {
                "合同法": ["中华人民共和国民法典", "中华人民共和国合同法"],
                "婚姻法": ["中华人民共和国民法典", "中华人民共和国婚姻法"],
                "继承法": ["中华人民共和国民法典", "中华人民共和国继承法"],
                "物权法": ["中华人民共和国民法典", "中华人民共和国物权法"],
                "侵权责任法": ["中华人民共和国民法典", "中华人民共和国侵权责任法"],
                "民法总则": ["中华人民共和国民法典"],
                "民法通则": ["中华人民共和国民法典"],
                "民法典": ["中华人民共和国民法典"],
                "刑法": ["中华人民共和国刑法"],
                "刑事诉讼法": ["中华人民共和国刑事诉讼法"],
                "劳动法": ["中华人民共和国劳动法", "中华人民共和国劳动合同法", "中华人民共和国劳动合同法实施条例", "社会保险法"],
            }
            
            # 如果查询在映射中，添加对应的现行法律
            if query in law_name_mapping:
                possible_law_names.extend(law_name_mapping[query])
            
            # 添加标准格式
            possible_law_names.extend([
                f"中华人民共和国{query}",
                query,
            ])
            
            # 如果查询不以"法"结尾，尝试添加"法"字
            if not query.endswith("法"):
                possible_law_names.append(f"{query}法")
                possible_law_names.append(f"中华人民共和国{query}法")
            
            # 去重
            possible_law_names = list(dict.fromkeys(possible_law_names))
            
            logger.debug(f"尝试搜索的法律名称: {possible_law_names}")
            
            # 尝试直接搜索法律名称
            for law_name in possible_law_names:
                metadata_results = self.search_by_metadata({"source": law_name}, limit=500)  # 获取更多条文
                if metadata_results:
                    logger.info(f"直接匹配到法律: {law_name}，共 {len(metadata_results)} 条")
                    
                    # 对匹配到的法律条文进行处理
                    filtered_results = []
                    for result in metadata_results:
                        # 给法律名称匹配的结果设置较高的相似度
                        result['similarity'] = 0.85
                        result['distance'] = 0.15
                        result['search_type'] = 'law_name_match'
                        filtered_results.append(result)
                    
                    all_results.extend(filtered_results)
            
            # ========== 第3步：基于法律类型的相关搜索 ==========
            logger.info(f"第3步：基于法律类型的相关搜索")
            
            # 预设法律类型与关键词的映射
            law_keywords = {
                "中华人民共和国民法典": ["民事", "权利", "合同", "婚姻", "继承", "财产", "物权", "侵权", "人格", "家庭"],
                "中华人民共和国刑法": ["刑事", "犯罪", "刑罚", "量刑", "盗窃", "诈骗", "伤害", "抢劫", "杀人", "强奸", "贪污", "受贿"],
                "中华人民共和国刑事诉讼法": ["刑事诉讼", "侦查", "起诉", "审判", "辩护", "证据"],
                "中华人民共和国劳动合同法": ["劳动", "合同", "工资", "加班", "解雇", "辞职", "社保"],
                "中华人民共和国劳动法": ["劳动", "就业", "工资", "福利", "工时", "休假"],
                "中华人民共和国公司法": ["公司", "股东", "股权", "董事会", "企业"],
                "中华人民共和国知识产权法": ["专利", "商标", "著作权", "版权", "知识产权"],
                "中华人民共和国道路交通安全法": ["交通", "驾驶", "车辆", "事故", "违章"],
                "中华人民共和国消费者权益保护法": ["消费者", "维权", "退货", "赔偿", "欺诈"],
                "中华人民共和国个人所得税法": ["个人所得", "个税", "纳税", "税率"],
                "中华人民共和国税收征收管理法": ["税收", "税务", "征管", "纳税"],
            }
            
            # 计算查询与各法律类型的相关性
            law_relevance = {}
            for law_name, law_terms in law_keywords.items():
                relevance = 0
                for term in law_terms:
                    if term in query.lower():
                        relevance += 1
                if relevance > 0:
                    law_relevance[law_name] = relevance
            
            # 按相关性排序
            sorted_laws = sorted(law_relevance.items(), key=lambda x: x[1], reverse=True)
            
            if sorted_laws:
                # 获取最相关的法律
                most_relevant_law = sorted_laws[0][0]
                logger.info(f"找到最相关的法律: {most_relevant_law}，进行关键词再匹配...")
                
                # 搜索该法律的条文
                law_results = self.search_by_metadata({"source": most_relevant_law}, limit=100)
                if law_results:
                    # 对结果进行关键词再匹配
                    keywords = [k.strip() for k in query.split() if k.strip()]
                    if not keywords:
                        keywords = [query]
                    
                    filtered_results = []
                    for result in law_results:
                        content = result['pure_text'].lower()
                        match_count = 0
                        matched_keywords = []
                        
                        for keyword in keywords:
                            keyword_lower = keyword.lower()
                            if keyword_lower in content:
                                match_count += 1
                                matched_keywords.append(keyword)
                        
                        if match_count > 0:
                            similarity = min(0.8 + (match_count / len(keywords)) * 0.1, 0.9)
                            result['similarity'] = round(similarity, 4)
                            result['distance'] = round(1 - similarity, 4)
                            result['matched_keywords'] = matched_keywords
                            result['search_type'] = 'law_type_match_with_keyword'
                            filtered_results.append(result)
                    
                    # 如果没有关键词匹配，返回该法律的所有条文
                    if not filtered_results:
                        logger.info(f"关键词未匹配到内容，添加 {most_relevant_law} 的所有条文")
                        for result in law_results:
                            result['similarity'] = 0.75
                            result['distance'] = 0.25
                            result['search_type'] = 'law_type_match'
                            filtered_results.append(result)
                    
                    all_results.extend(filtered_results)
            
            # ========== 第4步：向量搜索（备选）==========
            logger.info(f"第4步：向量搜索（备选）")
            
            try:
                results = self.collection.query(
                    query_texts=[query],
                    n_results=top_k * 3,
                    include=['documents', 'metadatas', 'distances']
                )

                formatted_results = []

                if results and 'ids' in results and results['ids'] and len(results['ids']) > 0 and results['ids'][0]:
                    ids = results['ids'][0]
                    documents = results['documents'][0]
                    metadatas = results['metadatas'][0]
                    distances = results['distances'][0]

                    for i in range(len(ids)):
                        distance = distances[i]
                        similarity = 1 / (1 + distance)

                        if similarity < min_similarity:
                            continue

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
                            'distance': round(distances[i], 4),
                            'search_type': 'vector_search'
                        }
                        formatted_results.append(result)

                all_results.extend(formatted_results)
            except Exception as vec_error:
                logger.warning(f"向量搜索失败: {vec_error}")

            # ========== 第5步：合并结果并去重 ==========
            logger.info(f"第5步：合并结果并去重")
            
            # 去重：使用id作为唯一标识
            unique_results = {}
            for result in all_results:
                result_id = result['id']
                if result_id not in unique_results:
                    unique_results[result_id] = result
                else:
                    # 如果已存在，保留相似度更高的结果
                    if result.get('similarity', 0) > unique_results[result_id].get('similarity', 0):
                        unique_results[result_id] = result
            
            # 转换为列表并按相似度排序
            final_results = sorted(unique_results.values(), key=lambda x: x.get('similarity', 0), reverse=True)
            
            # 过滤掉相似度低于阈值的结果
            final_results = [r for r in final_results if r.get('similarity', 0) >= min_similarity]
            
            # 限制返回数量
            final_results = final_results[:top_k]
            
            logger.info(f"搜索完成，返回 {len(final_results)} 条结果")
            
            # 如果没有结果，尝试返回默认结果
            if not final_results:
                logger.info(f"所有搜索方法都没有返回结果，返回默认结果")
                # 获取所有法律类型的结果
                default_results = self.search_by_metadata({}, limit=top_k)
                for result in default_results:
                    result['similarity'] = 0.5
                    result['distance'] = 1.0
                    result['search_type'] = 'default'
                return default_results[:top_k]
            
            return final_results

        except Exception as e:
            logger.error(f"搜索失败: {e}")
            # 发生异常时，尝试元数据搜索作为最后的备选
            try:
                logger.debug(f"尝试元数据搜索作为最后备选: {query}")
                metadata_results = self.search_by_metadata({}, limit=top_k)
                # 为元数据搜索结果添加默认相似度
                for result in metadata_results:
                    result['similarity'] = 0.5
                    result['distance'] = 1.0
                    result['search_type'] = 'fallback'
                return metadata_results[:top_k]
            except Exception as fallback_error:
                logger.error(f"元数据搜索也失败: {fallback_error}")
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
            # 构建where条件 - ChromaDB 需要使用 $and 操作符来组合多个条件
            where_conditions = None
            
            if filters:
                conditions = []
                for key, value in filters.items():
                    if value:  # 只添加非空值
                        conditions.append({key: value})
                
                if len(conditions) == 1:
                    # 单个条件
                    where_conditions = conditions[0]
                elif len(conditions) > 1:
                    # 多个条件使用 $and
                    where_conditions = {"$and": conditions}
            
            # 执行查询
            # 如果没有筛选条件，不传递where参数，这样会返回所有文档
            if where_conditions:
                results = self.collection.get(
                    where=where_conditions,
                    limit=limit,
                    include=['documents', 'metadatas']
                )
            else:
                # 没有筛选条件，获取所有文档
                results = self.collection.get(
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