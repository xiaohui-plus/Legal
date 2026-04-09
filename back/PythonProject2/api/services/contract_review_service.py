"""
通用合同审查服务（增强版）

提供合同类型识别、法律风险分析、不合理条款检测、严谨性检查、公平性分析等功能
"""

import logging
import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
from collections import defaultdict

logger = logging.getLogger(__name__)


class ContractReviewService:
    """通用合同审查服务"""
    
    # 合同类型关键词
    CONTRACT_TYPE_KEYWORDS = {
        "技术服务合同": ["技术服务", "技术开发", "技术转让", "技术咨询", "技术培训"],
        "买卖合同": ["买卖", "购销", "采购", "销售"],
        "租赁合同": ["租赁", "出租", "承租", "租金"],
        "劳动合同": ["劳动合同", "用人单位", "劳动者", "劳动报酬"],
        "借款合同": ["借款", "贷款", "出借人", "借款人"],
        "承揽合同": ["承揽", "定作人", "承揽人"],
        "建设工程合同": ["建设工程", "施工", "发包人", "承包人"],
        "运输合同": ["运输", "托运人", "承运人"],
        "保管合同": ["保管", "寄存人", "保管人"],
        "仓储合同": ["仓储", "存货人", "保管人"],
        "委托合同": ["委托", "委托人", "受托人"],
        "行纪合同": ["行纪", "委托人", "行纪人"],
        "居间合同": ["居间", "委托人", "居间人"],
        "合伙协议": ["合伙", "合伙人", "合伙事务"],
        "股权转让协议": ["股权转让", "转让方", "受让方", "股权"],
        "保密协议": ["保密", "保密信息", "保密义务"],
        "离婚协议": ["离婚", "男方", "女方", "子女抚养"],
        "遗嘱": ["遗嘱", "立遗嘱人", "继承人", "遗产"],
    }
    
    # 风险条款关键词
    RISK_KEYWORDS = {
        "极高风险": [
            "单方面", "任意", "自行决定", "无需通知", "不予退还",
            "不承担责任", "免除责任", "无需承担", "仅需", "无权",
            "不得提出", "不得要求", "不得异议"
        ],
        "高风险": [
            "逾期.*违约金.*%", "按日.*%", "10倍", "不限", "无上限",
            "大小写不一致", "虚构", "不详", "未提供", "无具体"
        ],
        "中风险": [
            "未约定", "未明确", "可根据", "有权调整", "自行组织"
        ]
    }
    
    # 不合理条款模式
    UNFAIR_CLAUSE_PATTERNS = [
        {
            "name": "单方面修改权",
            "pattern": r"(乙方|甲方).*单方面.*修改",
            "severity": "极高",
            "description": "一方拥有单方面修改合同的权利，严重违反合同平等原则"
        },
        {
            "name": "免责条款过度",
            "pattern": r"(不承担|免除|无需承担).*责任",
            "severity": "高",
            "description": "过度免除一方责任，可能导致权利义务严重失衡"
        },
        {
            "name": "违约金过高",
            "pattern": r"违约金.*(\d+)倍|违约金.*(\d+)%",
            "severity": "高",
            "description": "违约金比例过高，可能被认定为不合理"
        },
        {
            "name": "限制权利",
            "pattern": r"(不得|无权).*(提出|要求|异议|查询)",
            "severity": "高",
            "description": "过度限制一方的合法权利"
        },
        {
            "name": "信息不完整",
            "pattern": r"(未填写|未提供|不详|无具体|虚构)",
            "severity": "中",
            "description": "合同信息不完整，可能影响合同效力"
        },
        {
            "name": "金额不一致",
            "pattern": r"(大小写不一致|金额.*不符)",
            "severity": "高",
            "description": "金额大小写不一致，存在欺诈风险"
        },
    ]
    
    # 法律术语准确性检查模式
    LEGAL_TERM_PATTERNS = {
        "模糊表述": [
            r"适当", r"合理", r"必要时", r"酌情", r"尽量", r"尽可能",
            r"大约", r"左右", r"基本", r"一般", r"通常"
        ],
        "不确定期限": [
            r"尽快", r"及时", r"立即", r"马上", r"不久", r"近期"
        ],
        "不明确金额": [
            r"若干", r"一定", r"部分", r"相关", r"有关"
        ],
        "权利义务不清": [
            r"可以.*也可以", r"或者.*或者", r"等等", r"之类"
        ]
    }
    
    # 公平性检查模式
    FAIRNESS_PATTERNS = {
        "单方决定权": [
            r"(甲方|出租方|卖方|用人单位).*单方.*决定",
            r"(甲方|出租方|卖方|用人单位).*有权.*调整",
            r"(甲方|出租方|卖方|用人单位).*自行.*确定",
            r"(甲方|出租方|卖方|用人单位).*无需.*同意"
        ],
        "单方解除权": [
            r"(甲方|出租方|卖方|用人单位).*可以.*解除",
            r"(甲方|出租方|卖方|用人单位).*有权.*终止",
            r"(乙方|承租方|买方|劳动者).*不得.*解除"
        ],
        "责任不对等": [
            r"(甲方|出租方|卖方|用人单位).*不承担.*责任",
            r"(乙方|承租方|买方|劳动者).*承担.*全部.*责任",
            r"(甲方|出租方|卖方|用人单位).*免除.*责任"
        ],
        "违约金不对等": [
            r"(乙方|承租方|买方|劳动者).*违约金.*(\d+)倍",
            r"(甲方|出租方|卖方|用人单位).*违约金.*不超过"
        ],
        "限制权利": [
            r"(乙方|承租方|买方|劳动者).*不得.*提出",
            r"(乙方|承租方|买方|劳动者).*不得.*要求",
            r"(乙方|承租方|买方|劳动者).*无权.*查询",
            r"(乙方|承租方|买方|劳动者).*放弃.*权利"
        ]
    }
    
    # 严谨性检查项
    RIGOR_CHECK_ITEMS = {
        "日期一致性": [
            r"\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日",
            r"\d{4}-\d{1,2}-\d{1,2}",
            r"\d{4}/\d{1,2}/\d{1,2}"
        ],
        "金额一致性": [
            r"[人民币￥]?\s*[0-9,，]+\.?\d*\s*元",
            r"[人民币￥]?\s*[0-9,，]+\.?\d*\s*万元"
        ],
        "身份信息": [
            r"身份证号[：:]\s*\d{15,18}[Xx]?",
            r"统一社会信用代码[：:]\s*[0-9A-Z]{18}"
        ],
        "联系方式": [
            r"电话[：:]\s*1[3-9]\d{9}",
            r"电话[：:]\s*0\d{2,3}-?\d{7,8}"
        ]
    }
    
    def __init__(self):
        """初始化合同审查服务"""
        pass
    
    def review_contract(self, text: str) -> Dict:
        """
        审查合同（增强版）
        
        Args:
            text: 合同文本
            
        Returns:
            审查结果，包括：
            - 基础信息（类型、基本信息）
            - 风险分析（风险条款、不合理条款、缺失要素）
            - 严谨性分析（法律术语、逻辑一致性）
            - 公平性分析（权利义务对等性、单方面条款）
            - 问题清单（按严重程度和类型分类）
            - 修改建议（具体可操作的建议）
        """
        try:
            # 1. 识别合同类型
            contract_type, confidence = self.identify_contract_type(text)
            
            # 2. 提取基本信息
            basic_info = self.extract_basic_info(text)
            
            # 3. 检测风险条款
            risk_clauses = self.detect_risk_clauses(text)
            
            # 4. 检测不合理条款
            unfair_clauses = self.detect_unfair_clauses(text)
            
            # 5. 检查必要要素
            missing_elements = self.check_essential_elements(text, contract_type)
            
            # 6. 严谨性检查（新增）
            rigor_analysis = self.check_legal_rigor(text, basic_info)
            
            # 7. 公平性分析（新增）
            fairness_analysis = self.analyze_fairness(text)
            
            # 8. 生成问题清单（新增）
            issues = self.generate_issue_list(
                risk_clauses, unfair_clauses, missing_elements,
                rigor_analysis, fairness_analysis
            )
            
            # 9. 计算综合评分
            scores = self.calculate_comprehensive_scores(
                risk_clauses, unfair_clauses, missing_elements,
                rigor_analysis, fairness_analysis
            )
            
            # 10. 生成修改建议（增强版）
            suggestions = self.generate_enhanced_suggestions(
                contract_type, issues, scores
            )
            
            return {
                # 基础信息
                "contract_type": contract_type,
                "confidence": confidence,
                "basic_info": basic_info,
                
                # 评分
                "scores": scores,
                
                # 风险分析
                "risk_clauses": risk_clauses,
                "unfair_clauses": unfair_clauses,
                "missing_elements": missing_elements,
                
                # 严谨性分析（新增）
                "rigor_analysis": rigor_analysis,
                
                # 公平性分析（新增）
                "fairness_analysis": fairness_analysis,
                
                # 问题清单（新增）
                "issues": issues,
                
                # 建议
                "suggestions": suggestions,
                
                # 摘要
                "summary": self.generate_enhanced_summary(
                    contract_type, scores, issues
                )
            }
            
        except Exception as e:
            logger.error(f"合同审查失败: {str(e)}", exc_info=True)
            raise
    
    def identify_contract_type(self, text: str) -> Tuple[str, float]:
        """
        识别合同类型
        
        Args:
            text: 合同文本
            
        Returns:
            (合同类型, 置信度)
        """
        best_match = "通用合同"
        max_score = 0
        
        for contract_type, keywords in self.CONTRACT_TYPE_KEYWORDS.items():
            score = sum(1 for keyword in keywords if keyword in text)
            if score > max_score:
                max_score = score
                best_match = contract_type
        
        # 计算置信度
        if max_score == 0:
            confidence = 0.0
        else:
            # 基于匹配关键词数量计算置信度
            confidence = min(max_score / 3.0, 1.0)  # 最多3个关键词达到100%
        
        return best_match, round(confidence, 2)
    
    def extract_basic_info(self, text: str) -> Dict:
        """
        提取合同基本信息
        
        Args:
            text: 合同文本
            
        Returns:
            基本信息字典
        """
        info = {}
        
        # 提取合同编号
        contract_no_match = re.search(r'合同编号[：:]\s*([^\n]+)', text)
        if contract_no_match:
            info["contract_no"] = contract_no_match.group(1).strip()
        
        # 提取甲方
        party_a_match = re.search(r'甲方[（(]?[^）)]*[）)]?[：:]\s*([^\n]+)', text)
        if party_a_match:
            info["party_a"] = party_a_match.group(1).strip()
        
        # 提取乙方
        party_b_match = re.search(r'乙方[（(]?[^）)]*[）)]?[：:]\s*([^\n]+)', text)
        if party_b_match:
            info["party_b"] = party_b_match.group(1).strip()
        
        # 提取日期
        dates = re.findall(r'\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日', text)
        if dates:
            info["dates"] = dates
        
        # 提取金额
        amounts = re.findall(r'[人民币￥]?\s*[0-9,，]+\.?\d*\s*元', text)
        if amounts:
            info["amounts"] = amounts
        
        return info
    
    def detect_risk_clauses(self, text: str) -> List[Dict]:
        """
        检测风险条款
        
        Args:
            text: 合同文本
            
        Returns:
            风险条款列表
        """
        risk_clauses = []
        
        for risk_level, keywords in self.RISK_KEYWORDS.items():
            for keyword in keywords:
                # 查找包含风险关键词的句子
                pattern = f'[^。.！!？?]*{keyword}[^。.！!？?]*[。.！!？?]'
                matches = re.findall(pattern, text)
                
                for match in matches:
                    risk_clauses.append({
                        "level": risk_level,
                        "keyword": keyword,
                        "clause": match.strip(),
                        "position": text.find(match)
                    })
        
        # 按位置排序并去重
        risk_clauses = sorted(risk_clauses, key=lambda x: x["position"])
        seen = set()
        unique_clauses = []
        for clause in risk_clauses:
            if clause["clause"] not in seen:
                seen.add(clause["clause"])
                unique_clauses.append(clause)
        
        return unique_clauses
    
    def detect_unfair_clauses(self, text: str) -> List[Dict]:
        """
        检测不合理条款
        
        Args:
            text: 合同文本
            
        Returns:
            不合理条款列表
        """
        unfair_clauses = []
        
        for pattern_info in self.UNFAIR_CLAUSE_PATTERNS:
            matches = re.finditer(pattern_info["pattern"], text)
            
            for match in matches:
                # 获取匹配位置前后的上下文
                start = max(0, match.start() - 50)
                end = min(len(text), match.end() + 50)
                context = text[start:end]
                
                unfair_clauses.append({
                    "name": pattern_info["name"],
                    "severity": pattern_info["severity"],
                    "description": pattern_info["description"],
                    "matched_text": match.group(0),
                    "context": context,
                    "position": match.start()
                })
        
        return unfair_clauses
    
    def check_essential_elements(self, text: str, contract_type: str) -> List[Dict]:
        """
        检查合同必要要素
        
        Args:
            text: 合同文本
            contract_type: 合同类型
            
        Returns:
            缺失要素列表
        """
        missing_elements = []
        
        # 通用必要要素
        essential_elements = [
            {"name": "合同主体", "patterns": [r'甲方', r'乙方'], "required": True},
            {"name": "合同标的", "patterns": [r'服务内容', r'标的', r'工作内容'], "required": True},
            {"name": "合同价款", "patterns": [r'费用', r'价款', r'金额', r'报酬'], "required": True},
            {"name": "履行期限", "patterns": [r'期限', r'时间', r'日期'], "required": True},
            {"name": "违约责任", "patterns": [r'违约', r'责任'], "required": True},
            {"name": "争议解决", "patterns": [r'争议', r'仲裁', r'诉讼'], "required": False},
        ]
        
        for element in essential_elements:
            found = any(re.search(pattern, text) for pattern in element["patterns"])
            
            if not found and element["required"]:
                missing_elements.append({
                    "name": element["name"],
                    "severity": "高" if element["required"] else "中",
                    "description": f"合同缺少必要要素：{element['name']}"
                })
        
        return missing_elements
        # 新增方法 - 需要添加到 ContractReviewService 类中

    def check_legal_rigor(self, text: str, basic_info: Dict) -> Dict:
        """
        检查法律严谨性
        
        Args:
            text: 合同文本
            basic_info: 基本信息
            
        Returns:
            严谨性分析结果
        """
        rigor_issues = []
        
        # 1. 检查模糊表述
        for category, patterns in self.LEGAL_TERM_PATTERNS.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text)
                for match in matches:
                    start = max(0, match.start() - 30)
                    end = min(len(text), match.end() + 30)
                    context = text[start:end]
                    
                    rigor_issues.append({
                        "category": "法律术语",
                        "type": category,
                        "severity": "中",
                        "matched_text": match.group(0),
                        "context": context,
                        "description": f"使用了{category}'{match.group(0)}'，可能导致理解歧义",
                        "suggestion": f"建议使用明确具体的表述替代'{match.group(0)}'"
                    })
        
        # 2. 检查日期一致性
        dates = re.findall(r'\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日', text)
        if len(dates) > 1:
            # 检查日期格式是否统一
            date_formats = set()
            for date in dates:
                if '年' in date:
                    date_formats.add('中文格式')
                elif '-' in date:
                    date_formats.add('短横线格式')
                elif '/' in date:
                    date_formats.add('斜杠格式')
            
            if len(date_formats) > 1:
                rigor_issues.append({
                    "category": "格式一致性",
                    "type": "日期格式不统一",
                    "severity": "低",
                    "description": f"合同中使用了{len(date_formats)}种不同的日期格式",
                    "suggestion": "建议统一使用一种日期格式（推荐：YYYY年MM月DD日）"
                })
        
        # 3. 检查金额大小写一致性
        amounts = re.findall(r'[人民币￥]?\s*[0-9,，]+\.?\d*\s*元', text)
        if amounts:
            # 检查是否有大写金额
            has_chinese_amount = bool(re.search(r'[壹贰叁肆伍陆柒捌玖拾佰仟万亿元整]', text))
            
            if not has_chinese_amount and len(amounts) > 0:
                rigor_issues.append({
                    "category": "金额规范",
                    "type": "缺少大写金额",
                    "severity": "中",
                    "description": "重要金额应同时标注大小写",
                    "suggestion": "建议在重要金额后添加大写金额，如：5000元（伍仟元整）"
                })
        
        # 4. 检查身份信息完整性
        has_party_a = bool(re.search(r'甲方', text))
        has_party_b = bool(re.search(r'乙方', text))
        
        if has_party_a:
            party_a_id = re.search(r'甲方.*身份证号[：:]\s*\d{15,18}[Xx]?', text)
            party_a_phone = re.search(r'甲方.*电话[：:]\s*1[3-9]\d{9}', text)
            
            if not party_a_id:
                rigor_issues.append({
                    "category": "身份信息",
                    "type": "甲方身份证号缺失",
                    "severity": "高",
                    "description": "未找到甲方的身份证号或统一社会信用代码",
                    "suggestion": "建议补充甲方的身份证号（个人）或统一社会信用代码（企业）"
                })
            
            if not party_a_phone:
                rigor_issues.append({
                    "category": "联系方式",
                    "type": "甲方联系电话缺失",
                    "severity": "中",
                    "description": "未找到甲方的联系电话",
                    "suggestion": "建议补充甲方的联系电话"
                })
        
        if has_party_b:
            party_b_id = re.search(r'乙方.*身份证号[：:]\s*\d{15,18}[Xx]?', text)
            party_b_phone = re.search(r'乙方.*电话[：:]\s*1[3-9]\d{9}', text)
            
            if not party_b_id:
                rigor_issues.append({
                    "category": "身份信息",
                    "type": "乙方身份证号缺失",
                    "severity": "高",
                    "description": "未找到乙方的身份证号或统一社会信用代码",
                    "suggestion": "建议补充乙方的身份证号（个人）或统一社会信用代码（企业）"
                })
            
            if not party_b_phone:
                rigor_issues.append({
                    "category": "联系方式",
                    "type": "乙方联系电话缺失",
                    "severity": "中",
                    "description": "未找到乙方的联系电话",
                    "suggestion": "建议补充乙方的联系电话"
                })
        
        # 5. 检查条款编号规范性
        has_numbering = bool(re.search(r'第[一二三四五六七八九十]+条', text))
        has_arabic_numbering = bool(re.search(r'第\d+条', text))
        
        if has_numbering and has_arabic_numbering:
            rigor_issues.append({
                "category": "格式一致性",
                "type": "条款编号不统一",
                "severity": "低",
                "description": "合同中同时使用了中文数字和阿拉伯数字编号",
                "suggestion": "建议统一使用一种编号方式（推荐：第1条、第2条...）"
            })
        
        # 计算严谨性评分
        rigor_score = 100
        for issue in rigor_issues:
            if issue["severity"] == "高":
                rigor_score -= 15
            elif issue["severity"] == "中":
                rigor_score -= 8
            elif issue["severity"] == "低":
                rigor_score -= 3
        
        rigor_score = max(0, rigor_score)
        
        # 确定严谨性等级
        if rigor_score >= 90:
            rigor_level = "优秀"
        elif rigor_score >= 75:
            rigor_level = "良好"
        elif rigor_score >= 60:
            rigor_level = "一般"
        else:
            rigor_level = "较差"
        
        return {
            "score": rigor_score,
            "level": rigor_level,
            "issues": rigor_issues,
            "issue_count": len(rigor_issues),
            "summary": f"法律严谨性评分：{rigor_score}分（{rigor_level}），发现{len(rigor_issues)}个严谨性问题"
        }

    def analyze_fairness(self, text: str) -> Dict:
        """
        分析合同公平性
        
        Args:
            text: 合同文本
            
        Returns:
            公平性分析结果
        """
        fairness_issues = []
        
        # 1. 检测单方面条款
        for category, patterns in self.FAIRNESS_PATTERNS.items():
            for pattern in patterns:
                matches = re.finditer(pattern, text)
                for match in matches:
                    start = max(0, match.start() - 50)
                    end = min(len(text), match.end() + 50)
                    context = text[start:end]
                    
                    # 判断严重程度
                    if category in ["单方决定权", "单方解除权"]:
                        severity = "高"
                    elif category in ["责任不对等", "违约金不对等"]:
                        severity = "高"
                    elif category == "限制权利":
                        severity = "极高"
                    else:
                        severity = "中"
                    
                    fairness_issues.append({
                        "category": "公平性",
                        "type": category,
                        "severity": severity,
                        "matched_text": match.group(0),
                        "context": context,
                        "description": self._get_fairness_description(category),
                        "suggestion": self._get_fairness_suggestion(category)
                    })
        
        # 2. 分析权利义务对等性
        party_a_rights = len(re.findall(r'甲方.*有权|甲方.*可以', text))
        party_b_rights = len(re.findall(r'乙方.*有权|乙方.*可以', text))
        
        party_a_obligations = len(re.findall(r'甲方.*应当|甲方.*必须|甲方.*不得', text))
        party_b_obligations = len(re.findall(r'乙方.*应当|乙方.*必须|乙方.*不得', text))
        
        # 计算权利义务比例
        if party_a_rights + party_b_rights > 0:
            rights_ratio = abs(party_a_rights - party_b_rights) / (party_a_rights + party_b_rights)
        else:
            rights_ratio = 0
        
        if party_a_obligations + party_b_obligations > 0:
            obligations_ratio = abs(party_a_obligations - party_b_obligations) / (party_a_obligations + party_b_obligations)
        else:
            obligations_ratio = 0
        
        # 如果权利或义务严重不对等
        if rights_ratio > 0.5:
            fairness_issues.append({
                "category": "权利对等性",
                "type": "权利分配不均",
                "severity": "高",
                "description": f"甲方权利条款{party_a_rights}处，乙方权利条款{party_b_rights}处，差异较大",
                "suggestion": "建议平衡双方权利，确保合同公平性"
            })
        
        if obligations_ratio > 0.5:
            fairness_issues.append({
                "category": "义务对等性",
                "type": "义务分配不均",
                "severity": "高",
                "description": f"甲方义务条款{party_a_obligations}处，乙方义务条款{party_b_obligations}处，差异较大",
                "suggestion": "建议平衡双方义务，避免单方面承担过多责任"
            })
        
        # 3. 检查弱势方保护
        weak_party_protection = []
        
        # 检查是否有保护性条款
        if re.search(r'不可抗力', text):
            weak_party_protection.append("包含不可抗力条款")
        
        if re.search(r'争议解决|仲裁|诉讼', text):
            weak_party_protection.append("包含争议解决条款")
        
        if re.search(r'提前.*通知|提前.*天', text):
            weak_party_protection.append("包含提前通知条款")
        
        # 计算公平性评分
        fairness_score = 100
        for issue in fairness_issues:
            if issue["severity"] == "极高":
                fairness_score -= 20
            elif issue["severity"] == "高":
                fairness_score -= 12
            elif issue["severity"] == "中":
                fairness_score -= 6
        
        fairness_score = max(0, fairness_score)
        
        # 确定公平性等级
        if fairness_score >= 85:
            fairness_level = "公平"
        elif fairness_score >= 70:
            fairness_level = "基本公平"
        elif fairness_score >= 50:
            fairness_level = "存在不公平条款"
        else:
            fairness_level = "严重不公平"
        
        return {
            "score": fairness_score,
            "level": fairness_level,
            "issues": fairness_issues,
            "issue_count": len(fairness_issues),
            "rights_distribution": {
                "party_a_rights": party_a_rights,
                "party_b_rights": party_b_rights,
                "balance": "平衡" if rights_ratio < 0.3 else "不平衡"
            },
            "obligations_distribution": {
                "party_a_obligations": party_a_obligations,
                "party_b_obligations": party_b_obligations,
                "balance": "平衡" if obligations_ratio < 0.3 else "不平衡"
            },
            "weak_party_protection": weak_party_protection,
            "summary": f"公平性评分：{fairness_score}分（{fairness_level}），发现{len(fairness_issues)}个公平性问题"
        }

    def _get_fairness_description(self, category: str) -> str:
        """获取公平性问题描述"""
        descriptions = {
            "单方决定权": "一方拥有单方面决定权，可能导致另一方权益受损",
            "单方解除权": "一方拥有单方面解除权，而另一方受到限制，权利不对等",
            "责任不对等": "双方责任承担不对等，一方过度免责或另一方承担过重责任",
            "违约金不对等": "违约金约定不对等，可能对一方过于苛刻",
            "限制权利": "过度限制一方的合法权利，违反公平原则"
        }
        return descriptions.get(category, "存在公平性问题")

    def _get_fairness_suggestion(self, category: str) -> str:
        """获取公平性问题建议"""
        suggestions = {
            "单方决定权": "建议修改为双方协商决定，或设置合理的限制条件",
            "单方解除权": "建议赋予双方对等的解除权，或明确解除条件",
            "责任不对等": "建议平衡双方责任，确保责任与权利相匹配",
            "违约金不对等": "建议设置对等的违约金标准，或参考法律规定的合理范围",
            "限制权利": "建议删除或修改该条款，保障双方的合法权利"
        }
        return suggestions.get(category, "建议修改该条款以确保公平性")

    def generate_issue_list(self, risk_clauses: List[Dict], 
                        unfair_clauses: List[Dict],
                        missing_elements: List[Dict],
                        rigor_analysis: Dict,
                        fairness_analysis: Dict) -> Dict:
        """
        生成问题清单（按严重程度和类型分类）
        
        Args:
            risk_clauses: 风险条款
            unfair_clauses: 不合理条款
            missing_elements: 缺失要素
            rigor_analysis: 严谨性分析
            fairness_analysis: 公平性分析
            
        Returns:
            分类的问题清单
        """
        issues_by_severity = {
            "致命": [],
            "严重": [],
            "一般": [],
            "提示": []
        }
        
        issues_by_type = {
            "合法性": [],
            "公平性": [],
            "严谨性": [],
            "完整性": []
        }
        
        # 处理风险条款
        for clause in risk_clauses:
            severity_map = {"极高风险": "致命", "高风险": "严重", "中风险": "一般"}
            severity = severity_map.get(clause["level"], "一般")
            
            issue = {
                "type": "合法性",
                "severity": severity,
                "title": f"风险条款：{clause['keyword']}",
                "description": clause["clause"],
                "suggestion": "建议删除或修改该风险条款"
            }
            
            issues_by_severity[severity].append(issue)
            issues_by_type["合法性"].append(issue)
        
        # 处理不合理条款
        for clause in unfair_clauses:
            severity_map = {"极高": "致命", "高": "严重", "中": "一般"}
            severity = severity_map.get(clause["severity"], "一般")
            
            issue = {
                "type": "合法性",
                "severity": severity,
                "title": clause["name"],
                "description": clause["description"],
                "context": clause["context"],
                "suggestion": "建议修改该不合理条款"
            }
            
            issues_by_severity[severity].append(issue)
            issues_by_type["合法性"].append(issue)
        
        # 处理缺失要素
        for element in missing_elements:
            severity_map = {"高": "严重", "中": "一般"}
            severity = severity_map.get(element["severity"], "一般")
            
            issue = {
                "type": "完整性",
                "severity": severity,
                "title": f"缺少必要要素：{element['name']}",
                "description": element["description"],
                "suggestion": f"建议补充{element['name']}"
            }
            
            issues_by_severity[severity].append(issue)
            issues_by_type["完整性"].append(issue)
        
        # 处理严谨性问题
        for rigor_issue in rigor_analysis.get("issues", []):
            severity_map = {"高": "严重", "中": "一般", "低": "提示"}
            severity = severity_map.get(rigor_issue["severity"], "提示")
            
            issue = {
                "type": "严谨性",
                "severity": severity,
                "title": rigor_issue["type"],
                "description": rigor_issue["description"],
                "suggestion": rigor_issue["suggestion"]
            }
            
            if "context" in rigor_issue:
                issue["context"] = rigor_issue["context"]
            
            issues_by_severity[severity].append(issue)
            issues_by_type["严谨性"].append(issue)
        
        # 处理公平性问题
        for fairness_issue in fairness_analysis.get("issues", []):
            severity_map = {"极高": "致命", "高": "严重", "中": "一般"}
            severity = severity_map.get(fairness_issue["severity"], "一般")
            
            issue = {
                "type": "公平性",
                "severity": severity,
                "title": fairness_issue["type"],
                "description": fairness_issue["description"],
                "suggestion": fairness_issue["suggestion"]
            }
            
            if "context" in fairness_issue:
                issue["context"] = fairness_issue["context"]
            
            issues_by_severity[severity].append(issue)
            issues_by_type["公平性"].append(issue)
        
        # 统计
        total_issues = sum(len(issues) for issues in issues_by_severity.values())
        
        return {
            "by_severity": issues_by_severity,
            "by_type": issues_by_type,
            "total": total_issues,
            "critical_count": len(issues_by_severity["致命"]),
            "serious_count": len(issues_by_severity["严重"]),
            "normal_count": len(issues_by_severity["一般"]),
            "tip_count": len(issues_by_severity["提示"])
        }

    def calculate_comprehensive_scores(self, risk_clauses: List[Dict],
                                    unfair_clauses: List[Dict],
                                    missing_elements: List[Dict],
                                    rigor_analysis: Dict,
                                    fairness_analysis: Dict) -> Dict:
        """
        计算综合评分
        
        Returns:
            包含各维度评分的字典
        """
        # 1. 风险评分（原有逻辑）
        risk_score = 100
        for clause in risk_clauses:
            if clause["level"] == "极高风险":
                risk_score -= 30
            elif clause["level"] == "高风险":
                risk_score -= 20
            elif clause["level"] == "中风险":
                risk_score -= 10
        
        for clause in unfair_clauses:
            if clause["severity"] == "极高":
                risk_score -= 25
            elif clause["severity"] == "高":
                risk_score -= 15
            elif clause["severity"] == "中":
                risk_score -= 8
        
        for element in missing_elements:
            if element["severity"] == "高":
                risk_score -= 15
            elif element["severity"] == "中":
                risk_score -= 8
        
        risk_score = max(0, min(risk_score, 100))
        
        # 确定风险等级
        if risk_score >= 70:
            risk_level = "风险较小"
        elif risk_score >= 50:
            risk_level = "低风险"
        elif risk_score >= 30:
            risk_level = "中风险"
        elif risk_score >= 10:
            risk_level = "高风险"
        else:
            risk_level = "极高风险"
        
        # 2. 严谨性评分
        rigor_score = rigor_analysis.get("score", 100)
        rigor_level = rigor_analysis.get("level", "优秀")
        
        # 3. 公平性评分
        fairness_score = fairness_analysis.get("score", 100)
        fairness_level = fairness_analysis.get("level", "公平")
        
        # 4. 综合评分（加权平均）
        overall_score = int(
            risk_score * 0.4 +  # 风险占40%
            rigor_score * 0.3 +  # 严谨性占30%
            fairness_score * 0.3  # 公平性占30%
        )
        
        # 确定综合等级
        if overall_score >= 85:
            overall_level = "优秀"
        elif overall_score >= 70:
            overall_level = "良好"
        elif overall_score >= 60:
            overall_level = "一般"
        elif overall_score >= 40:
            overall_level = "较差"
        else:
            overall_level = "很差"
        
        return {
            "overall": {
                "score": overall_score,
                "level": overall_level
            },
            "risk": {
                "score": risk_score,
                "level": risk_level
            },
            "rigor": {
                "score": rigor_score,
                "level": rigor_level
            },
            "fairness": {
                "score": fairness_score,
                "level": fairness_level
            }
        }

    def generate_enhanced_suggestions(self, contract_type: str,
                                    issues: Dict,
                                    scores: Dict) -> List[Dict]:
        """
        生成增强版修改建议
        
        Returns:
            结构化的建议列表
        """
        suggestions = []
        
        # 1. 致命问题建议
        critical_issues = issues["by_severity"]["致命"]
        if critical_issues:
            suggestions.append({
                "priority": "紧急",
                "category": "致命问题",
                "title": f"发现{len(critical_issues)}个致命问题，强烈建议拒绝签署或要求重大修改",
                "items": [
                    {
                        "issue": issue["title"],
                        "action": issue["suggestion"]
                    }
                    for issue in critical_issues[:5]  # 最多显示5个
                ]
            })
        
        # 2. 严重问题建议
        serious_issues = issues["by_severity"]["严重"]
        if serious_issues:
            suggestions.append({
                "priority": "重要",
                "category": "严重问题",
                "title": f"发现{len(serious_issues)}个严重问题，建议与对方协商修改",
                "items": [
                    {
                        "issue": issue["title"],
                        "action": issue["suggestion"]
                    }
                    for issue in serious_issues[:5]
                ]
            })
        
        # 3. 公平性建议
        if scores["fairness"]["score"] < 70:
            fairness_issues = issues["by_type"]["公平性"]
            suggestions.append({
                "priority": "重要",
                "category": "公平性改进",
                "title": "合同存在公平性问题，建议进行以下调整",
                "items": [
                    {
                        "issue": issue["title"],
                        "action": issue["suggestion"]
                    }
                    for issue in fairness_issues[:3]
                ]
            })
        
        # 4. 严谨性建议
        if scores["rigor"]["score"] < 75:
            rigor_issues = issues["by_type"]["严谨性"]
            suggestions.append({
                "priority": "一般",
                "category": "严谨性改进",
                "title": "建议提高合同的法律严谨性",
                "items": [
                    {
                        "issue": issue["title"],
                        "action": issue["suggestion"]
                    }
                    for issue in rigor_issues[:3]
                ]
            })
        
        # 5. 完整性建议
        completeness_issues = issues["by_type"]["完整性"]
        if completeness_issues:
            suggestions.append({
                "priority": "一般",
                "category": "完整性改进",
                "title": "建议补充缺失的必要要素",
                "items": [
                    {
                        "issue": issue["title"],
                        "action": issue["suggestion"]
                    }
                    for issue in completeness_issues
                ]
            })
        
        # 6. 通用建议
        suggestions.append({
            "priority": "提示",
            "category": "通用建议",
            "title": "签署前的注意事项",
            "items": [
                {"issue": "专业审查", "action": "建议咨询专业律师进行详细审查"},
                {"issue": "证据保全", "action": "建议保留合同原件及所有相关证据材料"},
                {"issue": "仔细阅读", "action": "建议逐条仔细阅读全部条款，确保理解无误"},
                {"issue": "协商修改", "action": "如有疑问或不满意的条款，应与对方充分协商"}
            ]
        })
        
        return suggestions

    def generate_enhanced_summary(self, contract_type: str,
                                scores: Dict,
                                issues: Dict) -> str:
        """
        生成增强版审查摘要
        
        Returns:
            摘要文本
        """
        summary_parts = []
        
        # 1. 基本信息
        summary_parts.append(f"本合同识别为【{contract_type}】")
        
        # 2. 综合评分
        overall = scores["overall"]
        summary_parts.append(f"综合评分{overall['score']}分（{overall['level']}）")
        
        # 3. 各维度评分
        risk = scores["risk"]
        rigor = scores["rigor"]
        fairness = scores["fairness"]
        
        summary_parts.append(
            f"其中：风险评分{risk['score']}分（{risk['level']}）、"
            f"严谨性{rigor['score']}分（{rigor['level']}）、"
            f"公平性{fairness['score']}分（{fairness['level']}）"
        )
        
        # 4. 问题统计
        if issues["total"] > 0:
            summary_parts.append(
                f"共发现{issues['total']}个问题："
                f"致命{issues['critical_count']}个、"
                f"严重{issues['serious_count']}个、"
                f"一般{issues['normal_count']}个、"
                f"提示{issues['tip_count']}个"
            )
        
        # 5. 总体建议
        if issues["critical_count"] > 0:
            summary_parts.append("⚠️ 存在致命问题，强烈建议拒绝签署或要求重大修改")
        elif issues["serious_count"] > 0:
            summary_parts.append("⚠️ 存在严重问题，建议与对方协商修改后再签署")
        elif overall["score"] >= 70:
            summary_parts.append("✓ 整体质量良好，但仍建议仔细阅读全部条款")
        else:
            summary_parts.append("⚠️ 整体质量一般，建议谨慎对待")
        
        return "。".join(summary_parts) + "。"

    def calculate_risk_score(self, risk_clauses: List[Dict], 
                            unfair_clauses: List[Dict],
                            missing_elements: List[Dict]) -> Tuple[int, str]:
        """
        计算风险评分
        
        Args:
            risk_clauses: 风险条款列表
            unfair_clauses: 不合理条款列表
            missing_elements: 缺失要素列表
            
        Returns:
            (风险评分, 风险等级)
        """
        score = 0
        
        # 风险条款评分
        for clause in risk_clauses:
            if clause["level"] == "极高风险":
                score += 30
            elif clause["level"] == "高风险":
                score += 20
            elif clause["level"] == "中风险":
                score += 10
        
        # 不合理条款评分
        for clause in unfair_clauses:
            if clause["severity"] == "极高":
                score += 25
            elif clause["severity"] == "高":
                score += 15
            elif clause["severity"] == "中":
                score += 8
        
        # 缺失要素评分
        for element in missing_elements:
            if element["severity"] == "高":
                score += 15
            elif element["severity"] == "中":
                score += 8
        
        # 限制最高分数
        score = min(score, 100)
        
        # 确定风险等级
        if score >= 70:
            risk_level = "极高风险"
        elif score >= 50:
            risk_level = "高风险"
        elif score >= 30:
            risk_level = "中风险"
        elif score >= 10:
            risk_level = "低风险"
        else:
            risk_level = "风险较小"
        
        return score, risk_level
    
    def generate_suggestions(self, contract_type: str, 
                           risk_clauses: List[Dict],
                           unfair_clauses: List[Dict],
                           missing_elements: List[Dict]) -> List[str]:
        """
        生成审查建议
        
        Args:
            contract_type: 合同类型
            risk_clauses: 风险条款列表
            unfair_clauses: 不合理条款列表
            missing_elements: 缺失要素列表
            
        Returns:
            建议列表
        """
        suggestions = []
        
        # 针对风险条款的建议
        if any(c["level"] == "极高风险" for c in risk_clauses):
            suggestions.append("⚠️ 发现极高风险条款，建议立即与对方协商修改或拒绝签署")
        
        # 针对不合理条款的建议
        if unfair_clauses:
            suggestions.append(f"⚠️ 发现 {len(unfair_clauses)} 处不合理条款，建议要求对方修改")
            
            # 具体建议
            for clause in unfair_clauses[:3]:  # 只显示前3个
                suggestions.append(f"  - {clause['name']}: {clause['description']}")
        
        # 针对缺失要素的建议
        if missing_elements:
            suggestions.append(f"⚠️ 合同缺少 {len(missing_elements)} 个必要要素，建议补充完整")
            for element in missing_elements:
                suggestions.append(f"  - 补充{element['name']}")
        
        # 通用建议
        suggestions.append("💡 建议在签署前咨询专业律师进行详细审查")
        suggestions.append("💡 建议保留合同原件及所有相关证据材料")
        
        return suggestions
    
    def generate_summary(self, contract_type: str, risk_level: str,
                        risk_count: int, unfair_count: int, 
                        missing_count: int) -> str:
        """
        生成审查摘要
        
        Args:
            contract_type: 合同类型
            risk_level: 风险等级
            risk_count: 风险条款数量
            unfair_count: 不合理条款数量
            missing_count: 缺失要素数量
            
        Returns:
            摘要文本
        """
        summary = f"本合同识别为【{contract_type}】，整体风险等级为【{risk_level}】。"
        
        if risk_count > 0:
            summary += f"发现 {risk_count} 处风险条款，"
        
        if unfair_count > 0:
            summary += f"{unfair_count} 处不合理条款，"
        
        if missing_count > 0:
            summary += f"缺少 {missing_count} 个必要要素。"
        
        if risk_level in ["极高风险", "高风险"]:
            summary += "强烈建议谨慎对待，必要时拒绝签署。"
        elif risk_level == "中风险":
            summary += "建议与对方协商修改相关条款后再签署。"
        else:
            summary += "整体风险可控，但仍建议仔细阅读全部条款。"
        
        return summary


# 创建全局实例
contract_review_service = ContractReviewService()
