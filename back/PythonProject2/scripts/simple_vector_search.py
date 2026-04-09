"""
简化向量搜索服务
直接读取ChromaDB的SQLite数据库进行搜索
"""

import sqlite3
import json
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Optional
from logger import get_logger
from api_client import get_zhipu_client
from config_loader import get_config

logger = get_logger(__name__)


class SimpleVectorSearch:
    """简化向量搜索服务"""
    
    def __init__(self):
        self.db_path = Path(get_config('database.vector_db.path', './legal_vector_db'))
        self.sqlite_path = self.db_path / "chroma.sqlite3"
        self.api_client = None
        self.check_database()
    
    def check_database(self):
        """检查数据库是否存在"""
        if not self.sqlite_path.exists():
            logger.error(f"ChromaDB SQLite文件不存在: {self.sqlite_path}")
            return False
        
        try:
            # 测试连接
            conn = sqlite3.connect(str(self.sqlite_path))
            cursor = conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = cursor.fetchall()
            conn.close()
            
            logger.info(f"✅ ChromaDB数据库连接成功")
            logger.info(f"  数据库路径: {self.sqlite_path}")
            logger.info(f"  表数量: {len(tables)}")
            return True
            
        except Exception as e:
            logger.error(f"❌ 数据库连接失败: {e}")
            return False
    
    def get_api_client(self):
        """获取API客户端"""
        if self.api_client is None:
            self.api_client = get_zhipu_client()
        return self.api_client
    
    def get_all_documents(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取所有文档（用于测试）"""
        try:
            conn = sqlite3.connect(str(self.sqlite_path))
            cursor = conn.cursor()
            
            # 查询文档数据
            cursor.execute("""
                SELECT id, document, metadata 
                FROM embeddings 
                LIMIT ?
            """, (limit,))
            
            results = cursor.fetchall()
            conn.close()
            
            documents = []
            for row in results:
                doc_id, document, metadata_json = row
                
                try:
                    metadata = json.loads(metadata_json) if metadata_json else {}
                except:
                    metadata = {}
                
                documents.append({
                    'id': doc_id,
                    'content': document,
                    'pure_text': metadata.get('text_content', document),
                    'metadata': {
                        'law_name': metadata.get('source', ''),
                        'article_id': metadata.get('article', ''),
                        'chapter': metadata.get('chapter', ''),
                        'part': metadata.get('part', ''),
                        'section': metadata.get('section', '')
                    }
                })
            
            logger.info(f"✅ 获取文档成功，返回 {len(documents)} 条")
            return documents
            
        except Exception as e:
            logger.error(f"❌ 获取文档失败: {e}")
            return []
    
    def search_by_keyword(self, keyword: str, limit: int = 10) -> List[Dict[str, Any]]:
        """基于关键词的文本搜索"""
        try:
            conn = sqlite3.connect(str(self.sqlite_path))
            cursor = conn.cursor()
            
            # 使用LIKE进行文本搜索
            cursor.execute("""
                SELECT id, document, metadata 
                FROM embeddings 
                WHERE document LIKE ? OR metadata LIKE ?
                LIMIT ?
            """, (f'%{keyword}%', f'%{keyword}%', limit))
            
            results = cursor.fetchall()
            conn.close()
            
            documents = []
            for row in results:
                doc_id, document, metadata_json = row
                
                try:
                    metadata = json.loads(metadata_json) if metadata_json else {}
                except:
                    metadata = {}
                
                documents.append({
                    'id': doc_id,
                    'content': document,
                    'pure_text': metadata.get('text_content', document),
                    'metadata': {
                        'law_name': metadata.get('source', ''),
                        'article_id': metadata.get('article', ''),
                        'chapter': metadata.get('chapter', ''),
                        'part': metadata.get('part', ''),
                        'section': metadata.get('section', '')
                    },
                    'match_type': 'keyword'
                })
            
            logger.info(f"✅ 关键词搜索完成，返回 {len(documents)} 条结果")
            return documents
            
        except Exception as e:
            logger.error(f"❌ 关键词搜索失败: {e}")
            return []
    
    def get_database_info(self) -> Dict[str, Any]:
        """获取数据库信息"""
        try:
            conn = sqlite3.connect(str(self.sqlite_path))
            cursor = conn.cursor()
            
            # 获取记录数量
            cursor.execute("SELECT COUNT(*) FROM embeddings")
            count = cursor.fetchone()[0]
            
            # 获取表信息
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
            tables = [row[0] for row in cursor.fetchall()]
            
            conn.close()
            
            return {
                "database_type": "ChromaDB (SQLite)",
                "database_path": str(self.sqlite_path),
                "total_records": count,
                "tables": tables,
                "database_connected": True
            }
            
        except Exception as e:
            logger.error(f"获取数据库信息失败: {e}")
            return {"error": str(e)}


# 全局实例
_search_service = None


def get_search_service() -> SimpleVectorSearch:
    """获取搜索服务实例"""
    global _search_service
    if _search_service is None:
        _search_service = SimpleVectorSearch()
    return _search_service


if __name__ == "__main__":
    # 测试搜索服务
    print("🔧 测试简化向量搜索服务...")
    
    service = SimpleVectorSearch()
    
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
        print(f"   法律: {result['metadata'].get('law_name', '')}")
        print(f"   章节: {result['metadata'].get('chapter', '')}")
    
    # 测试获取文档
    print(f"\n📄 获取前5条文档...")
    docs = service.get_all_documents(limit=5)
    print(f"📊 文档数量: {len(docs)}")
    
    for i, doc in enumerate(docs, 1):
        print(f"\n{i}. ID: {doc['id']}")
        print(f"   条文: {doc['pure_text'][:50]}...")
    
    print("\n✅ 简化向量搜索服务测试完成")