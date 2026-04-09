"""
5W1H信息提取服务
从证据文本中提取结构化的Who/What/When/Where/Why/How信息
"""

import re
from typing import Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel

from logger import get_logger

logger = get_logger(__name__)


class WhoEntity(BaseModel):
    """人物实体"""
    name: str  # 姓名
    role: Optional[str] = None  # 角色（原告/被告/证人/第三方）
    identity: Optional[str] = None  # 身份（律师/法官/当事人）
    contact: Optional[str] = None  # 联系方式
    mentions: List[int] = []  # 出现位置
    confidence: float = 1.0


class WhatEntity(BaseModel):
    """事件实体"""
    event_type: str  # 事件类型（借款/转账/承诺/违约）
    description: str  # 事件描述
    amount: Optional[float] = None  # 金额
    object: Optional[str] = None  # 标的物
    mentions: List[int] = []  # 出现位置
    confidence: float = 1.0


class WhenEntity(BaseModel):
    """时间实体"""
    time_text: str  # 原始时间文本
    time_normalized: Optional[str] = None  # 标准化时间（ISO 8601）
    time_type: str  # 时间类型（absolute/relative）
    mentions: List[int] = []  # 出现位置
    confidence: float = 1.0


class WhereEntity(BaseModel):
    """地点实体"""
    location: str  # 地点名称
    location_type: str  # 地点类型（province/city/district/address/place）
    mentions: List[int] = []  # 出现位置
    confidence: float = 1.0


class WhyEntity(BaseModel):
    """原因实体"""
    reason: str  # 原因描述
    reason_type: str  # 原因类型（purpose/cause）
    mentions: List[int] = []  # 出现位置
    confidence: float = 1.0


class HowEntity(BaseModel):
    """方式实体"""
    method: str  # 方式描述
    method_type: str  # 方式类型（payment/communication/action）
    mentions: List[int] = []  # 出现位置
    confidence: float = 1.0


class FiveW1HResult(BaseModel):
    """5W1H提取结果"""
    evidence_id: Optional[int] = None
    case_id: Optional[str] = None
    who: List[WhoEntity] = []  # 人物列表
    what: List[WhatEntity] = []  # 事件列表
    when: List[WhenEntity] = []  # 时间列表
    where: List[WhereEntity] = []  # 地点列表
    why: List[WhyEntity] = []  # 原因列表
    how: List[HowEntity] = []  # 方式列表
    confidence: float = 1.0  # 整体置信度


class FiveW1HExtractor:
    """5W1H信息提取器"""
    
    def __init__(self):
        """初始化提取器"""
        # 常见姓氏
        self.common_surnames = set([
            '王', '李', '张', '刘', '陈', '杨', '黄', '赵', '周', '吴',
            '徐', '孙', '马', '朱', '胡', '郭', '何', '高', '林', '罗',
            '郑', '梁', '谢', '宋', '唐', '许', '韩', '冯', '邓', '曹',
            '彭', '曾', '肖', '田', '董', '袁', '潘', '于', '蒋', '蔡',
            '余', '杜', '叶', '程', '苏', '魏', '吕', '丁', '任', '沈'
        ])
        
        # 事件类型关键词
        self.event_keywords = {
            '借款': ['借款', '借钱', '借', '贷款'],
            '转账': ['转账', '汇款', '打款', '支付'],
            '承诺': ['承诺', '保证', '答应', '同意'],
            '违约': ['违约', '毁约', '不履行', '拒绝'],
            '签约': ['签订', '签署', '签字', '盖章'],
            '交付': ['交付', '交货', '送达', '提供'],
            '催款': ['催款', '催收', '要求还款', '提醒'],
            '还款': ['还款', '归还', '偿还', '清偿']
        }
        
        # 时间关键词
        self.time_keywords = {
            'absolute': ['年', '月', '日', '时', '分', '秒'],
            'relative': ['昨天', '今天', '明天', '前天', '后天',
                        '上周', '本周', '下周', '上月', '本月', '下月',
                        '去年', '今年', '明年', '前年', '后年']
        }
        
        # 地点关键词
        self.location_keywords = {
            'province': ['省', '自治区', '特别行政区'],
            'city': ['市'],
            'district': ['区', '县'],
            'place': ['银行', '法院', '公司', '学校', '医院', '酒店']
        }
        
        # 原因关键词
        self.reason_keywords = {
            'purpose': ['为了', '用于', '目的是', '打算'],
            'cause': ['因为', '由于', '因', '缘于', '鉴于']
        }
        
        # 方式关键词
        self.method_keywords = {
            'payment': ['现金', '转账', '支票', '汇票', '微信', '支付宝', '银行卡'],
            'communication': ['电话', '短信', '微信', '邮件', '书面', '口头'],
            'action': ['通过', '采用', '使用', '以...方式']
        }
        
        logger.info("5W1H提取器初始化完成")
    
    def extract(self, text: str, evidence_id: Optional[int] = None,
                case_id: Optional[str] = None) -> FiveW1HResult:
        """
        提取5W1H信息
        
        Args:
            text: 文本内容
            evidence_id: 证据ID
            case_id: 案件ID
        
        Returns:
            FiveW1HResult: 提取结果
        """
        result = FiveW1HResult(
            evidence_id=evidence_id,
            case_id=case_id
        )
        
        # 提取Who（人物）
        result.who = self._extract_who(text)
        
        # 提取What（事件）
        result.what = self._extract_what(text)
        
        # 提取When（时间）
        result.when = self._extract_when(text)
        
        # 提取Where（地点）
        result.where = self._extract_where(text)
        
        # 提取Why（原因）
        result.why = self._extract_why(text)
        
        # 提取How（方式）
        result.how = self._extract_how(text)
        
        # 计算整体置信度
        result.confidence = self._calculate_confidence(result)
        
        logger.info(f"5W1H提取完成: Who={len(result.who)}, What={len(result.what)}, "
                   f"When={len(result.when)}, Where={len(result.where)}, "
                   f"Why={len(result.why)}, How={len(result.how)}")
        
        return result
    
    def _extract_who(self, text: str) -> List[WhoEntity]:
        """提取人物信息"""
        entities = []
        
        # 1. 使用姓名模式识别
        name_pattern = re.compile(
            r'(' + '|'.join(self.common_surnames) + r')[\u4e00-\u9fa5]{1,2}'
        )
        
        for match in name_pattern.finditer(text):
            name = match.group()
            
            # 排除常见词
            if self._is_common_word(name):
                continue
            
            # 判断角色
            role = self._identify_role(text, match.start(), name)
            
            entities.append(WhoEntity(
                name=name,
                role=role,
                mentions=[match.start()],
                confidence=0.8
            ))
        
        # 2. 识别"原告"、"被告"等角色关键词
        role_patterns = {
            '原告': r'原告[：:]\s*([\u4e00-\u9fa5]{2,4})',
            '被告': r'被告[：:]\s*([\u4e00-\u9fa5]{2,4})',
            '证人': r'证人[：:]\s*([\u4e00-\u9fa5]{2,4})',
            '第三人': r'第三人[：:]\s*([\u4e00-\u9fa5]{2,4})'
        }
        
        for role, pattern in role_patterns.items():
            for match in re.finditer(pattern, text):
                name = match.group(1)
                entities.append(WhoEntity(
                    name=name,
                    role=role,
                    mentions=[match.start()],
                    confidence=0.95
                ))
        
        # 去重
        entities = self._deduplicate_entities(entities, key=lambda x: x.name)
        
        logger.info(f"提取人物 {len(entities)} 个")
        return entities
    
    def _identify_role(self, text: str, position: int, name: str) -> Optional[str]:
        """识别人物角色"""
        # 在姓名前后50个字符内查找角色关键词
        start = max(0, position - 50)
        end = min(len(text), position + len(name) + 50)
        context = text[start:end]
        
        role_keywords = {
            '原告': ['原告', '起诉方', '申请人'],
            '被告': ['被告', '被起诉方', '被申请人'],
            '证人': ['证人', '见证人'],
            '律师': ['律师', '代理人'],
            '法官': ['法官', '审判员'],
            '第三方': ['第三人', '第三方']
        }
        
        for role, keywords in role_keywords.items():
            for keyword in keywords:
                if keyword in context:
                    return role
        
        return None
    
    def _is_common_word(self, word: str) -> bool:
        """判断是否为常见词（避免误识别为姓名）"""
        common_words = {
            '王者', '李白', '张三', '刘备', '陈述', '杨柳',
            '黄金', '赵云', '周末', '吴国', '徐州', '孙权',
            '马上', '朱红', '胡说', '郭靖', '何时', '高兴',
            '林木', '罗马', '郑重', '梁山', '谢谢', '宋朝',
            '唐朝', '许多', '韩国', '冯河', '邓小', '曹操'
        }
        return word in common_words
    
    def _extract_what(self, text: str) -> List[WhatEntity]:
        """提取事件信息"""
        entities = []
        
        # 识别事件类型
        for event_type, keywords in self.event_keywords.items():
            for keyword in keywords:
                for match in re.finditer(re.escape(keyword), text):
                    # 提取事件描述（前后20个字符）
                    start = max(0, match.start() - 20)
                    end = min(len(text), match.end() + 20)
                    description = text[start:end].strip()
                    
                    # 提取金额
                    amount = self._extract_amount(description)
                    
                    entities.append(WhatEntity(
                        event_type=event_type,
                        description=description,
                        amount=amount,
                        mentions=[match.start()],
                        confidence=0.85
                    ))
        
        # 去重
        entities = self._deduplicate_entities(entities, key=lambda x: x.event_type)
        
        logger.info(f"提取事件 {len(entities)} 个")
        return entities
    
    def _extract_amount(self, text: str) -> Optional[float]:
        """提取金额"""
        # 金额模式：数字 + 单位
        amount_patterns = [
            r'(\d+(?:\.\d+)?)\s*万元',
            r'(\d+(?:\.\d+)?)\s*元',
            r'¥\s*(\d+(?:\.\d+)?)',
            r'(\d+(?:\.\d+)?)\s*块'
        ]
        
        for pattern in amount_patterns:
            match = re.search(pattern, text)
            if match:
                amount = float(match.group(1))
                # 如果是"万元"，乘以10000
                if '万' in match.group():
                    amount *= 10000
                return amount
        
        return None
    
    def _extract_when(self, text: str) -> List[WhenEntity]:
        """提取时间信息"""
        entities = []
        
        # 1. 绝对时间
        # 完整日期：2024年1月15日
        date_pattern1 = r'(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日'
        for match in re.finditer(date_pattern1, text):
            time_text = match.group()
            year, month, day = match.groups()
            time_normalized = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
            
            entities.append(WhenEntity(
                time_text=time_text,
                time_normalized=time_normalized,
                time_type='absolute',
                mentions=[match.start()],
                confidence=0.95
            ))
        
        # 日期：1月15日
        date_pattern2 = r'(\d{1,2})\s*月\s*(\d{1,2})\s*日'
        for match in re.finditer(date_pattern2, text):
            time_text = match.group()
            month, day = match.groups()
            # 假设是当前年份
            year = datetime.now().year
            time_normalized = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
            
            entities.append(WhenEntity(
                time_text=time_text,
                time_normalized=time_normalized,
                time_type='absolute',
                mentions=[match.start()],
                confidence=0.85
            ))
        
        # 2. 相对时间
        for keyword in self.time_keywords['relative']:
            for match in re.finditer(re.escape(keyword), text):
                entities.append(WhenEntity(
                    time_text=keyword,
                    time_type='relative',
                    mentions=[match.start()],
                    confidence=0.9
                ))
        
        # 去重
        entities = self._deduplicate_entities(entities, key=lambda x: x.time_text)
        
        logger.info(f"提取时间 {len(entities)} 个")
        return entities
    
    def _extract_where(self, text: str) -> List[WhereEntity]:
        """提取地点信息"""
        entities = []
        
        # 1. 省级地点
        for keyword in self.location_keywords['province']:
            pattern = r'([\u4e00-\u9fa5]{2,}' + re.escape(keyword) + r')'
            for match in re.finditer(pattern, text):
                location = match.group()
                entities.append(WhereEntity(
                    location=location,
                    location_type='province',
                    mentions=[match.start()],
                    confidence=0.95
                ))
        
        # 2. 市级地点
        for keyword in self.location_keywords['city']:
            pattern = r'([\u4e00-\u9fa5]{2,}' + re.escape(keyword) + r')'
            for match in re.finditer(pattern, text):
                location = match.group()
                entities.append(WhereEntity(
                    location=location,
                    location_type='city',
                    mentions=[match.start()],
                    confidence=0.95
                ))
        
        # 3. 区县级地点
        for keyword in self.location_keywords['district']:
            pattern = r'([\u4e00-\u9fa5]{2,}' + re.escape(keyword) + r')'
            for match in re.finditer(pattern, text):
                location = match.group()
                entities.append(WhereEntity(
                    location=location,
                    location_type='district',
                    mentions=[match.start()],
                    confidence=0.95
                ))
        
        # 4. 场所
        for keyword in self.location_keywords['place']:
            pattern = r'([\u4e00-\u9fa5]{2,}' + re.escape(keyword) + r')'
            for match in re.finditer(pattern, text):
                location = match.group()
                entities.append(WhereEntity(
                    location=location,
                    location_type='place',
                    mentions=[match.start()],
                    confidence=0.9
                ))
        
        # 去重
        entities = self._deduplicate_entities(entities, key=lambda x: x.location)
        
        logger.info(f"提取地点 {len(entities)} 个")
        return entities
    
    def _extract_why(self, text: str) -> List[WhyEntity]:
        """提取原因信息"""
        entities = []
        
        # 识别原因短语
        for reason_type, keywords in self.reason_keywords.items():
            for keyword in keywords:
                pattern = re.escape(keyword) + r'([\u4e00-\u9fa5]{2,20})'
                for match in re.finditer(pattern, text):
                    reason = match.group(1)
                    entities.append(WhyEntity(
                        reason=reason,
                        reason_type=reason_type,
                        mentions=[match.start()],
                        confidence=0.85
                    ))
        
        # 去重
        entities = self._deduplicate_entities(entities, key=lambda x: x.reason)
        
        logger.info(f"提取原因 {len(entities)} 个")
        return entities
    
    def _extract_how(self, text: str) -> List[HowEntity]:
        """提取方式信息"""
        entities = []
        
        # 识别方式短语
        for method_type, keywords in self.method_keywords.items():
            for keyword in keywords:
                for match in re.finditer(re.escape(keyword), text):
                    # 提取方式描述（前后10个字符）
                    start = max(0, match.start() - 10)
                    end = min(len(text), match.end() + 10)
                    method = text[start:end].strip()
                    
                    entities.append(HowEntity(
                        method=method,
                        method_type=method_type,
                        mentions=[match.start()],
                        confidence=0.85
                    ))
        
        # 去重
        entities = self._deduplicate_entities(entities, key=lambda x: x.method)
        
        logger.info(f"提取方式 {len(entities)} 个")
        return entities
    
    def _deduplicate_entities(self, entities: List, key) -> List:
        """去重实体"""
        seen = set()
        result = []
        
        for entity in entities:
            k = key(entity)
            if k not in seen:
                seen.add(k)
                result.append(entity)
        
        return result
    
    def _calculate_confidence(self, result: FiveW1HResult) -> float:
        """计算整体置信度"""
        confidences = []
        
        for entity_list in [result.who, result.what, result.when,
                           result.where, result.why, result.how]:
            if entity_list:
                avg_confidence = sum(e.confidence for e in entity_list) / len(entity_list)
                confidences.append(avg_confidence)
        
        if confidences:
            return sum(confidences) / len(confidences)
        else:
            return 0.0


# 全局提取器实例
five_w1h_extractor = FiveW1HExtractor()


# 使用示例
def example_usage():
    """使用示例"""
    extractor = FiveW1HExtractor()
    
    # 测试文本
    text = """
    原告：张三，被告：李四。
    2024年1月15日，原告张三通过银行转账向被告李四借款10万元，
    用于购买房屋。双方约定借款期限为一年，利息按照年利率5%计算。
    借款地点为北京市朝阳区建国路1号中国银行。
    因为被告李四急需资金周转，所以向原告张三借款。
    """
    
    # 提取5W1H
    result = extractor.extract(text, evidence_id=1, case_id="case_001")
    
    print("=== 5W1H提取结果 ===\n")
    
    print("Who（人物）:")
    for entity in result.who:
        print(f"  - {entity.name} ({entity.role})")
    
    print("\nWhat（事件）:")
    for entity in result.what:
        print(f"  - {entity.event_type}: {entity.description}")
        if entity.amount:
            print(f"    金额: {entity.amount}元")
    
    print("\nWhen（时间）:")
    for entity in result.when:
        print(f"  - {entity.time_text} ({entity.time_type})")
        if entity.time_normalized:
            print(f"    标准化: {entity.time_normalized}")
    
    print("\nWhere（地点）:")
    for entity in result.where:
        print(f"  - {entity.location} ({entity.location_type})")
    
    print("\nWhy（原因）:")
    for entity in result.why:
        print(f"  - {entity.reason} ({entity.reason_type})")
    
    print("\nHow（方式）:")
    for entity in result.how:
        print(f"  - {entity.method} ({entity.method_type})")
    
    print(f"\n整体置信度: {result.confidence:.2f}")


if __name__ == "__main__":
    example_usage()
