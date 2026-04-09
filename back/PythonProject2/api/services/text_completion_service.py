"""
文本补全服务
使用LLM补全短文本的上下文信息，提升向量表征质量
"""

from typing import List, Dict, Any, Optional
from logger import get_logger
from api_client import get_qwen_client

logger = get_logger(__name__)


class TextCompletionService:
    """文本补全服务"""
    
    def __init__(self):
        """初始化文本补全服务"""
        self.llm_client = get_qwen_client()
        
        # 补全提示词模板
        self.completion_prompts = {
            "default": """请补全以下法律短文本，使其成为完整的法律概念描述。
只返回补全后的文本，不要添加任何解释。

短文本: {text}

补全后的文本:""",
            
            "legal_concept": """作为法律专家，请将以下法律概念补全为完整的法律定义和说明。
包括：定义、适用范围、相关法律条款、实际应用等。
只返回补全后的文本。

法律概念: {text}

补全后的文本:""",
            
            "legal_term": """请将以下法律术语补全为完整的法律术语解释。
包括：术语定义、法律依据、实际含义、相关案例等。
只返回补全后的文本。

法律术语: {text}

补全后的文本:""",
            
            "case_scenario": """请将以下法律案例场景补全为完整的案例描述。
包括：事实背景、法律问题、相关法律条款、可能的处理方式等。
只返回补全后的文本。

案例场景: {text}

补全后的文本:""",
        }
    
    def complete_text(
        self,
        text: str,
        prompt_type: str = "default",
        max_tokens: int = 500
    ) -> str:
        """
        补全短文本
        
        Args:
            text: 短文本
            prompt_type: 提示词类型
            max_tokens: 最大生成令牌数
        
        Returns:
            补全后的文本
        """
        logger.info(f"补全短文本: '{text}' (类型: {prompt_type})")
        
        # 获取提示词
        prompt_template = self.completion_prompts.get(prompt_type, self.completion_prompts["default"])
        prompt = prompt_template.format(text=text)
        
        try:
            # 调用LLM进行补全
            response = self.llm_client.create_chat_completion(
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=max_tokens,
                temperature=0.3  # 降低温度，使输出更稳定
            )
            
            # 提取补全文本
            completed_text = response.strip()
            
            if not completed_text:
                logger.warning(f"补全失败，返回原文本")
                return text
            
            logger.info(f"补全成功: '{completed_text[:100]}...'")
            return completed_text
            
        except Exception as e:
            logger.error(f"补全过程出错: {e}")
            return text
    
    def batch_complete_texts(
        self,
        texts: List[str],
        prompt_type: str = "default",
        max_tokens: int = 500
    ) -> List[str]:
        """
        批量补全文本
        
        Args:
            texts: 短文本列表
            prompt_type: 提示词类型
            max_tokens: 最大生成令牌数
        
        Returns:
            补全后的文本列表
        """
        logger.info(f"批量补全 {len(texts)} 个文本")
        
        completed_texts = []
        for i, text in enumerate(texts):
            logger.info(f"处理 {i+1}/{len(texts)}: {text}")
            completed = self.complete_text(text, prompt_type, max_tokens)
            completed_texts.append(completed)
        
        return completed_texts
    
    def complete_with_context(
        self,
        text: str,
        context: Optional[str] = None,
        prompt_type: str = "default"
    ) -> str:
        """
        基于上下文补全文本
        
        Args:
            text: 短文本
            context: 上下文信息
            prompt_type: 提示词类型
        
        Returns:
            补全后的文本
        """
        if context:
            # 如果提供了上下文，使用上下文辅助补全
            enhanced_prompt = f"""请基于以下上下文，补全法律短文本。

上下文: {context}

短文本: {text}

补全后的文本:"""
            
            try:
                response = self.llm_client.create_chat_completion(
                    messages=[
                        {
                            "role": "user",
                            "content": enhanced_prompt
                        }
                    ],
                    max_tokens=500,
                    temperature=0.3
                )
                
                completed_text = response.strip()
                return completed_text if completed_text else text
                
            except Exception as e:
                logger.error(f"基于上下文的补全失败: {e}")
                return self.complete_text(text, prompt_type)
        else:
            return self.complete_text(text, prompt_type)
    
    def get_completion_suggestions(self, text: str) -> Dict[str, str]:
        """
        获取多种补全建议
        
        Args:
            text: 短文本
        
        Returns:
            不同类型的补全建议
        """
        logger.info(f"生成多种补全建议: '{text}'")
        
        suggestions = {}
        
        for prompt_type in ["legal_concept", "legal_term", "case_scenario"]:
            try:
                completed = self.complete_text(text, prompt_type, max_tokens=300)
                suggestions[prompt_type] = completed
            except Exception as e:
                logger.warning(f"生成 {prompt_type} 补全失败: {e}")
                suggestions[prompt_type] = text
        
        return suggestions


# 全局实例
_text_completion_service = None


def get_text_completion_service() -> TextCompletionService:
    """获取文本补全服务实例"""
    global _text_completion_service
    if _text_completion_service is None:
        _text_completion_service = TextCompletionService()
    return _text_completion_service


if __name__ == "__main__":
    # 测试文本补全
    print("=" * 100)
    print("文本补全服务测试")
    print("=" * 100)
    
    service = TextCompletionService()
    
    # 测试短文本
    test_texts = [
        "一夫一妻",
        "工伤赔偿",
        "劳动合同纠纷",
        "股东权利"
    ]
    
    print(f"\n单个文本补全测试:")
    print("-" * 100)
    
    for text in test_texts[:2]:  # 只测试前2个
        print(f"\n原始文本: {text}")
        
        # 使用法律概念补全
        completed = service.complete_text(text, prompt_type="legal_concept")
        print(f"补全后: {completed[:200]}...")
    
    print("\n✅ 文本补全服务测试完成")
