import os
import json
import argparse
import chromadb
from chromadb import Documents, EmbeddingFunction, Embeddings
from pathlib import Path
from tqdm import tqdm

from config_loader import get_config
from logger import get_logger
from api_client import get_zhipu_client
from db_version_manager import DBVersionManager

# 初始化日志和客户端
logger = get_logger(__name__)
client = get_zhipu_client()

# ---------------- 配置区域 ----------------
DB_PATH = Path(get_config('database.vector_db.path', './legal_vector_db'))
COLLECTION_NAME = get_config('database.vector_db.collection_name', 'legal_knowledge')
DATA_FILE_PATH = Path(get_config('paths.laws_knowledge_base', 'laws_knowledge_base.jsonl'))
BATCH_SIZE = get_config('database.vector_db.batch_size', 10)
EMBEDDING_DIM = get_config('database.vector_db.embedding_dimension', 1024)


# --- 定义智谱 Embedding 函数 ---
class ZhipuEmbeddingFunction(EmbeddingFunction):
    """智谱AI向量化函数（使用统一API客户端）"""
    
    def __call__(self, input: Documents) -> Embeddings:
        embeddings = []
        
        for text in input:
            try:
                embedding = client.create_embedding(text)
                embeddings.append(embedding)
            except Exception as e:
                logger.warning(f"向量化出错: {e} | 文本片段: {text[:20]}...")
                # 出错时填充一个全0向量，防止程序崩溃
                embeddings.append([0.0] * EMBEDDING_DIM)
        
        return embeddings


def load_jsonl_data(file_path: Path) -> list:
    """
    读取JSONL文件
    
    Args:
        file_path: JSONL文件路径
        
    Returns:
        list: 数据列表
    """
    logger.info(f"正在读取文件: {file_path} ...")
    
    raw_data = []
    
    if not file_path.exists():
        logger.error(f"找不到文件 {file_path}，请确保文件存在。")
        return raw_data
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if line:
                    try:
                        raw_data.append(json.loads(line))
                    except json.JSONDecodeError as e:
                        logger.warning(f"第 {line_num} 行格式错误，跳过: {e}")
                        continue
        
        logger.info(f"成功加载数据，共 {len(raw_data)} 条切片。")
    except Exception as e:
        logger.error(f"读取文件失败: {e}", exc_info=True)
    
    return raw_data


def prepare_data(raw_data: list) -> tuple:
    """
    预处理数据
    
    Args:
        raw_data: 原始数据列表
        
    Returns:
        tuple: (ids, documents, metadatas)
    """
    logger.info("正在处理数据格式...")
    
    ids = []
    documents = []
    metadatas = []
    
    for index, item in enumerate(raw_data):
        # 构造唯一 ID
        ids.append(f"law_{index}")
        
        # 构造用于向量化的文本 (Document)
        documents.append(item['content'])
        
        # 构造元数据 (Metadata)
        metadatas.append({
            "source": item.get('law_name', '未知法规'),
            "article": item.get('article_id', ''),
            "chapter": item.get('chapter', ''),
            "part": item.get('part', ''),
            "section": item.get('section', ''),
            "text_content": item.get('pure_text', item.get('content', ''))
        })
    
    logger.info(f"数据预处理完成，共 {len(ids)} 条记录")
    return ids, documents, metadatas


def build_database(incremental=False, force=False):
    """
    构建向量数据库
    
    Args:
        incremental: 是否增量更新模式
        force: 是否强制重建（忽略版本管理）
    """
    logger.info("=" * 60)
    logger.info("向量数据库构建程序启动")
    logger.info(f"模式: {'增量更新' if incremental else '全量构建'}")
    logger.info("=" * 60)
    
    # 初始化版本管理器
    version_manager = None
    if incremental and not force:
        version_manager = DBVersionManager()
        logger.info("增量更新模式已启用")
    
    # 读取数据
    raw_data = load_jsonl_data(DATA_FILE_PATH)
    if not raw_data:
        logger.error("没有数据可处理")
        return
    
    # 检查是否需要处理
    if version_manager:
        # 检查数据文件是否有变化
        if not version_manager.is_file_modified(DATA_FILE_PATH):
            logger.info("数据文件未变化，无需更新")
            return
        logger.info("检测到数据文件变化，开始增量更新")
    
    # 预处理数据
    ids, documents, metadatas = prepare_data(raw_data)
    
    # 初始化 ChromaDB
    logger.info("正在初始化 ChromaDB...")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    
    chroma_client = chromadb.PersistentClient(path=str(DB_PATH))
    
    # 获取或创建集合
    collection = chroma_client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=ZhipuEmbeddingFunction()
    )
    
    logger.info(f"ChromaDB 初始化成功，集合名称: {COLLECTION_NAME}")
    logger.info(f"当前数据库记录数: {collection.count()}")
    
    # 如果是全量构建且数据库已有数据，先清空
    if not incremental and collection.count() > 0:
        logger.warning("全量构建模式：清空现有数据...")
        try:
            chroma_client.delete_collection(name=COLLECTION_NAME)
            collection = chroma_client.create_collection(
                name=COLLECTION_NAME,
                embedding_function=ZhipuEmbeddingFunction()
            )
            logger.info("数据库已清空")
        except Exception as e:
            logger.error(f"清空数据库失败: {e}")
    
    # 批量写入数据库
    total_steps = len(ids)
    logger.info(f"开始向量化并写入数据库 (共 {total_steps} 条，批次大小: {BATCH_SIZE})...")
    logger.info("请耐心等待，这可能需要一些时间...")
    
    success_count = 0
    error_count = 0
    
    for i in tqdm(range(0, total_steps, BATCH_SIZE), desc="写入进度"):
        end = min(i + BATCH_SIZE, total_steps)
        
        # 提取当前批次的数据
        batch_ids = ids[i:end]
        batch_docs = documents[i:end]
        batch_meta = metadatas[i:end]
        
        try:
            # 如果是增量模式，先尝试删除已存在的记录
            if incremental:
                try:
                    collection.delete(ids=batch_ids)
                except:
                    pass  # 忽略删除失败（可能记录不存在）
            
            collection.add(
                ids=batch_ids,
                documents=batch_docs,
                metadatas=batch_meta
            )
            success_count += len(batch_ids)
        except Exception as e:
            logger.error(f"批次写入失败 ({i}-{end}): {e}")
            error_count += len(batch_ids)
    
    # 更新版本管理
    if version_manager:
        version_manager.mark_file_processed(DATA_FILE_PATH)
        version_manager.save()
        logger.info("版本信息已更新")
    
    logger.info("=" * 60)
    logger.info(f"写入完成！")
    logger.info(f"成功: {success_count} 条")
    logger.info(f"失败: {error_count} 条")
    logger.info(f"数据库总数据量: {collection.count()}")
    logger.info(f"数据库路径: {DB_PATH.absolute()}")
    logger.info("=" * 60)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='向量数据库构建工具')
    parser.add_argument('--incremental', '-i', action='store_true',
                       help='增量更新模式（只处理变化的数据）')
    parser.add_argument('--force', '-f', action='store_true',
                       help='强制重建（忽略版本管理）')
    
    args = parser.parse_args()
    
    try:
        build_database(incremental=args.incremental, force=args.force)
    except KeyboardInterrupt:
        logger.info("用户中断程序")
    except Exception as e:
        logger.error(f"程序异常退出: {e}", exc_info=True)


if __name__ == "__main__":
    main()