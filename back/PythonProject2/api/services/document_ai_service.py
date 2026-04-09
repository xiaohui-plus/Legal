"""
文档AI智能分析服务
使用通义千问对文档进行深度分析和审查
"""

import logging
from typing import Dict, List, Optional, Any
from pathlib import Path

from api_client import get_qwen_client, get_tencent_yuanqi_client
from config_loader import get_config

logger = logging.getLogger(__name__)


class DocumentAIService:
    """文档AI智能分析服务"""
    
    def __init__(self):
        # 直接使用通义千问进行文档分析
        try:
            self.client = get_qwen_client()
            logger.info("使用通义千问进行文档分析")
        except Exception as e:
            logger.error(f"通义千问初始化失败: {e}")
            raise
    
    def analyze_document(self, file_content: str, file_type: str, document_type: str = "general", sensitivity: str = "medium", custom_rule: Optional[str] = None) -> Dict[str, Any]:
        """
        使用AI分析文档内容
        
        Args:
            file_content: 文档文本内容
            file_type: 文件类型 (pdf, docx, txt等)
            document_type: 文档类型 (general, rental, labor, divorce, will, custom等)
            sensitivity: 敏感级别 (high, medium, low)
            custom_rule: 自定义审查规则（仅当document_type为custom时使用）
            
        Returns:
            AI分析结果，包含风险评估、问题列表、修改建议等
        """
        try:
            # 构建系统提示词
            system_prompt = self._build_analysis_prompt(document_type, sensitivity, custom_rule)
            
            # 构建用户消息
            if document_type == "custom":
                user_message = f"""请对以下文档进行专业审查和分析：

【文档类型】{self._get_document_type_name(document_type)}
【文件格式】{file_type.upper()}

【文档内容】
{file_content[:8000]}  # 限制内容长度，避免超出token限制

请按照系统提示的要求，对该文档进行全面审查，并以JSON格式返回分析结果。"""
            else:
                user_message = f"""请对以下法律文书进行专业审查和分析：

【文档类型】{self._get_document_type_name(document_type)}
【文件格式】{file_type.upper()}

【文档内容】
{file_content[:8000]}  # 限制内容长度，避免超出token限制

请按照系统提示的要求，对该文档进行全面审查，并以JSON格式返回分析结果。"""
            
            # 调用AI进行分析
            messages = [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message}
            ]
            
            response = self.client.create_chat_completion(
                messages=messages,
                temperature=0.3,
                max_tokens=4000
            )
            
            # 解析AI返回的结果
            result = self._parse_ai_response(response)
            return result
            
        except Exception as e:
            logger.error(f"AI文档分析失败: {e}", exc_info=True)
            return self._get_fallback_result(str(e))
    
    def _build_analysis_prompt(self, document_type: str, sensitivity: str = "medium", custom_rule: Optional[str] = None) -> str:
        """构建分析提示词"""
        
        # 添加敏感级别说明
        sensitivity_prompt = f"\n\n【审查敏感级别】{self._get_sensitivity_name(sensitivity)}\n\n"
        
        # 如果是自定义规则，使用通用审查提示词
        if document_type == "custom" and custom_rule:
            base_prompt = """你是一位专业的内容审查专家，拥有丰富的文档分析经验。

你的任务是对用户上传的文档按照用户指定的规则进行全面、专业的审查分析，识别问题并提供修改建议。

## 输出格式要求

请以JSON格式返回分析结果，格式如下：

```json
{
    "total_issues": 8,
    "risk_summary": "该文档主要存在格式不规范、内容不完整等问题...",
    "issues": [
        {
            "id": 0,
            "level": "high",
            "title": "问题标题",
            "type": "内容问题-高风险",
            "desc": "详细描述问题...",
            "suggestion": "具体的修改建议...",
            "position": null
        }
    ]
}
```

级别说明：
- high: 高风险，需要重点修改
- medium: 中风险，需要修改完善
- low: 低风险，建议优化

请确保返回的是有效的JSON格式。"""
            
            custom_prompt = f"\n\n用户自定义审查规则：\n{custom_rule}\n\n请严格按照用户指定的规则进行审查分析。"
            return base_prompt + sensitivity_prompt + custom_prompt
        else:
            # 法律文书审查提示词
            base_prompt = """你是一位资深的法律文档审查专家，拥有丰富的合同审查和法律文书分析经验。

你的任务是对用户上传的法律文书进行全面、专业的审查分析，识别潜在风险，并提供修改建议。

## 审查维度

1. **合规性审查**
   - 检查是否符合相关法律法规
   - 识别违反强制性规定的条款
   - 评估法律效力和可执行性

2. **风险条款识别**
   - 识别对一方明显不利的条款
   - 发现模糊不清、容易产生歧义的表述
   - 找出缺失的重要条款

3. **格式规范检查**
   - 检查文档结构是否完整
   - 验证必要要素是否齐全
   - 检查金额、日期等关键信息的规范性

4. **逻辑一致性检查**
   - 检查条款之间是否存在矛盾
   - 验证权利义务是否对等
   - 评估违约责任是否合理

## 输出格式要求

请以JSON格式返回分析结果，格式如下：

```json
{
    "total_issues": 8,
    "risk_summary": "该合同整体风险等级为中等，主要存在付款条款不规范、违约责任缺失等问题...",
    "issues": [
        {
            "id": 0,
            "level": "high",
            "title": "问题标题",
            "type": "风险条款-高风险",
            "desc": "详细描述问题...",
            "suggestion": "具体的修改建议...",
            "position": null
        }
    ]
}
```

级别说明：
- high: 高风险，可能导致严重法律后果
- medium: 中风险，需要修改完善
- low: 低风险，建议优化

请确保返回的是有效的JSON格式。"""
            
            # 根据文档类型添加特定提示
            type_specific_prompts = {
                "rental": "\n\n这是租赁合同，请特别关注：租金支付方式、押金退还条件、房屋维修责任、提前解约条款等。",
                "labor": "\n\n这是劳动合同，请特别关注：试用期约定、工资支付、社保缴纳、竞业限制、解除条件等。",
                "divorce": "\n\n这是离婚协议，请特别关注：财产分割、子女抚养、探视权、债务承担等。",
                "will": "\n\n这是遗嘱，请特别关注：遗嘱形式合法性、继承人指定、财产范围、见证人要求等。",
                "loan": "\n\n这是借款合同，请特别关注：利率约定、还款方式、担保条款、逾期责任等。"
            }
            return base_prompt + sensitivity_prompt + type_specific_prompts.get(document_type, "")
    
    def _get_document_type_name(self, document_type: str) -> str:
        """获取文档类型中文名"""
        type_names = {
            "general": "通用合同",
            "rental": "租赁合同",
            "labor": "劳动合同",
            "divorce": "离婚协议",
            "will": "遗嘱",
            "loan": "借款合同",
            "custom": "自定义规则"
        }
        return type_names.get(document_type, "未知类型")
    
    def _get_sensitivity_name(self, sensitivity: str) -> str:
        """获取敏感级别中文名"""
        sensitivity_names = {
            "high": "高（严格审查）",
            "medium": "中（平衡审查）",
            "low": "低（宽松审查）"
        }
        return sensitivity_names.get(sensitivity, "中（平衡审查）")
    
    def _parse_ai_response(self, response: str) -> Dict[str, Any]:
        """解析AI返回的响应"""
        import json
        import re
        
        try:
            # 尝试直接解析JSON
            result = json.loads(response)
            return result
        except json.JSONDecodeError:
            # 如果直接解析失败，尝试从文本中提取JSON
            try:
                # 查找JSON代码块
                json_match = re.search(r'```json\s*(.*?)\s*```', response, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group(1))
                    return result
                
                # 查找花括号包裹的内容
                json_match = re.search(r'\{.*\}', response, re.DOTALL)
                if json_match:
                    result = json.loads(json_match.group(0))
                    return result
            except Exception as e:
                logger.warning(f"JSON解析失败: {e}")
        
        # 如果解析失败，返回文本格式的结果
        return {
            "total_issues": 1,
            "risk_summary": "AI分析完成，但返回格式非标准JSON",
            "issues": [
                {
                    "id": 0,
                    "level": "medium",
                    "title": "AI分析结果",
                    "type": "AI分析",
                    "desc": response[:500],
                    "suggestion": "请查看完整分析内容",
                    "position": None
                }
            ]
        }
    
    def _get_fallback_result(self, error_msg: str) -> Dict[str, Any]:
        """获取失败时的默认结果"""
        return {
            "total_issues": 1,
            "risk_summary": f"AI分析服务暂时不可用: {error_msg}",
            "issues": [
                {
                    "id": 0,
                    "level": "medium",
                    "title": "分析服务异常",
                    "type": "系统提示",
                    "desc": f"AI分析服务暂时不可用，错误信息: {error_msg}",
                    "suggestion": "请稍后重试，或联系管理员检查AI服务配置",
                    "position": None
                }
            ]
        }


# 单例实例
document_ai_service = DocumentAIService()
