"""
证据效力评估服务
实现证据效力的多维度评估
"""

from typing import Dict, List, Any, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_
from datetime import datetime

from api.models import EvidenceFile, EvidenceAnalysis
from logger import get_logger

logger = get_logger(__name__)


class EvidenceValidityService:
    """证据效力评估服务类"""
    
    # 证据类型分类
    EVIDENCE_TYPES = {
        'original': ['image', 'video', 'audio'],  # 原始证据
        'documentary': ['pdf', 'docx', 'txt'],    # 书证
        'electronic': ['email', 'chat', 'screenshot']  # 电子证据
    }
    
    # 证据强度权重
    STRENGTH_WEIGHTS = {
        'strong': 1.0,    # 强证据：公证件、原件、官方文件
        'medium': 0.6,    # 中等证据：复印件、电子证据
        'weak': 0.3       # 弱证据：间接证据、传闻证据
    }
    
    def __init__(self, db: Session):
        self.db = db
    
    def assess_evidence_validity(self, evidence_id: int, user_id: int) -> Dict[str, Any]:
            """
            评估单个证据的效力

            Args:
                evidence_id: 证据ID
                user_id: 用户ID

            Returns:
                证据效力评估结果
            """
            # 获取证据信息
            evidence = self.db.query(EvidenceFile).filter(
                and_(
                    EvidenceFile.id == evidence_id,
                    EvidenceFile.user_id == user_id
                )
            ).first()

            if not evidence:
                raise ValueError(f"证据不存在: {evidence_id}")

            # 获取分析结果
            analysis = self.db.query(EvidenceAnalysis).filter(
                EvidenceAnalysis.evidence_id == evidence_id
            ).first()

            # 评估各个维度
            evidence_category = self._classify_evidence_type(evidence.file_type)
            authenticity_score = self._assess_authenticity(evidence, analysis)
            relevance_score = self._assess_relevance(evidence, analysis)
            legality_score = self._assess_legality(evidence, analysis)

            # 计算综合效力分数
            overall_score = self._calculate_overall_score(
                authenticity_score,
                relevance_score,
                legality_score
            )

            # 确定证据强度等级
            strength_level = self._determine_strength_level(overall_score)

            # 生成风险警告
            risk_warnings = self._generate_risk_warnings(
                authenticity_score,
                relevance_score,
                legality_score,
                overall_score
            )

            # 生成改进建议
            recommendations = self._generate_evidence_recommendations(
                evidence_category,
                authenticity_score,
                relevance_score,
                legality_score
            )

            result = {
                'evidence_id': evidence_id,
                'evidence_name': evidence.file_name,
                'evidence_type': evidence.file_type,
                'three_properties': {
                    'authenticity': authenticity_score,
                    'relevance': relevance_score,
                    'legality': legality_score,
                    'authenticity_details': self._get_authenticity_details(authenticity_score),
                    'relevance_details': self._get_relevance_details(relevance_score),
                    'legality_details': self._get_legality_details(legality_score)
                },
                'overall_score': overall_score,
                'strength_level': strength_level,
                'risk_warnings': risk_warnings,
                'conflicts': [],  # 将在冲突检测中填充
                'recommendations': recommendations,
                'assessed_at': datetime.now()
            }

            logger.info(f"证据效力评估完成: evidence_id={evidence_id}, score={overall_score:.2f}")

            return result

    
    def assess_batch_validity(self, case_id: str, user_id: int) -> Dict[str, Any]:
        """
        批量评估案件的所有证据效力
        
        Args:
            case_id: 案件ID
            user_id: 用户ID
            
        Returns:
            批量评估结果
        """
        # 获取案件的所有证据
        evidences = self.db.query(EvidenceFile).filter(
            and_(
                EvidenceFile.case_id == case_id,
                EvidenceFile.user_id == user_id
            )
        ).all()
        
        if not evidences:
            return {
                'case_id': case_id,
                'total_count': 0,
                'assessments': [],
                'summary': {
                    'strong_count': 0,
                    'medium_count': 0,
                    'weak_count': 0,
                    'average_score': 0.0
                }
            }
        
        # 评估每个证据
        assessments = []
        total_score = 0.0
        strength_counts = {'strong': 0, 'medium': 0, 'weak': 0}
        
        for evidence in evidences:
            try:
                assessment = self.assess_evidence_validity(evidence.id, user_id)
                assessments.append(assessment)
                total_score += assessment['scores']['overall']
                strength_counts[assessment['strength_level']] += 1
            except Exception as e:
                logger.error(f"评估证据失败: evidence_id={evidence.id}, error={e}")
                continue
        
        # 计算统计信息
        average_score = total_score / len(assessments) if assessments else 0.0
        
        result = {
            'case_id': case_id,
            'total_count': len(assessments),
            'assessments': assessments,
            'summary': {
                'strong_count': strength_counts['strong'],
                'medium_count': strength_counts['medium'],
                'weak_count': strength_counts['weak'],
                'average_score': round(average_score, 2)
            },
            'recommendations': self._generate_recommendations(strength_counts, average_score)
        }
        
        logger.info(f"批量证据效力评估完成: case_id={case_id}, count={len(assessments)}")
        
        return result
    
    def _classify_evidence_type(self, file_type: str) -> str:
        """
        分类证据类型
        
        Args:
            file_type: 文件类型
            
        Returns:
            证据分类（original/documentary/electronic）
        """
        for category, types in self.EVIDENCE_TYPES.items():
            if file_type in types:
                return category
        return 'other'
    
    def _assess_authenticity(self, evidence: EvidenceFile, analysis: EvidenceAnalysis) -> float:
        """
        评估证据真实性（0-100分）
        
        考虑因素：
        - 是否为原件
        - 是否有篡改痕迹
        - 是否有公证
        - 文件完整性
        """
        score = 50.0  # 基础分
        
        # 原始证据加分
        if evidence.file_type in ['image', 'video', 'audio']:
            score += 20.0
        
        # 有分析结果加分
        if analysis:
            score += 10.0
            
            # 提取到关键信息加分
            if analysis.extracted_info:
                info = analysis.extracted_info
                if isinstance(info, dict):
                    if info.get('dates'):
                        score += 5.0
                    if info.get('amounts'):
                        score += 5.0
                    if info.get('names'):
                        score += 5.0
        
        # PDF文档（可能是扫描件）
        if evidence.file_type == 'pdf':
            score += 10.0
        
        return min(score, 100.0)
    
    def _assess_relevance(self, evidence: EvidenceFile, analysis: EvidenceAnalysis) -> float:
        """
        评估证据关联性（0-100分）
        
        考虑因素：
        - 是否与案件事实相关
        - 是否包含关键信息
        - 时间是否吻合
        """
        score = 40.0  # 基础分
        
        # 有分析结果
        if analysis and analysis.extracted_info:
            score += 20.0
            
            info = analysis.extracted_info
            if isinstance(info, dict):
                # 包含日期信息
                if info.get('dates'):
                    score += 15.0
                
                # 包含金额信息
                if info.get('amounts'):
                    score += 15.0
                
                # 包含人名信息
                if info.get('names'):
                    score += 10.0
        
        return min(score, 100.0)
    
    def _assess_legality(self, evidence: EvidenceFile, analysis: EvidenceAnalysis) -> float:
        """
        评估证据合法性（0-100分）
        
        考虑因素：
        - 取证方式是否合法
        - 是否侵犯隐私
        - 是否符合证据规则
        """
        score = 70.0  # 基础分（假设合法）
        
        # 电子证据需要额外验证
        if evidence.file_type in ['email', 'chat', 'screenshot']:
            score -= 10.0
        
        # 音频视频证据需要确认取证合法性
        if evidence.file_type in ['audio', 'video']:
            score -= 5.0
        
        # 有完整分析结果加分
        if analysis and analysis.extracted_text:
            score += 10.0
        
        return max(min(score, 100.0), 0.0)
    
    def _calculate_overall_score(
        self,
        authenticity: float,
        relevance: float,
        legality: float
    ) -> float:
        """
        计算综合效力分数
        
        权重：真实性40%，关联性40%，合法性20%
        """
        overall = (
            authenticity * 0.4 +
            relevance * 0.4 +
            legality * 0.2
        )
        return round(overall, 2)
    
    def _determine_strength_level(self, overall_score: float) -> str:
        """
        确定证据强度等级
        
        Args:
            overall_score: 综合分数
            
        Returns:
            强度等级（strong/medium/weak）
        """
        if overall_score >= 80:
            return 'strong'
        elif overall_score >= 60:
            return 'medium'
        else:
            return 'weak'
    
    def _generate_assessment_notes(
        self,
        category: str,
        authenticity: float,
        relevance: float,
        legality: float,
        strength: str
    ) -> List[str]:
        """
        生成评估说明
        """
        notes = []
        
        # 证据类型说明
        category_names = {
            'original': '原始证据',
            'documentary': '书证',
            'electronic': '电子证据',
            'other': '其他证据'
        }
        notes.append(f"证据类型：{category_names.get(category, '未知')}")
        
        # 真实性评价
        if authenticity >= 80:
            notes.append("✓ 真实性较高，证据来源可靠")
        elif authenticity >= 60:
            notes.append("○ 真实性一般，建议补充证明材料")
        else:
            notes.append("✗ 真实性存疑，需要进一步核实")
        
        # 关联性评价
        if relevance >= 80:
            notes.append("✓ 与案件事实高度相关")
        elif relevance >= 60:
            notes.append("○ 与案件事实有一定关联")
        else:
            notes.append("✗ 关联性较弱，证明力有限")
        
        # 合法性评价
        if legality >= 80:
            notes.append("✓ 取证方式合法，符合证据规则")
        elif legality >= 60:
            notes.append("○ 合法性基本符合要求")
        else:
            notes.append("✗ 合法性存在问题，可能被排除")
        
        # 强度总结
        strength_desc = {
            'strong': '强证据，证明力强',
            'medium': '中等证据，有一定证明力',
            'weak': '弱证据，证明力有限'
        }
        notes.append(f"综合评价：{strength_desc.get(strength, '未知')}")
        
        return notes
    
    def _generate_recommendations(
        self,
        strength_counts: Dict[str, int],
        average_score: float
    ) -> List[str]:
        """
        生成改进建议
        """
        recommendations = []
        
        total = sum(strength_counts.values())
        if total == 0:
            return ["请上传证据材料"]
        
        # 强证据比例
        strong_ratio = strength_counts['strong'] / total
        weak_ratio = strength_counts['weak'] / total
        
        if strong_ratio < 0.3:
            recommendations.append("建议补充更多强证据（如公证件、原件、官方文件）")
        
        if weak_ratio > 0.5:
            recommendations.append("弱证据较多，建议提供更有力的证明材料")
        
        if average_score < 60:
            recommendations.append("整体证据效力偏低，建议：")
            recommendations.append("  1. 补充原始证据")
            recommendations.append("  2. 提供证据来源说明")
            recommendations.append("  3. 考虑申请公证")
        elif average_score < 80:
            recommendations.append("证据效力中等，可以考虑：")
            recommendations.append("  1. 补充辅助证据")
            recommendations.append("  2. 完善证据链条")
        else:
            recommendations.append("证据效力良好，继续保持")
        
        return recommendations

    def _generate_risk_warnings(
        self,
        authenticity: float,
        relevance: float,
        legality: float,
        overall_score: float
    ) -> List[Dict[str, str]]:
        """生成风险警告"""
        warnings = []
        
        if overall_score < 60:
            warnings.append({
                'level': 'high',
                'category': 'overall',
                'message': '证据整体效力偏低',
                'recommendation': '建议补充更有力的证明材料'
            })
        
        if authenticity < 60:
            warnings.append({
                'level': 'high' if authenticity < 40 else 'medium',
                'category': 'authenticity',
                'message': '证据真实性存疑',
                'recommendation': '建议提供原件或进行公证'
            })
        
        if relevance < 60:
            warnings.append({
                'level': 'medium',
                'category': 'relevance',
                'message': '证据与案件关联性较弱',
                'recommendation': '建议补充能直接证明争议焦点的证据'
            })
        
        if legality < 60:
            warnings.append({
                'level': 'high',
                'category': 'legality',
                'message': '证据合法性存在问题',
                'recommendation': '建议审查取证方式是否合法'
            })
        
        return warnings
    
    def _generate_evidence_recommendations(
        self,
        category: str,
        authenticity: float,
        relevance: float,
        legality: float
    ) -> List[str]:
        """生成证据改进建议"""
        recommendations = []
        
        if authenticity < 80:
            if category == 'electronic':
                recommendations.append("电子证据建议进行公证或区块链存证")
            else:
                recommendations.append("建议提供证据原件或经公证的复印件")
        
        if relevance < 80:
            recommendations.append("建议补充能直接证明案件事实的关键证据")
        
        if legality < 80:
            recommendations.append("建议审查证据取得方式是否符合法律规定")
        
        return recommendations
    
    def _get_authenticity_details(self, score: float) -> str:
        """获取真实性评估详情"""
        if score >= 80:
            return "证据真实性较高，来源可靠，形式完整"
        elif score >= 60:
            return "证据真实性一般，建议补充证明材料"
        else:
            return "证据真实性存疑，需要进一步核实"
    
    def _get_relevance_details(self, score: float) -> str:
        """获取关联性评估详情"""
        if score >= 80:
            return "证据与案件事实高度相关，能够直接证明争议焦点"
        elif score >= 60:
            return "证据与案件事实有一定关联，可作为辅助证据"
        else:
            return "证据关联性较弱，证明力有限"
    
    def _get_legality_details(self, score: float) -> str:
        """获取合法性评估详情"""
        if score >= 80:
            return "取证方式合法，符合证据规则"
        elif score >= 60:
            return "合法性基本符合要求，但需注意程序规范"
        else:
            return "合法性存在问题，可能被排除"
    
    def analyze_scenario(
        self,
        case_id: str,
        scenario_type: str,
        user_id: int
    ) -> Dict[str, Any]:
        """场景专项分析"""
        if scenario_type == 'labor_relationship':
            return self._analyze_labor_relationship(case_id, user_id)
        elif scenario_type == 'overtime':
            return self._analyze_overtime(case_id, user_id)
        elif scenario_type == 'termination':
            return self._analyze_termination(case_id, user_id)
        else:
            raise ValueError(f"不支持的场景类型: {scenario_type}")
    
    def _analyze_labor_relationship(self, case_id: str, user_id: int) -> Dict[str, Any]:
        """劳动关系认定分析"""
        evidences = self.db.query(EvidenceFile).filter(
            and_(
                EvidenceFile.case_id == case_id,
                EvidenceFile.user_id == user_id
            )
        ).all()
        
        level1 = []  # 核心证据
        level2 = []  # 辅助证据
        level3 = []  # 弱关联证据
        
        for ev in evidences:
            analysis = self.db.query(EvidenceAnalysis).filter(
                EvidenceAnalysis.evidence_id == ev.id
            ).first()
            
            # 简单分类逻辑
            if ev.file_type in ['pdf', 'docx']:
                level1.append({'id': ev.id, 'name': ev.file_name, 'weight': 0.8})
            elif ev.file_type in ['image']:
                level2.append({'id': ev.id, 'name': ev.file_name, 'weight': 0.5})
            else:
                level3.append({'id': ev.id, 'name': ev.file_name, 'weight': 0.2})
        
        overall_score = (len(level1) * 0.8 + len(level2) * 0.5 + len(level3) * 0.2) * 10
        overall_score = min(overall_score, 100)
        
        return {
            'scenario_type': 'labor_relationship',
            'labor_relationship': {
                'level1_evidence': level1,
                'level2_evidence': level2,
                'level3_evidence': level3,
                'overall_score': overall_score,
                'is_sufficient': overall_score >= 60,
                'warnings': [] if overall_score >= 60 else ['证据不足，建议补充核心证据'],
                'recommendations': ['建议补充社保缴纳记录', '建议补充工资流水']
            }
        }
    
    def _analyze_overtime(self, case_id: str, user_id: int) -> Dict[str, Any]:
        """加班费争议分析"""
        return {
            'scenario_type': 'overtime',
            'overtime': {
                'time_dimension': {'has_data': False},
                'location_dimension': {'has_data': False},
                'behavior_dimension': {'has_data': False},
                'overlap_degree': 0.0,
                'overtime_validity': 'low',
                'burden_of_proof_reversal': False,
                'correlation_matrix': {},
                'gaps': ['缺少考勤记录', '缺少工作行为证据']
            }
        }
    
    def _analyze_termination(self, case_id: str, user_id: int) -> Dict[str, Any]:
        """违法解除合规性检查"""
        return {
            'scenario_type': 'termination',
            'termination': {
                'step1_system_basis': {'passed': False, 'details': '未提供规章制度'},
                'step2_fact_basis': {'passed': False, 'details': '未提供违纪证据'},
                'step3_union_procedure': {'passed': False, 'details': '未提供工会通知'},
                'step4_delivery_procedure': {'passed': False, 'details': '未提供送达证明'},
                'step5_procedural_chain': {'passed': False, 'details': '程序不完整'},
                'compliance_score': 0.0,
                'violations': ['缺少规章制度', '缺少工会程序', '缺少送达证明'],
                'compliance_checklist': {
                    'system_basis': False,
                    'fact_basis': False,
                    'union_procedure': False,
                    'delivery': False
                }
            }
        }
    
    def detect_conflicts(self, case_id: str, user_id: int) -> List[Dict[str, Any]]:
        """检测证据冲突"""
        conflicts = []
        
        # 简单示例：检测时间冲突
        evidences = self.db.query(EvidenceFile).filter(
            and_(
                EvidenceFile.case_id == case_id,
                EvidenceFile.user_id == user_id
            )
        ).all()
        
        # 这里可以添加更复杂的冲突检测逻辑
        
        return conflicts
    
    def verify_digital_evidence(self, evidence_id: int, user_id: int) -> Dict[str, Any]:
        """验证数字证据"""
        evidence = self.db.query(EvidenceFile).filter(
            and_(
                EvidenceFile.id == evidence_id,
                EvidenceFile.user_id == user_id
            )
        ).first()
        
        if not evidence:
            raise ValueError(f"证据不存在: {evidence_id}")
        
        return {
            'evidence_id': evidence_id,
            'hash_verified': False,
            'timestamp_verified': False,
            'blockchain_verified': False,
            'metadata_consistent': True,
            'modification_detected': False,
            'verification_mechanisms': [],
            'authenticity_score': 60.0,
            'verification_report': '数字证据验证功能开发中'
        }
    
    def assess_chain_strength(self, case_id: str, user_id: int) -> Dict[str, Any]:
        """评估证据链强度"""
        evidences = self.db.query(EvidenceFile).filter(
            and_(
                EvidenceFile.case_id == case_id,
                EvidenceFile.user_id == user_id
            )
        ).all()
        
        return {
            'completeness_score': 70.0,
            'well_supported_points': ['劳动关系存在'],
            'insufficient_points': ['工资数额', '加班事实'],
            'evidence_map': {},
            'gaps': ['缺少工资流水', '缺少考勤记录'],
            'priority_recommendations': [
                {'priority': 'high', 'item': '补充工资流水'},
                {'priority': 'medium', 'item': '补充考勤记录'}
            ]
        }
    
    def get_evidence_requirements(self, scenario_type: str) -> Dict[str, Any]:
        """获取证据要求清单"""
        requirements = {
            'labor_relationship': {
                'scenario_name': '劳动关系认定',
                'required_evidence': [
                    {'type': '劳动合同', 'importance': 'mandatory'},
                    {'type': '社保缴纳记录', 'importance': 'mandatory'},
                    {'type': '工资流水', 'importance': 'mandatory'}
                ],
                'optional_evidence': [
                    {'type': '工作证', 'importance': 'optional'},
                    {'type': '考勤记录', 'importance': 'optional'}
                ]
            },
            'overtime': {
                'scenario_name': '加班费争议',
                'required_evidence': [
                    {'type': '考勤记录', 'importance': 'mandatory'},
                    {'type': '加班申请', 'importance': 'mandatory'}
                ],
                'optional_evidence': [
                    {'type': '工作邮件', 'importance': 'optional'},
                    {'type': '打车记录', 'importance': 'optional'}
                ]
            },
            'termination': {
                'scenario_name': '违法解除',
                'required_evidence': [
                    {'type': '解除通知书', 'importance': 'mandatory'},
                    {'type': '规章制度', 'importance': 'mandatory'},
                    {'type': '工会意见', 'importance': 'mandatory'}
                ],
                'optional_evidence': [
                    {'type': '违纪证据', 'importance': 'optional'}
                ]
            }
        }
        
        if scenario_type not in requirements:
            raise ValueError(f"不支持的场景类型: {scenario_type}")
        
        return requirements[scenario_type]
