"""
案由知识库服务
提供案由识别、知识查询等功能
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
import json


class CaseTypeKnowledgeService:
    """案由知识库服务"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def get_all_case_types(self, category: Optional[str] = None) -> Dict[str, Any]:
        """
        获取所有案由列表
        
        Args:
            category: 案由分类（可选）
            
        Returns:
            案由列表（按分类分组）
        """
        # 构建查询
        if category:
            query = text("""
                SELECT case_type, case_category 
                FROM case_type_knowledge 
                WHERE case_category LIKE :category
                ORDER BY case_category, case_type
            """)
            result = self.db.execute(query, {"category": f"%{category}%"})
        else:
            query = text("""
                SELECT case_type, case_category 
                FROM case_type_knowledge 
                ORDER BY case_category, case_type
            """)
            result = self.db.execute(query)
        
        # 按分类分组
        categories = {}
        for row in result:
            case_type = row[0]
            case_category = row[1]
            
            # 提取一级分类
            parts = case_category.split(' > ')
            if len(parts) >= 2:
                main_category = parts[1]  # 跳过"民事"，取"合同纠纷"等
            else:
                main_category = "其他"
            
            if main_category not in categories:
                categories[main_category] = {
                    "name": main_category,
                    "case_types": []
                }
            
            categories[main_category]["case_types"].append(case_type)
        
        return {
            "categories": list(categories.values())
        }
    
    def get_case_type_knowledge(self, case_type: str) -> Optional[Dict[str, Any]]:
        """
        获取案由知识
        
        Args:
            case_type: 案由类型
            
        Returns:
            案由知识详情
        """
        result = self.db.execute(
            text("""
                SELECT case_type, case_category, legal_elements, evidence_types,
                       evidence_ranking, burden_of_proof, legal_provisions, 
                       typical_cases, keywords, version
                FROM case_type_knowledge
                WHERE case_type = :case_type
            """),
            {"case_type": case_type}
        )
        
        row = result.fetchone()
        if not row:
            return None
        
        # 解析JSON字段
        try:
            legal_elements = json.loads(row[2]) if row[2] else []
            evidence_types = json.loads(row[3]) if row[3] else []
            evidence_ranking = json.loads(row[4]) if row[4] else []
            burden_of_proof = json.loads(row[5]) if row[5] else {}
            legal_provisions = json.loads(row[6]) if row[6] else []
            typical_cases = json.loads(row[7]) if row[7] else []
        except:
            legal_elements = []
            evidence_types = []
            evidence_ranking = []
            burden_of_proof = {}
            legal_provisions = []
            typical_cases = []
        
        return {
            "case_type": row[0],
            "case_category": row[1],
            "legal_elements": legal_elements,
            "evidence_types": evidence_types,
            "evidence_ranking": evidence_ranking,
            "burden_of_proof": burden_of_proof,
            "legal_provisions": legal_provisions,
            "typical_cases": typical_cases,
            "keywords": row[8],
            "version": row[9]
        }
    
    def identify_case_type(self, case_description: str) -> List[Dict[str, Any]]:
        """
        识别案由类型
        
        Args:
            case_description: 案件描述
            
        Returns:
            识别结果列表（按相关性排序）
        """
        # 获取所有案由
        result = self.db.execute(
            text("SELECT case_type, keywords FROM case_type_knowledge")
        )
        
        scores = []
        for row in result:
            case_type = row[0]
            keywords = row[1]
            
            if not keywords:
                continue
            
            # 计算关键词匹配得分
            keyword_list = [k.strip() for k in keywords.split(',')]
            match_count = sum(1 for keyword in keyword_list if keyword in case_description)
            
            if match_count > 0:
                # 简单的相关性计算：匹配关键词数量 / 总关键词数量
                confidence = min(match_count / len(keyword_list), 1.0)
                
                # 生成识别原因
                matched_keywords = [k for k in keyword_list if k in case_description]
                reason = f"案件描述包含{', '.join(matched_keywords[:3])}等关键词，符合{case_type}特征"
                
                scores.append({
                    "case_type": case_type,
                    "confidence": round(confidence, 2),
                    "reason": reason
                })
        
        # 按相关性排序，返回Top 3
        scores.sort(key=lambda x: x["confidence"], reverse=True)
        top_results = scores[:3]
        
        # 如果有结果，推荐置信度最高的
        recommended = top_results[0]["case_type"] if top_results else None
        
        return {
            "identified_cases": top_results,
            "recommended": recommended
        }
    
    def get_evidence_requirements(self, case_type: str) -> Optional[Dict[str, Any]]:
        """
        获取证据要求
        
        Args:
            case_type: 案由类型
            
        Returns:
            证据要求详情
        """
        knowledge = self.get_case_type_knowledge(case_type)
        if not knowledge:
            return None
        
        legal_elements = knowledge.get("legal_elements", [])
        
        required_evidence = []
        optional_evidence = []
        
        for element in legal_elements:
            evidence_types = element.get("evidence_types", [])
            proof_ranking = element.get("proof_strength_ranking", [])
            best_evidence = proof_ranking[0] if proof_ranking else (evidence_types[0] if evidence_types else "")
            
            item = {
                "legal_element": element.get("name", ""),
                "evidence_types": evidence_types,
                "best_evidence": best_evidence,
                "description": element.get("description", "")
            }
            
            if element.get("is_required", False):
                required_evidence.append(item)
            else:
                optional_evidence.append(item)
        
        return {
            "case_type": case_type,
            "required_evidence": required_evidence,
            "optional_evidence": optional_evidence
        }
    
    def compare_case_types(self, case_types: List[str]) -> Dict[str, Any]:
        """
        对比多个案由
        
        Args:
            case_types: 案由类型列表
            
        Returns:
            对比结果
        """
        comparison = []
        
        for case_type in case_types:
            knowledge = self.get_case_type_knowledge(case_type)
            if knowledge:
                comparison.append({
                    "case_type": case_type,
                    "legal_elements_count": len(knowledge.get("legal_elements", [])),
                    "required_elements": [
                        e["name"] for e in knowledge.get("legal_elements", [])
                        if e.get("is_required", False)
                    ],
                    "burden_of_proof": knowledge.get("burden_of_proof", {}),
                    "legal_provisions": knowledge.get("legal_provisions", [])
                })
        
        return {
            "comparison": comparison
        }
