"""
隐私脱敏服务
自动识别并脱敏敏感信息，确保数据安全合规
"""

import re
from typing import Dict, List, Tuple, Optional
from pydantic import BaseModel

from logger import get_logger

logger = get_logger(__name__)


class MaskedItem(BaseModel):
    """脱敏项"""
    type: str  # "id_card" | "phone" | "bank_card" | "name" | "address"
    original: str  # 原始值
    masked: str  # 脱敏值
    position: Tuple[int, int]  # 位置（起始，结束）
    confidence: float = 1.0  # 识别置信度


class PrivacyMaskResult(BaseModel):
    """隐私脱敏结果"""
    original_text: str  # 原始文本
    masked_text: str  # 脱敏后文本
    masked_items: List[MaskedItem]  # 脱敏项列表
    mask_count: int  # 脱敏数量


class PrivacyMaskService:
    """隐私脱敏服务"""
    
    def __init__(self):
        """初始化隐私脱敏服务"""
        # 身份证号正则（18位）
        self.id_card_pattern = re.compile(
            r'\b[1-9]\d{5}(18|19|20)\d{2}(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])\d{3}[\dXx]\b'
        )
        
        # 手机号正则（11位，1开头）
        self.phone_pattern = re.compile(
            r'\b1[3-9]\d{9}\b'
        )
        
        # 银行卡号正则（16-19位）
        self.bank_card_pattern = re.compile(
            r'\b\d{16,19}\b'
        )
        
        # 常见姓氏（用于姓名识别）
        self.common_surnames = set([
            '王', '李', '张', '刘', '陈', '杨', '黄', '赵', '周', '吴',
            '徐', '孙', '马', '朱', '胡', '郭', '何', '高', '林', '罗',
            '郑', '梁', '谢', '宋', '唐', '许', '韩', '冯', '邓', '曹',
            '彭', '曾', '肖', '田', '董', '袁', '潘', '于', '蒋', '蔡',
            '余', '杜', '叶', '程', '苏', '魏', '吕', '丁', '任', '沈'
        ])
        
        logger.info("隐私脱敏服务初始化完成")
    
    def mask_text(
        self,
        text: str,
        mask_types: Optional[List[str]] = None
    ) -> PrivacyMaskResult:
        """
        对文本进行隐私脱敏
        
        Args:
            text: 原始文本
            mask_types: 要脱敏的类型列表，None表示全部
                       可选: ["id_card", "phone", "bank_card", "name", "address"]
        
        Returns:
            PrivacyMaskResult: 脱敏结果
        """
        if mask_types is None:
            mask_types = ["id_card", "phone", "bank_card", "name"]
        
        masked_text = text
        masked_items = []
        
        # 按顺序进行脱敏（从长到短，避免重复脱敏）
        if "id_card" in mask_types:
            masked_text, items = self._mask_id_cards(masked_text)
            masked_items.extend(items)
        
        if "bank_card" in mask_types:
            masked_text, items = self._mask_bank_cards(masked_text)
            masked_items.extend(items)
        
        if "phone" in mask_types:
            masked_text, items = self._mask_phones(masked_text)
            masked_items.extend(items)
        
        if "name" in mask_types:
            masked_text, items = self._mask_names(masked_text)
            masked_items.extend(items)
        
        if "address" in mask_types:
            masked_text, items = self._mask_addresses(masked_text)
            masked_items.extend(items)
        
        logger.info(f"脱敏完成，共脱敏 {len(masked_items)} 项")
        
        return PrivacyMaskResult(
            original_text=text,
            masked_text=masked_text,
            masked_items=masked_items,
            mask_count=len(masked_items)
        )
    
    def _mask_id_cards(self, text: str) -> Tuple[str, List[MaskedItem]]:
        """
        脱敏身份证号
        策略：保留前6位和后4位，中间用****替换
        """
        items = []
        matches = list(self.id_card_pattern.finditer(text))
        
        # 从后往前替换，避免位置偏移
        for match in reversed(matches):
            id_card = match.group()
            
            # 验证身份证号
            if not self._validate_id_card(id_card):
                continue
            
            # 脱敏：保留前6位和后4位
            masked = id_card[:6] + '****' + id_card[-4:]
            
            items.append(MaskedItem(
                type="id_card",
                original=id_card,
                masked=masked,
                position=(match.start(), match.end()),
                confidence=1.0
            ))
            
            # 替换文本
            text = text[:match.start()] + masked + text[match.end():]
        
        # 反转items以保持原始顺序
        items.reverse()
        
        logger.info(f"脱敏身份证号 {len(items)} 个")
        return text, items
    
    def _validate_id_card(self, id_card: str) -> bool:
        """
        验证身份证号
        简单验证：检查长度和校验码
        """
        if len(id_card) != 18:
            return False
        
        # 校验码权重
        weights = [7, 9, 10, 5, 8, 4, 2, 1, 6, 3, 7, 9, 10, 5, 8, 4, 2]
        check_codes = ['1', '0', 'X', '9', '8', '7', '6', '5', '4', '3', '2']
        
        try:
            # 计算校验码
            sum_val = sum(int(id_card[i]) * weights[i] for i in range(17))
            check_code = check_codes[sum_val % 11]
            
            return id_card[-1].upper() == check_code
        except (ValueError, IndexError):
            return False
    
    def _mask_phones(self, text: str) -> Tuple[str, List[MaskedItem]]:
        """
        脱敏手机号
        策略：保留前3位和后4位，中间用****替换
        """
        items = []
        matches = list(self.phone_pattern.finditer(text))
        
        for match in reversed(matches):
            phone = match.group()
            
            # 脱敏：保留前3位和后4位
            masked = phone[:3] + '****' + phone[-4:]
            
            items.append(MaskedItem(
                type="phone",
                original=phone,
                masked=masked,
                position=(match.start(), match.end()),
                confidence=1.0
            ))
            
            text = text[:match.start()] + masked + text[match.end():]
        
        items.reverse()
        logger.info(f"脱敏手机号 {len(items)} 个")
        return text, items
    
    def _mask_bank_cards(self, text: str) -> Tuple[str, List[MaskedItem]]:
        """
        脱敏银行卡号
        策略：保留后4位，其余用****替换
        """
        items = []
        matches = list(self.bank_card_pattern.finditer(text))
        
        for match in reversed(matches):
            card = match.group()
            
            # 验证银行卡号（Luhn算法）
            if not self._validate_bank_card(card):
                continue
            
            # 脱敏：保留后4位
            masked = '*' * (len(card) - 4) + card[-4:]
            
            items.append(MaskedItem(
                type="bank_card",
                original=card,
                masked=masked,
                position=(match.start(), match.end()),
                confidence=1.0
            ))
            
            text = text[:match.start()] + masked + text[match.end():]
        
        items.reverse()
        logger.info(f"脱敏银行卡号 {len(items)} 个")
        return text, items
    
    def _validate_bank_card(self, card: str) -> bool:
        """
        验证银行卡号（Luhn算法）
        """
        try:
            digits = [int(d) for d in card]
            checksum = 0
            
            # 从右往左，奇数位乘2
            for i in range(len(digits) - 1, -1, -1):
                digit = digits[i]
                if (len(digits) - i) % 2 == 0:
                    digit *= 2
                    if digit > 9:
                        digit -= 9
                checksum += digit
            
            return checksum % 10 == 0
        except (ValueError, IndexError):
            return False
    
    def _mask_names(self, text: str) -> Tuple[str, List[MaskedItem]]:
        """
        脱敏姓名
        策略：保留姓氏，名字用*替换
        使用简单的规则识别姓名（姓氏+1-2个字）
        """
        items = []
        
        # 姓名模式：常见姓氏 + 1-2个汉字
        name_pattern = re.compile(
            r'(' + '|'.join(self.common_surnames) + r')[\u4e00-\u9fa5]{1,2}'
        )
        
        matches = list(name_pattern.finditer(text))
        
        for match in reversed(matches):
            name = match.group()
            
            # 排除一些常见词（避免误识别）
            if self._is_common_word(name):
                continue
            
            # 脱敏：保留姓氏，名字用*替换
            masked = name[0] + '*' * (len(name) - 1)
            
            items.append(MaskedItem(
                type="name",
                original=name,
                masked=masked,
                position=(match.start(), match.end()),
                confidence=0.8  # 姓名识别置信度较低
            ))
            
            text = text[:match.start()] + masked + text[match.end():]
        
        items.reverse()
        logger.info(f"脱敏姓名 {len(items)} 个")
        return text, items
    
    def _is_common_word(self, word: str) -> bool:
        """判断是否为常见词（避免误识别为姓名）"""
        common_words = {
            '王者', '李白', '张三', '刘备', '陈述', '杨柳',
            '黄金', '赵云', '周末', '吴国', '徐州', '孙权',
            '马上', '朱红', '胡说', '郭靖', '何时', '高兴',
            '林木', '罗马', '郑重', '梁山', '谢谢', '宋朝',
            '唐朝', '许多', '韩国', '冯河', '邓小', '曹操',
            '彭湃', '曾经', '肖像', '田野', '董事', '袁绍',
            '潘金', '于是', '蒋介', '蔡伦', '余地', '杜甫',
            '叶子', '程序', '苏州', '魏国', '吕布', '丁香',
            '任何', '沈阳'
        }
        return word in common_words
    
    def _mask_addresses(self, text: str) -> Tuple[str, List[MaskedItem]]:
        """
        脱敏地址
        策略：保留省市，详细地址用***替换
        """
        items = []
        
        # 地址模式：省/市 + 区/县 + 详细地址
        # 简化版：识别"省"、"市"、"区"、"县"、"路"、"街"、"号"等关键词
        address_pattern = re.compile(
            r'[\u4e00-\u9fa5]{2,}(省|市|自治区)[\u4e00-\u9fa5]{2,}(市|区|县)[\u4e00-\u9fa5\d]{2,}(路|街|道|巷|号|室|楼|层)'
        )
        
        matches = list(address_pattern.finditer(text))
        
        for match in reversed(matches):
            address = match.group()
            
            # 提取省市部分
            province_match = re.search(r'([\u4e00-\u9fa5]{2,}(省|市|自治区))', address)
            city_match = re.search(r'([\u4e00-\u9fa5]{2,}(市|区|县))', address)
            
            if province_match and city_match:
                province = province_match.group()
                city = city_match.group()
                masked = province + city + '***'
            else:
                # 如果无法识别省市，全部脱敏
                masked = '***'
            
            items.append(MaskedItem(
                type="address",
                original=address,
                masked=masked,
                position=(match.start(), match.end()),
                confidence=0.7  # 地址识别置信度较低
            ))
            
            text = text[:match.start()] + masked + text[match.end():]
        
        items.reverse()
        logger.info(f"脱敏地址 {len(items)} 个")
        return text, items
    
    def unmask_text(
        self,
        masked_text: str,
        masked_items: List[MaskedItem]
    ) -> str:
        """
        还原脱敏文本（需要权限验证）
        
        Args:
            masked_text: 脱敏后的文本
            masked_items: 脱敏项列表
        
        Returns:
            str: 还原后的文本
        """
        text = masked_text
        
        # 从后往前还原，避免位置偏移
        for item in reversed(masked_items):
            # 查找脱敏值的位置
            pos = text.find(item.masked)
            if pos != -1:
                text = text[:pos] + item.original + text[pos + len(item.masked):]
        
        logger.info(f"还原脱敏文本，共还原 {len(masked_items)} 项")
        return text


# 全局隐私脱敏服务实例
privacy_mask_service = PrivacyMaskService()


# 使用示例
def example_usage():
    """使用示例"""
    service = PrivacyMaskService()
    
    # 测试文本
    text = """
    借款人张三，身份证号：110101199001011234，手机号：13812345678，
    银行卡号：6222021234567890123，住址：北京市朝阳区建国路1号。
    借款金额：10万元，借款期限：2024年1月15日至2024年7月15日。
    """
    
    # 脱敏
    result = service.mask_text(text)
    
    print("原始文本：")
    print(result.original_text)
    print("\n脱敏后文本：")
    print(result.masked_text)
    print(f"\n共脱敏 {result.mask_count} 项：")
    for item in result.masked_items:
        print(f"  - {item.type}: {item.original} -> {item.masked}")
    
    # 还原
    unmasked = service.unmask_text(result.masked_text, result.masked_items)
    print("\n还原后文本：")
    print(unmasked)


if __name__ == "__main__":
    example_usage()
