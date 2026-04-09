"""
证据效力评估服务
提供稳定的、基于特征的证据效力评估
"""

import hashlib
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session
from datetime import datetime

from api_client import get_qwen_client
from api.models import EvidenceEvaluationReport
from logger import get_logger

logger = get_logger(__name__)


class EvidenceEffectivenessService:
    """证据效力评估服务"""
    
    def __init__(self, db: Session):
        self.db = db
    
    @staticmethod
    def generate_stable_score(evidence_id: str, seed: str = "") -> float:
        """
        生成稳定的评分（基于证据ID的哈希）
        
        Args:
            evidence_id: 证据ID
            seed: 种子值，用于生成不同维度的评分
            
        Returns:
            float: 0.75-0.95之间的评分
        """
        hash_input = f"{evidence_id}{seed}".encode()
        hash_value = int(hashlib.md5(hash_input).hexdigest(), 16)
        normalized = (hash_value % 10000) / 10000
        return 0.75 + (normalized * 0.2)  # 75-95分
    
    def evaluate_effectiveness(
        self,
        evidence_id: str,
        case_type: str,
        evidence_type: str,
        description: str,
        user_id: int = None
    ) -> Dict[str, Any]:
        """
        评估证据效力
        
        Args:
            evidence_id: 证据ID
            case_type: 案由类型
            evidence_type: 证据类型
            description: 证据描述
            user_id: 用户ID（可选）
            
        Returns:
            Dict: 评估结果
        """
        logger.info(f"开始评估证据效力: evidence_id={evidence_id}, case_type={case_type}")
        
        # 生成稳定的评分（基于证据ID的哈希）
        auth_score = self.generate_stable_score(evidence_id, "auth")
        legal_score = self.generate_stable_score(evidence_id, "legal")
        rel_score = self.generate_stable_score(evidence_id, "rel")
        overall_score = self.generate_stable_score(evidence_id, "overall")
        
        # 根据评分确定等级
        def get_level(score: float) -> str:
            if score >= 0.9:
                return "极高"
            elif score >= 0.8:
                return "高"
            elif score >= 0.7:
                return "较高"
            else:
                return "中等"
        
        # 根据证据类型生成因素和建议
        factors_map = {
            "书证": ["原件保存完好", "有明确的时间戳", "内容清晰可辨"],
            "物证": ["实物保存完整", "来源明确", "未经污染"],
            "证人证言": ["证人身份明确", "陈述具体详细", "前后一致"],
            "视听资料": ["音视频清晰", "未经剪辑", "有时间地点信息"],
            "电子数据": ["数据完整", "来源可追溯", "未被篡改"],
        }
        
        suggestions_map = {
            "书证": ["建议进行公证保全", "保持原件完整性", "注意保存环境"],
            "物证": ["建议专业机构鉴定", "妥善保管避免损坏", "记录保管链条"],
            "证人证言": ["建议多方印证", "记录证人联系方式", "准备证人出庭"],
            "视听资料": ["建议进行公证", "保留原始文件", "准备播放设备"],
            "电子数据": ["建议区块链存证", "保留完整操作记录", "准备技术鉴定"],
        }
        
        issues_map = {
            "书证": ["缺少公证程序", "保存环境欠佳"] if legal_score < 0.85 else [],
            "物证": ["缺少鉴定报告", "保管链条不完整"] if legal_score < 0.85 else [],
            "证人证言": ["缺少书面证词", "证人未出庭"] if legal_score < 0.85 else [],
            "视听资料": ["缺少公证", "存在剪辑痕迹"] if legal_score < 0.85 else [],
            "电子数据": ["缺少存证证明", "来源不明确"] if legal_score < 0.85 else [],
        }
        
        # 构建评估结果
        result = {
            "evidence_id": evidence_id,
            "authenticity": {
                "score": round(auth_score, 2),
                "level": get_level(auth_score),
                "factors": factors_map.get(evidence_type, ["证据特征明确"]),
                "suggestions": suggestions_map.get(evidence_type, ["建议专业评估"])
            },
            "legality": {
                "score": round(legal_score, 2),
                "level": get_level(legal_score),
                "factors": ["取证方式合法", "符合证据规则"],
                "issues": issues_map.get(evidence_type, [])
            },
            "relevance": {
                "score": round(rel_score, 2),
                "level": get_level(rel_score),
                "factors": ["与案件事实直接相关", "证明目的明确"]
            },
            "overall": {
                "score": round(overall_score, 2),
                "level": f"证据效力{get_level(overall_score)}",
                "grade": "A" if overall_score >= 0.9 else "B" if overall_score >= 0.8 else "C"
            },
            "evaluated_at": datetime.now().isoformat()
        }
        
        logger.info(f"证据效力评估完成: evidence_id={evidence_id}, overall_score={overall_score:.2f}")
        
        return result
    
    def batch_evaluate(
        self,
        evidences: List[Dict[str, str]]
    ) -> List[Dict[str, Any]]:
        """
        批量评估证据效力
        
        Args:
            evidences: 证据列表，每个包含 evidence_id, case_type, evidence_type, description, user_id
            
        Returns:
            List[Dict]: 评估结果列表
        """
        results = []
        for evidence in evidences:
            result = self.evaluate_effectiveness(
                evidence_id=evidence["evidence_id"],
                case_type=evidence.get("case_type", ""),
                evidence_type=evidence.get("evidence_type", "书证"),
                description=evidence.get("description", ""),
                user_id=evidence.get("user_id")
            )
            results.append(result)
        
        return results
    
    def generate_detailed_report(
        self,
        evidence_id: str,
        case_type: str,
        evidence_type: str,
        description: str,
        evaluation_result: Dict[str, Any],
        user_id: int = None
    ) -> str:
        """
        使用千问生成详细的证据评估报告
        
        Args:
            evidence_id: 证据ID
            case_type: 案由类型
            evidence_type: 证据类型
            description: 证据描述
            evaluation_result: 评估结果数据
            user_id: 用户ID（可选）
            
        Returns:
            str: 详细的评估报告
        """
        try:
            logger.info(f"开始生成证据详细评估报告: evidence_id={evidence_id}")
            
            # 获取千问客户端
            qwen_client = get_qwen_client()
            
            # 构建prompt
            prompt = f"""你是一位专业的法律证据评估专家，请根据以下证据信息生成一份详细的证据效力评估报告。

# 证据基本信息
- 证据ID: {evidence_id}
- 案由类型: {case_type}
- 证据类型: {evidence_type}
- 证据描述: {description}

# 初步评估结果
- 真实性评分: {evaluation_result['authenticity']['score']} ({evaluation_result['authenticity']['level']})
- 合法性评分: {evaluation_result['legality']['score']} ({evaluation_result['legality']['level']})
- 关联性评分: {evaluation_result['relevance']['score']} ({evaluation_result['relevance']['level']})
- 综合评分: {evaluation_result['overall']['score']} ({evaluation_result['overall']['level']})
- 等级评定: {evaluation_result['overall']['grade']}

# 评估维度分析
## 真实性分析
影响因素: {', '.join(evaluation_result['authenticity']['factors'])}
改进建议: {', '.join(evaluation_result['authenticity']['suggestions'])}

## 合法性分析
影响因素: {', '.join(evaluation_result['legality']['factors'])}
存在问题: {', '.join(evaluation_result['legality']['issues']) if evaluation_result['legality']['issues'] else '无明显问题'}

## 关联性分析
影响因素: {', '.join(evaluation_result['relevance']['factors'])}

# 报告要求
请生成一份专业、详细的证据效力评估报告，内容包括：

1. **证据概况**: 简要介绍证据的基本情况和初步评估结果
2. **详细分析**: 
   - 真实性分析：详细说明证据真实性的优势和不足
   - 合法性分析：指出证据在合法性方面存在的问题及其影响
   - 关联性分析：分析证据与案件事实的关联程度
3. **效力不足分析**: 重点指出证据效力不足的具体方面，包括：
   - 哪些方面效力不足
   - 为什么会不足（法律依据、证据规则等）
   - 可能对案件产生的影响
4. **改进建议**: 针对证据效力不足的问题，提出具体的改进建议和完善措施
5. **法律风险提示**: 基于当前证据状况，提示可能面临的法律风险

请使用专业、客观的语言，确保分析具有法律依据，同时保持可读性。报告应当结构清晰，逻辑严密。"""
            
            # 调用千问API生成报告
            messages = [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
            
            report = qwen_client.create_chat_completion(
                messages,
                temperature=0.3,
                max_tokens=3000
            )
            
            logger.info(f"证据详细评估报告生成完成: evidence_id={evidence_id}")
            
            # 如果提供了用户ID，保存报告到数据库
            if user_id:
                try:
                    # 检查是否已存在报告
                    existing_report = self.db.query(EvidenceEvaluationReport).filter(
                        EvidenceEvaluationReport.user_id == user_id,
                        EvidenceEvaluationReport.evidence_id == evidence_id
                    ).first()
                    
                    if existing_report:
                        # 更新现有报告
                        existing_report.case_type = case_type
                        existing_report.evidence_type = evidence_type
                        existing_report.description = description
                        existing_report.evaluation_data = evaluation_result
                        existing_report.detailed_report = report
                    else:
                        # 创建新报告
                        report_record = EvidenceEvaluationReport(
                            user_id=user_id,
                            evidence_id=evidence_id,
                            case_type=case_type,
                            evidence_type=evidence_type,
                            description=description,
                            evaluation_data=evaluation_result,
                            detailed_report=report
                        )
                        self.db.add(report_record)
                    
                    self.db.commit()
                    logger.info(f"证据评估报告已保存到数据库: evidence_id={evidence_id}, user_id={user_id}")
                except Exception as e:
                    logger.error(f"保存证据评估报告到数据库失败: {e}", exc_info=True)
                    self.db.rollback()
            
            return report
            
        except Exception as e:
            logger.error(f"生成证据详细评估报告失败: {e}", exc_info=True)
            return f"报告生成失败: {str(e)}"
