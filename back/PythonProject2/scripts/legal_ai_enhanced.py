#!/usr/bin/env python3
"""
优化版法律AI助手 - 专业提示词系统
基于用户提供的专业提示词优化方案
"""

import re
import json
from typing import Dict, List, Tuple, Optional
from datetime import datetime

class LegalAIEnhanced:
    """增强版法律AI助手"""
    
    def __init__(self):
        self.legal_knowledge = self._init_legal_knowledge()
        self.scenario_patterns = self._init_scenario_patterns()
        self.priority_rules = self._init_priority_rules()
    
    def _init_legal_knowledge(self) -> Dict[str, Dict]:
        """初始化法律知识库"""
        return {
            "劳动合同": {
                "content": """根据《劳动合同法》规定，劳动合同试用期最长不得超过6个月。

**法律依据：**
• 《劳动合同法》第19条：合同期限3个月以上不满1年的，试用期不得超过1个月
• 合同期限1年以上不满3年的，试用期不得超过2个月  
• 3年以上固定期限和无固定期限的劳动合同，试用期不得超过6个月

**实操建议：**
1. 试用期工资不得低于本单位相同岗位最低档工资的80%
2. 试用期包含在劳动合同期限内
3. 用人单位在试用期解除劳动合同需证明员工不符合录用条件

**关键时间节点：**
• 劳动仲裁申请期限：1年
• 工伤认定申请期限：1年

**需要补充信息（如适用）：**
• 是否签订书面劳动合同
• 工作年限、月工资标准
• 争议类型（拖欠工资/违法辞退/工伤/社保）
• 用人单位是否出具书面文书

*本解答仅为法律分析，不构成正式法律意见，具体案件建议咨询执业律师。*""",
                "keywords": ["劳动合同", "试用期", "工作合同", "雇佣", "员工", "辞退", "工资", "社保", "工伤"],
                "scenario": "劳动纠纷",
                "priority": 2
            },
            
            "离婚": {
                "content": """申请离婚可通过协议离婚或诉讼离婚两种方式：

**协议离婚：**
• 法律依据：《民法典》第1076条
• 办理地点：双方到民政局办理
• 需要材料：身份证、户口本、结婚证、离婚协议书
• 冷静期：申请后30日内可撤回，期满后30日内需办理手续

**诉讼离婚：**
• 法律依据：《民法典》第1079条
• 适用情形：一方不同意离婚或对财产、子女抚养有争议
• 判决标准：夫妻感情确已破裂

**多重关系处理优先级：**
1. 子女抚养权（人身关系优先）
2. 财产分割（婚前/婚后财产区分）
3. 债务承担

**需要补充信息：**
• 结婚时间、子女年龄
• 财产类型（房产/车辆/存款等）
• 争议焦点（抚养权/财产分割/抚养费）
• 是否存在家暴、出轨等情形

*涉及财产标的较大（50万元以上）或事实复杂的，建议委托律师代理。*""",
                "keywords": ["离婚", "分居", "夫妻", "婚姻", "结婚", "抚养权", "财产分割"],
                "scenario": "婚姻家事",
                "priority": 1
            },
            
            "交通事故": {
                "content": """交通事故责任认定主要依据《道路交通安全法》：

**应急指引（优先操作）：**
1. 确保人身安全，立即撤离危险环境
2. 立即报警（110）和保险公司
3. 保护现场，拍照取证（车辆位置、损坏情况、路面状况）
4. 如有人员伤亡，立即拨打120急救

**责任认定：**
• 法律依据：《道路交通安全法》第76条
• 认定机关：交警部门根据当事人行为对事故的作用及过错程度确定
• 责任类型：全部责任、主要责任、同等责任、次要责任、无责任

**赔偿项目：**
• 医疗费、误工费、护理费、交通费
• 住院伙食补助费、营养费
• 残疾赔偿金、精神损害抚慰金（如适用）

**需要补充信息：**
• 事故发生时间、地点、经过
• 是否有人员伤亡及伤情程度
• 责任认定书结果
• 保险情况

*人身损害较重或争议较大的，建议委托专业律师处理。*""",
                "keywords": ["交通事故", "车祸", "撞车", "交通", "开车", "责任认定"],
                "scenario": "侵权纠纷",
                "priority": 1
            },
            
            "借贷": {
                "content": """根据《民法典》规定，借贷关系即使没有书面借条也可以成立：

**法律依据：**
• 《民法典》第667条：借款合同是借款人向贷款人借款，到期返还借款并支付利息的合同
• 《民法典》第668条：借款合同应当采用书面形式，但自然人之间借款另有约定的除外

**追讨方式（按优先级排序）：**
1. **证据固定**：转账记录、聊天记录、证人证言、录音录像等
2. **协商还款**：与对方协商制定还款计划，保留协商记录
3. **发送催款函**：书面催款并保留送达证据
4. **法律途径**：向法院起诉，申请财产保全

**关键时间节点：**
• 诉讼时效：3年（从知道或应当知道权利被侵害之日起计算）
• 利息约定：年利率不得超过LPR的4倍

**需要补充信息：**
• 借款金额、借款时间
• 约定的还款期限
• 是否约定利息
• 现有证据材料
• 催款情况

**实操建议：**
• 尽快采取行动，注意诉讼时效
• 申请财产保全防止对方转移财产
• 可先申请支付令（金额明确、证据充分的案件）

*建议尽快咨询专业律师，制定具体的追讨策略。*""",
                "keywords": ["借钱", "借款", "欠钱", "借条", "欠条", "债务", "还钱", "追债"],
                "scenario": "民事纠纷",
                "priority": 2
            },
            
            "大熊猫": {
                "content": """大熊猫是国家一级保护动物，受《野生动物保护法》严格保护：

**应急指引：**
1. 立即停止任何可能伤害大熊猫的行为
2. 保持安全距离，不要接近或投喂
3. 立即联系当地林业部门或森林公安：12119
4. 保护现场，等待专业人员处理

**法律依据：**
• 《野生动物保护法》第21条：禁止猎捕、杀害国家重点保护野生动物
• 《刑法》第341条：危害珍贵、濒危野生动物罪

**法律后果：**
• 捕杀、伤害大熊猫构成犯罪，最高可判处十年以上有期徒刑
• 并处罚金或者没收财产
• 情节特别严重的，可判处无期徒刑或死刑

**正确做法：**
1. 发现野生大熊猫应立即联系当地林业部门
2. 可拍照记录但不得干扰其正常活动
3. 配合相关部门的保护工作

*保护野生动物是每个公民的法定义务，请严格遵守相关法律法规。*""",
                "keywords": ["大熊猫", "熊猫", "国宝", "吃熊猫", "猎杀熊猫"],
                "scenario": "刑事相关",
                "priority": 1
            }
        }
    
    def _init_scenario_patterns(self) -> Dict[str, List[str]]:
        """初始化场景识别模式"""
        return {
            "紧急情况": ["紧急", "急", "立即", "马上", "现在", "刚刚发生", "突发"],
            "民事纠纷": ["合同", "违约", "赔偿", "损失", "纠纷", "争议"],
            "劳动纠纷": ["工作", "公司", "老板", "员工", "工资", "辞退", "社保"],
            "婚姻家事": ["结婚", "离婚", "夫妻", "孩子", "抚养", "财产分割"],
            "刑事相关": ["犯罪", "报案", "警察", "坐牢", "判刑", "违法"],
            "行政相关": ["政府", "部门", "处罚", "许可", "复议", "投诉"]
        }
    
    def _init_priority_rules(self) -> Dict[str, int]:
        """初始化优先级规则"""
        return {
            "人身安全": 1,
            "人身权益": 1,
            "紧急事项": 1,
            "财产权益": 2,
            "普通事项": 3,
            "时效较短": 1,
            "时效较长": 2
        }
    
    def analyze_question(self, question: str) -> Dict:
        """分析用户问题"""
        analysis = {
            "question": question,
            "scenarios": self._identify_scenarios(question),
            "keywords": self._extract_keywords(question),
            "urgency": self._assess_urgency(question),
            "missing_info": self._identify_missing_info(question),
            "legal_relations": self._identify_legal_relations(question)
        }
        return analysis
    
    def _identify_scenarios(self, question: str) -> List[str]:
        """识别问题场景"""
        scenarios = []
        question_lower = question.lower()
        
        for scenario, patterns in self.scenario_patterns.items():
            if any(pattern in question_lower for pattern in patterns):
                scenarios.append(scenario)
        
        return scenarios
    
    def _extract_keywords(self, question: str) -> List[str]:
        """提取关键词"""
        keywords = []
        question_lower = question.lower()
        
        for topic, data in self.legal_knowledge.items():
            for keyword in data["keywords"]:
                if keyword in question_lower:
                    keywords.append(keyword)
        
        return list(set(keywords))
    
    def _assess_urgency(self, question: str) -> str:
        """评估紧急程度"""
        urgent_patterns = ["紧急", "急", "立即", "马上", "现在", "刚刚", "突发", "受伤", "被抓", "被拘留"]
        question_lower = question.lower()
        
        if any(pattern in question_lower for pattern in urgent_patterns):
            return "紧急"
        return "普通"
    
    def _identify_missing_info(self, question: str) -> List[str]:
        """识别缺失信息"""
        missing_info = []
        
        # 基于问题内容判断可能缺失的信息
        if "合同" in question and "时间" not in question:
            missing_info.append("合同签订时间")
        
        if "借" in question and "金额" not in question and not re.search(r'\d+', question):
            missing_info.append("借款金额")
        
        if "离婚" in question and "孩子" not in question and "子女" not in question:
            missing_info.append("是否有子女")
        
        return missing_info
    
    def _identify_legal_relations(self, question: str) -> List[Dict]:
        """识别法律关系"""
        relations = []
        
        for topic, data in self.legal_knowledge.items():
            if any(keyword in question.lower() for keyword in data["keywords"]):
                relations.append({
                    "type": topic,
                    "scenario": data["scenario"],
                    "priority": data["priority"]
                })
        
        # 按优先级排序
        relations.sort(key=lambda x: x["priority"])
        return relations
    
    def generate_response(self, question: str) -> str:
        """生成法律建议回复"""
        analysis = self.analyze_question(question)
        
        # 如果是紧急情况，优先给出应急指引
        if analysis["urgency"] == "紧急":
            return self._generate_emergency_response(analysis)
        
        # 如果识别到多重法律关系，按优先级处理
        if len(analysis["legal_relations"]) > 1:
            return self._generate_multi_relation_response(analysis)
        
        # 单一法律关系的标准回复
        return self._generate_standard_response(analysis)
    
    def _generate_emergency_response(self, analysis: Dict) -> str:
        """生成紧急情况回复"""
        question = analysis["question"]
        
        # 优先匹配紧急情况的法律知识
        for topic, data in self.legal_knowledge.items():
            if any(keyword in question.lower() for keyword in data["keywords"]):
                response = f"⚠️ **紧急情况处理指引**\n\n{data['content']}\n\n"
                response += "**重要提醒：** 紧急情况建议尽快联系当地律师或相关主管部门，本解答仅为应急参考。"
                return response
        
        return self._generate_default_emergency_response()
    
    def _generate_multi_relation_response(self, analysis: Dict) -> str:
        """生成多重法律关系回复"""
        relations = analysis["legal_relations"]
        question = analysis["question"]
        
        response = "**多重法律关系分析**\n\n"
        response += "您的问题涉及多个法律关系，按优先级处理如下：\n\n"
        
        for i, relation in enumerate(relations[:3], 1):  # 最多显示3个关系
            topic = relation["type"]
            if topic in self.legal_knowledge:
                response += f"**{i}. {topic}（{relation['scenario']}）**\n"
                response += f"{self.legal_knowledge[topic]['content']}\n\n"
        
        if analysis["missing_info"]:
            response += "**需要补充的信息：**\n"
            for info in analysis["missing_info"]:
                response += f"• {info}\n"
        
        return response
    
    def _generate_standard_response(self, analysis: Dict) -> str:
        """生成标准回复"""
        question = analysis["question"]
        keywords = analysis["keywords"]
        
        # 匹配最相关的法律知识
        best_match = None
        max_score = 0
        
        for topic, data in self.legal_knowledge.items():
            score = sum(1 for keyword in data["keywords"] if keyword in question.lower())
            if score > max_score:
                max_score = score
                best_match = topic
        
        if best_match and max_score > 0:
            response = self.legal_knowledge[best_match]["content"]
            
            if analysis["missing_info"]:
                response += "\n\n**建议补充以下信息以获得更精准的建议：**\n"
                for info in analysis["missing_info"]:
                    response += f"• {info}\n"
            
            return response
        
        return self._generate_default_response(analysis)
    
    def _generate_default_response(self, analysis: Dict) -> str:
        """生成默认回复"""
        scenarios = analysis["scenarios"]
        
        response = "感谢您的咨询。基于您的问题，我为您提供以下法律分析：\n\n"
        
        if scenarios:
            response += f"**问题类型：** {', '.join(scenarios)}\n\n"
        
        response += """**通用建议：**
1. 收集相关证据材料（合同、转账记录、聊天记录等）
2. 咨询专业律师获取详细建议
3. 了解相关法律法规和诉讼时效
4. 如需更具体的帮助，请提供更多案件详情

**重要提醒：** 本解答仅为法律分析，不构成正式法律意见，具体案件建议咨询执业律师。"""
        
        if analysis["missing_info"]:
            response += "\n\n**建议补充以下信息：**\n"
            for info in analysis["missing_info"]:
                response += f"• {info}\n"
        
        return response
    
    def _generate_default_emergency_response(self) -> str:
        """生成默认紧急情况回复"""
        return """⚠️ **紧急情况处理指引**

**立即采取的步骤：**
1. **人身安全优先**：如有人身危险，立即撤离危险环境
2. **报警求助**：拨打110（紧急情况）或相关部门电话
3. **证据固定**：拍照、录像、保留相关材料
4. **寻求专业帮助**：联系律师或相关专业机构

**重要提醒：** 紧急情况建议尽快联系当地律师或相关主管部门，本解答仅为应急参考。如涉及人身安全，请立即报警！"""

# 全局实例
legal_ai_enhanced = LegalAIEnhanced()

def get_enhanced_legal_response(question: str) -> str:
    """获取增强版法律建议"""
    return legal_ai_enhanced.generate_response(question)