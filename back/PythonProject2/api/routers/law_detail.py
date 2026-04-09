"""
法律条文详情路由
提供法律条文详情、AI分析、类案推荐等功能
"""

from fastapi import APIRouter, Query, HTTPException, Path
from typing import Optional, Dict, Any, List
from logger import get_logger
from api.utils import success_response, error_response
from chroma_search_service import get_search_service
from api_client import get_qwen_client

logger = get_logger(__name__)

router = APIRouter(prefix="/api/law-detail", tags=["法律条文详情"])


@router.get("/{article_id}", summary="获取法律条文详情")
async def get_law_detail(
    article_id: str = Path(..., description="条文ID"),
    law_name: Optional[str] = Query(None, description="法律名称（可选，用于精确匹配）")
):
    """
    获取法律条文的详细信息
    
    - **article_id**: 条文编号（如：第一千零六十四条）
    - **law_name**: 法律名称（可选，用于精确匹配）
    
    返回条文的基本信息、AI分析、使用热度等
    """
    try:
        logger.info(f"获取法律条文详情: {article_id}, 法律: {law_name}")
        
        search_service = get_search_service()
        
        # 1. 获取条文基本信息
        filters = {"article": article_id}
        if law_name:
            filters["source"] = law_name
        
        results = search_service.search_by_metadata(filters, limit=1)
        
        if not results:
            return error_response(
                message=f"未找到条文: {article_id}",
                code=404
            )
        
        result = results[0]
        metadata = result['metadata']
        
        # 2. 构建基础条文数据
        law_detail = {
            "id": result['id'],
            "law_name": metadata.get('law_name', ''),
            "article_id": metadata.get('article_id', ''),
            "law_type": "original",  # 默认为原文
            "content": result['pure_text'],
            "chapter": metadata.get('chapter', ''),
            "part": metadata.get('part', ''),
            "section": metadata.get('section', ''),
            "effective_date": "2021-01-01",  # 默认值，可从元数据扩展
            "status": "现行有效",  # 默认值
            "citation_count": 1420,  # 默认值，可从数据库扩展
            "similarity": 0.95,  # 搜索结果中的相似度
            "relevance_score": 95  # 相关性百分比
        }
        
        # 3. 获取 AI 分析（调用 LLM）
        ai_analysis_raw = await _get_ai_analysis(result['pure_text'], metadata.get('law_name', ''))
        
        # 4. 构建 AI 分析数据结构
        ai_analysis = {
            "ai_summary": {
                "core_principle": ai_analysis_raw.get('core_principle', ''),
                "key_points": ai_analysis_raw.get('key_points', []),
                "risk_analysis": ai_analysis_raw.get('risk_analysis', '')
            },
            "judicial_interpretations": ai_analysis_raw.get('judicial_interpretations', []),
            "similar_cases": ai_analysis_raw.get('similar_cases', []),
            "lawyer_tips": ai_analysis_raw.get('lawyer_tips', [])
        }
        
        # 5. 获取使用热度数据
        usage_stats = _get_usage_stats()
        
        return success_response(
            data={
                "law": law_detail,
                "ai_analysis": ai_analysis,
                "usage_stats": {
                    "usage_trend": usage_stats.get('usage_trend', [])
                }
            },
            message="成功获取法律条文详情"
        )
        
    except Exception as e:
        logger.error(f"获取法律条文详情失败: {e}", exc_info=True)
        return error_response(
            message="获取详情失败，请稍后重试",
            code=500,
            error=str(e)
        )


@router.get("/{article_id}/analysis", summary="获取法律条文的AI分析")
async def get_law_analysis(
    article_id: str = Path(..., description="条文ID"),
    law_name: Optional[str] = Query(None, description="法律名称")
):
    """
    获取法律条文的 AI 智慧分析
    
    包括：核心原则、关键要点、风险分析、司法解释、类案推荐、律师建议等
    """
    try:
        logger.info(f"获取法律条文AI分析: {article_id}")
        
        search_service = get_search_service()
        
        # 获取条文内容
        filters = {"article": article_id}
        if law_name:
            filters["source"] = law_name
        
        results = search_service.search_by_metadata(filters, limit=1)
        
        if not results:
            return error_response(
                message=f"未找到条文: {article_id}",
                code=404
            )
        
        result = results[0]
        
        # 获取 AI 分析
        ai_analysis_raw = await _get_ai_analysis(result['pure_text'], result['metadata'].get('law_name', ''))
        
        # 构建 AI 分析数据结构
        ai_analysis = {
            "ai_summary": {
                "core_principle": ai_analysis_raw.get('core_principle', ''),
                "key_points": ai_analysis_raw.get('key_points', []),
                "risk_analysis": ai_analysis_raw.get('risk_analysis', '')
            },
            "judicial_interpretations": ai_analysis_raw.get('judicial_interpretations', []),
            "similar_cases": ai_analysis_raw.get('similar_cases', []),
            "lawyer_tips": ai_analysis_raw.get('lawyer_tips', [])
        }
        
        return success_response(
            data=ai_analysis,
            message="成功获取AI分析"
        )
        
    except Exception as e:
        logger.error(f"获取AI分析失败: {e}", exc_info=True)
        return error_response(
            message="获取分析失败，请稍后重试",
            code=500,
            error=str(e)
        )


@router.get("/{article_id}/similar-cases", summary="获取类案推荐")
async def get_similar_cases(
    article_id: str = Path(..., description="条文ID"),
    law_name: Optional[str] = Query(None, description="法律名称"),
    limit: int = Query(5, description="返回数量", ge=1, le=20)
):
    """
    获取与该条文相关的类案推荐
    
    - **article_id**: 条文ID
    - **limit**: 返回的案例数量
    
    返回相关的典型案例列表
    """
    try:
        logger.info(f"获取类案推荐: {article_id}")
        
        # 获取条文内容
        search_service = get_search_service()
        filters = {"article": article_id}
        if law_name:
            filters["source"] = law_name
        
        results = search_service.search_by_metadata(filters, limit=1)
        
        if not results:
            return error_response(
                message=f"未找到条文: {article_id}",
                code=404
            )
        
        result = results[0]
        
        # 获取类案推荐
        similar_cases = await _get_similar_cases(result['pure_text'], limit)
        
        return success_response(
            data={
                "similar_cases": similar_cases
            },
            message="成功获取类案推荐"
        )
        
    except Exception as e:
        logger.error(f"获取类案推荐失败: {e}", exc_info=True)
        return error_response(
            message="获取类案推荐失败，请稍后重试",
            code=500,
            error=str(e)
        )


# ==================== 辅助函数 ====================

async def _get_ai_analysis(content: str, law_name: str) -> Dict[str, Any]:
    """
    使用 LLM 获取 AI 分析
    """
    try:
        client = get_qwen_client()
        
        prompt = f"""请对以下法律条文进行专业分析，返回 JSON 格式的结果：

法律名称: {law_name}
条文内容: {content}

请返回以下内容（JSON格式）：
{{
  "core_principle": "核心原则（一句话总结）",
  "key_points": ["关键要点1", "关键要点2", "关键要点3"],
  "risk_analysis": "风险分析（针对实务应用）",
  "judicial_interpretations": [
    {{
      "title": "司法解释标题",
      "content": "司法解释内容摘要",
      "relevance": 0.95
    }}
  ],
  "lawyer_tips": ["律师建议1", "律师建议2", "律师建议3"]
}}

只返回 JSON，不要其他内容。"""
        
        response_text = client.create_chat_completion(
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1000,
            temperature=0.3
        )
        
        # 尝试解析 JSON
        import json
        try:
            ai_analysis = json.loads(response_text)
        except:
            # 如果解析失败，尝试提取 JSON 部分
            try:
                start = response_text.find('{')
                end = response_text.rfind('}') + 1
                if start != -1 and end > start:
                    json_str = response_text[start:end]
                    ai_analysis = json.loads(json_str)
                else:
                    raise ValueError("无法找到 JSON 部分")
            except:
                # 如果仍然失败，返回默认结构
                ai_analysis = {
                    "core_principle": "法律条文的核心原则",
                    "key_points": ["关键要点"],
                    "risk_analysis": "实务应用中的风险分析",
                    "judicial_interpretations": [],
                    "lawyer_tips": ["律师建议"]
                }
        
        return ai_analysis
        
    except Exception as e:
        logger.error(f"获取AI分析失败: {e}")
        return {
            "core_principle": "法律条文的核心原则",
            "key_points": ["关键要点"],
            "risk_analysis": "实务应用中的风险分析",
            "judicial_interpretations": [],
            "lawyer_tips": ["律师建议"]
        }


async def _get_similar_cases(content: str, limit: int = 5) -> List[Dict[str, Any]]:
    """
    获取类案推荐（模拟数据）
    
    实际应用中应该从案例数据库查询
    """
    try:
        # 这里返回模拟数据，实际应该从案例库查询
        similar_cases = [
            {
                "title": "江某与孙某离婚后共债纠纷案",
                "year": 2025,
                "similarity": 0.98,
                "case_id": "case_001",
                "summary": "涉及夫妻共同债务认定的典型案例"
            },
            {
                "title": "某商业银行诉李某名义借款纠纷案",
                "year": 2024,
                "similarity": 0.95,
                "case_id": "case_002",
                "summary": "关于超出家庭日常生活需要债务的认定"
            },
            {
                "title": "王某与张某离婚纠纷案",
                "year": 2024,
                "similarity": 0.92,
                "case_id": "case_003",
                "summary": "涉及举证责任分配的案例"
            }
        ]
        
        return similar_cases[:limit]
        
    except Exception as e:
        logger.error(f"获取类案推荐失败: {e}")
        return []


def _get_usage_stats() -> Dict[str, Any]:
    """
    获取使用热度数据
    
    实际应该从数据库查询真实数据
    """
    return {
        "usage_trend": [
            {"year": 2021, "count": 420},
            {"year": 2022, "count": 680},
            {"year": 2023, "count": 1100},
            {"year": 2024, "count": 1450},
            {"year": 2025, "count": 1980},
            {"year": 2026, "count": 2400}
        ]
    }
