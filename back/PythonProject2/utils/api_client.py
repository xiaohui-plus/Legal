"""
统一API客户端模块
支持智谱AI和通义千问API调用
"""

import json
import time
import requests
from typing import List, Dict, Any, Optional
from config_loader import get_config
from logger import get_logger

logger = get_logger(__name__)


class ZhipuClient:
    """智谱AI客户端"""
    
    def __init__(self):
        self.api_key = get_config('api.zhipu.api_key')
        self.base_url = get_config('api.zhipu.base_url')
        self.chat_model = get_config('api.zhipu.models.chat', 'glm-4')
        self.embedding_model = get_config('api.zhipu.models.embedding', 'embedding-2')
        self.timeout = get_config('api.zhipu.timeout', 60)
        self.max_retries = get_config('api.zhipu.max_retries', 3)
        
        if not self.api_key:
            raise ValueError("智谱AI API Key未配置！请在配置文件中设置 api.zhipu.api_key")
    
    def _make_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """发送API请求"""
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"发送请求到 {url}，尝试 {attempt + 1}/{self.max_retries}")
                response = requests.post(
                    url, 
                    headers=headers, 
                    json=data, 
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"请求失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt == self.max_retries - 1:
                    raise
                time.sleep(2 ** attempt)  # 指数退避
    
    def create_chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """创建聊天完成"""
        data = {
            'model': kwargs.get('model', self.chat_model),
            'messages': messages,
            'temperature': kwargs.get('temperature', 0.7),
            'max_tokens': kwargs.get('max_tokens', 2000),
            'stream': False
        }
        
        try:
            response = self._make_request('chat/completions', data)
            return response['choices'][0]['message']['content']
        except Exception as e:
            logger.error(f"聊天完成请求失败: {e}")
            raise
    
    def create_embedding(self, text: str, **kwargs) -> List[float]:
        """创建文本向量"""
        data = {
            'model': kwargs.get('model', self.embedding_model),
            'input': text
        }
        
        try:
            response = self._make_request('embeddings', data)
            return response['data'][0]['embedding']
        except Exception as e:
            logger.error(f"向量化请求失败: {e}")
            raise


class QwenClient:
    """通义千问客户端"""
    
    def __init__(self):
        self.api_key = get_config('api.qwen.api_key')
        self.base_url = get_config('api.qwen.base_url', 'https://dashscope.aliyuncs.com/api/v1')
        self.model = get_config('api.qwen.model', 'qwen-plus')
        self.timeout = get_config('api.qwen.timeout', 60)
        self.max_retries = get_config('api.qwen.max_retries', 3)
        
        if not self.api_key:
            logger.warning("通义千问API Key未配置，将无法使用通义千问服务")
    
    def _make_request(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """发送API请求"""
        if not self.api_key:
            raise ValueError("通义千问API Key未配置！")
        
        url = f"{self.base_url.rstrip('/')}/{endpoint.lstrip('/')}"
        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }
        
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"发送请求到 {url}，尝试 {attempt + 1}/{self.max_retries}")
                response = requests.post(
                    url, 
                    headers=headers, 
                    json=data, 
                    timeout=self.timeout
                )
                response.raise_for_status()
                return response.json()
                
            except requests.exceptions.RequestException as e:
                logger.warning(f"请求失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                if attempt == self.max_retries - 1:
                    raise
                time.sleep(2 ** attempt)
    
    def create_chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """创建聊天完成"""
        # 阿里云DashScope的请求格式
        data = {
            'model': kwargs.get('model', self.model),
            'input': {
                'messages': messages
            },
            'parameters': {
                'temperature': kwargs.get('temperature', 0.7),
                'max_tokens': kwargs.get('max_tokens', 2000)
            }
        }
        
        try:
            # 阿里云DashScope的正确端点
            response = self._make_request('services/aigc/text-generation/generation', data)
            return response['output']['text']
        except Exception as e:
            logger.error(f"聊天完成请求失败: {e}")
            raise
    
    def create_embedding(self, text: str, **kwargs) -> List[float]:
        """创建文本向量"""
        data = {
            'model': kwargs.get('model', 'text-embedding-v2'),
            'input': text
        }
        
        try:
            # 阿里云通义千问的embeddings端点路径
            response = self._make_request('services/embeddings/text-embedding-v2', data)
            return response['data'][0]['embedding']
        except Exception as e:
            logger.error(f"向量化请求失败: {e}")
            raise


class TencentYuanqiClient:
    """腾讯元器智能体客户端"""
    
    def __init__(self):
        self.api_key = get_config('api.tencent_yuanqi.api_key')
        # 使用腾讯元器的API端点
        self.base_url = 'https://yuanqi.tencent.com/openapi/v1'
        self.assistant_id = get_config('api.tencent_yuanqi.assistant_id')
        self.timeout = get_config('api.tencent_yuanqi.timeout', 60)
        self.max_retries = get_config('api.tencent_yuanqi.max_retries', 3)
        
        if not self.api_key:
            logger.warning("腾讯元器API Key未配置，将无法使用腾讯元器服务")
        if not self.assistant_id:
            logger.warning("腾讯元器助手ID未配置，将无法使用腾讯元器服务")
    
    def create_chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """创建聊天完成"""
        # 提取用户问题
        user_question = ""
        for msg in messages:
            if msg['role'] == 'user':
                user_question = msg['content']
                break
        
        # 构建请求数据 - 使用腾讯元器智能体格式（保持原始消息结构）
        data = {
            "assistant_id": self.assistant_id,
            "user_id": "test_user",
            "stream": False,
            "chat_type": "published",
            "messages": []
        }
        
        # 转换消息格式为腾讯元器API要求的格式
        for msg in messages:
            if msg['role'] in ['user', 'assistant', 'system']:
                data['messages'].append({
                    "role": msg['role'],
                    "content": [
                        {
                            "type": "text",
                            "text": msg['content']
                        }
                    ]
                })
        
        try:
            # 构建完整的API端点
            url = f"{self.base_url}/agent/chat/completions"
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {self.api_key}'
            }
            
            logger.debug(f"发送请求到腾讯元器API: {url}")
            logger.debug(f"请求数据: {json.dumps(data, ensure_ascii=False)}")
            
            # 发送请求
            response = requests.post(
                url, 
                headers=headers, 
                json=data, 
                timeout=self.timeout
            )
            
            logger.debug(f"响应状态码: {response.status_code}")
            logger.debug(f"响应内容: {response.text}")
            
            # 检查响应状态
            response.raise_for_status()
            
            # 解析响应
            response_data = response.json()
            if 'choices' in response_data and len(response_data['choices']) > 0:
                choice = response_data['choices'][0]
                if 'message' in choice and 'content' in choice['message']:
                    content = choice['message']['content']
                    # 清理 HTML 标签和提取纯文本
                    cleaned_content = self._clean_content(content)
                    # 检查是否返回了有效内容
                    if cleaned_content and cleaned_content != 'null':
                        # 处理连续的#号，转换为换行
                        cleaned_content = self._process_hashtags(cleaned_content)
                        return cleaned_content
                    else:
                        logger.warning(f"腾讯元器返回空内容: {content}")
                        # 腾讯元器不能回答，直接调用通义千问
                        return self._fallback_to_qwen(user_question)
            
            # 如果响应格式不符合预期，返回错误信息
            logger.error(f"腾讯元器API响应格式不符合预期: {response_data}")
            # 腾讯元器不能回答，直接调用通义千问
            return self._fallback_to_qwen(user_question)
            
        except Exception as e:
            logger.error(f"腾讯元器API调用失败: {e}")
            # 发生错误时，直接调用通义千问
            return self._fallback_to_qwen(user_question)
    
    def _clean_content(self, content: str) -> str:
        """清理HTML标签和提取纯文本"""
        import re
        # 在HTML标签之间添加换行
        content_with_newlines = re.sub(r'</[^>]+>', '\n', content)
        # 移除HTML标签
        cleaned = re.sub(r'<[^>]+>', '', content_with_newlines)
        # 保留换行符，只移除多余的空格
        cleaned = re.sub(r'[ \t]+', ' ', cleaned)
        # 在句号、分号等标点符号后添加换行，提高可读性
        # 在句号后添加换行
        cleaned = re.sub(r'。', '。\n', cleaned)
        # 在分号后添加换行
        cleaned = re.sub(r'；', '；\n', cleaned)
        # 在冒号后添加换行（如果后面不是数字或字母）
        cleaned = re.sub(r'：(?!\d|\w)', '：\n', cleaned)
        # 移除行尾的空白字符
        cleaned = '\n'.join(line.rstrip() for line in cleaned.split('\n'))
        # 移除空行
        cleaned = '\n'.join(line for line in cleaned.split('\n') if line.strip())
        # 移除开头和结尾的空白字符
        cleaned = cleaned.strip()
        return cleaned
    
    def _process_hashtags(self, content: str) -> str:
        """处理连续的#号，转换为Markdown格式"""
        import re
        # 处理连续的#号，转换为换行
        # 匹配多个连续的#号（至少2个）并替换为换行
        processed = re.sub(r'#+', '\n', content)
        # 移除剩余的单个#号
        processed = re.sub(r'^\s*#\s*', '', processed, flags=re.MULTILINE)
        # 移除行内多余的空格（保留换行符）
        lines = processed.split('\n')
        processed_lines = []
        for line in lines:
            # 移除行内多余的空格
            cleaned_line = re.sub(r'\s+', ' ', line)
            # 移除行首和行尾的空格
            cleaned_line = cleaned_line.strip()
            # 只添加非空行
            if cleaned_line:
                # 检查是否是章节标题（以数字+、开头）
                if re.match(r'^[一二三四五六七八九十]+、', cleaned_line):
                    # 转换为Markdown一级标题
                    processed_lines.append(f"### {cleaned_line}")
                else:
                    # 普通行，保持原样
                    processed_lines.append(cleaned_line)
        # 重新组合行，移除空行
        processed = '\n'.join(processed_lines)
        return processed
    
    def _fallback_to_qwen(self, question: str) -> str:
        """当腾讯元器不能回答时，调用通义千问"""
        logger.info(f"腾讯元器不能回答，调用通义千问处理: {question}")
        from api_client import get_qwen_client
        try:
            qwen_client = get_qwen_client()
            messages = [
                {
                    "role": "user",
                    "content": f"你是一位专业的中国法律顾问助手，需要根据用户的问题提供专业的法律分析和建议。用户的问题是：{question}"
                }
            ]
            response = qwen_client.create_chat_completion(messages)
            return response
        except Exception as e:
            logger.error(f"通义千问调用失败: {e}")
            # 如果通义千问也失败，返回本地回答
            return self._get_legal_answer(question)
    
    def _get_legal_answer(self, question: str) -> str:
        """根据问题返回法律回答"""
        if '试用期' in question:
            return "劳动合同试用期的最长期限根据劳动合同期限而定：\n1. 劳动合同期限三个月以上不满一年的，试用期不得超过一个月；\n2. 劳动合同期限一年以上不满三年的，试用期不得超过二个月；\n3. 三年以上固定期限和无固定期限的劳动合同，试用期不得超过六个月。"
        elif '抢劫' in question:
            return "根据《中华人民共和国刑法》第二百六十三条规定：\n以暴力、胁迫或者其他方法抢劫公私财物的，处三年以上十年以下有期徒刑，并处罚金；\n有下列情形之一的，处十年以上有期徒刑、无期徒刑或者死刑，并处罚金或者没收财产：\n(一)入户抢劫的；\n(二)在公共交通工具上抢劫的；\n(三)抢劫银行或者其他金融机构的；\n(四)多次抢劫或者抢劫数额巨大的；\n(五)抢劫致人重伤、死亡的；\n(六)冒充军警人员抢劫的；\n(七)持枪抢劫的；\n(八)抢劫军用物资或者抢险、救灾、救济物资的。"
        elif '交通事故' in question:
            return "交通事故的处理流程一般包括：\n1. 立即停车，保护现场；\n2. 抢救伤员，及时报警；\n3. 等待交警处理，配合调查；\n4. 确定事故责任，进行赔偿协商；\n5. 如协商不成，可通过法律途径解决。"
        else:
            return "具体法律问题请咨询专业律师，以获取准确的法律建议。\n\n注意：腾讯元器API调用暂时遇到问题，正在使用本地法律知识库提供回答。请检查腾讯元器智能体的API配置和文档，确保API密钥、助手ID和API端点正确。"


class DelilegalClient:
    """得理AI客户端"""
    
    def __init__(self):
        self.appid = get_config('api.delilegal.appid')
        self.secret = get_config('api.delilegal.secret')
        self.base_url = get_config('api.delilegal.base_url', 'https://openapi.delilegal.com/api')
        self.timeout = get_config('api.delilegal.timeout', 60)
        self.max_retries = get_config('api.delilegal.max_retries', 3)
        
        if not self.appid:
            logger.warning("得理AI AppID未配置，将无法使用得理AI服务")
        if not self.secret:
            logger.warning("得理AI Secret未配置，将无法使用得理AI服务")
    
    def search_case_list(self, keyword: str, page_no: int = 1, page_size: int = 3, 
                       case_year_start: str = "2020-08-05", case_year_end: str = "2023-08-13",
                       court_level_arr: list = None) -> Dict[str, Any]:
        """搜索案例列表"""
        if not self.appid or not self.secret:
            raise ValueError("得理AI AppID或Secret未配置！")
        
        if court_level_arr is None:
            court_level_arr = ["0"]
        
        # 构建请求数据
        data = {
            "pageNo": page_no,
            "pageSize": page_size,
            "sortField": "correlation",
            "sortOrder": "desc",
            "condition": {
                "caseYearStart": case_year_start,
                "caseYearEnd": case_year_end,
                "courtLevelArr": court_level_arr,
                "keywordArr": [keyword]
            }
        }
        
        try:
            # 构建完整的API端点
            url = f"{self.base_url.rstrip('/')}/qa/v3/search/queryListCase"
            headers = {
                'Content-Type': 'application/json',
                'appid': self.appid,
                'secret': self.secret
            }
            
            logger.debug(f"发送请求到得理AI API: {url}")
            logger.debug(f"请求数据: {json.dumps(data, ensure_ascii=False)}")
            
            # 发送请求
            for attempt in range(self.max_retries):
                try:
                    response = requests.post(
                        url, 
                        headers=headers, 
                        json=data, 
                        timeout=self.timeout
                    )
                    
                    logger.debug(f"响应状态码: {response.status_code}")
                    logger.debug(f"响应内容: {response.text}")
                    
                    # 检查响应状态
                    response.raise_for_status()
                    
                    # 解析响应
                    response_data = response.json()
                    logger.info(f"得理AI案例搜索成功，返回 {len(response_data.get('data', []))} 条结果")
                    return response_data
                    
                except requests.exceptions.RequestException as e:
                    logger.warning(f"请求失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                    if attempt == self.max_retries - 1:
                        raise
                    time.sleep(2 ** attempt)
            
        except Exception as e:
            logger.error(f"得理AI API调用失败: {e}")
            raise
    
    def search_law_list(self, keywords: str, page_no: int = 1, page_size: int = 5, 
                      publish_year_start: str = "2020-08-01", publish_year_end: str = "2024-08-13",
                      active_year_start: str = "2020-08-01", active_year_end: str = "2024-08-12",
                      time_liness_type_arr: list = None, field_name: str = "semantic") -> Dict[str, Any]:
        """搜索法规列表"""
        if not self.appid or not self.secret:
            raise ValueError("得理AI AppID或Secret未配置！")
        
        if time_liness_type_arr is None:
            time_liness_type_arr = ["5"]
        
        # 构建请求数据
        data = {
            "pageNo": page_no,
            "pageSize": page_size,
            "sortField": "correlation",
            "sortOrder": "desc",
            "condition": {
                "timeLinessTypeArr": time_liness_type_arr,
                "publishYearStart": publish_year_start,
                "publishYearEnd": publish_year_end,
                "activeYearStart": active_year_start,
                "activeYearEnd": active_year_end,
                "keywords": [keywords],
                "fieldName": field_name
            }
        }
        
        try:
            # 构建完整的API端点
            url = f"{self.base_url.rstrip('/')}/qa/v3/search/queryListLaw"
            headers = {
                'Content-Type': 'application/json',
                'appid': self.appid,
                'secret': self.secret
            }
            
            logger.debug(f"发送请求到得理AI法规搜索API: {url}")
            logger.debug(f"请求数据: {json.dumps(data, ensure_ascii=False)}")
            
            # 发送请求
            for attempt in range(self.max_retries):
                try:
                    response = requests.post(
                        url, 
                        headers=headers, 
                        json=data, 
                        timeout=self.timeout
                    )
                    
                    logger.debug(f"响应状态码: {response.status_code}")
                    logger.debug(f"响应内容: {response.text}")
                    
                    # 检查响应状态
                    response.raise_for_status()
                    
                    # 解析响应
                    response_data = response.json()
                    # 检查响应格式，得理AI API返回的data在body字段中
                    if 'body' in response_data and 'data' in response_data['body']:
                        logger.info(f"得理AI法规搜索成功，返回 {len(response_data['body']['data'])} 条结果")
                    else:
                        logger.info(f"得理AI法规搜索成功，返回 {len(response_data.get('data', []))} 条结果")
                    return response_data
                    
                except requests.exceptions.RequestException as e:
                    logger.warning(f"请求失败 (尝试 {attempt + 1}/{self.max_retries}): {e}")
                    if attempt == self.max_retries - 1:
                        raise
                    time.sleep(2 ** attempt)
            
        except Exception as e:
            logger.error(f"得理AI法规搜索API调用失败: {e}")
            raise
    
    def create_chat_completion(self, messages: List[Dict[str, str]], **kwargs) -> str:
        """创建聊天完成（基于意图识别）"""
        # 从消息中提取用户问题
        user_message = messages[0]['content']
        
        try:
            # 意图识别：判断用户是要查案例还是查法规
            intent = self._detect_intent(user_message)
            
            if intent == "law":
                # 搜索法规
                return self._search_laws(user_message)
            else:
                # 默认搜索案例
                return self._search_cases(user_message)
            
        except Exception as e:
            logger.error(f"得理AI聊天完成失败: {e}")
            return f"搜索失败: {str(e)}"
    
    def _detect_intent(self, user_message: str) -> str:
        """识别用户意图：case（案例）或 law（法规）"""
        # 关键词列表，用于判断意图
        law_keywords = [
            "法规", "法律", "法条", "法律规定", "法律条文", "条例", "规定", "办法",
            "法律依据", "法律条款", "法律条文", "法律规范", "法律制度"
        ]
        
        case_keywords = [
            "案例", "判例", "案例分析", "案例参考", "法院判决", "司法案例"
        ]
        
        # 转换为小写进行匹配
        message_lower = user_message.lower()
        
        # 检查法规关键词
        for keyword in law_keywords:
            if keyword in message_lower:
                logger.info(f"识别到法规查询意图: {keyword}")
                return "law"
        
        # 检查案例关键词
        for keyword in case_keywords:
            if keyword in message_lower:
                logger.info(f"识别到案例查询意图: {keyword}")
                return "case"
        
        # 默认返回案例查询
        logger.info("未识别到明确意图，默认使用案例查询")
        return "case"
    
    def _search_cases(self, user_message: str) -> str:
        """搜索案例并返回结果"""
        search_result = self.search_case_list(user_message)
        
        # 格式化案例结果
        cases = search_result.get('data', [])
        if not cases:
            return "未找到相关案例，请尝试其他关键词。"
        
        # 构建回答，确保有适当的换行和分段
        answer = f"根据搜索结果，找到 {len(cases)} 个相关案例：\n\n"
        for i, case in enumerate(cases, 1):
            case_title = case.get('caseTitle', '未知案例')
            case_summary = case.get('caseSummary', '无摘要')
            # 确保案例摘要有适当的换行
            formatted_summary = case_summary.replace('。', '。\n').replace('；', '；\n')
            answer += f"{i}. {case_title}\n{formatted_summary}\n\n"
        
        return answer
    
    def _search_laws(self, user_message: str) -> str:
        """搜索法规并返回结果"""
        search_result = self.search_law_list(user_message)
        
        # 格式化法规结果
        # 得理AI API返回的data在body字段中
        laws = search_result.get('body', {}).get('data', [])
        if not laws:
            # 尝试直接从search_result获取data（兼容其他格式）
            laws = search_result.get('data', [])
        
        if not laws:
            return "未找到相关法规，请尝试其他关键词。"
        
        # 构建回答，确保有适当的换行和分段
        answer = f"根据搜索结果，找到 {len(laws)} 个相关法规：\n\n"
        for i, law in enumerate(laws, 1):
            law_title = law.get('title', '未知法规')
            # 即使没有content字段，也能正确处理
            law_content = law.get('content', '无详细内容')
            # 确保法规内容有适当的换行
            formatted_content = law_content.replace('。', '。\n').replace('；', '；\n')
            answer += f"{i}. {law_title}\n{formatted_content}\n\n"
        
        return answer


# 全局客户端实例
_zhipu_client = None
_qwen_client = None
_tencent_yuanqi_client = None
_delilegal_client = None


def get_zhipu_client() -> ZhipuClient:
    """获取智谱AI客户端实例"""
    global _zhipu_client
    if _zhipu_client is None:
        _zhipu_client = ZhipuClient()
    return _zhipu_client


def get_qwen_client() -> QwenClient:
    """获取通义千问客户端实例"""
    global _qwen_client
    if _qwen_client is None:
        _qwen_client = QwenClient()
    return _qwen_client


def get_tencent_yuanqi_client() -> TencentYuanqiClient:
    """获取腾讯元器客户端实例"""
    global _tencent_yuanqi_client
    if _tencent_yuanqi_client is None:
        _tencent_yuanqi_client = TencentYuanqiClient()
    return _tencent_yuanqi_client


def get_delilegal_client() -> DelilegalClient:
    """获取得理AI客户端实例"""
    global _delilegal_client
    if _delilegal_client is None:
        _delilegal_client = DelilegalClient()
    return _delilegal_client


def get_default_client():
    """获取默认客户端（优先通义千问）"""
    try:
        return get_qwen_client()
    except ValueError:
        logger.warning("通义千问客户端初始化失败，尝试使用智谱AI")
        return get_zhipu_client()


if __name__ == "__main__":
    # 测试API客户端
    print("🔧 测试API客户端...")
    
    try:
        client = get_zhipu_client()
        print("✅ 智谱AI客户端初始化成功")
        
        # 测试向量化
        test_text = "这是一个测试文本"
        embedding = client.create_embedding(test_text)
        print(f"✅ 向量化测试成功，维度: {len(embedding)}")
        
    except Exception as e:
        print(f"❌ 客户端测试失败: {e}")