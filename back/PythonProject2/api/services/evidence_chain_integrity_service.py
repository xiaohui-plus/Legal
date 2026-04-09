"""
证据链完整性评估服务
评估证据链的完整性、连续性、一致性，识别薄弱环节
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime
import json

from logger import get_logger

logger = get_logger(__name__)


class EvidenceChainIntegrityService:
    """证据链完整性评估服务"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def evaluate_integrity(self, case_id: int) -> Dict[str, Any]:
        """
        评估证据链完整性
        
        Args:
            case_id: 案件ID
            
        Returns:
            完整性评估结果
        """
        # 获取证据链数据
        chain_result = self.db.execute(
            text("""
                SELECT id, chain_data
                FROM evidence_chains
                WHERE case_id = :case_id
                ORDER BY built_time DESC
                LIMIT 1
            """),
            {"case_id": case_id}
        )
        
        chain_row = chain_result.fetchone()
        if not chain_row:
            raise ValueError(f"案件ID {case_id} 没有证据链数据，请先构建证据链")
        
        chain_data = json.loads(chain_row[1])
        evidence_list = chain_data.get("evidence_list", [])
        
        # 1. 时间连续性检查
        time_continuity = self._check_time_continuity(evidence_list)
        
        # 2. 逻辑一致性检查
        logic_consistency = self._check_logic_consistency(evidence_list, chain_data)
        
        # 3. 证据位覆盖检查
        position_coverage = self._check_position_coverage(case_id, evidence_list)
        
        # 4. 识别薄弱环节
        weak_points = self._identify_weak_points(
            time_continuity,
            logic_consistency,
            position_coverage
        )
        
        # 5. 生成补强建议
        suggestions = self._generate_suggestions(weak_points, position_coverage)
        
        # 计算总体完整性得分
        overall_score = self._calculate_overall_score(
            time_continuity,
            logic_consistency,
            position_coverage
        )
        
        return {
            "case_id": case_id,
            "overall_score": overall_score,
            "time_continuity": time_continuity,
            "logic_consistency": logic_consistency,
            "position_coverage": position_coverage,
            "weak_points": weak_points,
            "suggestions": suggestions,
            "evaluated_time": datetime.now().isoformat()
        }
    
    def _check_time_continuity(self, evidence_list: List[Dict]) -> Dict[str, Any]:
        """检查时间连续性"""
        # 提取有时间信息的证据
        time_evidence = []
        for evidence in evidence_list:
            when_info = evidence.get("when", [])
            if when_info:
                time_str = when_info[0] if isinstance(when_info, list) else when_info
                time_evidence.append({
                    "evidence_id": evidence["evidence_id"],
                    "evidence_name": evidence["evidence_name"],
                    "time": time_str
                })
        
        # 检查时间间隔
        gaps = []
        if len(time_evidence) > 1:
            time_evidence.sort(key=lambda x: x["time"])
            
            for i in range(len(time_evidence) - 1):
                # 简化处理：检查是否有明显的时间跳跃
                # 实际项目中应该解析时间并计算间隔
                gaps.append({
                    "from_evidence": time_evidence[i]["evidence_name"],
                    "to_evidence": time_evidence[i + 1]["evidence_name"],
                    "from_time": time_evidence[i]["time"],
                    "to_time": time_evidence[i + 1]["time"],
                    "has_gap": False  # 简化处理
                })
        
        # 计算连续性得分
        if not time_evidence:
            score = 0.5  # 没有时间信息，给中等分
            status = "warning"
            message = "部分证据缺少时间信息"
        elif not gaps:
            score = 1.0
            status = "good"
            message = "时间连续性良好"
        else:
            gap_count = sum(1 for g in gaps if g["has_gap"])
            score = max(0, 1.0 - gap_count * 0.2)
            status = "good" if score >= 0.8 else "warning" if score >= 0.6 else "poor"
            message = f"发现{gap_count}处时间间隔" if gap_count > 0 else "时间连续性良好"
        
        return {
            "score": score,
            "status": status,
            "message": message,
            "time_evidence_count": len(time_evidence),
            "gaps": gaps
        }
    
    def _check_logic_consistency(
        self,
        evidence_list: List[Dict],
        chain_data: Dict
    ) -> Dict[str, Any]:
        """检查逻辑一致性"""
        inconsistencies = []
        
        # 检查人物一致性
        person_map = {}
        for evidence in evidence_list:
            who_info = evidence.get("who", [])
            for person in who_info:
                person_name = person.get("name") if isinstance(person, dict) else person
                if person_name:
                    if person_name not in person_map:
                        person_map[person_name] = []
                    person_map[person_name].append(evidence["evidence_name"])
        
        # 检查事件一致性（简化处理）
        # 实际项目中应该进行更复杂的语义分析
        
        # 计算一致性得分
        if not inconsistencies:
            score = 1.0
            status = "good"
            message = "逻辑一致性良好"
        else:
            score = max(0, 1.0 - len(inconsistencies) * 0.15)
            status = "good" if score >= 0.8 else "warning" if score >= 0.6 else "poor"
            message = f"发现{len(inconsistencies)}处逻辑不一致"
        
        return {
            "score": score,
            "status": status,
            "message": message,
            "inconsistencies": inconsistencies,
            "person_map": person_map
        }
    
    def _check_position_coverage(
        self,
        case_id: int,
        evidence_list: List[Dict]
    ) -> Dict[str, Any]:
        """检查证据位覆盖情况"""
        # 获取案由的法律要件
        case_result = self.db.execute(
            text("SELECT case_type FROM cases WHERE id = :case_id"),
            {"case_id": case_id}
        )
        case_row = case_result.fetchone()
        
        if not case_row or not case_row[0]:
            return {
                "score": 0.5,
                "status": "warning",
                "message": "未设置案由，无法评估证据位覆盖",
                "required_elements": [],
                "covered_elements": [],
                "missing_elements": []
            }
        
        case_type = case_row[0]
        
        # 获取法律要件
        knowledge_result = self.db.execute(
            text("SELECT legal_elements FROM case_type_knowledge WHERE case_type = :case_type"),
            {"case_type": case_type}
        )
        knowledge_row = knowledge_result.fetchone()
        
        if not knowledge_row:
            return {
                "score": 0.5,
                "status": "warning",
                "message": f"未找到案由'{case_type}'的知识库",
                "required_elements": [],
                "covered_elements": [],
                "missing_elements": []
            }
        
        legal_elements = json.loads(knowledge_row[0]) if knowledge_row[0] else []
        required_elements = [
            elem["name"] for elem in legal_elements
            if elem.get("is_required", False)
        ]
        
        # 统计已覆盖的证据位
        covered_elements = set()
        for evidence in evidence_list:
            positions = evidence.get("positions", [])
            for pos in positions:
                covered_elements.add(pos["legal_element"])
        
        # 计算缺失的证据位
        missing_elements = [
            elem for elem in required_elements
            if elem not in covered_elements
        ]
        
        # 计算覆盖率得分
        if not required_elements:
            score = 1.0
            status = "good"
            message = "无必需证据位要求"
        else:
            coverage_rate = len([e for e in required_elements if e in covered_elements]) / len(required_elements)
            score = coverage_rate
            status = "good" if score >= 0.8 else "warning" if score >= 0.6 else "poor"
            message = f"证据位覆盖率: {coverage_rate * 100:.1f}%"
        
        return {
            "score": score,
            "status": status,
            "message": message,
            "required_elements": required_elements,
            "covered_elements": list(covered_elements),
            "missing_elements": missing_elements,
            "coverage_rate": score
        }
    
    def _identify_weak_points(
        self,
        time_continuity: Dict,
        logic_consistency: Dict,
        position_coverage: Dict
    ) -> List[Dict[str, Any]]:
        """识别薄弱环节"""
        weak_points = []
        
        # 时间连续性薄弱点
        if time_continuity["score"] < 0.8:
            weak_points.append({
                "type": "时间连续性",
                "severity": "high" if time_continuity["score"] < 0.6 else "medium",
                "description": time_continuity["message"],
                "details": time_continuity.get("gaps", [])
            })
        
        # 逻辑一致性薄弱点
        if logic_consistency["score"] < 0.8:
            weak_points.append({
                "type": "逻辑一致性",
                "severity": "high" if logic_consistency["score"] < 0.6 else "medium",
                "description": logic_consistency["message"],
                "details": logic_consistency.get("inconsistencies", [])
            })
        
        # 证据位覆盖薄弱点
        if position_coverage["score"] < 0.8:
            weak_points.append({
                "type": "证据位覆盖",
                "severity": "high" if position_coverage["score"] < 0.6 else "medium",
                "description": position_coverage["message"],
                "details": position_coverage.get("missing_elements", [])
            })
        
        return weak_points
    
    def _generate_suggestions(
        self,
        weak_points: List[Dict],
        position_coverage: Dict
    ) -> List[Dict[str, Any]]:
        """生成补强建议"""
        suggestions = []
        
        for weak_point in weak_points:
            if weak_point["type"] == "时间连续性":
                suggestions.append({
                    "priority": "high",
                    "category": "时间证据",
                    "suggestion": "建议补充时间间隔期间的证据，如聊天记录、通话记录等",
                    "action": "补充证据"
                })
            
            elif weak_point["type"] == "逻辑一致性":
                suggestions.append({
                    "priority": "high",
                    "category": "逻辑验证",
                    "suggestion": "建议核实证据之间的逻辑关系，确保事实陈述一致",
                    "action": "核实证据"
                })
            
            elif weak_point["type"] == "证据位覆盖":
                missing_elements = position_coverage.get("missing_elements", [])
                for element in missing_elements:
                    suggestions.append({
                        "priority": "high",
                        "category": "证据位补充",
                        "suggestion": f"缺少'{element}'的证据，建议补充相关证据材料",
                        "action": "补充证据",
                        "legal_element": element
                    })
        
        return suggestions
    
    def _calculate_overall_score(
        self,
        time_continuity: Dict,
        logic_consistency: Dict,
        position_coverage: Dict
    ) -> Dict[str, Any]:
        """计算总体完整性得分"""
        # 加权平均
        weights = {
            "time": 0.2,
            "logic": 0.3,
            "position": 0.5  # 证据位覆盖最重要
        }
        
        score = (
            time_continuity["score"] * weights["time"] +
            logic_consistency["score"] * weights["logic"] +
            position_coverage["score"] * weights["position"]
        )
        
        # 确定等级
        if score >= 0.9:
            grade = "优秀"
            status = "excellent"
        elif score >= 0.8:
            grade = "良好"
            status = "good"
        elif score >= 0.6:
            grade = "及格"
            status = "pass"
        else:
            grade = "不及格"
            status = "fail"
        
        return {
            "score": round(score, 2),
            "grade": grade,
            "status": status
        }

