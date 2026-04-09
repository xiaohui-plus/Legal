#!/usr/bin/env python3
"""
从laws_raw_docs构建向量数据库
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


def skip_table_of_contents(lines):
    """跳过文档开头的目录部分，返回正文开始的行号"""
    in_toc = False
    toc_end_index = 0
    consecutive_non_toc = 0
    
    for i, line in enumerate(lines):
        line = line.strip()
        
        if not line:
            continue
        
        # 检测目录开始
        if re.match(r'^目\s*录$', line):
            in_toc = True
            continue
        
        # 如果在目录中
        if in_toc or i < 50:  # 前50行可能是目录
            if is_table_of_contents_line(line):
                toc_end_index = i
                consecutive_non_toc = 0
            else:
                # 检测是否是实际法条（有完整内容）
                if re.match(r'^\s*第[零一二三四五六七八九十百千壹贰叁肆伍陆柒捌玖拾佰仟\d]+条', line):
                    # 如果这一行很长（超过20字），可能是真正的法条
                    if len(line) > 20:
                        consecutive_non_toc += 1
                        if consecutive_non_toc >= 2:  # 连续2条真实法条，说明目录结束
                            return max(0, toc_end_index)
                else:
                    consecutive_non_toc += 1
                    if consecutive_non_toc >= 3:  # 连续3行非目录内容
                        return max(0, toc_end_index)
    
    return 0  # 没有检测到目录


def parse_law_structure(law_title, full_text):
    """解析法律文本结构"""
    lines = full_text.split('\n')
    
    # 跳过目录部分
    start_index = skip_table_of_contents(lines)
    if start_index > 0:
        logger.info(f"  跳过目录部分（前{start_index}行）")
        lines = lines[start_index:]
    
    chunks = []
    
    # 状态变量
    current_part = ""
    current_chapter = ""
    current_section = ""
    current_article_num = ""
    current_article_content = []
    
    # 法条匹配正则
    article_pattern = re.compile(
        r"^\s*(第[零一二三四五六七八九十百千壹贰叁肆伍陆柒捌玖拾佰仟\d]+条(?:之[一二三四五六七八九十\d]+)?)"
    )
    
    def save_current_article():
        """保存当前法条"""
        nonlocal current_article_num, current_article_content
        
        if current_article_num and current_article_content:
            body = "".join(current_article_content)
            body = re.sub(r'\s+', ' ', body).strip()
            
            # 构建上下文文本
            context_str = f"《{law_title}》"
            if current_part: context_str += f" {current_part}"
            if current_chapter: context_str += f" {current_chapter}"
            if current_section: context_str += f" {current_section}"
            
            full_content_for_rag = f"{context_str} {current_article_num} {body}"
            
            chunk = {
                "law_name": law_title,
                "part": current_part,
                "chapter": current_chapter,
                "section": current_section,
                "article_id": current_article_num,
                "content": full_content_for_rag,
                "pure_text": f"{current_article_num} {body}"
            }
            chunks.append(chunk)
        
        current_article_num = ""
        current_article_content = []
    
    # 逐行扫描
    for line in lines:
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
    
    logger.info(f"找到 {len(files)} 个法律文档")
    
    total_chunks = 0
    seen_contents = set()
    duplicate_count = 0
    
    try:
        # 确保输出目录存在
        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f_out:
            for file_path in tqdm(files, desc="处理进度"):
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
        from api_client import get_zhipu_client
        
        # 配置
        DB_PATH = Path(get_config('database.vector_db.path', './legal_vector_db'))
        COLLECTION_NAME = get_config('database.vector_db.collection_name', 'legal_knowledge')
        BATCH_SIZE = get_config('database.vector_db.batch_size', 3)
        EMBEDDING_DIM = get_config('database.vector_db.embedding_dimension', 1024)
        
        # 定义智谱Embedding函数
        class ZhipuEmbeddingFunction(EmbeddingFunction):
            def __init__(self):
                self.client = get_zhipu_client()
            
            def __call__(self, input: Documents) -> Embeddings:
                embeddings = []
                for text in input:
                    try:
                        embedding = self.client.create_embedding(text)
                        embeddings.append(embedding)
                    except Exception as e:
                        logger.warning(f"向量化出错: {e}")
                        embeddings.append([0.0] * EMBEDDING_DIM)
                return embeddings
        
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
        collection = chroma_client.create_collection(
            name=COLLECTION_NAME,
            embedding_function=ZhipuEmbeddingFunction()
        )
        
        logger.info(f"ChromaDB初始化成功，集合名称: {COLLECTION_NAME}")
        
        # 批量写入
        total_steps = len(ids)
        logger.info(f"开始向量化并写入数据库 (共 {total_steps} 条，批次大小: {BATCH_SIZE})")
        logger.info("⚠️  这可能需要较长时间，请耐心等待...")
        
        success_count = 0
        error_count = 0
        
        import time
        
        for i in tqdm(range(0, total_steps, BATCH_SIZE), desc="向量化进度"):
            end = min(i + BATCH_SIZE, total_steps)
            
            batch_ids = ids[i:end]
            batch_docs = documents[i:end]
            batch_meta = metadatas[i:end]
            
            try:
                collection.add(
                    ids=batch_ids,
                    documents=batch_docs,
                    metadatas=batch_meta
                )
                success_count += len(batch_ids)
                # 添加延迟，避免API频率限制
                time.sleep(2)  # 每批次暂停2秒
            except Exception as e:
                logger.error(f"批次写入失败 ({i}-{end}): {e}")
                error_count += len(batch_ids)
                # 出错后增加延迟
                time.sleep(5)
        
        logger.info("=" * 70)
        logger.info(f"✅ 向量数据库构建完成")
        logger.info(f"  - 成功: {success_count} 条")
        logger.info(f"  - 失败: {error_count} 条")
        logger.info(f"  - 数据库总量: {collection.count()}")
        logger.info(f"  - 数据库路径: {DB_PATH.absolute()}")
        logger.info("=" * 70)
        
        return True
        
    except Exception as e:
        logger.error(f"构建向量数据库失败: {e}", exc_info=True)
        return False


def main():
    """主函数"""
    print("=" * 70)
    print("法律文档向量数据库构建工具")
    print("=" * 70)
    print(f"输入目录: {INPUT_DIR}")
    print(f"中间文件: {OUTPUT_FILE}")
    print(f"向量数据库: {get_config('database.vector_db.path', './legal_vector_db')}")
    print("=" * 70)
    
    # 步骤1: 处理TXT为JSONL
    if not process_laws_to_jsonl():
        logger.error("❌ 步骤1失败，程序终止")
        return
    
    # 步骤2: 构建向量数据库
    if not build_vector_database():
        logger.error("❌ 步骤2失败，程序终止")
        return
    
    print("\n" + "=" * 70)
    print("✅ 全部完成！向量数据库已准备就绪")
    print("=" * 70)
    print("\n💡 下一步:")
    print("  1. 启动后端服务: python start_server_8001.bat")
    print("  2. 测试向量搜索: python scripts/chroma_search_service.py")
    print("  3. 检查数据库: python scripts/inspect_chroma_db.py")
    print("=" * 70)


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
    except Exception as e:
        logger.error(f"程序异常: {e}", exc_info=True)
