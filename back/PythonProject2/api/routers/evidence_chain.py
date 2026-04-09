"""
证据链分析API路由
提供证据链构建、时序图、关系图谱、完整性评估等接口
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from api.database import get_db
from api.services.evidence_chain_service import EvidenceChainService
from api.services.evidence_chain_integrity_service import EvidenceChainIntegrityService
from logger import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/api/v1/evidence/chain",
    tags=["证据链分析"]
)


# ==================== API接口 ====================

@router.post("/build/{case_id}")
async def build_evidence_chain(
    case_id: str,
    db: Session = Depends(get_db)
):
    """
    构建证据链
    
    分析案件所有证据，构建完整的证据链，包括时间关系、人物关系、事件关系、证据位关系
    
    **参数**:
    - case_id: 案件ID
    
    **返回**:
    ```json
    {
        "code": 200,
        "message": "证据链构建成功",
        "data": {
            "chain_id": 123,
            "case_id": 456,
            "evidence_count": 5,
            "evidence_list": [...],
            "time_relations": [
                {
                    "from_evidence": 1,
                    "to_evidence": 2,
                    "relation_type": "时间先后",
                    "description": "借条 发生在 转账记录 之前"
                }
            ],
            "person_relations": [...],
            "event_relations": [...],
            "position_relations": [...],
            "built_time": "2024-02-11T10:30:00"
        }
    }
    ```
    """
    try:
        service = EvidenceChainService(db)
        result = service.build_evidence_chain(case_id)
        
        return {
            "code": 200,
            "message": "证据链构建成功",
            "data": result
        }
    
    except Exception as e:
        logger.error(f"构建证据链失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"构建证据链失败: {str(e)}")


@router.get("/timeline/{case_id}")
async def get_timeline(
    case_id: str,
    db: Session = Depends(get_db)
):
    """
    获取证据链时序图
    
    返回证据的时间线数据，用于前端展示时序图
    
    **参数**:
    - case_id: 案件ID
    
    **返回**:
    ```json
    {
        "code": 200,
        "message": "获取成功",
        "data": {
            "case_id": 456,
            "timeline": [
                {
                    "evidence_id": 1,
                    "evidence_name": "借条",
                    "time": "2023-01-15",
                    "description": "借款10万元"
                },
                {
                    "evidence_id": 2,
                    "evidence_name": "转账记录",
                    "time": "2023-01-16",
                    "description": "转账10万元"
                }
            ],
            "relations": [...]
        }
    }
    ```
    """
    try:
        service = EvidenceChainService(db)
        result = service.get_timeline(case_id)
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": result
        }
    
    except Exception as e:
        logger.error(f"获取时序图失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取时序图失败: {str(e)}")


@router.get("/graph/{case_id}")
async def get_graph(
    case_id: str,
    db: Session = Depends(get_db)
):
    """
    获取G6关系图谱
    
    返回G6格式的图谱数据，用于前端展示证据关系网络
    
    **参数**:
    - case_id: 案件ID
    
    **返回**:
    ```json
    {
        "code": 200,
        "message": "获取成功",
        "data": {
            "case_id": 456,
            "nodes": [
                {
                    "id": "1",
                    "label": "借条",
                    "type": "evidence",
                    "evidence_type": "书证",
                    "style": {
                        "fill": "#5B8FF9"
                    }
                }
            ],
            "edges": [
                {
                    "id": "edge_0",
                    "source": "1",
                    "target": "2",
                    "label": "时间先后",
                    "style": {
                        "stroke": "#5B8FF9"
                    }
                }
            ]
        }
    }
    ```
    
    **前端使用示例**:
    ```javascript
    // 使用AntV G6渲染图谱
    const graph = new G6.Graph({
        container: 'container',
        width: 800,
        height: 600,
        layout: {
            type: 'force',
            preventOverlap: true
        }
    });
    
    // 加载数据
    graph.data(response.data);
    graph.render();
    ```
    """
    try:
        service = EvidenceChainService(db)
        result = service.get_graph(case_id)
        
        return {
            "code": 200,
            "message": "获取成功",
            "data": result
        }
    
    except Exception as e:
        logger.error(f"获取关系图谱失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"获取关系图谱失败: {str(e)}")




@router.post("/evaluate/{case_id}")
async def evaluate_integrity(
    case_id: str,
    db: Session = Depends(get_db)
):
    """
    评估证据链完整性
    
    全面评估证据链的完整性，包括时间连续性、逻辑一致性、证据位覆盖等维度
    
    **参数**:
    - case_id: 案件ID
    
    **返回**:
    ```json
    {
        "code": 200,
        "message": "评估完成",
        "data": {
            "case_id": 456,
            "overall_score": {
                "score": 0.85,
                "grade": "良好",
                "status": "good"
            },
            "time_continuity": {
                "score": 0.9,
                "status": "good",
                "message": "时间连续性良好",
                "time_evidence_count": 5,
                "gaps": []
            },
            "logic_consistency": {
                "score": 0.95,
                "status": "good",
                "message": "逻辑一致性良好",
                "inconsistencies": []
            },
            "position_coverage": {
                "score": 0.75,
                "status": "warning",
                "message": "证据位覆盖率: 75.0%",
                "required_elements": ["借款合意", "款项交付", "还款义务", "催款事实"],
                "covered_elements": ["借款合意", "款项交付", "还款义务"],
                "missing_elements": ["催款事实"],
                "coverage_rate": 0.75
            },
            "weak_points": [
                {
                    "type": "证据位覆盖",
                    "severity": "medium",
                    "description": "证据位覆盖率: 75.0%",
                    "details": ["催款事实"]
                }
            ],
            "suggestions": [
                {
                    "priority": "high",
                    "category": "证据位补充",
                    "suggestion": "缺少'催款事实'的证据，建议补充相关证据材料",
                    "action": "补充证据",
                    "legal_element": "催款事实"
                }
            ],
            "evaluated_time": "2024-02-11T10:30:00"
        }
    }
    ```
    """
    try:
        service = EvidenceChainIntegrityService(db)
        result = service.evaluate_integrity(case_id)
        
        return {
            "code": 200,
            "message": "评估完成",
            "data": result
        }
    
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"评估证据链完整性失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"评估证据链完整性失败: {str(e)}")
