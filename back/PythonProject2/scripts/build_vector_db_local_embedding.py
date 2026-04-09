#!/usr/bin/env python3
"""
从laws_raw_docs构建向量数据库（使用本地Embedding模型）
完整流程：TXT -> JSONL -> ChromaDB向量数据库
"""

import os
import sys
import json
import re
from pathlib import Path
from tqdm import tqdm

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from config_loader import get_config
from logger import get_logger

logger = get_logger(__name__)

# 配置 - 使用相对路径
INPUT_DIR = Path(get_config('paths.laws_raw_docs', 'laws_raw_docs'))
OUTPUT_FILE = Path(get_config('paths.laws_knowledge_base', 'laws_knowledge_base.jsonl'))

# 重要法律列表（只处理这些法律）
IMPORTANT_LAWS = [
    '中华人民共和国民法典',
    '中华人民共和国刑法',
    '中华人民共和国劳动合同法',
    '中华人民共和国刑事诉讼法',
    '中华人民共和国民事诉讼法',
    '中华人民共和国劳动法',
    '中华人民共和国消费者权益保护法',
    '中华人民共和国食品安全法',
    '中华人民共和国环境保护法',
    '中华人民共和国行政诉讼法'
]


def read_file_content(file_path):
    """读取文件内容"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        try:
            with open(file_path, 'r', encoding='gbk') as f:
                return f.read()
        except Exception as e:
            logger.error(f"无法读取文件 {file_path}: {e}")
            return None
    except Exception as e:
        logger.error(f"读取错误 {file_path}: {e}")
        return None


def clean_text(text):
    """数据清洗"""
    if not text:
        return text
    
    # 修正常见OCR错误
    ocr_fixes = {
        '笫': '第',
        '條': '条',
        '編': '编',
        '節': '节',
        '○': '〇',
    }
    for wrong, correct in ocr_fixes.items():
        text = text.replace(wrong, correct)
    
    # 去除多余空白
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n\s*\n', '\n', text)
    
    return text


def is_header(line):
    """判断是否是编、章、节标题"""
    clean_str = re.sub(r'\s+', '', line)
    
    if re.match(r"^第[零一二三四五六七八九十百千壹贰叁肆伍陆柒捌玖拾佰仟\d]+编", clean_str):
        return 'part', line.strip()
    
    if re.match(r"^第[零一二三四五六七八九十百千壹贰叁肆伍陆柒捌玖拾佰仟\d]+章", clean_str):
        return 'chapter', line.strip()
    if re.match(r"^(总则|附则|附录)", clean_str):
        return 'chapter', line.strip()
    
    if re.match(r"^第[零一二三四五六七八九十百千壹贰叁肆伍陆柒捌玖拾佰仟\d]+节", clean_str):
        return 'section', line.strip()
    
    return None, None


def is_table_of_contents_line(line):
    """判断是否是目录行"""
    clean_line = line.strip()
    
    # 常见目录特征
    toc_patterns = [
        r'^目\s*录$',  # "目录"
        r'^第[一二三四五六七八九十百千\d]+编\s+.{1,20}$',  # "第一编 总则"（目录格式，较短）
        r'^第[一二三四五六七八九十百千\d]+章\s+.{1,20}$',  # "第一章 基本原则"（目录格式）
        r'^第[一二三四五六七八九十百千\d]+节\s+.{1,20}$',  # "第一节 一般规定"（目录格式）
        r'^\s*第[一二三四五六七八九十百千\d]+条\s+.{1,20}$',  # "第一条 立法目的"（目录格式，较短）
        r'^[\d\s\.]+$',  # 纯数字和点（页码）
        r'^\d+$',  # 纯数字（页码）
    ]
    
    for pattern in toc_patterns:
        if re.match(pattern, clean_line):
            return True
    
    return False


def parse_law_structure(law_name, text):
    """解析法律文档结构"""
    lines = text.split('\n')
    chunks = []
    
    current_article_num = ""
    current_article_content = []
    current_part = ""
    current_chapter = ""
    current_section = ""
    
    # 跳过目录部分
    skip_lines = 0
    for i, line in enumerate(lines):
        if is_table_of_contents_line(line):
            skip_lines = i + 1
        else:
            break
    
    if skip_lines > 0:
        logger.info(f"  跳过目录部分（前{skip_lines}行）")
    
    # 解析法条
    article_pattern = re.compile(r'^\s*第([一二三四五六七八九十百千壹贰叁肆伍陆柒捌玖拾佰仟\d]+(?:之一|之二|之三|之一百零一|之一百零二)?)(?=[条|款|项|目])')
    
    def save_current_article():
        nonlocal current_article_num, current_article_content
        if current_article_num and current_article_content:
            content = ' '.join(current_article_content).strip()
            if content:
                chunk = {
                    'law_name': law_name,
                    'article_id': current_article_num + '条',
                    'chapter': current_chapter,
                    'part': current_part,
                    'section': current_section,
                    'content': content,
                    'pure_text': content
                }
                chunks.append(chunk)
        current_article_num = ""
        current_article_content = []
    
    for line in lines[skip_lines:]:
        line = line.strip()
        if not line:
            continue
        
        # 检测结构标题
        h_type, h_text = is_header(line)
        if h_type:
            save_current_article()
            
            if h_type == 'part':
                current_part = h_text
                current_chapter = ""
                current_section = ""
            elif h_type == 'chapter':
                current_chapter = h_text
                current_section = ""
            elif h_type == 'section':
                current_section = h_text
            continue
        
        # 检测新法条
        match = article_pattern.match(line)
        if match:
            save_current_article()
            current_article_num = match.group(1)
            content_rest = line[len(current_article_num):].strip()
            if content_rest:
                current_article_content.append(content_rest)
        else:
            if current_article_num:
                current_article_content.append(line)
    
    # 保存最后一条
    save_current_article()
    
    return chunks


def process_laws_to_jsonl():
    """处理法律文档为JSONL格式"""
    logger.info("=" * 70)
    logger.info("步骤1: 处理法律文档为JSONL格式")
    logger.info("=" * 70)
    
    if not INPUT_DIR.exists():
        logger.error(f"输入目录不存在: {INPUT_DIR}")
        return False
    
    files = list(INPUT_DIR.glob('*.txt'))
    
    if not files:
        logger.error(f"未找到TXT文件: {INPUT_DIR}")
        return False
    
    # 过滤只处理重要法律
    important_files = []
    for file_path in files:
        law_title = file_path.stem
        if any(important_law in law_title for important_law in IMPORTANT_LAWS):
            important_files.append(file_path)
    
    logger.info(f"找到 {len(important_files)} 部重要法律文档")
    logger.info(f"处理法律: {[f.stem for f in important_files]}")
    
    total_chunks = 0
    seen_contents = set()
    duplicate_count = 0
    
    try:
        # 确保输出目录存在
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f_out:
            for file_path in tqdm(important_files, desc="处理进度"):
                law_title = file_path.stem
                
                # 读取文件
                text = read_file_content(file_path)
                if not text:
                    logger.warning(f"跳过文件: {file_path.name}")
                    continue
                
                # 清洗文本
                text = clean_text(text)
                
                # 解析结构
                chunks = parse_law_structure(law_title, text)
                
                # 去重并写入
                for chunk in chunks:
                    content_hash = chunk['content']
                    
                    if content_hash in seen_contents:
                        duplicate_count += 1
                        continue
                    
                    seen_contents.add(content_hash)
                    f_out.write(json.dumps(chunk, ensure_ascii=False) + '\n')
                    total_chunks += 1
        
        logger.info("=" * 70)
        logger.info(f"✅ JSONL文件生成完成")
        logger.info(f"  - 生成数据: {total_chunks} 条")
        logger.info(f"  - 去除重复: {duplicate_count} 条")
        logger.info(f"  - 输出文件: {OUTPUT_FILE}")
        logger.info("=" * 70)
        
        return True
        
    except Exception as e:
        logger.error(f"处理失败: {e}", exc_info=True)
        return False


def build_vector_database():
    """构建向量数据库"""
    logger.info("\n" + "=" * 70)
    logger.info("步骤2: 构建ChromaDB向量数据库")
    logger.info("=" * 70)
    
    try:
        # 导入必要的模块
        import chromadb
        from chromadb import Documents, EmbeddingFunction, Embeddings
        
        # 尝试导入本地embedding模型
        try:
            from sentence_transformers import SentenceTransformer
            logger.info("✅ 本地SentenceTransformer模型可用")
            local_embedding = True
        except ImportError:
            logger.warning("❌ 本地SentenceTransformer模型不可用，使用ChromaDB默认模型")
            local_embedding = False
        
        # 配置
        DB_PATH = Path(get_config('database.vector_db.path', './legal_vector_db'))
        COLLECTION_NAME = get_config('database.vector_db.collection_name', 'legal_knowledge')
        BATCH_SIZE = 32  # 本地模型可以使用更大的批次
        EMBEDDING_DIM = 768 if local_embedding else 1024
        
        # 定义本地Embedding函数
        class LocalEmbeddingFunction(EmbeddingFunction):
            def __init__(self):
                if local_embedding:
                    # 使用中文BERT模型
                    self.model = SentenceTransformer('paraphrase-multilingual-MiniLM-L12-v2')
                    logger.info("✅ 本地Embedding模型初始化成功")
                else:
                    self.model = None
            
            def __call__(self, input: Documents) -> Embeddings:
                if local_embedding:
                    try:
                        # 使用本地模型生成embedding
                        embeddings = self.model.encode(input).tolist()
                        return embeddings
                    except Exception as e:
                        logger.warning(f"本地向量化出错: {e}")
                        # 生成随机向量作为 fallback
                        return [[0.0] * EMBEDDING_DIM for _ in input]
                else:
                    # 没有本地模型，使用空向量
                    return [[0.0] * EMBEDDING_DIM for _ in input]
        
        # 读取JSONL数据
        logger.info(f"读取JSONL文件: {OUTPUT_FILE}")
        raw_data = []
        with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line:
                    raw_data.append(json.loads(line))
        
        logger.info(f"加载了 {len(raw_data)} 条数据")
        
        # 准备数据
        ids = []
        documents = []
        metadatas = []
        
        for index, item in enumerate(raw_data):
            ids.append(f"law_{index}")
            documents.append(item['content'])
            metadatas.append({
                "source": item.get('law_name', '未知法规'),
                "article": item.get('article_id', ''),
                "chapter": item.get('chapter', ''),
                "part": item.get('part', ''),
                "section": item.get('section', ''),
                "text_content": item.get('pure_text', item.get('content', ''))
            })
        
        # 初始化ChromaDB
        logger.info("初始化ChromaDB...")
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        
        chroma_client = chromadb.PersistentClient(path=str(DB_PATH))
        
        # 删除旧集合（如果存在）
        try:
            chroma_client.delete_collection(name=COLLECTION_NAME)
            logger.info("已删除旧的向量数据库")
        except:
            pass
        
        # 创建新集合
        if local_embedding:
            collection = chroma_client.create_collection(
                name=COLLECTION_NAME,
                embedding_function=LocalEmbeddingFunction()
            )
        else:
            # 使用ChromaDB默认的embedding
            collection = chroma_client.create_collection(
                name=COLLECTION_NAME
            )
        
        logger.info(f"ChromaDB初始化成功，集合名称: {COLLECTION_NAME}")
        
        # 批量写入
        total_steps = len(ids)
        logger.info(f"开始向量化并写入数据库 (共 {total_steps} 条，批次大小: {BATCH_SIZE})")
        logger.info("⚠️  这可能需要几分钟时间，请耐心等待...")
        
        success_count = 0
        error_count = 0
        
        # 分批处理
        for i in range(0, len(ids), BATCH_SIZE):
            batch_ids = ids[i:i+BATCH_SIZE]
            batch_docs = documents[i:i+BATCH_SIZE]
            batch_metas = metadatas[i:i+BATCH_SIZE]
            
            try:
                collection.add(
                    ids=batch_ids,
                    documents=batch_docs,
                    metadatas=batch_metas
                )
                success_count += len(batch_ids)
                
                # 显示进度
                progress = int((i + len(batch_ids)) / total_steps * 100)
                print(f"向量化进度: {progress:3d}% | {i + len(batch_ids)}/{total_steps} | 成功: {success_count} | 失败: {error_count}", end="\r")
                
            except Exception as e:
                logger.warning(f"批次处理失败: {e}")
                error_count += len(batch_ids)
                # 遇到错误也继续处理
                continue
        
        print()  # 换行
        
        logger.info("=" * 70)
        logger.info(f"✅ 向量数据库构建完成")
        logger.info(f"  - 成功: {success_count} 条")
        logger.info(f"  - 失败: {error_count} 条")
        logger.info(f"  - 数据库位置: {DB_PATH}")
        logger.info(f"  - 使用模型: {'本地SentenceTransformer' if local_embedding else 'ChromaDB默认'}")
        logger.info("=" * 70)
        
        return True
        
    except Exception as e:
        logger.error(f"构建向量数据库失败: {e}", exc_info=True)
        return False


def main():
    """主函数"""
    logger.info("=" * 70)
    logger.info("法律文档向量数据库构建工具（本地Embedding版）")
    logger.info("=" * 70)
    logger.info(f"输入目录: {INPUT_DIR}")
    logger.info(f"中间文件: {OUTPUT_FILE}")
    logger.info(f"重要法律: {len(IMPORTANT_LAWS)} 部")
    logger.info("=" * 70)
    
    # 步骤1: 处理法律文档为JSONL格式
    if not process_laws_to_jsonl():
        logger.error("步骤1失败，退出")
        return 1
    
    # 步骤2: 构建向量数据库
    if not build_vector_database():
        logger.error("步骤2失败，退出")
        return 1
    
    logger.info("\n" + "=" * 70)
    logger.info("🎉 构建完成！")
    logger.info("法律查询功能现在应该可以正常使用了。")
    logger.info("=" * 70)
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
