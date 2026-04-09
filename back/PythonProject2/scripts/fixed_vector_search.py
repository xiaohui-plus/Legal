"""
修正版向量搜索服务
基于ChromaDB的SQLite数据库进行搜索
"""

import sqlite3
import json
from pathlib import Path
from typing import List, Dict, Any
from logger import get_logger
from config_loader import get_config

logger = get_logger(__name__)


class FixedVectorSearch:
    """修正版向量搜索服务"""
    
    def __init__(self):
        self.db_path = Path(get_config('database.vector_db.path', './legal_vector_db'))
        self.sqlite_path = self.db_path / "chroma.sqlite3"
        self.check_database()
    
    def check_database(self):
        """检查数据库是否存在"""
        if not self.sqlite_path.exists():
            logger.error(f"ChromaDB SQLite文件不存在: {self.sqlite_path}")
            return False
        
        try:
            conn = sqlite3.connect(str(self.sqlite_path))
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM embedding_metadata WHERE key = 'chroma:document'")
            count = cursor.fetchone()[0]
            conn.close()
            
            logger.info(f"✅ ChromaDB数据库连接成功，文档数量: {count}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 数据库连接失败: {e}")
            return False
    
    def search_by_keyword(self, keyword: str, limit: int = 10) -> List[Dict[str, Any]]:
        """基于关键词的文本搜索"""
        try:
            conn = sqlite3.connect(str(self.sqlite_path))
            cursor = conn.cursor()
            
            # 查询包含关键词的文档
            cursor.execute("""
                SELECT string_value
                FROM embedding_metadata 
                WHERE key = 'chroma:document' AND string_value LIKE ?
                LIMIT ?
            """, (f'%{keyword}%', limit))
            
            documents = []
            for i, row in enumerate(cursor.fetchall()):
                document_content = row[0]
                
                # 提取条文号（如果存在）
                article_id = ""
                if "第" in document_content and "条" in document_content:
                    try:
                        start = document_content.find("第")
                        end = document_content.find("条", start) + 1
                        if start != -1 and end != -1:
                            article_id = document_content[start:end]
                    except:
                        pass
                
                documents.append({
                    'id': f"search_{i}",
                    'content': document_content,
                    'pure_text': document_content,
                    'metadata': {
                        'law_name': '中华人民共和国民法典',
                        'article_id': article_id,
                        'chapter': '',
                        'part': '',
                        'section': ''
                    },
                    'match_type': 'keyword'
                })
            
            conn.close()
            
            logger.info(f"✅ 关键词搜索完成，返回 {len(documents)} 条结果")
            return documents
            
        except Exception as e:
            logger.error(f"❌ 关键词搜索失败: {e}")
            return []
    
    def get_all_documents(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取所有文档（用于测试）"""
        try:
            conn = sqlite3.connect(str(self.sqlite_path))
            cursor = conn.cursor()
            
            # 获取所有文档内容
            cursor.execute("""
                SELECT string_value FROM embedding_metadata 
                WHERE key = 'chroma:document'
                LIMIT ?
            """, (limit,))
            
            documents = []
            for i, row in enumerate(cursor.fetchall()):
                document_content = row[0]
                
                # 提取条文号
                article_id = ""
                if "第" in document_content and "条" in document_content:
                    try:
                        start = document_content.find("第")
                        end = document_content.find("条", start) + 1
                        if start != -1 and end != -1:
                            article_id = document_content[start:end]
                    except:
                        pass
                
                documents.append({
                    'id': f"doc_{i}",
                    'content': document_content,
                    'pure_text': document_content,
                    'metadata': {
                        'law_name': '中华人民共和国民法典',
                        'article_id': article_id,
                        'chapter': '',
                        'part': '',
                        'section': ''
                    }
                })
            
            conn.close()
            
            logger.info(f"✅ 获取文档成功，返回 {len(documents)} 条")
            return documents
            
        except Exception as e:
            logger.error(f"❌ 获取文档失败: {e}")
            return []
    
    def get_database_info(self) -> Dict[str, Any]:
        """获取数据库信息"""
        try:
            conn = sqlite3.connect(str(self.sqlite_path))
            cursor = conn.cursor()
            
            # 获取文档数量
            cursor.execute("SELECT COUNT(*) FROM embedding_metadata WHERE key = 'chroma:document'")
            doc_count = cursor.fetchone()[0]
            
            # 获取总记录数
            cursor.execute("SELECT COUNT(*) FROM embedding_metadata")
            total_count = cursor.fetchone()[0]
            
            conn.close()
            
            return {
                "database_type": "ChromaDB (SQLite)",
                "database_path": str(self.sqlite_path),
                "document_count": doc_count,
                "total_records": total_count,
                "database_connected": True
            }
            
        except Exception as e:
            logger.error(f"获取数据库信息失败: {e}")
            return {"error": str(e)}


# 全局实例
_search_service = None


def get_search_service() -> FixedVectorSearch:
    """获取搜索服务实例"""
    global _search_service
    if _search_service is None:
        _search_service = FixedVectorSearch()
    return _search_service


if __name__ == "__main__":
    # 测试搜索服务
    print("🔧 测试修正版向量搜索服务...")
    
    service = FixedVectorSearch()
    
    # 获取数据库信息
    info = service.get_database_info()
    print(f"\n📊 数据库信息:")
    for key, value in info.items():
        print(f"  {key}: {value}")
    
    # 测试关键词搜索
    test_keyword = "民事权利能力"
    results = service.search_by_keyword(test_keyword, limit=5)
    
    print(f"\n🔍 关键词搜索: {test_keyword}")
    print(f"📊 搜索结果: {len(results)} 条")
    
    for i, result in enumerate(results, 1):
        print(f"\n{i}. ID: {result['id']}")
        print(f"   条文: {result['pure_text'][:100]}...")
        print(f"   条文号: {result['metadata'].get('article_id', '')}")
    
    # 测试获取文档
    print(f"\n📄 获取前5条文档...")
    docs = service.get_all_documents(limit=5)
    print(f"📊 文档数量: {len(docs)}")
    
    for i, doc in enumerate(docs, 1):
        print(f"\n{i}. ID: {doc['id']}")
        print(f"   条文: {doc['pure_text'][:80]}...")
        print(f"   条文号: {doc['metadata'].get('article_id', '')}")
    
    print("\n✅ 修正版向量搜索服务测试完成")