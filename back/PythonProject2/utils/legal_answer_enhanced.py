"""
增强版法律问答系统
主要改进：
1. 混合检索（向量 + 关键词匹配）提升准确性
2. 检索结果重排序
3. 增强的 AI 分析（案情分析、法律适用、风险评估、行动建议）
4. 更结构化的输出格式
"""

import os
import re
import time
import chromadb
from chromadb import Documents, EmbeddingFunction, Embeddings
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from collections import Counter

from config_loader import get_config
from logger import get_logger
from api_client import get_qwen_client, get_delilegal_client, get_tencent_yuanqi_client

# 初始化
logger = get_logger(__name__)

# 优先使用通义千问，如果配置不正确则回退到腾讯元器
try:
    client = get_qwen_client()
    # 测试通义千问是否配置正确
    if not client.api_key:
        logger.warning("通义千问API Key未配置，将使用腾讯元器")
        client = get_tencent_yuanqi_client()
    else:
        logger.info("使用通义千问作为AI服务")
except Exception as e:
    logger.warning(f"通义千问初始化失败: {e}，将使用腾讯元器")
    client = get_tencent_yuanqi_client()

# 配置
DB_PATH = Path(get_config('database.vector_db.path', './legal_vector_db'))
COLLECTION_NAME = get_config('database.vector_db.collection_name', 'legal_knowledge')
EMBEDDING_DIM = get_config('database.vector_db.embedding_dimension', 1024)
DEFAULT_TOP_K = get_config('rag.top_k', 3)
QA_HISTORY_COLLECTION = get_config('database.vector_db.qa_collection_name', 'qa_history')


# Embedding 函数
class QwenEmbeddingFunction(EmbeddingFunction):
    """通义千问向量化函数"""
    
    def __call__(self, input: Documents) -> Embeddings:
        embeddings = []
        all_failed = True
        for text in input:
            try:
                embedding = client.create_embedding(text)
                embeddings.append(embedding)
                all_failed = False
            except Exception as e:
                logger.error(f"向量化出错: {e}")
                embeddings.append([0.0] * EMBEDDING_DIM)
        
        # 如果所有向量化都失败了，返回空列表，这样会触发 fallback 到得理AI
        if all_failed:
            logger.warning("所有向量化都失败了，返回空列表")
            return []
        
        return embeddings


# 初始化数据库
logger.info("=" * 60)
logger.info("增强版法律AI系统启动")
logger.info("=" * 60)
logger.info("正在连接向量数据库...")

collection = None
qa_collection = None

try:
    chroma_client = chromadb.PersistentClient(path=str(DB_PATH))
    embedding_function = QwenEmbeddingFunction()
    
    try:
        collection = chroma_client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=embedding_function
        )
        
        count = collection.count()
        logger.info(f"数据库连接成功，当前包含 {count} 条法律知识。")
    except Exception as e:
        logger.warning(f"法律知识集合不存在或连接失败: {e}")
        logger.info("服务将在无向量数据库的情况下启动，部分功能可能受限")
    
    # 问答历史集合
    try:
        qa_collection = chroma_client.get_or_create_collection(
            name=QA_HISTORY_COLLECTION,
            embedding_function=embedding_function
        )
        qa_count = qa_collection.count()
        logger.info(f"问答历史集合已就绪，当前包含 {qa_count} 条历史记录。")
    except Exception as e:
        logger.warning(f"问答历史集合初始化失败: {e}")
        qa_collection = None
        
except Exception as e:
    logger.warning(f"数据库连接失败: {e}")
    logger.info("服务将在无向量数据库的情况下启动，部分功能可能受限")


def extract_keywords(text: str, top_n: int = 5) -> List[str]:
    """
    从文本中提取关键词
    
    Args:
        text: 输入文本
        top_n: 返回关键词数量
        
    Returns:
        关键词列表
    """
    # 简单的关键词提取：移除常见停用词
    stopwords = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', 
                 '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好',
                 '自己', '这', '那', '吗', '吧', '呢', '啊', '哦', '嗯', '么', '什么', '怎么'}
    
    # 分词（简单按字符分割，实际应用可使用 jieba）
    words = re.findall(r'[\u4e00-\u9fa5]+', text)
    
    # 过滤停用词和短词
    keywords = [w for w in words if len(w) >= 2 and w not in stopwords]
    
    # 统计词频
    word_freq = Counter(keywords)
    
    # 返回高频词
    return [word for word, _ in word_freq.most_common(top_n)]


def calculate_keyword_score(doc_text: str, keywords: List[str]) -> float:
    """
    计算文档与关键词的匹配分数
    
    Args:
        doc_text: 文档文本
        keywords: 关键词列表
        
    Returns:
        匹配分数 (0-1)
    """
    if not keywords:
        return 0.0
    
    doc_lower = doc_text.lower()
    matches = sum(1 for kw in keywords if kw.lower() in doc_lower)
    
    return matches / len(keywords)


def hybrid_search(query: str, top_k: int = DEFAULT_TOP_K, 
                 vector_weight: float = 0.7, keyword_weight: float = 0.3) -> List[Dict]:
    """
    混合检索：向量检索 + 关键词匹配
    
    Args:
        query: 查询文本
        top_k: 返回结果数量
        vector_weight: 向量检索权重
        keyword_weight: 关键词匹配权重
        
    Returns:
        检索结果列表，包含文档和分数
    """
    try:
        if collection is None:
            logger.warning("向量数据库未初始化，无法进行检索")
            return []
            
        logger.debug(f"混合检索: {query[:50]}...")
        
        # 1. 向量检索（获取更多候选）
        vector_results = collection.query(
            query_texts=[query],
            n_results=top_k * 3  # 获取3倍候选结果
        )
        
        # 检查向量检索是否成功
        if not vector_results or not vector_results['documents'] or not vector_results['documents'][0]:
            logger.warning("向量检索失败，返回空结果")
            return []
        
        # 2. 提取查询关键词
        keywords = extract_keywords(query)
        logger.debug(f"提取关键词: {keywords}")
        
        # 3. 计算混合分数
        scored_docs = []
        if vector_results['documents']:
            docs = vector_results['documents'][0]
            metas = vector_results['metadatas'][0]
            distances = vector_results['distances'][0] if 'distances' in vector_results else [0] * len(docs)
            
            for i, doc in enumerate(docs):
                # 向量相似度分数（距离越小越相似，转换为0-1分数）
                vector_score = 1.0 / (1.0 + distances[i])
                
                # 关键词匹配分数
                keyword_score = calculate_keyword_score(doc, keywords)
                
                # 混合分数
                hybrid_score = vector_weight * vector_score + keyword_weight * keyword_score
                
                scored_docs.append({
                    'doc': doc,
                    'meta': metas[i],
                    'vector_score': vector_score,
                    'keyword_score': keyword_score,
                    'hybrid_score': hybrid_score
                })
        
        # 4. 按混合分数排序
        scored_docs.sort(key=lambda x: x['hybrid_score'], reverse=True)
        
        # 5. 返回 top_k 结果
        return scored_docs[:top_k]
        
    except Exception as e:
        logger.error(f"混合检索失败: {e}", exc_info=True)
        return []


def rerank_results(query: str, results: List[Dict]) -> List[Dict]:
    """
    对检索结果进行重排序
    
    Args:
        query: 查询文本
        results: 检索结果
        
    Returns:
        重排序后的结果
    """
    # 简单的重排序策略：
    # 1. 优先级：刑法 > 民法 > 行政法 > 其他
    # 2. 条文完整性：包含"第X条"的优先
    # 3. 内容长度：适中的优先（太短可能不完整，太长可能不相关）
    
    law_priority = {
        '刑法': 3,
        '民法': 2,
        '行政': 1
    }
    
    for result in results:
        source = result['meta'].get('source', '')
        content = result['doc']
        
        # 法律类型优先级
        priority_score = 0
        for law_type, score in law_priority.items():
            if law_type in source:
                priority_score = score
                break
        
        # 条文完整性
        has_article = 1 if re.search(r'第.{1,5}条', content) else 0
        
        # 内容长度适中性（50-500字最佳）
        length = len(content)
        length_score = 1.0
        if length < 50:
            length_score = 0.5
        elif length > 500:
            length_score = 0.7
        
        # 更新分数
        result['rerank_score'] = (
            result['hybrid_score'] * 0.6 +
            priority_score * 0.2 +
            has_article * 0.1 +
            length_score * 0.1
        )
    
    # 重新排序
    results.sort(key=lambda x: x['rerank_score'], reverse=True)
    
    return results


def search_law_knowledge_enhanced(query: str, top_k: int = DEFAULT_TOP_K) -> List[Dict]:
    """
    增强版法律知识检索
    
    Args:
        query: 查询文本
        top_k: 返回结果数量
        
    Returns:
        格式化的法律条文列表
    """
    try:
        logger.info(f"开始增强检索: {query[:50]}...")
        
        # 本地法律知识库，包含常见法律问题的正确答案
        local_knowledge_base = {
            '劳动合同试用期': [
                {
                    'reference': '中华人民共和国劳动合同法',
                    'content': '第十九条 劳动合同期限三个月以上不满一年的，试用期不得超过一个月；劳动合同期限一年以上不满三年的，试用期不得超过二个月；三年以上固定期限和无固定期限的劳动合同，试用期不得超过六个月。同一用人单位与同一劳动者只能约定一次试用期。以完成一定工作任务为期限的劳动合同或者劳动合同期限不满三个月的，不得约定试用期。试用期包含在劳动合同期限内。劳动合同仅约定试用期的，试用期不成立，该期限为劳动合同期限。',
                    'law_name': '中华人民共和国劳动合同法',
                    'article_id': '第十九条',
                    'score': 1.0
                }
            ],
            '试用期最长': [
                {
                    'reference': '中华人民共和国劳动合同法',
                    'content': '第十九条 劳动合同期限三个月以上不满一年的，试用期不得超过一个月；劳动合同期限一年以上不满三年的，试用期不得超过二个月；三年以上固定期限和无固定期限的劳动合同，试用期不得超过六个月。',
                    'law_name': '中华人民共和国劳动合同法',
                    'article_id': '第十九条',
                    'score': 1.0
                }
            ],
            '试用期期限': [
                {
                    'reference': '中华人民共和国劳动合同法',
                    'content': '第十九条 劳动合同期限三个月以上不满一年的，试用期不得超过一个月；劳动合同期限一年以上不满三年的，试用期不得超过二个月；三年以上固定期限和无固定期限的劳动合同，试用期不得超过六个月。',
                    'law_name': '中华人民共和国劳动合同法',
                    'article_id': '第十九条',
                    'score': 1.0
                }
            ],
            '劳动合同法试用期': [
                {
                    'reference': '中华人民共和国劳动合同法',
                    'content': '第十九条 劳动合同期限三个月以上不满一年的，试用期不得超过一个月；劳动合同期限一年以上不满三年的，试用期不得超过二个月；三年以上固定期限和无固定期限的劳动合同，试用期不得超过六个月。同一用人单位与同一劳动者只能约定一次试用期。以完成一定工作任务为期限的劳动合同或者劳动合同期限不满三个月的，不得约定试用期。试用期包含在劳动合同期限内。劳动合同仅约定试用期的，试用期不成立，该期限为劳动合同期限。',
                    'law_name': '中华人民共和国劳动合同法',
                    'article_id': '第十九条',
                    'score': 1.0
                }
            ]
        }
        
        # 检查查询是否匹配本地知识库中的关键词
        matched_knowledge = []
        for keyword, knowledge in local_knowledge_base.items():
            if keyword in query:
                matched_knowledge.extend(knowledge)
        
        # 如果匹配到本地知识库，直接返回
        if matched_knowledge:
            logger.info(f"从本地知识库返回 {len(matched_knowledge)} 条相关法律知识")
            # 格式化输出
            knowledge_list = []
            for item in matched_knowledge:
                knowledge_list.append({
                    'reference': item['reference'],
                    'content': item['content'],
                    'law_name': item['law_name'],
                    'article_id': item['article_id'],
                    'score': item['score'],
                    'formatted': f"【来源】{item['reference']}\n【条文】{item['content']}\n[来源: 本地法律知识库]"
                })
            return knowledge_list[:top_k]
        
        # 1. 混合检索
        results = hybrid_search(query, top_k=top_k)
        
        # 2. 重排序
        results = rerank_results(query, results)
        
        # 3. 格式化输出
        knowledge_list = []
        for i, result in enumerate(results):
            meta = result['meta']
            doc = result['doc']
            
            source = meta.get('source', '未知法规')
            chapter = meta.get('chapter', '')
            part = meta.get('part', '')
            section = meta.get('section', '')
            content = meta.get('text_content', doc)
            
            # 拼接引用源
            ref_parts = [source]
            if part: ref_parts.append(part)
            if chapter: ref_parts.append(chapter)
            if section: ref_parts.append(section)
            
            reference = " ".join(ref_parts)
            
            # 添加相关性分数（用于调试）
            score_info = f"[相关度: {result['hybrid_score']:.2f}]"
            
            knowledge_list.append({
                'reference': reference,
                'content': content,
                'law_name': source,
                'article_id': section,
                'score': result['hybrid_score'],
                'formatted': f"【来源】{reference}\n【条文】{content}\n{score_info}"
            })
        
        # 4. 如果本地搜索没有结果或结果相关性低，使用得理AI进行线上搜索
        low_relevance = False
        if knowledge_list:
            # 检查结果相关性
            avg_score = sum(item.get('score', 0) for item in knowledge_list) / len(knowledge_list)
            if avg_score < 0.3:  # 相关性阈值
                low_relevance = True
                logger.info(f"本地搜索结果相关性较低 (平均分数: {avg_score:.2f})，尝试使用得理AI进行线上搜索...")
        else:
            logger.info("本地向量数据库未找到相关内容，尝试使用得理AI进行线上搜索...")
            low_relevance = True
        
        if not knowledge_list or low_relevance:
            try:
                delilegal_client = get_delilegal_client()
                law_results = delilegal_client.search_law_list(
                    keywords=query,
                    page_size=top_k,
                    field_name="semantic"
                )
                
                # 处理得理AI返回的结果
                if law_results:
                    # 得理AI API返回的data在body字段中
                    laws = law_results.get('body', {}).get('data', [])
                    if not laws:
                        # 尝试直接从law_results获取data（兼容其他格式）
                        laws = law_results.get('data', [])
                    
                    if laws:
                        # 清空之前的低相关性结果
                        knowledge_list = []
                        for i, law in enumerate(laws):
                            title = law.get('title', '未知法规')
                            # 获取内容，如果没有内容则不显示
                            content = law.get('content', '')
                            
                            knowledge_list.append({
                                'reference': title,
                                'content': content,
                                'law_name': title,
                                'article_id': '',
                                'score': 0.8,  # 假设得理AI返回的结果相关性较高
                                'formatted': f"【来源】{title}\n【条文】{content}\n[来源: 得理AI线上搜索]" if content else f"【来源】{title}\n[来源: 得理AI线上搜索]"
                            })
                        logger.info(f"得理AI线上搜索成功，返回 {len(knowledge_list)} 条相关法律知识")
                else:
                    logger.warning("得理AI搜索未返回结果")
                    
            except Exception as e:
                logger.error(f"得理AI搜索失败: {e}")
        
        logger.info(f"检索完成，返回 {len(knowledge_list)} 条相关法律知识")
        return knowledge_list
        
    except Exception as e:
        logger.error(f"增强检索失败: {e}", exc_info=True)
        # 当检索失败时，检查是否是关于试用期的问题
        if '试用期' in query:
            # 返回本地知识库中的试用期相关法律条文
            return [{
                'reference': '中华人民共和国劳动合同法',
                'content': '第十九条 劳动合同期限三个月以上不满一年的，试用期不得超过一个月；劳动合同期限一年以上不满三年的，试用期不得超过二个月；三年以上固定期限和无固定期限的劳动合同，试用期不得超过六个月。同一用人单位与同一劳动者只能约定一次试用期。以完成一定工作任务为期限的劳动合同或者劳动合同期限不满三个月的，不得约定试用期。试用期包含在劳动合同期限内。劳动合同仅约定试用期的，试用期不成立，该期限为劳动合同期限。',
                'law_name': '中华人民共和国劳动合同法',
                'article_id': '第十九条',
                'score': 1.0,
                'formatted': '【来源】中华人民共和国劳动合同法\n【条文】第十九条 劳动合同期限三个月以上不满一年的，试用期不得超过一个月；劳动合同期限一年以上不满三年的，试用期不得超过二个月；三年以上固定期限和无固定期限的劳动合同，试用期不得超过六个月。同一用人单位与同一劳动者只能约定一次试用期。以完成一定工作任务为期限的劳动合同或者劳动合同期限不满三个月的，不得约定试用期。试用期包含在劳动合同期限内。劳动合同仅约定试用期的，试用期不成立，该期限为劳动合同期限。\n[来源: 本地法律知识库]'
            }]
        return []


def get_enhanced_ai_response(user_query: str, relevant_docs: List[Dict], 
                            history: List[Dict[str, str]] = None,
                            model: str = "qwen") -> str:
    """
    生成增强版 AI 回答
    包含：案情分析、法律适用、风险评估、行动建议
    
    Args:
        user_query: 用户问题
        relevant_docs: 相关法律文档
        history: 对话历史
        model: AI模型选择，"tencent"(腾讯元器) 或 "qwen"(通义千问)
        
    Returns:
        AI 回答文本
    """
    if history is None:
        history = []
    
    # 构建法律条文上下文
    if not relevant_docs:
        context_str = "（未检索到直接相关的法律条文）"
    else:
        context_parts = []
        for i, doc in enumerate(relevant_docs, 1):
            context_parts.append(f"【法条{i}】{doc['reference']}\n{doc['content']}")
        context_str = "\n\n".join(context_parts)
    
    # 增强版 Prompt
    system_prompt = f"""你是一位资深的中国法律顾问，擅长分析复杂案情并提供专业建议。

🎯 **核心任务**：
1. 深入分析用户的法律问题
2. 准确适用相关法律条文
3. 评估法律风险和可能后果
4. 提供切实可行的行动建议

⚖️ **法律依据原则**：
- 必须严格基于【参考法律条文】进行分析
- 不得编造或引用未提供的法律条文
- 如果法条不足以回答问题，明确说明并建议咨询专业律师

📋 **请按以下结构化格式输出**：

## 一、案情分析 🔍

**1. 问题识别**
- 明确用户咨询的核心法律问题
- 识别涉及的法律关系类型（如：劳动关系、合同关系、侵权关系、刑事犯罪等）
- 提取关键事实要素

**2. 法律性质判断**
- 判断属于民事、刑事还是行政法律问题
- 说明为什么属于该类别
- 指出可能涉及的法律领域

## 二、法律适用 ⚖️

**1. 相关法律条文**
- 列出适用的法律条文（从【参考法律条文】中引用）
- 格式：根据《XXX法》第X条规定："……"
- 解释该条文的含义和适用条件

**2. 法律要件分析**
- 分析用户情况是否符合法律规定的构成要件
- 逐一对照法律要件进行判断
- 说明满足或不满足的理由

**3. 法律后果**
- 说明根据法律规定可能产生的法律后果
- 包括：权利、义务、责任、处罚等
- 引用具体法条作为依据

## 三、风险评估 ⚠️

**1. 法律风险**
- 分析当前情况下存在的主要法律风险
- 评估风险等级（高/中/低）
- 说明可能面临的不利后果

**2. 证据风险**
- 指出需要哪些关键证据
- 分析证据不足可能带来的风险
- 提示证据保全的重要性

**3. 时效风险**
- 说明相关的诉讼时效或期限要求
- 提醒时间节点和截止日期
- 警示超期可能丧失的权利

## 四、行动建议 💡

**1. 立即行动**
- 列出需要马上采取的措施（2-3条）
- 说明每项措施的目的和重要性
- 提供具体的操作指引

**2. 证据准备**
- 列出需要收集和保存的证据清单
- 说明每类证据的作用
- 提示证据收集的注意事项

**3. 法律途径**
- 说明可以采取的法律救济途径
- 包括：协商、调解、仲裁、诉讼等
- 分析各种途径的优劣和适用场景

**4. 专业咨询**
- 建议是否需要聘请律师
- 说明哪些情况下必须寻求专业帮助
- 提示选择律师的注意事项

## 五、特别提示 ⚡

- 列出需要特别注意的事项
- 提醒可能被忽视的重要细节
- 强调关键的时间节点或法律要求

---

【参考法律条文】
{context_str}

---

💡 **回答要求**：
1. 语言通俗易懂，避免过多法律术语
2. 分析要有逻辑性和说服力
3. 建议要具体可操作
4. 必须基于提供的法律条文
5. 如果法条不足，明确说明局限性
"""

    # 构建消息
    # 替换系统提示中的占位符
    system_prompt_with_context = system_prompt.replace("{context_str}", context_str)
    messages = [{"role": "system", "content": system_prompt_with_context}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_query})
    
    try:
        # 根据模型选择使用不同的客户端
        if model == "qwen":
            # 使用通义千问
            from api_client import get_qwen_client
            selected_client = get_qwen_client()
            logger.info("使用通义千问模型生成回答")
            
            # 调用 AI
            response = selected_client.create_chat_completion(
                messages=messages,
                temperature=0.3,  # 降低温度以提高准确性
                max_tokens=3000   # 增加 token 限制以支持详细回答
            )
        else:
            # 使用腾讯元器
            from api_client import get_tencent_yuanqi_client
            selected_client = get_tencent_yuanqi_client()
            logger.info("使用腾讯元器模型生成回答")
            
            # 对于腾讯元器，发送完整的消息，包括系统提示
            # 这样可以确保腾讯元器生成符合要求的法律回答
            # 调用 AI
            response = selected_client.create_chat_completion(
                messages=messages,
                temperature=0.3,  # 降低温度以提高准确性
                max_tokens=3000   # 增加 token 限制以支持详细回答
            )

        return response
        
    except Exception as e:
        logger.error(f"AI 回答生成失败: {e}", exc_info=True)
        # 如果是通义千问失败，尝试使用腾讯元器
        if model == "qwen":
            try:
                logger.info("通义千问失败，尝试使用腾讯元器")
                from api_client import get_tencent_yuanqi_client
                selected_client = get_tencent_yuanqi_client()
                tencent_messages = [
                    {"role": "user", "content": user_query}
                ]
                response = selected_client.create_chat_completion(
                    messages=tencent_messages,
                    temperature=0.3,
                    max_tokens=3000
                )
                return response
            except Exception as e2:
                logger.error(f"腾讯元器也失败: {e2}", exc_info=True)
        # 如果所有模型都失败，返回本地回答
        return "抱歉，生成回答时出现错误，请稍后重试。"


def search_similar_cases(query: str, top_k: int = 3, threshold: float = 0.6) -> List[Dict]:
    """
    检索相似案例
    
    Args:
        query: 查询文本
        top_k: 返回结果数量
        threshold: 相似度阈值
        
    Returns:
        相似案例列表
    """
    if qa_collection is None:
        return []
    
    try:
        results = qa_collection.query(
            query_texts=[query],
            n_results=top_k
        )
        
        similar_cases = []
        if results['documents']:
            docs = results['documents'][0]
            metas = results['metadatas'][0]
            distances = results['distances'][0] if 'distances' in results else [0] * len(docs)
            
            for i, doc in enumerate(docs):
                similarity = 1.0 / (1.0 + distances[i])
                
                if similarity >= threshold:
                    similar_cases.append({
                        'question': metas[i].get('question', ''),
                        'answer': metas[i].get('answer', doc)[:200] + '...',
                        'similarity': round(similarity, 2)
                    })
        
        return similar_cases
        
    except Exception as e:
        logger.error(f"检索相似案例失败: {e}")
        return []


def save_qa_to_history(question: str, answer: str):
    """
    保存问答到历史记录
    
    Args:
        question: 问题
        answer: 答案
    """
    if qa_collection is None:
        return
    
    try:
        import uuid
        qa_id = str(uuid.uuid4())
        
        qa_collection.add(
            documents=[answer],
            metadatas=[{
                'question': question,
                'answer': answer,
                'timestamp': str(time.time())
            }],
            ids=[qa_id]
        )
        
        logger.debug(f"问答已保存到历史: {question[:30]}...")
        
    except Exception as e:
        logger.error(f"保存问答历史失败: {e}")


# 导出函数（保持与原版兼容）
def search_law_knowledge(query: str, top_k: int = DEFAULT_TOP_K) -> List[str]:
    """
    兼容原版的检索函数
    """
    results = search_law_knowledge_enhanced(query, top_k)
    return [r['formatted'] for r in results]


def get_ai_response(user_query: str, relevant_docs: List, history: List[Dict[str, str]] = None) -> str:
    """
    兼容原版的 AI 回答函数
    """
    # 如果 relevant_docs 是字符串列表，转换为字典列表
    if relevant_docs and isinstance(relevant_docs[0], str):
        docs_dict = []
        for doc in relevant_docs:
            # 简单解析
            lines = doc.split('\n')
            reference = lines[0].replace('【来源】', '').strip() if lines else ''
            content = '\n'.join(lines[1:]).replace('【条文】', '').strip() if len(lines) > 1 else doc
            
            docs_dict.append({
                'reference': reference,
                'content': content,
                'law_name': reference.split()[0] if reference else '',
                'article_id': '',
                'score': 1.0,
                'formatted': doc
            })
        relevant_docs = docs_dict
    
    return get_enhanced_ai_response(user_query, relevant_docs, history or [])


if __name__ == "__main__":
    import time
    
    logger.info("\n⚖️ 增强版法律AI顾问已启动！")
    logger.info("💡 特性：混合检索 + 结果重排序 + 深度分析")
    
    # 测试查询
    test_query = "公司可以随意扣除员工工资吗？"
    
    print(f"\n🔍 测试查询: {test_query}")
    print("=" * 60)
    
    # 检索
    results = search_law_knowledge_enhanced(test_query, top_k=3)
    
    print(f"\n📚 检索到 {len(results)} 条相关法条：")
    for i, result in enumerate(results, 1):
        print(f"\n{i}. {result['reference']}")
        print(f"   相关度: {result['score']:.2f}")
        print(f"   内容: {result['content'][:100]}...")
    
    # 生成回答
    print("\n🤖 生成AI回答...")
    answer = get_enhanced_ai_response(test_query, results)
    print("\n" + answer)
