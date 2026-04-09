import os
import re
import json
from tqdm import tqdm
from pathlib import Path

from config_loader import get_config
from logger import get_logger, log_function_call

# 初始化日志
logger = get_logger(__name__)

# === ⚙️ 配置区域 ===
INPUT_DIR = Path(get_config('paths.laws_raw_docs', 'laws_raw_docs'))
OUTPUT_FILE = Path(get_config('paths.laws_knowledge_base', 'laws_knowledge_base.jsonl'))


@log_function_call
def read_file_content(file_path):
    """
    读取文件内容，自动处理 UTF-8 和 GBK 编码问题
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return f.read()
    except UnicodeDecodeError:
        try:
            # 如果不是UTF-8，尝试用GBK读取（Windows常用于中文）
            logger.warning(f"文件 {file_path} 不是UTF-8编码，尝试GBK编码")
            with open(file_path, 'r', encoding='gbk') as f:
                return f.read()
        except Exception as e:
            logger.error(f"无法读取文件 {file_path}: {e}")
            return None
    except Exception as e:
        logger.error(f"读取错误 {file_path}: {e}")
        return None


def clean_text(text):
    """
    数据清洗功能
    
    功能：
    - 修正常见OCR错误
    - 统一标点符号
    - 去除多余空白
    - 统一日期格式
    """
    if not text:
        return text
    
    # 1. 修正常见OCR错误
    ocr_fixes = {
        '笫': '第',  # 常见OCR错误
        '條': '条',
        '編': '编',
        '節': '节',
        '章': '章',
        '○': '〇',  # 统一零的写法
    }
    for wrong, correct in ocr_fixes.items():
        text = text.replace(wrong, correct)
    
    # 2. 统一标点符号（全角转半角，除了特定符号）
    punctuation_map = {
        '，': ',',
        '。': '.',
        '；': ';',
        '：': ':',
        '！': '!',
        '？': '?',
        '（': '(',
        '）': ')',
        '【': '[',
        '】': ']',
        '"': '"',
        '"': '"',
        ''': "'",
        ''': "'",
    }
    # 注意：《》保留全角，因为是书名号
    for full, half in punctuation_map.items():
        text = text.replace(full, half)
    
    # 3. 统一日期格式
    # 将 "一九九八年" 转换为 "1998年"
    # 这里简化处理，实际可能需要更复杂的逻辑
    
    # 4. 去除多余空白（但保留必要的空格）
    text = re.sub(r'[ \t]+', ' ', text)  # 多个空格变一个
    text = re.sub(r'\n\s*\n', '\n', text)  # 多个换行变一个
    
    return text


def is_header(line):
    """
    判断一行是否是 编、章、节 的标题
    处理技巧：去除行内所有空格后再匹配，解决 "第 一 章" 这种排版问题
    
    改进：
    - 支持更多数字格式（包括大写数字）
    - 支持附则、总则等特殊章节
    """
    # 去除所有空白字符（空格、全角空格、制表符）
    clean_str = re.sub(r'\s+', '', line)

    # 匹配：第一编、第1编、第壹编
    if re.match(r"^第[零一二三四五六七八九十百千壹贰叁肆伍陆柒捌玖拾佰仟\d]+编", clean_str):
        return 'part', line.strip()
    
    # 匹配：第一章、第1章、总则、附则
    if re.match(r"^第[零一二三四五六七八九十百千壹贰叁肆伍陆柒捌玖拾佰仟\d]+章", clean_str):
        return 'chapter', line.strip()
    if re.match(r"^(总则|附则|附录)", clean_str):
        return 'chapter', line.strip()
    
    # 匹配：第一节、第1节
    if re.match(r"^第[零一二三四五六七八九十百千壹贰叁肆伍陆柒捌玖拾佰仟\d]+节", clean_str):
        return 'section', line.strip()

    return None, None


@log_function_call
def parse_law_structure(law_title, full_text):
    """
    【核心解析逻辑】状态机模式解析 txt 文本
    
    改进：
    - 增强正则表达式
    - 添加解析质量检查
    """
    logger.debug(f"开始解析法律文本: {law_title}")
    lines = full_text.split('\n')
    chunks = []
    
    # 统计信息
    stats = {
        'total_lines': len(lines),
        'empty_lines': 0,
        'header_lines': 0,
        'article_lines': 0,
        'content_lines': 0,
        'skipped_lines': 0
    }

    # --- 状态变量 ---
    current_part = ""  # 当前编
    current_chapter = ""  # 当前章
    current_section = ""  # 当前节

    # --- 法条缓存 ---
    current_article_num = ""  # 当前法条号（如：第十三条）
    current_article_content = []  # 当前法条的内容行

    # 正则：匹配法条开头
    # 改进：支持更多格式
    # - 中文数字: 第十三条
    # - 阿拉伯数字: 第13条
    # - 带之的: 第十三条之一、第13条之2
    # - 大写数字: 第拾叁条
    article_pattern = re.compile(
        r"^\s*(第[零一二三四五六七八九十百千壹贰叁肆伍陆柒捌玖拾佰仟\d]+条(?:之[一二三四五六七八九十\d]+)?)"
    )

    def save_current_article():
        """内部函数：将当前缓存的法条保存为一条数据"""
        nonlocal current_article_num, current_article_content

        if current_article_num and current_article_content:
            # 1. 合并多行内容，并清洗多余空格
            body = "".join(current_article_content)
            body = re.sub(r'\s+', ' ', body).strip()  # 将连续空格/换行变成单个空格

            # 2. 构建 RAG 专用的上下文文本 (Contextualized Text)
            # 格式：<<法律名>> 编 章 节 法条号 内容
            # 这种格式让向量数据库能精准定位
            context_str = f"《{law_title}》"
            if current_part: context_str += f" {current_part}"
            if current_chapter: context_str += f" {current_chapter}"
            if current_section: context_str += f" {current_section}"

            full_content_for_rag = f"{context_str} {current_article_num} {body}"

            # 3. 生成数据对象
            chunk = {
                "law_name": law_title,
                "part": current_part,
                "chapter": current_chapter,
                "section": current_section,
                "article_id": current_article_num,
                "content": full_content_for_rag,  # 用于向量化
                "pure_text": f"{current_article_num} {body}"  # 用于展示
            }
            chunks.append(chunk)

        # 清空缓存，准备下一条
        current_article_num = ""
        current_article_content = []

    # --- 逐行扫描 ---
    for line in lines:
        line = line.strip()  # 去首尾空格
        if not line:
            stats['empty_lines'] += 1
            continue

        # 1. 检测是否是结构标题 (编/章/节)
        h_type, h_text = is_header(line)
        if h_type:
            save_current_article()  # 遇到新标题，先保存手头的法条
            stats['header_lines'] += 1

            # 状态更新逻辑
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

        # 2. 检测是否是新法条 (第X条)
        match = article_pattern.match(line)
        if match:
            save_current_article()  # 保存上一条
            stats['article_lines'] += 1

            current_article_num = match.group(1)  # 获取 "第十三条"

            # 获取同一行剩余的文本 (例如：第十三条 【标题】内容...)
            content_rest = line[len(current_article_num):].strip()
            if content_rest:
                current_article_content.append(content_rest)

        # 3. 既不是标题也不是新法条，归入当前法条内容
        else:
            if current_article_num:
                current_article_content.append(line)
                stats['content_lines'] += 1
            else:
                # 这里的内容是前言或目录部分
                stats['skipped_lines'] += 1

    # 循环结束，保存最后一条
    save_current_article()

    # 解析质量检查
    quality_score = 0
    if stats['total_lines'] > 0:
        # 计算有效行占比
        effective_lines = stats['header_lines'] + stats['article_lines'] + stats['content_lines']
        quality_score = (effective_lines / stats['total_lines']) * 100
    
    logger.debug(f"法律文本 {law_title} 解析完成")
    logger.debug(f"  - 总行数: {stats['total_lines']}")
    logger.debug(f"  - 标题行: {stats['header_lines']}")
    logger.debug(f"  - 法条行: {stats['article_lines']}")
    logger.debug(f"  - 内容行: {stats['content_lines']}")
    logger.debug(f"  - 跳过行: {stats['skipped_lines']}")
    logger.debug(f"  - 空白行: {stats['empty_lines']}")
    logger.debug(f"  - 解析质量: {quality_score:.1f}%")
    logger.debug(f"  - 生成条目: {len(chunks)}")
    
    # 质量警告
    if quality_score < 50:
        logger.warning(f"文件 {law_title} 解析质量较低 ({quality_score:.1f}%)，可能需要人工检查")
    if len(chunks) == 0:
        logger.error(f"文件 {law_title} 未解析出任何法条！")
    
    return chunks


def main():
    """主函数"""
    logger.info("=" * 60)
    logger.info("法律文本处理程序启动")
    logger.info("=" * 60)
    
    # 检查文件夹
    if not INPUT_DIR.exists():
        logger.error(f"找不到文件夹 '{INPUT_DIR}'")
        logger.info(f"请创建一个名为 {INPUT_DIR.name} 的文件夹，并将 .txt 文件放入其中。")
        return

    # 获取所有 txt 文件
    files = list(INPUT_DIR.glob('*.txt'))

    if not files:
        logger.warning(f"在 '{INPUT_DIR}' 中没有找到 .txt 文件。")
        return

    logger.info(f"开始处理 {len(files)} 个文本文件...")

    total_chunks = 0
    seen_contents = set()  # 用于去重
    duplicate_count = 0

    try:
        with open(OUTPUT_FILE, 'w', encoding='utf-8') as f_out:
            for file_path in tqdm(files, desc="处理进度"):
                # 法律名称 = 文件名去掉后缀
                law_title = file_path.stem

                # 1. 读取
                text = read_file_content(file_path)
                if not text: 
                    logger.warning(f"跳过文件: {file_path.name}")
                    continue
                
                # 2. 数据清洗
                text = clean_text(text)

                # 3. 解析
                chunks = parse_law_structure(law_title, text)

                # 4. 去重并写入
                for chunk in chunks:
                    # 使用content字段作为去重依据
                    content_hash = chunk['content']
                    
                    if content_hash in seen_contents:
                        duplicate_count += 1
                        logger.debug(f"发现重复条文: {chunk['article_id']}")
                        continue
                    
                    seen_contents.add(content_hash)
                    f_out.write(json.dumps(chunk, ensure_ascii=False) + '\n')
                    total_chunks += 1

        logger.info("=" * 60)
        logger.info(f"处理完成！")
        logger.info(f"  - 生成数据: {total_chunks} 条")
        logger.info(f"  - 去除重复: {duplicate_count} 条")
        logger.info(f"  - 结果文件: {OUTPUT_FILE.absolute()}")
        logger.info("=" * 60)

        # 打印一条预览
        if total_chunks > 0:
            logger.info("数据预览 (最后一条):")
            with open(OUTPUT_FILE, 'r', encoding='utf-8') as f:
                lines = f.readlines()
                preview = json.dumps(json.loads(lines[-1]), indent=2, ensure_ascii=False)
                logger.info(f"\n{preview}")
                
    except Exception as e:
        logger.error(f"处理过程中发生错误: {e}", exc_info=True)
        raise


if __name__ == "__main__":
    main()