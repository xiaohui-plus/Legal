"""
合同审查API路由
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from typing import Dict, Optional
from pathlib import Path
import os

from api.database import get_db
from api.schemas import ResponseModel
from api.services.auth_service import AuthService
from api.services.contract_review_service import contract_review_service
from api.services.docx_service import docx_service
from api.services.pdf_service import pdf_service
from logger import get_logger

logger = get_logger(__name__)


def format_for_frontend(review_result: Dict) -> Dict:
    """
    将审查结果格式化为前端友好的格式
    
    Args:
        review_result: 原始审查结果
        
    Returns:
        格式化后的结果
    """
    issues = review_result.get('issues', {})
    scores = review_result.get('scores', {})
    basic_info = review_result.get('basic_info', {})
    file_info = review_result.get('file_info', {})
    
    # 构建问题列表
    issue_items = []
    issue_id = 1
    
    # 按严重程度排序
    severity_order = ['致命', '严重', '一般', '提示']
    for severity in severity_order:
        for issue in issues.get('by_severity', {}).get(severity, []):
            issue_type = issue.get('type', '未知')
            
            # 确定问题类型标签
            if issue_type in ['合法性', '风险问题']:
                type_label = '风险问题'
                icon = '⚠️'
            elif issue_type == '公平性':
                type_label = '公平性问题'
                icon = '⚖️'
            elif issue_type == '严谨性':
                type_label = '严谨性问题'
                icon = '📝'
            elif issue_type == '完整性':
                type_label = '完整性问题'
                icon = '📋'
            else:
                type_label = '优化建议'
                icon = '💡'
            
            # 确定颜色
            color_map = {'致命': 'red', '严重': 'orange', '一般': 'yellow', '提示': 'blue'}
            color = color_map.get(severity, 'gray')
            
            issue_items.append({
                'id': issue_id,
                'type': type_label,
                'severity': severity,
                'icon': icon,
                'color': color,
                'title': issue.get('title', ''),
                'description': issue.get('description', ''),
                'location': issue.get('context', '')[:50] + '...' if issue.get('context') else '详见合同',
                'suggestion': issue.get('suggestion', '')
            })
            issue_id += 1
    
    # 获取风险徽章
    risk_level = scores.get('risk', {}).get('level', '未知')
    risk_badges = {
        '极高风险': '🔴',
        '高风险': '⚠️',
        '中风险': '⚡',
        '低风险': '✓',
        '风险较小': '✓'
    }
    risk_badge = risk_badges.get(risk_level, '•')
    
    # 构建返回格式
    return {
        'header': {
            'file_name': file_info.get('filename', '未知文件'),
            'contract_type': review_result.get('contract_type', '通用合同'),
            'risk_level': risk_level,
            'risk_badge': risk_badge,
            'overall_score': scores.get('overall', {}).get('score', 0),
            'confidence': review_result.get('confidence', 0)
        },
        'issues_summary': {
            'total': issues.get('total', 0),
            'critical': issues.get('critical_count', 0),
            'serious': issues.get('serious_count', 0),
            'normal': issues.get('normal_count', 0),
            'tip': issues.get('tip_count', 0),
            'items': issue_items
        },
        'key_info': {
            'parties': {
                'party_a': {
                    'label': '出租方' if '租赁' in review_result.get('contract_type', '') else '甲方',
                    'name': basic_info.get('party_a', '未提供'),
                    'id_number': '未提供',
                    'address': '未提供',
                    'phone': '未提供'
                },
                'party_b': {
                    'label': '承租方' if '租赁' in review_result.get('contract_type', '') else '乙方',
                    'name': basic_info.get('party_b', '未提供'),
                    'id_number': '未提供',
                    'address': '未提供',
                    'phone': '未提供'
                }
            },
            'key_terms': []
        },
        'scores': {
            'overall': {
                'score': scores.get('overall', {}).get('score', 0),
                'level': scores.get('overall', {}).get('level', '未知'),
                'color': _get_score_color(scores.get('overall', {}).get('score', 0)),
                'description': _get_score_description(scores.get('overall', {}).get('score', 0))
            },
            'dimensions': [
                {
                    'name': '风险评分',
                    'score': scores.get('risk', {}).get('score', 0),
                    'level': scores.get('risk', {}).get('level', '未知'),
                    'color': _get_score_color(scores.get('risk', {}).get('score', 0)),
                    'icon': '⚠️'
                },
                {
                    'name': '严谨性',
                    'score': scores.get('rigor', {}).get('score', 0),
                    'level': scores.get('rigor', {}).get('level', '未知'),
                    'color': _get_score_color(scores.get('rigor', {}).get('score', 0)),
                    'icon': '📝'
                },
                {
                    'name': '公平性',
                    'score': scores.get('fairness', {}).get('score', 0),
                    'level': scores.get('fairness', {}).get('level', '未知'),
                    'color': _get_score_color(scores.get('fairness', {}).get('score', 0)),
                    'icon': '⚖️'
                }
            ]
        },
        'actions': {
            'primary': _get_primary_action(issues, scores),
            'secondary': [
                {'text': '查看详细报告', 'type': 'default'},
                {'text': '导出PDF报告', 'type': 'default'},
                {'text': '继续上传', 'type': 'default'}
            ]
        },
        'statistics': {
            'by_severity': {
                '致命': issues.get('critical_count', 0),
                '严重': issues.get('serious_count', 0),
                '一般': issues.get('normal_count', 0),
                '提示': issues.get('tip_count', 0)
            },
            'by_type': {
                '风险问题': len(issues.get('by_type', {}).get('合法性', [])),
                '公平性问题': len(issues.get('by_type', {}).get('公平性', [])),
                '严谨性问题': len(issues.get('by_type', {}).get('严谨性', [])),
                '完整性问题': len(issues.get('by_type', {}).get('完整性', []))
            }
        },
        # 保留原始数据供需要时使用
        'raw_data': review_result
    }


def _get_score_color(score: int) -> str:
    """获取评分对应的颜色"""
    if score >= 85:
        return 'green'
    elif score >= 70:
        return 'blue'
    elif score >= 60:
        return 'yellow'
    elif score >= 40:
        return 'orange'
    else:
        return 'red'


def _get_score_description(score: int) -> str:
    """获取评分描述"""
    if score >= 85:
        return '合同质量优秀'
    elif score >= 70:
        return '合同质量良好'
    elif score >= 60:
        return '合同质量一般'
    elif score >= 40:
        return '合同存在较多问题'
    else:
        return '合同存在严重问题'


def _get_primary_action(issues: Dict, scores: Dict) -> Dict:
    """获取主要操作建议"""
    critical_count = issues.get('critical_count', 0)
    serious_count = issues.get('serious_count', 0)
    overall_score = scores.get('overall', {}).get('score', 0)
    
    if critical_count > 0:
        return {
            'text': '拒绝签署',
            'type': 'danger',
            'reason': '存在致命问题，强烈建议拒绝签署或要求重大修改'
        }
    elif serious_count > 0 or overall_score < 60:
        return {
            'text': '协商修改',
            'type': 'warning',
            'reason': '存在严重问题，建议与对方协商修改后再签署'
        }
    else:
        return {
            'text': '可以签署',
            'type': 'success',
            'reason': '整体质量良好，但仍建议仔细阅读全部条款'
        }

router = APIRouter(
    prefix="/api/v1/contract",
    tags=["合同审查"]
)


@router.post("/review", response_model=ResponseModel)
async def review_contract_file(
    file: UploadFile = File(...),
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional)
):
    """
    审查合同文件（支持游客模式）
    
    支持的文件格式：
    - DOCX
    - PDF
    - TXT
    
    Returns:
        合同审查结果，包括：
        - 合同类型识别
        - 风险评分
        - 风险条款列表
        - 不合理条款列表
        - 缺失要素列表
        - 审查建议
    
    **游客模式：** 无需登录即可使用，但审查结果不保存到数据库
    """
    try:
        user_id = current_user["user_id"] if current_user else None
        is_guest = user_id is None or user_id == 0
        
        # 检查文件类型
        file_ext = Path(file.filename).suffix.lower()
        if file_ext not in ['.docx', '.pdf', '.txt']:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="不支持的文件格式，仅支持 DOCX、PDF、TXT"
            )
        
        # 保存临时文件
        temp_dir = Path("temp_uploads")
        temp_dir.mkdir(exist_ok=True)
        
        temp_file_path = temp_dir / f"contract_{os.urandom(8).hex()}{file_ext}"
        
        try:
            # 保存上传的文件
            content = await file.read()
            with open(temp_file_path, 'wb') as f:
                f.write(content)
            
            # 提取文本
            if file_ext == '.docx':
                text = docx_service.extract_text(str(temp_file_path))
            elif file_ext == '.pdf':
                text = pdf_service.extract_text(str(temp_file_path))
            else:  # .txt
                with open(temp_file_path, 'r', encoding='utf-8') as f:
                    text = f.read()
            
            # 审查合同
            review_result = contract_review_service.review_contract(text)
            
            # 添加文件信息
            review_result["file_info"] = {
                "filename": file.filename,
                "file_type": file_ext[1:],
                "file_size": len(content),
                "text_length": len(text)
            }
            
            # 添加用户信息（如果已登录）
            if current_user:
                review_result["user_id"] = current_user.get("user_id")
                review_result["guest_mode"] = False
            else:
                review_result["guest_mode"] = True
            
            # 格式化为前端友好的格式
            frontend_data = format_for_frontend(review_result)
            
            return {
                "code": 200,
                "message": "合同审查完成",
                "data": frontend_data,
                "skip_history": True,  # 游客模式标记
                "guest_mode": is_guest
            }
            
        finally:
            # 清理临时文件
            if temp_file_path.exists():
                temp_file_path.unlink()
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"合同审查失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"合同审查失败: {str(e)}"
        )


@router.post("/review/text", response_model=ResponseModel)
async def review_contract_text(
    text: str,
    current_user: Optional[Dict] = Depends(AuthService.get_current_user_optional)
):
    """
    审查合同文本（支持游客模式）
    
    Args:
        text: 合同文本内容
    
    Returns:
        合同审查结果
    
    **游客模式：** 无需登录即可使用，但审查结果不保存到数据库
    """
    try:
        user_id = current_user["user_id"] if current_user else None
        is_guest = user_id is None or user_id == 0
        
        if not text or len(text.strip()) < 100:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="合同文本过短，至少需要100个字符"
            )
        
        # 审查合同
        review_result = contract_review_service.review_contract(text)
        
        # 添加文件信息（文本模式）
        review_result["file_info"] = {
            "filename": "文本输入",
            "file_type": "text",
            "file_size": len(text.encode('utf-8')),
            "text_length": len(text)
        }
        
        # 添加用户信息（如果已登录）
        if current_user:
            review_result["user_id"] = current_user.get("user_id")
            review_result["guest_mode"] = False
        else:
            review_result["guest_mode"] = True
        
        # 格式化为前端友好的格式
        frontend_data = format_for_frontend(review_result)
        
        return {
            "code": 200,
            "message": "合同审查完成",
            "data": frontend_data,
            "skip_history": True,  # 游客模式标记
            "guest_mode": is_guest
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"合同审查失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"合同审查失败: {str(e)}"
        )


@router.get("/types", response_model=ResponseModel)
async def get_contract_types():
    """
    获取支持的合同类型列表
    
    Returns:
        合同类型列表
    """
    try:
        from api.services.contract_review_service import ContractReviewService
        
        types = list(ContractReviewService.CONTRACT_TYPE_KEYWORDS.keys())
        
        return {
            "code": 200,
            "message": "获取合同类型成功",
            "data": {
                "types": types,
                "total": len(types)
            }
        }
        
    except Exception as e:
        logger.error(f"获取合同类型失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"获取合同类型失败: {str(e)}"
        )
