"""
证据位服务
提供证据位标注、分析等功能
"""

from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text
import json


class EvidencePosition:
    """证据位数据类"""
    def __init__(self, evidence_id: int, case_id: str, case_type: str,
                 legal_element: str, proof_strength: float, is_required: bool,
                 legal_basis: str = None, description: str = None):
        self.evidence_id = evidence_id
        self.case_id = case_id
        self.case_type = case_type
        self.legal_element = legal_element
        self.proof_strength = proof_strength
        self.is_required = is_required
        self.legal_basis = legal_basis
        self.description = description


class EvidencePositionService:
    """证据位服务"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def annotate(self, evidence_id: int, case_type: str, auto: bool = True) -> List[EvidencePosition]:
        """
        标注证据位
        
        Args:
            evidence_id: 证据ID
            case_type: 案由类型
            auto: 是否自动标注
            
        Returns:
            证据位列表
        """
        # 获取证据信息
        result = self.db.execute(
            text("SELECT case_id, extracted_text FROM evidence_files WHERE id = :evidence_id"),
            {"evidence_id": evidence_id}
        )
        evidence = result.fetchone()
        
        if not evidence:
            return []
        
        case_id = evidence[0]
        text_content = evidence[1] or ""
        
        # 获取案由的法律要件
        legal_elements = self._get_legal_elements(case_type)
        
        if not legal_elements:
            return []
        
        # 计算相关性并标注
        positions = []
        for element in legal_elements:
            relevance = self._calculate_relevance(text_content, element)
            
            if relevance > 0.3:  # 阈值
                position = EvidencePosition(
                    evidence_id=evidence_id,
                    case_id=case_id,
                    case_type=case_type,
                    legal_element=element['name'],
                    proof_strength=relevance,
                    is_required=element['is_required'],
                    legal_basis=element.get('legal_basis', ''),
                    description=f"证明{element['description']}"
                )
                positions.append(position)
                
                # 保存到数据库
                self._save_position(position)
        
        return positions
    
    def _get_legal_elements(self, case_type: str) -> List[Dict]:
        """获取案由的法律要件"""
        result = self.db.execute(
            text("SELECT legal_elements FROM case_type_knowledge WHERE case_type = :case_type"),
            {"case_type": case_type}
        )
        row = result.fetchone()
        
        if not row or not row[0]:
            return []
        
        try:
            return json.loads(row[0])
        except:
            return []
    
    def _calculate_relevance(self, text: str, element: Dict) -> float:
        """
        计算相关性
        
        简化版本：基于关键词匹配
        """
        if not text:
            return 0.0
        
        keywords = element.get('keywords', [])
        if not keywords:
            return 0.0
        
        # 关键词匹配得分
        match_count = sum(1 for keyword in keywords if keyword in text)
        keyword_score = min(match_count / len(keywords), 1.0)
        
        return keyword_score
    
    def _save_position(self, position: EvidencePosition):
        """保存证据位到数据库"""
        try:
            # 检查是否已存在
            result = self.db.execute(
                text("""
                    SELECT id FROM evidence_positions 
                    WHERE evidence_id = :evidence_id AND legal_element = :legal_element
                """),
                {
                    "evidence_id": position.evidence_id,
                    "legal_element": position.legal_element
                }
            )
            existing = result.fetchone()
            
            if existing:
                # 更新
                self.db.execute(
                    text("""
                        UPDATE evidence_positions 
                        SET proof_strength = :proof_strength,
                            is_required = :is_required,
                            legal_basis = :legal_basis,
                            description = :description
                        WHERE id = :id
                    """),
                    {
                        "id": existing[0],
                        "proof_strength": position.proof_strength,
                        "is_required": position.is_required,
                        "legal_basis": position.legal_basis,
                        "description": position.description
                    }
                )
            else:
                # 插入
                self.db.execute(
                    text("""
                        INSERT INTO evidence_positions 
                        (evidence_id, case_id, case_type, legal_element, proof_strength, 
                         is_required, legal_basis, description)
                        VALUES 
                        (:evidence_id, :case_id, :case_type, :legal_element, :proof_strength,
                         :is_required, :legal_basis, :description)
                    """),
                    {
                        "evidence_id": position.evidence_id,
                        "case_id": position.case_id,
                        "case_type": position.case_type,
                        "legal_element": position.legal_element,
                        "proof_strength": position.proof_strength,
                        "is_required": position.is_required,
                        "legal_basis": position.legal_basis,
                        "description": position.description
                    }
                )
            
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            print(f"保存证据位失败: {e}")
    
    def get_position_distribution(self, case_id: str) -> Dict[str, Any]:
        """获取证据位分布"""
        # 获取案由类型
        result = self.db.execute(
            text("""
                SELECT DISTINCT ep.case_type 
                FROM evidence_positions ep
                WHERE ep.case_id = :case_id
                LIMIT 1
            """),
            {"case_id": case_id}
        )
        case_type_row = result.fetchone()
        case_type = case_type_row[0] if case_type_row else "未知"
        
        # 获取所有证据位
        result = self.db.execute(
            text("""
                SELECT ep.legal_element, ep.proof_strength, ep.evidence_id,
                       ef.file_name
                FROM evidence_positions ep
                JOIN evidence_files ef ON ep.evidence_id = ef.id
                WHERE ep.case_id = :case_id
                ORDER BY ep.legal_element, ep.proof_strength DESC
            """),
            {"case_id": case_id}
        )
        
        # 按法律要件分组
        distribution = {}
        for row in result:
            legal_element = row[0]
            proof_strength = float(row[1])
            evidence_id = row[2]
            file_name = row[3]
            
            if legal_element not in distribution:
                distribution[legal_element] = {
                    "evidence_count": 0,
                    "avg_proof_strength": 0.0,
                    "evidences": []
                }
            
            distribution[legal_element]["evidences"].append({
                "evidence_id": evidence_id,
                "file_name": file_name,
                "proof_strength": proof_strength
            })
            distribution[legal_element]["evidence_count"] += 1
        
        # 计算平均证明强度
        for element, data in distribution.items():
            if data["evidences"]:
                avg_strength = sum(e["proof_strength"] for e in data["evidences"]) / len(data["evidences"])
                data["avg_proof_strength"] = round(avg_strength, 2)
        
        return {
            "case_id": case_id,
            "case_type": case_type,
            "position_distribution": distribution
        }
    
    def analyze_coverage(self, case_id: str) -> Dict[str, Any]:
        """分析法律要件覆盖情况"""
        # 获取案由类型
        result = self.db.execute(
            text("""
                SELECT DISTINCT ep.case_type 
                FROM evidence_positions ep
                WHERE ep.case_id = :case_id
                LIMIT 1
            """),
            {"case_id": case_id}
        )
        case_type_row = result.fetchone()
        
        if not case_type_row:
            return {
                "case_id": case_id,
                "case_type": "未知",
                "coverage": {
                    "total_elements": 0,
                    "covered_elements": 0,
                    "coverage_rate": 0.0,
                    "elements": {}
                }
            }
        
        case_type = case_type_row[0]
        
        # 获取所有法律要件
        legal_elements = self._get_legal_elements(case_type)
        
        # 获取已标注的证据位
        result = self.db.execute(
            text("""
                SELECT legal_element, COUNT(*) as count, AVG(proof_strength) as avg_strength
                FROM evidence_positions
                WHERE case_id = :case_id
                GROUP BY legal_element
            """),
            {"case_id": case_id}
        )
        
        covered_elements = {}
        for row in result:
            covered_elements[row[0]] = {
                "evidence_count": row[1],
                "avg_proof_strength": round(float(row[2]), 2)
            }
        
        # 分析覆盖情况
        elements = {}
        covered_count = 0
        
        for element in legal_elements:
            element_name = element['name']
            is_covered = element_name in covered_elements
            
            if is_covered:
                covered_count += 1
            
            elements[element_name] = {
                "is_required": element['is_required'],
                "is_covered": is_covered,
                "evidence_count": covered_elements.get(element_name, {}).get("evidence_count", 0),
                "avg_proof_strength": covered_elements.get(element_name, {}).get("avg_proof_strength", 0.0)
            }
        
        total_elements = len(legal_elements)
        coverage_rate = covered_count / total_elements if total_elements > 0 else 0.0
        
        return {
            "case_id": case_id,
            "case_type": case_type,
            "coverage": {
                "total_elements": total_elements,
                "covered_elements": covered_count,
                "coverage_rate": round(coverage_rate, 2),
                "elements": elements
            }
        }
    
    def generate_suggestions(self, case_id: str) -> List[Dict]:
        """生成补强建议"""
        coverage = self.analyze_coverage(case_id)
        suggestions = []
        
        for element_name, info in coverage['coverage']['elements'].items():
            if info['is_required'] and not info['is_covered']:
                # 必备要件缺失
                suggestions.append({
                    "legal_element": element_name,
                    "priority": "high",
                    "suggestion": f"缺少{element_name}证据，建议尽快补充相关证据",
                    "evidence_types": self._get_evidence_types(coverage['case_type'], element_name)
                })
            elif info['is_covered'] and info['avg_proof_strength'] < 0.6:
                # 证明强度不足
                suggestions.append({
                    "legal_element": element_name,
                    "priority": "medium",
                    "suggestion": f"{element_name}证据证明力较弱，建议补充更有力的证据",
                    "evidence_types": self._get_evidence_types(coverage['case_type'], element_name)
                })
        
        return suggestions
    
    def _get_evidence_types(self, case_type: str, legal_element: str) -> List[str]:
        """获取法律要件对应的证据类型"""
        legal_elements = self._get_legal_elements(case_type)
        
        for element in legal_elements:
            if element['name'] == legal_element:
                return element.get('evidence_types', [])
        
        return []
