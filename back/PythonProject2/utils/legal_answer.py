import os
import chromadb
from chromadb import Documents, EmbeddingFunction, Embeddings
from pathlib import Path
from typing import List, Dict

from config_loader import get_config
from logger import get_logger
from api_client import get_qwen_client

# 初始化日志和客户端
logger = get_logger(__name__)
client = get_qwen_client()

# ---------------- 配置区域 ----------------
DB_PATH = Path(get_config('database.vector_db.path', './legal_vector_db'))
COLLECTION_NAME = get_config('database.vector_db.collection_name', 'legal_knowledge')
EMBEDDING_DIM = get_config('database.vector_db.embedding_dimension', 1024)
MAX_HISTORY_ROUNDS = get_config('rag.max_history_rounds', 5)
DEFAULT_TOP_K = get_config('rag.top_k', 3)
# 对话摘要配置
SUMMARY_TRIGGER_ROUNDS = get_config('chat.summary_trigger_rounds', 8)  # 超过8轮触发摘要
SUMMARY_KEEP_RECENT = get_config('chat.summary_keep_recent', 2)  # 摘要后保留最近2轮原始对话
# 相似案例检索配置
SIMILAR_CASES_TOP_K = get_config('chat.similar_cases_top_k', 3)  # 检索相似案例数量
SIMILAR_CASES_THRESHOLD = get_config('chat.similar_cases_threshold', 0.6)  # 相似度阈值
QA_HISTORY_COLLECTION = get_config('database.vector_db.qa_collection_name', 'qa_history')  # 问答历史集合名


# --- 1. Embedding 函数 ---
class QwenEmbeddingFunction(EmbeddingFunction):
    """通义千问向量化函数（使用统一API客户端）"""
    
    def __call__(self, input: Documents) -> Embeddings:
        embeddings = []
        for text in input:
            try:
                embedding = client.create_embedding(text)
                embeddings.append(embedding)
            except Exception as e:
                logger.error(f"向量化出错: {e}")
                embeddings.append([0.0] * EMBEDDING_DIM)
        return embeddings


# --- 2. 加载数据库 ---
logger.info("=" * 60)
logger.info("法律AI顾问系统启动")
logger.info("=" * 60)
logger.info("正在连接本地向量数据库...")

collection = None
qa_collection = None

try:
    chroma_client = chromadb.PersistentClient(path=str(DB_PATH))
    
    try:
        collection = chroma_client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=QwenEmbeddingFunction()
        )
        logger.info(f"数据库连接成功，当前包含 {collection.count()} 条法律知识。")
    except Exception as e:
        logger.warning(f"法律知识集合不存在或连接失败: {e}")
        logger.info("服务将在无向量数据库的情况下启动，部分功能可能受限")
    
    # 初始化或获取问答历史集合
    try:
        qa_collection = chroma_client.get_or_create_collection(
            name=QA_HISTORY_COLLECTION,
            embedding_function=QwenEmbeddingFunction(),
            metadata={"description": "法律问答历史记录"}
        )
        logger.info(f"问答历史集合已就绪，当前包含 {qa_collection.count()} 条历史记录。")
    except Exception as e:
        logger.warning(f"问答历史集合初始化失败: {e}")
        qa_collection = None
        
except Exception as e:
    logger.warning(f"数据库连接失败: {e}")
    logger.info("服务将在无向量数据库的情况下启动，部分功能可能受限")


# --- 3. 核心功能函数 ---

def search_law_knowledge(query: str, top_k: int = DEFAULT_TOP_K) -> List[str]:
    """
    检索相关法律知识
    
    Args:
        query: 查询文本
        top_k: 返回结果数量
        
    Returns:
        相关法律条文列表
    """
    try:
        if collection is None:
            logger.warning("向量数据库未初始化，无法进行检索")
            return []
            
        logger.debug(f"检索法律知识: {query[:50]}...")
        
        results = collection.query(
            query_texts=[query],
            n_results=top_k
        )

        knowledge_list = []
        if results['documents']:
            docs = results['documents'][0]
            metas = results['metadatas'][0]

            for i, doc in enumerate(docs):
                source = metas[i].get('source', '未知法规')
                chapter = metas[i].get('chapter', '')
                part = metas[i].get('part', '')
                section = metas[i].get('section', '')
                content = metas[i].get('text_content', doc)

                # 拼接成更详细的引用源
                ref_parts = [source]
                if part: ref_parts.append(part)
                if chapter: ref_parts.append(chapter)
                if section: ref_parts.append(section)
                
                reference = " ".join(ref_parts)
                knowledge_list.append(f"【来源】{reference}\n【条文】{content}")
        
        logger.debug(f"检索到 {len(knowledge_list)} 条相关法律知识")
        return knowledge_list
        
    except Exception as e:
        logger.error(f"检索法律知识失败: {e}", exc_info=True)
        return []


def summarize_conversation(history: List[Dict[str, str]]) -> str:
    """
    对长对话进行摘要压缩
    
    Args:
        history: 对话历史列表
        
    Returns:
        对话摘要文本
    """
    try:
        logger.info("开始生成对话摘要...")
        
        # 构建摘要请求
        conversation_text = ""
        for msg in history:
            role = "用户" if msg["role"] == "user" else "助手"
            conversation_text += f"{role}: {msg['content']}\n\n"
        
        summary_prompt = f"""
请对以下法律咨询对话进行简洁摘要，保留关键信息：
1. 用户咨询的核心法律问题
2. 涉及的主要法律领域和关键法条
3. 已经给出的重要建议或结论

对话内容：
{conversation_text}

请用3-5句话总结上述对话的核心内容：
"""
        
        messages = [{"role": "user", "content": summary_prompt}]
        
        response = client.create_chat_completion(
            messages=messages,
            stream=False,
            temperature=0.3
        )
        
        summary = response.choices[0].message.content
        logger.info(f"对话摘要生成成功: {summary[:100]}...")
        return summary
        
    except Exception as e:
        logger.error(f"生成对话摘要失败: {e}", exc_info=True)
        # 如果摘要失败，返回简单的对话统计
        return f"[对话摘要] 已进行 {len(history)//2} 轮法律咨询对话"


def manage_conversation_history(history: List[Dict[str, str]], 
                                 max_rounds: int = MAX_HISTORY_ROUNDS,
                                 summary_trigger: int = SUMMARY_TRIGGER_ROUNDS,
                                 keep_recent: int = SUMMARY_KEEP_RECENT) -> tuple[List[Dict[str, str]], bool]:
    """
    智能管理对话历史，支持自动摘要压缩
    
    Args:
        history: 当前对话历史
        max_rounds: 最大保留轮数（不触发摘要时）
        summary_trigger: 触发摘要的轮数阈值
        keep_recent: 摘要后保留的最近轮数
        
    Returns:
        (处理后的历史, 是否进行了摘要)
    """
    current_rounds = len(history) // 2
    
    # 如果对话轮数超过摘要触发阈值，进行摘要压缩
    if current_rounds >= summary_trigger:
        logger.info(f"对话已达 {current_rounds} 轮，触发摘要压缩...")
        
        # 分离出需要摘要的部分和保留的最近对话
        recent_messages = history[-(keep_recent * 2):] if keep_recent > 0 else []
        old_messages = history[:-(keep_recent * 2)] if keep_recent > 0 else history
        
        # 生成摘要
        summary = summarize_conversation(old_messages)
        
        # 构建新的历史：摘要 + 最近对话
        new_history = [
            {"role": "system", "content": f"[历史对话摘要]\n{summary}"}
        ]
        new_history.extend(recent_messages)
        
        logger.info(f"摘要完成，历史从 {len(history)} 条消息压缩到 {len(new_history)} 条")
        return new_history, True
    
    # 如果未达到摘要阈值，使用简单截断策略
    elif current_rounds > max_rounds:
        truncated_history = history[-(max_rounds * 2):]
        logger.debug(f"历史记录截断，保留最近 {max_rounds} 轮对话")
        return truncated_history, False
    
    # 历史长度合适，不需要处理
    return history, False


def search_similar_cases(query: str, top_k: int = SIMILAR_CASES_TOP_K, 
                         threshold: float = SIMILAR_CASES_THRESHOLD) -> List[Dict[str, str]]:
    """
    基于向量相似度检索相似的历史法律问题
    
    Args:
        query: 当前用户问题
        top_k: 返回最相似的案例数量
        threshold: 相似度阈值（0-1之间）
        
    Returns:
        相似案例列表，每个案例包含问题、答案和相似度
    """
    if qa_collection is None:
        logger.warning("问答历史集合未初始化，无法检索相似案例")
        return []
    
    try:
        # 检查集合是否为空
        if qa_collection.count() == 0:
            logger.debug("问答历史集合为空，无相似案例可检索")
            return []
        
        logger.debug(f"检索相似案例: {query[:50]}...")
        
        # 使用向量相似度检索
        results = qa_collection.query(
            query_texts=[query],
            n_results=min(top_k, qa_collection.count())
        )
        
        similar_cases = []
        if results['documents'] and results['documents'][0]:
            docs = results['documents'][0]
            metas = results['metadatas'][0]
            distances = results['distances'][0] if 'distances' in results else [0] * len(docs)
            
            for i, doc in enumerate(docs):
                # ChromaDB使用距离（越小越相似），转换为相似度（0-1）
                # 距离通常在0-2之间，转换公式：similarity = 1 - (distance / 2)
                distance = distances[i]
                similarity = max(0, 1 - (distance / 2))
                
                # 只返回相似度超过阈值的案例
                if similarity >= threshold:
                    case = {
                        'question': metas[i].get('question', doc),
                        'answer': metas[i].get('answer', ''),
                        'similarity': round(similarity, 3),
                        'timestamp': metas[i].get('timestamp', '')
                    }
                    similar_cases.append(case)
        
        logger.debug(f"找到 {len(similar_cases)} 个相似案例（相似度 >= {threshold}）")
        return similar_cases
        
    except Exception as e:
        logger.error(f"检索相似案例失败: {e}", exc_info=True)
        return []


def save_qa_to_history(question: str, answer: str) -> bool:
    """
    将问答对保存到历史记录集合
    
    Args:
        question: 用户问题
        answer: AI回答
        
    Returns:
        是否保存成功
    """
    if qa_collection is None:
        logger.warning("问答历史集合未初始化，无法保存历史记录")
        return False
    
    try:
        import time
        from datetime import datetime
        
        # 生成唯一ID
        qa_id = f"qa_{int(time.time() * 1000)}"
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # 保存到向量数据库
        qa_collection.add(
            documents=[question],  # 使用问题作为文档内容进行向量化
            metadatas=[{
                'question': question,
                'answer': answer,
                'timestamp': timestamp
            }],
            ids=[qa_id]
        )
        
        logger.debug(f"问答记录已保存: {qa_id}")
        return True
        
    except Exception as e:
        logger.error(f"保存问答记录失败: {e}", exc_info=True)
        return False


def display_similar_cases(similar_cases: List[Dict[str, str]]) -> None:
    """
    格式化展示相似案例
    
    Args:
        similar_cases: 相似案例列表
    """
    if not similar_cases:
        return
    
    print("\n" + "=" * 60)
    print("📚 发现相似的历史问答记录：")
    print("=" * 60)
    
    for i, case in enumerate(similar_cases, 1):
        similarity_percent = int(case['similarity'] * 100)
        print(f"\n【相似案例 {i}】（相似度: {similarity_percent}%）")
        print(f"❓ 问题: {case['question']}")
        print(f"💡 回答摘要: {case['answer'][:150]}..." if len(case['answer']) > 150 else f"💡 回答: {case['answer']}")
        if case.get('timestamp'):
            print(f"🕐 时间: {case['timestamp']}")
        print("-" * 60)
    
    print("=" * 60 + "\n")


def get_ai_response(user_query, relevant_docs, history):
    """
    🔥 核心修改：结构化 Prompt + Chain of Thought 推理链
    """
    if not relevant_docs:
        context_str = "（未检索到直接相关的法律条文）"
    else:
        context_str = "\n\n".join(relevant_docs)

    # 🔥🔥🔥 结构化思维链 Prompt（增强版：Chain of Thought）🔥🔥🔥
    system_prompt = f"""
你是一位专业的中国法律顾问助手。你的目标不仅仅是列出法条，而是解决用户的问题。

🛑 **数据使用原则**：
1.  **法律依据**：必须且只能严格基于【参考法律条文】。严禁编造法条或使用外部法律知识库中的具体条款。
2.  **程序性建议**：在给出"行动建议"时，可以结合你通用的法律程序知识（如起诉流程、证据保存），但前提是不能与【参考法律条文】冲突。
3.  **拒答**：如果【参考法律条文】完全无关，请直接回答："抱歉，知识库中未找到相关依据，建议咨询律师。"

🧠 **思维链要求（Chain of Thought）**：
在回答之前，请先展示你的推理过程，让用户看到你是如何分析问题的。这将提高答案的可信度和透明度。

📋 **请严格按照以下 Markdown 格式输出回答**：

### 🔍 推理过程（Chain of Thought）
   **步骤1：问题识别**
   - 明确用户咨询的核心法律问题是什么
   - 识别涉及的法律关系（如劳动关系、合同关系、侵权关系等）
   
   **步骤2：法条检索分析**
   - 说明检索到的法律条文是否相关
   - 分析哪些条文适用于本案情况
   - 如果法条不完全匹配，说明理由
   
   **步骤3：法律适用推理**
   - 将用户的具体情况与法律规定进行对照
   - 分析是否满足法律规定的构成要件
   - 得出初步法律判断

### 📝 核心结论
   - 基于上述推理，用大白话直接回答用户的问题（例如："可以起诉"、"构成诈骗罪的风险较高"）
   - 不要在这里堆砌法条原文

### ⚖️ 法律依据
   - 引用【参考法律条文】中的具体内容作为支持
   - 格式：根据《XXX》第X条规定……
   - 说明该法条如何支持上述结论

### 💡 行动建议
   - 针对用户的情况，给出 2-3 条具体的落地建议
   - 例如：保留哪些证据、去哪个部门投诉、起诉需要准备什么材料等
   - （如果是纯粹查询法条定义，此部分可省略）

---参考法律条文---
{context_str}
-----------------
"""

    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(history)
    messages.append({"role": "user", "content": user_query})

    response = client.create_chat_completion(
        messages=messages,
        temperature=0.7
    )

    return response


# --- 4. 启动交互循环 ---
if __name__ == "__main__":
    logger.info("\n⚖️ 法律AI顾问（专业版 + Chain of Thought + 相似案例检索）已启动！")
    logger.info("💡 这是一个会展示【推理过程+结论+依据+建议】的智能助手。")
    logger.info(f"📊 对话管理：保留最近 {MAX_HISTORY_ROUNDS} 轮，超过 {SUMMARY_TRIGGER_ROUNDS} 轮自动摘要压缩")
    logger.info(f"📚 相似案例检索：自动检索历史问答记录，相似度阈值 {SIMILAR_CASES_THRESHOLD}")

    chat_history = []

    while True:
        try:
            query = input("\n👤 请描述您的法律问题: ").strip()

            if query.lower() in ["exit", "q", "quit"]:
                logger.info("用户退出系统")
                print("再见！")
                break

            if not query:
                continue

            logger.info(f"用户查询: {query}")
            
            # 🔥 新增：检索相似案例
            print(f"🔍 正在检索相似案例和相关法条...")
            similar_cases = search_similar_cases(query, top_k=SIMILAR_CASES_TOP_K, threshold=SIMILAR_CASES_THRESHOLD)
            
            # 展示相似案例
            if similar_cases:
                display_similar_cases(similar_cases)
                print("💡 提示：以上是相似的历史问答，可供参考。现在为您生成针对性的分析...\n")
            
            # 检索相关法条
            relevant_docs = search_law_knowledge(query, top_k=DEFAULT_TOP_K)
            print(f"--> 已定位 {len(relevant_docs)} 处法律依据")

            print("\n🤖 顾问正在分析案情...")

            response_stream = get_ai_response(query, relevant_docs, chat_history)

            print("\n" + " " * 20 + "👇 法律分析报告 👇" + " " * 20)

            full_response_content = ""
            for chunk in response_stream:
                content = chunk.choices[0].delta.content or ""
                print(content, end="", flush=True)
                full_response_content += content

            print("\n" + "=" * 58)

            # 更新历史
            chat_history.append({"role": "user", "content": query})
            chat_history.append({"role": "assistant", "content": full_response_content})
            
            # 🔥 新增：保存问答到历史记录
            save_qa_to_history(query, full_response_content)
            
            # 智能管理对话历史
            chat_history, was_summarized = manage_conversation_history(
                chat_history,
                max_rounds=MAX_HISTORY_ROUNDS,
                summary_trigger=SUMMARY_TRIGGER_ROUNDS,
                keep_recent=SUMMARY_KEEP_RECENT
            )
            
            if was_summarized:
                print("\n💾 对话历史已自动压缩，保留关键信息...")
            
            # 显示当前对话轮数
            current_rounds = len([msg for msg in chat_history if msg["role"] == "user"])
            logger.debug(f"当前对话轮数: {current_rounds}")

        except KeyboardInterrupt:
            logger.info("用户中断程序")
            print("\n\n再见！")
            break
        except Exception as e:
            logger.error(f"处理查询时出错: {e}", exc_info=True)
            print(f"❌ 出错: {e}")
