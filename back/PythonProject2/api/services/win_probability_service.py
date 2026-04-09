"""
胜诉概率评估服务
基于证据充分性、法律依据、程序合规性等维度评估胜诉概率
"""

from typing import Dict, List, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_
from datetime import datetime
import json

from api.models import EvidenceFile, EvidenceAnalysis, EvidenceChain
from api.services.evidence_validity_service import EvidenceValidityService
from logger import get_logger

logger = get_logger(__name__)


class WinProbabilityService:
    """胜诉概率评估服务类"""
    
    # 评估维度权重
    DIMENSION_WEIGHTS = {
        'evidence_sufficiency': 0.40,    # 证据充分性 40%
        'legal_basis': 0.30,             # 法律依据 30%
        'procedural_compliance': 0.20,   # 程序合规性 20%
        'opponent_defense': 0.10         # 对方抗辩 10%
    }
    
    def __init__(self, db: Session):
        self.db = db
        self.validity_service = EvidenceValidityService(db)
    
    def assess_win_probability(
        self,
        case_id: str,
        user_id: int,
        case_type: str = "civil",
        legal_basis_score: float = None,
        procedural_score: float = None
    ) -> Dict[str, Any]:
        """
        评估胜诉概率
        
        Args:
            case_id: 案件ID
            user_id: 用户ID
            case_type: 案件类型（civil/criminal/administrative）
            legal_basis_score: 法律依据评分（0-100），如果不提供则自动评估
            procedural_score: 程序合规性评分（0-100），如果不提供则自动评估
            
        Returns:
            胜诉概率评估结果
        """
        # 1. 评估证据充分性
        evidence_score = self._assess_evidence_sufficiency(case_id, user_id)
        
        # 2. 评估法律依据（如果未提供）
        if legal_basis_score is None:
            legal_basis_score = self._assess_legal_basis(case_id, user_id)
        
        # 3. 评估程序合规性（如果未提供）
        if procedural_score is None:
            procedural_score = self._assess_procedural_compliance(case_id, user_id)
        
        # 4. 评估对方抗辩风险
        opponent_score = self._assess_opponent_defense(case_id, user_id)
        
        # 5. 计算综合评分
        dimension_scores = {
            'evidence_sufficiency': evidence_score,
            'legal_basis': legal_basis_score,
            'procedural_compliance': procedural_score,
            'opponent_defense': opponent_score
        }
        
        overall_score = self._calculate_overall_score(dimension_scores)
        
        # 6. 计算胜诉概率
        win_probability = self._calculate_win_probability(overall_score)
        
        # 7. 确定风险等级
        risk_level = self._determine_risk_level(win_probability)
        
        # 8. 生成分析报告
        analysis_report = self._generate_analysis_report(
            dimension_scores,
            win_probability,
            risk_level
        )
        
        # 9. 生成建议
        recommendations = self._generate_recommendations(
            dimension_scores,
            win_probability
        )
        
        result = {
            'case_id': case_id,
            'case_type': case_type,
            'dimension_scores': dimension_scores,
            'overall_score': round(overall_score, 2),
            'win_probability': round(win_probability, 2),
            'risk_level': risk_level,
            'analysis_report': analysis_report,
            'recommendations': recommendations,
            'assessed_at': datetime.now().isoformat()
        }
        
        logger.info(f"胜诉概率评估完成: case_id={case_id}, probability={win_probability:.2f}%")
        
        return result
    
    def _assess_evidence_sufficiency(self, case_id: str, user_id: int) -> float:
        """
        评估证据充分性（0-100分）
        
        考虑因素：
        - 证据数量
        - 证据质量（强中弱比例）
        - 证据链完整性
        - 证据类型多样性
        """
        # 获取证据效力评估结果
        validity_result = self.validity_service.assess_batch_validity(case_id, user_id)
        
        if validity_result['total_count'] == 0:
            return 0.0
        
        score = 0.0
        summary = validity_result['summary']
        
        # 1. 证据数量评分（最多25分）
        count = validity_result['total_count']
        if count >= 10:
            score += 25.0
        elif count >= 5:
            score += 20.0
        elif count >= 3:
            score += 15.0
        elif count >= 1:
            score += 10.0
        
        # 2. 证据质量评分（最多40分）
        strong_count = summary['strong_count']
        medium_count = summary['medium_count']
        weak_count = summary['weak_count']
        
        quality_score = (
            strong_count * 10 +
            medium_count * 5 +
            weak_count * 2
        )
        score += min(quality_score, 40.0)
        
        # 3. 平均效力评分（最多35分）
        avg_score = summary['average_score']
        score += (avg_score / 100) * 35.0
        
        return min(score, 100.0)
    
    def _assess_legal_basis(self, case_id: str, user_id: int) -> float:
        """
        评估法律依据（0-100分）
        
        考虑因素：
        - 是否有明确的法律条文支持
        - 法律适用是否准确
        - 是否有相关判例支持
        """
        # 简化评估：基于证据中是否包含法律相关信息
        score = 60.0  # 基础分
        
        # 获取案件的证据
        evidences = self.db.query(EvidenceFile).filter(
            and_(
                EvidenceFile.case_id == case_id,
                EvidenceFile.user_id == user_id
            )
        ).all()
        
        # 检查是否有合同、协议等法律文件
        has_contract = any(
            'contract' in e.file_name.lower() or
            '合同' in e.file_name or
            '协议' in e.file_name
            for e in evidences
        )
        
        if has_contract:
            score += 20.0
        
        # 检查是否有法律咨询记录
        has_legal_doc = any(
            'legal' in e.file_name.lower() or
            '法律' in e.file_name or
            '律师' in e.file_name
            for e in evidences
        )
        
        if has_legal_doc:
            score += 20.0
        
        return min(score, 100.0)
    
    def _assess_procedural_compliance(self, case_id: str, user_id: int) -> float:
        """
        评估程序合规性（0-100分）
        
        考虑因素：
        - 诉讼时效是否在期限内
        - 管辖权是否正确
        - 证据是否合法取得
        """
        score = 70.0  # 基础分（假设基本合规）
        
        # 获取证据效力评估
        validity_result = self.validity_service.assess_batch_validity(case_id, user_id)
        
        if validity_result['total_count'] > 0:
            # 基于证据的平均合法性评分
            avg_legality = 0.0
            for assessment in validity_result['assessments']:
                avg_legality += assessment['scores']['legality']
            avg_legality /= validity_result['total_count']
            
            # 合法性影响程序合规性
            score = avg_legality * 0.7 + score * 0.3
        
        return min(score, 100.0)
    
    def _assess_opponent_defense(self, case_id: str, user_id: int) -> float:
        """
        评估对方抗辩风险（0-100分，分数越高表示对方抗辩风险越低）
        
        考虑因素：
        - 证据链是否完整
        - 是否有明显漏洞
        - 对方可能的抗辩理由
        """
        score = 50.0  # 基础分
        
        # 获取证据链信息
        chain = self.db.query(EvidenceChain).filter(
            and_(
                EvidenceChain.case_id == case_id,
                EvidenceChain.user_id == user_id
            )
        ).first()
        
        if chain:
            # 证据链完整性影响对方抗辩风险
            completeness = float(chain.completeness_score) if chain.completeness_score else 0.5
            score = completeness * 100
            
            # 如果有薄弱点，降低分数
            if chain.weak_points:
                weak_points = json.loads(chain.weak_points) if isinstance(chain.weak_points, str) else chain.weak_points
                if weak_points:
                    score -= len(weak_points) * 10
        
        return max(min(score, 100.0), 0.0)
    
    def _calculate_overall_score(self, dimension_scores: Dict[str, float]) -> float:
        """
        计算综合评分
        
        Args:
            dimension_scores: 各维度评分
            
        Returns:
            综合评分（0-100）
        """
        overall = 0.0
        for dimension, score in dimension_scores.items():
            weight = self.DIMENSION_WEIGHTS.get(dimension, 0.0)
            overall += score * weight
        
        return overall
    
    def _calculate_win_probability(self, overall_score: float) -> float:
        """
        计算胜诉概率（0-100%）
        
        使用Sigmoid函数将评分转换为概率
        """
        # 简化计算：线性映射
        # 60分以下：概率较低
        # 60-80分：概率中等
        # 80分以上：概率较高
        
        if overall_score >= 80:
            probability = 70 + (overall_score - 80) * 1.5
        elif overall_score >= 60:
            probability = 40 + (overall_score - 60) * 1.5
        else:
            probability = overall_score * 0.67
        
        return min(max(probability, 0.0), 100.0)
    
    def _determine_risk_level(self, win_probability: float) -> str:
        """
        确定风险等级
        
        Args:
            win_probability: 胜诉概率
            
        Returns:
            风险等级（low/medium/high）
        """
        if win_probability >= 70:
            return 'low'      # 低风险
        elif win_probability >= 40:
            return 'medium'   # 中等风险
        else:
            return 'high'     # 高风险
    
    def _generate_analysis_report(
        self,
        dimension_scores: Dict[str, float],
        win_probability: float,
        risk_level: str
    ) -> List[str]:
        """
        生成分析报告
        """
        report = []
        
        # 总体评价
        if win_probability >= 70:
            report.append("✓ 总体评估：胜诉概率较高，案件前景乐观")
        elif win_probability >= 40:
            report.append("○ 总体评估：胜诉概率中等，需要加强准备")
        else:
            report.append("✗ 总体评估：胜诉概率较低，建议谨慎考虑")
        
        # 各维度分析
        report.append("\n维度分析：")
        
        # 证据充分性
        evidence_score = dimension_scores['evidence_sufficiency']
        if evidence_score >= 80:
            report.append("  ✓ 证据充分性：证据充分，支持力度强")
        elif evidence_score >= 60:
            report.append("  ○ 证据充分性：证据基本充分，建议补充")
        else:
            report.append("  ✗ 证据充分性：证据不足，需要大量补充")
        
        # 法律依据
        legal_score = dimension_scores['legal_basis']
        if legal_score >= 80:
            report.append("  ✓ 法律依据：法律依据充分，适用准确")
        elif legal_score >= 60:
            report.append("  ○ 法律依据：法律依据基本明确")
        else:
            report.append("  ✗ 法律依据：法律依据不足，需要专业咨询")
        
        # 程序合规性
        procedural_score = dimension_scores['procedural_compliance']
        if procedural_score >= 80:
            report.append("  ✓ 程序合规性：程序合规，无明显瑕疵")
        elif procedural_score >= 60:
            report.append("  ○ 程序合规性：程序基本合规")
        else:
            report.append("  ✗ 程序合规性：程序存在问题，可能影响案件")
        
        # 对方抗辩
        opponent_score = dimension_scores['opponent_defense']
        if opponent_score >= 70:
            report.append("  ✓ 对方抗辩：证据链完整，对方抗辩空间小")
        elif opponent_score >= 40:
            report.append("  ○ 对方抗辩：存在一定抗辩空间，需要应对")
        else:
            report.append("  ✗ 对方抗辩：存在明显漏洞，对方抗辩风险高")
        
        return report
    
    def _generate_recommendations(
        self,
        dimension_scores: Dict[str, float],
        win_probability: float
    ) -> List[str]:
        """
        生成改进建议
        """
        recommendations = []
        
        # 基于各维度评分给出建议
        evidence_score = dimension_scores['evidence_sufficiency']
        if evidence_score < 70:
            recommendations.append("1. 补充证据材料：")
            recommendations.append("   - 收集更多原始证据")
            recommendations.append("   - 提供证人证言")
            recommendations.append("   - 申请调查取证")
        
        legal_score = dimension_scores['legal_basis']
        if legal_score < 70:
            recommendations.append("2. 加强法律依据：")
            recommendations.append("   - 咨询专业律师")
            recommendations.append("   - 查找相关判例")
            recommendations.append("   - 明确法律适用")
        
        procedural_score = dimension_scores['procedural_compliance']
        if procedural_score < 70:
            recommendations.append("3. 完善程序合规：")
            recommendations.append("   - 检查诉讼时效")
            recommendations.append("   - 确认管辖权")
            recommendations.append("   - 规范证据取得方式")
        
        opponent_score = dimension_scores['opponent_defense']
        if opponent_score < 60:
            recommendations.append("4. 应对对方抗辩：")
            recommendations.append("   - 完善证据链条")
            recommendations.append("   - 准备反驳理由")
            recommendations.append("   - 预判对方策略")
        
        # 总体建议
        if win_probability < 40:
            recommendations.append("\n⚠️  重要提示：")
            recommendations.append("   当前胜诉概率较低，建议：")
            recommendations.append("   - 考虑和解方案")
            recommendations.append("   - 评估诉讼成本")
            recommendations.append("   - 寻求专业法律帮助")
        elif win_probability < 70:
            recommendations.append("\n💡 建议：")
            recommendations.append("   继续完善证据和法律依据")
            recommendations.append("   做好充分的庭审准备")
        else:
            recommendations.append("\n✓ 建议：")
            recommendations.append("   保持现有优势")
            recommendations.append("   做好庭审陈述准备")
        
        return recommendations
    
    def generate_radar_chart_config(
        self,
        case_id: str,
        user_id: int
    ) -> Dict[str, Any]:
        """
        生成雷达图配置（ECharts格式）
        
        Args:
            case_id: 案件ID
            user_id: 用户ID
            
        Returns:
            ECharts雷达图配置
        """
        # 评估胜诉概率
        assessment = self.assess_win_probability(case_id, user_id)
        
        dimension_scores = assessment['dimension_scores']
        
        # ECharts雷达图配置
        chart_config = {
            'title': {
                'text': '胜诉概率雷达图',
                'subtext': f"案件ID: {case_id} | 胜诉概率: {assessment['win_probability']:.1f}%"
            },
            'tooltip': {
                'trigger': 'item'
            },
            'radar': {
                'indicator': [
                    {'name': '证据充分性', 'max': 100},
                    {'name': '法律依据', 'max': 100},
                    {'name': '程序合规性', 'max': 100},
                    {'name': '对方抗辩', 'max': 100}
                ],
                'shape': 'polygon',
                'splitNumber': 5
            },
            'series': [{
                'name': '评估维度',
                'type': 'radar',
                'data': [{
                    'value': [
                        dimension_scores['evidence_sufficiency'],
                        dimension_scores['legal_basis'],
                        dimension_scores['procedural_compliance'],
                        dimension_scores['opponent_defense']
                    ],
                    'name': '当前评估'
                }],
                'areaStyle': {
                    'opacity': 0.3
                }
            }]
        }
        
        return chart_config
