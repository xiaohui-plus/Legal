"""
法律条文查询路由
提供基于向量数据库的法律条文检索功能
"""

from fastapi import APIRouter, Depends, Query
from typing import Optional, List
from sqlalchemy.orm import Session

from api.database import get_db
from api.schemas import ResponseModel
from api.utils import success_response, error_response
from logger import get_logger
from chroma_search_service import get_search_service
from api.services.completion_enhanced_search import get_completion_enhanced_search_service

logger = get_logger(__name__)

router = APIRouter(prefix="/api/law-search", tags=["法律条文查询"])


@router.get("/search", summary="向量搜索法律条文")
async def search_laws(
    query: str = Query(..., description="搜索关键词或问题描述", min_length=1, max_length=500),
    top_k: int = Query(50, description="返回结果数量", ge=1, le=500),
    min_similarity: float = Query(0.1, description="最小相似度阈值（0-1）", ge=0, le=1),
    db: Session = Depends(get_db)
):
    """
    基于向量相似度搜索相关法律条文
    
    - **query**: 搜索关键词或法律问题描述
    - **top_k**: 返回最相关的法条数量（默认50条，最多100条）
    - **min_similarity**: 最小相似度阈值（默认0.1即10%，只返回相似度>10%的结果）
    
    返回按相似度降序排序的法律条文列表
    """
    try:
        logger.info(f"向量搜索法律条文: {query[:50]}... (top_k={top_k}, min_similarity={min_similarity})")
        
        # 获取搜索服务
        search_service = get_search_service()
        
        # 执行向量搜索（新增min_similarity参数）
        results = search_service.search_similar_documents(query, top_k=top_k, min_similarity=min_similarity)
        
        if not results:
            return success_response(
                data={
                    "results": [],
                    "total": 0,
                    "query": query,
                    "message": "未找到相关法律条文"
                },
                message="搜索完成，但未找到相关结果"
            )
        
        # 格式化结果
        formatted_results = []
        for result in results:
            formatted_results.append({
                "law_name": result['metadata'].get('law_name', ''),
                "article_id": result['metadata'].get('article_id', ''),
                "chapter": result['metadata'].get('chapter', ''),
                "content": result['pure_text'],
                "similarity": result['similarity'],
                "relevance_score": int(result['similarity'] * 100)  # 转换为百分比
            })
        
        return success_response(
            data={
                "results": formatted_results,
                "total": len(formatted_results),
                "query": query,
                "top_k": top_k,
                "skip_history": True  # 标记：不保存到历史记录
            },
            message=f"成功检索到 {len(formatted_results)} 条相关法律条文"
        )
        
    except Exception as e:
        logger.error(f"向量搜索失败: {e}", exc_info=True)
        return error_response(
            message="搜索失败，请稍后重试",
            code=500,
            error=str(e)
        )


@router.get("/search-by-law", summary="按法律名称搜索")
async def search_by_law_name(
    law_name: str = Query(..., description="法律名称", min_length=2),
    keyword: Optional[str] = Query(None, description="关键词筛选"),
    limit: int = Query(10, description="返回结果数量", ge=1, le=50),
    db: Session = Depends(get_db)
):
    """
    按法律名称搜索条文，可选关键词筛选
    
    - **law_name**: 法律名称（如：中华人民共和国民法典）
    - **keyword**: 可选的关键词筛选
    - **limit**: 返回结果数量
    
    返回指定法律的相关条文
    """
    try:
        logger.info(f"按法律名称搜索: {law_name}, 关键词: {keyword}")
        
        search_service = get_search_service()
        
        # 构建筛选条件
        filters = {"source": law_name}
        
        # 执行元数据搜索
        results = search_service.search_by_metadata(filters, limit=limit)
        
        if not results:
            return success_response(
                data={
                    "results": [],
                    "total": 0,
                    "law_name": law_name,
                    "message": f"未找到《{law_name}》的相关条文"
                },
                message="搜索完成，但未找到相关结果"
            )
        
        # 如果有关键词，进行二次筛选
        if keyword:
            results = [r for r in results if keyword in r['pure_text']]
        
        # 格式化结果
        formatted_results = []
        for result in results:
            formatted_results.append({
                "law_name": result['metadata'].get('law_name', ''),
                "article_id": result['metadata'].get('article_id', ''),
                "chapter": result['metadata'].get('chapter', ''),
                "part": result['metadata'].get('part', ''),
                "section": result['metadata'].get('section', ''),
                "content": result['pure_text']
            })
        
        return success_response(
            data={
                "results": formatted_results,
                "total": len(formatted_results),
                "law_name": law_name,
                "keyword": keyword,
                "skip_history": True  # 标记：不保存到历史记录
            },
            message=f"成功检索到 {len(formatted_results)} 条相关法律条文"
        )
        
    except Exception as e:
        logger.error(f"按法律名称搜索失败: {e}", exc_info=True)
        return error_response(
            message="搜索失败，请稍后重试",
            code=500,
            error=str(e)
        )


@router.get("/search-by-article", summary="按条款编号搜索")
async def search_by_article(
    law_name: str = Query(..., description="法律名称"),
    article_id: str = Query(..., description="条款编号（如：第一条、第10条）"),
    db: Session = Depends(get_db)
):
    """
    按条款编号精确搜索
    
    - **law_name**: 法律名称
    - **article_id**: 条款编号
    
    返回指定条款的详细内容
    """
    try:
        logger.info(f"按条款编号搜索: {law_name} {article_id}")
        
        search_service = get_search_service()
        
        # 构建筛选条件
        filters = {
            "source": law_name,
            "article": article_id
        }
        
        # 执行元数据搜索
        results = search_service.search_by_metadata(filters, limit=1)
        
        if not results:
            return success_response(
                data={
                    "result": None,
                    "message": f"未找到《{law_name}》{article_id}的内容"
                },
                message="未找到指定条款"
            )
        
        result = results[0]
        
        return success_response(
            data={
                "result": {
                    "law_name": result['metadata'].get('law_name', ''),
                    "article_id": result['metadata'].get('article_id', ''),
                    "chapter": result['metadata'].get('chapter', ''),
                    "part": result['metadata'].get('part', ''),
                    "section": result['metadata'].get('section', ''),
                    "content": result['pure_text']
                },
                "skip_history": True  # 标记：不保存到历史记录
            },
            message="成功找到指定条款"
        )
        
    except Exception as e:
        logger.error(f"按条款编号搜索失败: {e}", exc_info=True)
        return error_response(
            message="搜索失败，请稍后重试",
            code=500,
            error=str(e)
        )


@router.get("/database-info", summary="获取法律数据库信息")
async def get_database_info(db: Session = Depends(get_db)):
    """
    获取法律知识库的统计信息
    
    返回数据库类型、记录数量等信息
    """
    try:
        search_service = get_search_service()
        info = search_service.get_database_info()
        
        return success_response(
            data=info,
            message="成功获取数据库信息"
        )
        
    except Exception as e:
        logger.error(f"获取数据库信息失败: {e}", exc_info=True)
        return error_response(
            message="获取数据库信息失败",
            code=500,
            error=str(e)
        )


@router.get("/laws-list", summary="获取法律列表")
async def get_laws_list(
    limit: int = Query(50, description="返回数量", ge=1, le=100),
    db: Session = Depends(get_db)
):
    """
    获取数据库中所有法律的列表
    
    - **limit**: 返回的法律数量
    
    返回法律名称列表（去重）
    """
    try:
        logger.info("获取法律列表")
        
        search_service = get_search_service()
        
        # 获取所有文档（这里需要优化，实际应该查询唯一的法律名称）
        # 由于ChromaDB没有直接的去重查询，我们先获取一批文档然后去重
        results = search_service.search_by_metadata({}, limit=limit * 2)
        
        # 提取并去重法律名称
        law_names = set()
        for result in results:
            law_name = result['metadata'].get('law_name', '')
            if law_name:
                law_names.add(law_name)
        
        law_list = sorted(list(law_names))[:limit]
        
        return success_response(
            data={
                "laws": law_list,
                "total": len(law_list)
            },
            message=f"成功获取 {len(law_list)} 部法律"
        )
        
    except Exception as e:
        logger.error(f"获取法律列表失败: {e}", exc_info=True)
        return error_response(
            message="获取法律列表失败",
            code=500,
            error=str(e)
        )


@router.get("/search-with-completion", summary="使用补全法搜索法律条文")
async def search_with_completion(
    query: str = Query(..., description="搜索关键词或问题描述", min_length=1, max_length=500),
    method: str = Query("basic", description="补全方法: basic(基础补全) | multi(多补全) | iterative(迭代补全)"),
    completion_type: str = Query("legal_concept", description="补全类型: legal_concept(法律概念) | legal_term(法律术语) | case_scenario(案例场景)"),
    top_k: int = Query(50, description="返回结果数量", ge=1, le=500),
    min_similarity: float = Query(0.1, description="最小相似度阈值（0-1）", ge=0, le=1),
    db: Session = Depends(get_db)
):
    """
    使用文本补全法进行法律条文搜索
    
    补全法通过LLM补全短文本的上下文信息，提升向量表征质量，改善短文本匹配效果。
    
    - **query**: 搜索关键词或法律问题描述
    - **method**: 补全方法
      - `basic`: 基础补全 - 单次补全后搜索
      - `multi`: 多补全 - 多种补全方法合并结果
      - `iterative`: 迭代补全 - 多次迭代补全优化结果
    - **completion_type**: 补全类型（仅在method=basic时有效）
      - `legal_concept`: 法律概念补全
      - `legal_term`: 法律术语补全
      - `case_scenario`: 案例场景补全
    - **top_k**: 返回最相关的法条数量
    - **min_similarity**: 最小相似度阈值
    
    返回按相似度降序排序的法律条文列表
    """
    try:
        logger.info(f"补全法搜索: {query[:50]}... (method={method}, top_k={top_k})")
        
        # 获取搜索服务
        search_service = get_search_service()
        completion_search = get_completion_enhanced_search_service(search_service)
        
        # 根据方法选择搜索策略
        if method == "multi":
            results = completion_search.search_with_multi_completion(
                query=query,
                top_k=top_k,
                min_similarity=min_similarity
            )
        elif method == "iterative":
            results = completion_search.search_with_iterative_completion(
                query=query,
                top_k=top_k,
                min_similarity=min_similarity,
                iterations=2
            )
        else:  # basic
            results = completion_search.search_with_completion(
                query=query,
                top_k=top_k,
                min_similarity=min_similarity,
                enable_completion=True,
                completion_type=completion_type
            )
        
        if not results:
            return success_response(
                data={
                    "results": [],
                    "total": 0,
                    "query": query,
                    "method": method,
                    "message": "未找到相关法律条文"
                },
                message="搜索完成，但未找到相关结果"
            )
        
        # 格式化结果
        formatted_results = []
        for result in results:
            formatted_result = {
                "law_name": result['metadata'].get('law_name', ''),
                "article_id": result['metadata'].get('article_id', ''),
                "chapter": result['metadata'].get('chapter', ''),
                "content": result['pure_text'],
                "similarity": result['similarity'],
                "relevance_score": int(result['similarity'] * 100)
            }
            
            # 添加补全相关信息
            if 'original_query' in result:
                formatted_result['original_query'] = result['original_query']
            if 'completed_query' in result:
                formatted_result['completed_query'] = result['completed_query']
            if 'completion_method' in result:
                formatted_result['completion_method'] = result['completion_method']
            if 'multi_completion_score' in result:
                formatted_result['multi_completion_score'] = result['multi_completion_score']
            if 'completion_scores' in result:
                formatted_result['completion_scores'] = result['completion_scores']
            if 'iterative_completion_score' in result:
                formatted_result['iterative_completion_score'] = result['iterative_completion_score']
            
            formatted_results.append(formatted_result)
        
        return success_response(
            data={
                "results": formatted_results,
                "total": len(formatted_results),
                "query": query,
                "method": method,
                "top_k": top_k,
                "skip_history": True  # 标记：不保存到历史记录
            },
            message=f"成功检索到 {len(formatted_results)} 条相关法律条文（使用补全法）"
        )
        
    except Exception as e:
        logger.error(f"补全法搜索失败: {e}", exc_info=True)
        return error_response(
            message="搜索失败，请稍后重试",
            code=500,
            error=str(e)
        )
