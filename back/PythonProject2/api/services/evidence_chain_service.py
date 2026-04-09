"""
证据链分析服务
提供证据链构建、时序分析、关系图谱生成等功能
"""

from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime
import json

from logger import get_logger

logger = get_logger(__name__)


class EvidenceChainService:
    """证据链分析服务"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def build_evidence_chain(self, case_id: str) -> Dict[str, Any]:
        """
        构建证据链
        
        Args:
            case_id: 案件ID
            
        Returns:
            证据链构建结果
        """
        # 获取案件所有证据
        evidence_result = self.db.execute(
            text("""
                SELECT id, evidence_name, evidence_type, upload_time, 
                       file_path, description
                FROM evidence
                WHERE case_id = :case_id
                ORDER BY upload_time
            """),
            {"case_id": case_id}
        )
        
        evidence_list = []
        for row in evidence_result:
            evidence_id = row[0]
            
            # 获取证据的5W1H信息
            analysis_result = self.db.execute(
                text("""
                    SELECT who_info, what_info, when_info, where_info, 
                           why_info, how_info
                    FROM evidence_analysis
                    WHERE evidence_id = :evidence_id
                """),
                {"evidence_id": evidence_id}
            )
            
            analysis_row = analysis_result.fetchone()
            
            who_info = json.loads(analysis_row[0]) if analysis_row and analysis_row[0] else []
            what_info = json.loads(analysis_row[1]) if analysis_row and analysis_row[1] else []
            when_info = json.loads(analysis_row[2]) if analysis_row and analysis_row[2] else []
            where_info = json.loads(analysis_row[3]) if analysis_row and analysis_row[3] else []
            why_info = json.loads(analysis_row[4]) if analysis_row and analysis_row[4] else []
            how_info = json.loads(analysis_row[5]) if analysis_row and analysis_row[5] else []
            
            # 获取证据位信息
            position_result = self.db.execute(
                text("""
                    SELECT legal_element, relevance
                    FROM evidence_positions
                    WHERE evidence_id = :evidence_id
                    ORDER BY relevance DESC
                """),
                {"evidence_id": evidence_id}
            )
            
            positions = [
                {"legal_element": row[0], "relevance": row[1]}
                for row in position_result
            ]
            
            evidence_list.append({
                "evidence_id": evidence_id,
                "evidence_name": row[1],
                "evidence_type": row[2],
                "upload_time": row[3].isoformat() if row[3] else None,
                "who": who_info,
                "what": what_info,
                "when": when_info,
                "where": where_info,
                "why": why_info,
                "how": how_info,
                "positions": positions
            })
        
        # 分析时间关系
        time_relations = self._analyze_time_relations(evidence_list)
        
        # 分析人物关系
        person_relations = self._analyze_person_relations(evidence_list)
        
        # 分析事件关系
        event_relations = self._analyze_event_relations(evidence_list)
        
        # 分析证据位关系
        position_relations = self._analyze_position_relations(evidence_list)
        
        # 保存证据链到数据库
        chain_id = self._save_evidence_chain(
            case_id,
            evidence_list,
            time_relations,
            person_relations,
            event_relations,
            position_relations
        )
        
        return {
            "chain_id": chain_id,
            "case_id": case_id,
            "evidence_count": len(evidence_list),
            "evidence_list": evidence_list,
            "time_relations": time_relations,
            "person_relations": person_relations,
            "event_relations": event_relations,
            "position_relations": position_relations,
            "built_time": datetime.now().isoformat()
        }
    
    def _analyze_time_relations(self, evidence_list: List[Dict]) -> List[Dict]:
        """分析时间关系"""
        relations = []
        
        # 按时间排序证据
        time_sorted = []
        for evidence in evidence_list:
            when_info = evidence.get("when", [])
            if when_info:
                # 取第一个时间信息
                time_sorted.append({
                    "evidence_id": evidence["evidence_id"],
                    "evidence_name": evidence["evidence_name"],
                    "time": when_info[0] if isinstance(when_info, list) else when_info
                })
        
        # 生成时间关系
        for i in range(len(time_sorted) - 1):
            relations.append({
                "from_evidence": time_sorted[i]["evidence_id"],
                "to_evidence": time_sorted[i + 1]["evidence_id"],
                "relation_type": "时间先后",
                "description": f"{time_sorted[i]['evidence_name']} 发生在 {time_sorted[i + 1]['evidence_name']} 之前"
            })
        
        return relations
    
    def _analyze_person_relations(self, evidence_list: List[Dict]) -> List[Dict]:
        """分析人物关系"""
        relations = []
        person_evidence_map = {}
        
        # 建立人物-证据映射
        for evidence in evidence_list:
            who_info = evidence.get("who", [])
            for person in who_info:
                person_name = person.get("name") if isinstance(person, dict) else person
                if person_name:
                    if person_name not in person_evidence_map:
                        person_evidence_map[person_name] = []
                    person_evidence_map[person_name].append(evidence["evidence_id"])
        
        # 生成人物关系
        for person, evidence_ids in person_evidence_map.items():
            if len(evidence_ids) > 1:
                for i in range(len(evidence_ids) - 1):
                    relations.append({
                        "from_evidence": evidence_ids[i],
                        "to_evidence": evidence_ids[i + 1],
                        "relation_type": "共同人物",
                        "person": person,
                        "description": f"两份证据都涉及 {person}"
                    })
        
        return relations
    
    def _analyze_event_relations(self, evidence_list: List[Dict]) -> List[Dict]:
        """分析事件关系"""
        relations = []
        
        # 简单的事件关联分析（基于what信息）
        for i, evidence1 in enumerate(evidence_list):
            what1 = evidence1.get("what", [])
            if not what1:
                continue
            
            for j, evidence2 in enumerate(evidence_list[i + 1:], start=i + 1):
                what2 = evidence2.get("what", [])
                if not what2:
                    continue
                
                # 检查是否有共同的事件关键词
                keywords1 = set(str(w).split() for w in what1)
                keywords2 = set(str(w).split() for w in what2)
                
                # 简化处理：如果有任何交集，认为有关联
                if keywords1 & keywords2:
                    relations.append({
                        "from_evidence": evidence1["evidence_id"],
                        "to_evidence": evidence2["evidence_id"],
                        "relation_type": "事件关联",
                        "description": f"{evidence1['evidence_name']} 与 {evidence2['evidence_name']} 涉及相关事件"
                    })
        
        return relations
    
    def _analyze_position_relations(self, evidence_list: List[Dict]) -> List[Dict]:
        """分析证据位关系"""
        relations = []
        position_evidence_map = {}
        
        # 建立证据位-证据映射
        for evidence in evidence_list:
            positions = evidence.get("positions", [])
            for pos in positions:
                legal_element = pos.get("legal_element")
                if legal_element:
                    if legal_element not in position_evidence_map:
                        position_evidence_map[legal_element] = []
                    position_evidence_map[legal_element].append({
                        "evidence_id": evidence["evidence_id"],
                        "relevance": pos.get("relevance", 0)
                    })
        
        # 生成证据位关系
        for legal_element, evidence_items in position_evidence_map.items():
            if len(evidence_items) > 1:
                # 按相关性排序
                evidence_items.sort(key=lambda x: x["relevance"], reverse=True)
                
                for i in range(len(evidence_items) - 1):
                    relations.append({
                        "from_evidence": evidence_items[i]["evidence_id"],
                        "to_evidence": evidence_items[i + 1]["evidence_id"],
                        "relation_type": "共同证据位",
                        "legal_element": legal_element,
                        "description": f"两份证据都用于证明 {legal_element}"
                    })
        
        return relations
    
    def _save_evidence_chain(
        self,
        case_id: str,
        evidence_list: List[Dict],
        time_relations: List[Dict],
        person_relations: List[Dict],
        event_relations: List[Dict],
        position_relations: List[Dict]
    ) -> int:
        """保存证据链到数据库"""
        chain_data = {
            "evidence_list": evidence_list,
            "time_relations": time_relations,
            "person_relations": person_relations,
            "event_relations": event_relations,
            "position_relations": position_relations
        }
        
        result = self.db.execute(
            text("""
                INSERT INTO evidence_chains
                (case_id, chain_data, built_time)
                VALUES (:case_id, :chain_data, :built_time)
            """),
            {
                "case_id": case_id,
                "chain_data": json.dumps(chain_data, ensure_ascii=False),
                "built_time": datetime.now()
            }
        )
        self.db.commit()
        
        chain_id = result.lastrowid
        return chain_id
    
    def get_timeline(self, case_id: str) -> Dict[str, Any]:
        """
        获取证据链时序图
        
        Args:
            case_id: 案件ID
            
        Returns:
            时序图数据
        """
        # 获取最新的证据链
        result = self.db.execute(
            text("""
                SELECT id, chain_data
                FROM evidence_chains
                WHERE case_id = :case_id
                ORDER BY built_time DESC
                LIMIT 1
            """),
            {"case_id": case_id}
        )
        
        row = result.fetchone()
        if not row:
            # 如果没有证据链，先构建
            chain_result = self.build_evidence_chain(case_id)
            chain_data = {
                "evidence_list": chain_result["evidence_list"],
                "time_relations": chain_result["time_relations"]
            }
        else:
            chain_data = json.loads(row[1])
        
        # 提取时间线数据
        timeline_events = []
        for evidence in chain_data.get("evidence_list", []):
            when_info = evidence.get("when", [])
            if when_info:
                time_str = when_info[0] if isinstance(when_info, list) else when_info
                timeline_events.append({
                    "evidence_id": evidence["evidence_id"],
                    "evidence_name": evidence["evidence_name"],
                    "time": time_str,
                    "description": evidence.get("what", [""])[0] if evidence.get("what") else ""
                })
        
        # 按时间排序
        timeline_events.sort(key=lambda x: x.get("time", ""))
        
        return {
            "case_id": case_id,
            "timeline": timeline_events,
            "relations": chain_data.get("time_relations", [])
        }
    
    def get_graph(self, case_id: str) -> Dict[str, Any]:
        """
        获取G6关系图谱数据
        
        Args:
            case_id: 案件ID
            
        Returns:
            G6图谱数据
        """
        # 获取最新的证据链
        result = self.db.execute(
            text("""
                SELECT id, chain_data
                FROM evidence_chains
                WHERE case_id = :case_id
                ORDER BY built_time DESC
                LIMIT 1
            """),
            {"case_id": case_id}
        )
        
        row = result.fetchone()
        if not row:
            # 如果没有证据链，先构建
            chain_result = self.build_evidence_chain(case_id)
            chain_data = {
                "evidence_list": chain_result["evidence_list"],
                "time_relations": chain_result["time_relations"],
                "person_relations": chain_result["person_relations"],
                "event_relations": chain_result["event_relations"],
                "position_relations": chain_result["position_relations"]
            }
        else:
            chain_data = json.loads(row[1])
        
        # 构建G6图谱数据
        nodes = []
        edges = []
        
        # 添加证据节点
        for evidence in chain_data.get("evidence_list", []):
            nodes.append({
                "id": str(evidence["evidence_id"]),
                "label": evidence["evidence_name"],
                "type": "evidence",
                "evidence_type": evidence["evidence_type"],
                "style": {
                    "fill": "#5B8FF9"
                }
            })
        
        # 添加关系边
        edge_id = 0
        for relation in chain_data.get("time_relations", []):
            edges.append({
                "id": f"edge_{edge_id}",
                "source": str(relation["from_evidence"]),
                "target": str(relation["to_evidence"]),
                "label": "时间先后",
                "style": {
                    "stroke": "#5B8FF9"
                }
            })
            edge_id += 1
        
        for relation in chain_data.get("person_relations", []):
            edges.append({
                "id": f"edge_{edge_id}",
                "source": str(relation["from_evidence"]),
                "target": str(relation["to_evidence"]),
                "label": f"共同人物: {relation.get('person', '')}",
                "style": {
                    "stroke": "#5AD8A6"
                }
            })
            edge_id += 1
        
        for relation in chain_data.get("event_relations", []):
            edges.append({
                "id": f"edge_{edge_id}",
                "source": str(relation["from_evidence"]),
                "target": str(relation["to_evidence"]),
                "label": "事件关联",
                "style": {
                    "stroke": "#F6BD16"
                }
            })
            edge_id += 1
        
        for relation in chain_data.get("position_relations", []):
            edges.append({
                "id": f"edge_{edge_id}",
                "source": str(relation["from_evidence"]),
                "target": str(relation["to_evidence"]),
                "label": f"证据位: {relation.get('legal_element', '')}",
                "style": {
                    "stroke": "#E86452"
                }
            })
            edge_id += 1
        
        return {
            "case_id": case_id,
            "nodes": nodes,
            "edges": edges
        }

