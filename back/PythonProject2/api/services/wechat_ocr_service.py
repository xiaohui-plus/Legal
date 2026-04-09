"""
微信截图专用OCR识别服务
提升微信聊天截图的识别准确率至90%以上
"""

import re
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from api.services.ocr_service import OCRService
from api.schemas.evidence_chain import WeChatMessage, WeChatOCRResult
from api.models.evidence_chain import WeChatOCRCache
from api.database import get_db
from logger import get_logger

logger = get_logger(__name__)


class WeChatOCRService:
    """微信截图专用OCR识别服务"""
    
    def __init__(self):
        self.ocr_service = OCRService()
        self.amount_pattern = re.compile(r'¥?\s*(\d+(?:,\d{3})*(?:\.\d{2})?)\s*元?')
        self.time_pattern = re.compile(r'(\d{1,2}:\d{2})')
        self.date_pattern = re.compile(r'(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]?)')
        
    def recognize_wechat(self, image_path: str, evidence_id: Optional[int] = None) -> WeChatOCRResult:
        """
        识别微信截图
        
        Args:
            image_path: 图片路径
            evidence_id: 证据ID（用于缓存）
            
        Returns:
            WeChatOCRResult: 微信OCR识别结果
        """
        try:
            # 1. 检查缓存
            if evidence_id:
                cached_result = self._get_cached_result(evidence_id)
                if cached_result:
                    logger.info(f"使用缓存的微信OCR结果: evidence_id={evidence_id}")
                    return cached_result
            
            # 2. 执行OCR识别
            ocr_result = self.ocr_service.recognize(image_path)
            
            if not ocr_result or not ocr_result.get('text'):
                logger.warning(f"OCR识别失败或无文本: {image_path}")
                return self._create_empty_result(image_path)
            
            # 3. 识别微信界面布局
            chat_type = self._detect_chat_type(ocr_result)
            
            # 4. 解析对话结构
            messages = self._parse_messages(ocr_result)
            
            # 5. 提取参与者
            participants = self._extract_participants(messages)
            
            # 6. 提取关键信息
            extracted_info = self._extract_key_info(messages)
            
            # 7. 计算置信度
            confidence = self._calculate_confidence(ocr_result, messages)
            
            # 8. 构建结果
            result = WeChatOCRResult(
                image_id=str(evidence_id) if evidence_id else Path(image_path).stem,
                chat_type=chat_type,
                participants=participants,
                messages=messages,
                extracted_info=extracted_info,
                confidence=confidence
            )
            
            # 9. 缓存结果
            if evidence_id:
                self._cache_result(evidence_id, result)
            
            logger.info(f"微信OCR识别成功: {len(messages)}条消息, 置信度={confidence:.2f}")
            return result
            
        except Exception as e:
            logger.error(f"微信OCR识别失败: {e}", exc_info=True)
            return self._create_empty_result(image_path)
    
    def _detect_chat_type(self, ocr_result: Dict) -> str:
        """
        检测聊天类型（个人/群聊）
        
        Args:
            ocr_result: OCR识别结果
            
        Returns:
            str: "personal" 或 "group"
        """
        text = ocr_result.get('text', '')
        
        # 群聊特征：包含"群聊"、"@"、多个不同昵称
        if '群聊' in text or '群' in text:
            return 'group'
        
        # 统计不同的昵称数量
        lines = text.split('\n')
        unique_names = set()
        for line in lines:
            # 简单的昵称识别（实际应该更复杂）
            if ':' in line:
                name = line.split(':')[0].strip()
                if name and len(name) < 20:  # 昵称通常不超过20字符
                    unique_names.add(name)
        
        # 如果有3个以上不同昵称，可能是群聊
        if len(unique_names) >= 3:
            return 'group'
        
        return 'personal'
    
    def _parse_messages(self, ocr_result: Dict) -> List[WeChatMessage]:
        """
        解析消息列表
        
        Args:
            ocr_result: OCR识别结果
            
        Returns:
            List[WeChatMessage]: 消息列表
        """
        messages = []
        text = ocr_result.get('text', '')
        boxes = ocr_result.get('boxes', [])
        
        lines = text.split('\n')
        current_sender = None
        current_time = None
        
        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            
            # 识别时间戳
            time_match = self.time_pattern.search(line)
            if time_match:
                current_time = self._parse_time(time_match.group(1))
                continue
            
            # 识别发送方（通常在消息前）
            if ':' in line and len(line.split(':')[0]) < 20:
                parts = line.split(':', 1)
                current_sender = parts[0].strip()
                content = parts[1].strip() if len(parts) > 1 else ''
            else:
                content = line
            
            # 识别消息类型
            message_type = self._detect_message_type(content)
            
            # 提取金额（如果是转账/红包）
            amount = None
            if message_type in ['transfer', 'red_packet']:
                amount = self._extract_amount(content)
            
            # 获取边界框
            bbox = boxes[i] if i < len(boxes) else {'x': 0, 'y': 0, 'w': 0, 'h': 0}
            
            # 创建消息对象
            if content:
                message = WeChatMessage(
                    sender=current_sender or '未知',
                    receiver='对方',  # 简化处理
                    timestamp=current_time or datetime.now(),
                    content=content,
                    message_type=message_type,
                    amount=amount,
                    bbox=bbox
                )
                messages.append(message)
        
        return messages
    
    def _detect_message_type(self, content: str) -> str:
        """
        检测消息类型
        
        Args:
            content: 消息内容
            
        Returns:
            str: 消息类型
        """
        if '转账' in content or '收款' in content:
            return 'transfer'
        elif '红包' in content:
            return 'red_packet'
        elif '[语音]' in content or '语音通话' in content:
            return 'voice'
        elif '[图片]' in content:
            return 'image'
        elif '[视频]' in content:
            return 'video'
        else:
            return 'text'
    
    def _extract_amount(self, text: str) -> Optional[float]:
        """
        提取金额
        
        Args:
            text: 文本内容
            
        Returns:
            Optional[float]: 金额（元）
        """
        match = self.amount_pattern.search(text)
        if match:
            amount_str = match.group(1).replace(',', '')
            try:
                return float(amount_str)
            except ValueError:
                pass
        return None
    
    def _parse_time(self, time_str: str) -> datetime:
        """
        解析时间字符串
        
        Args:
            time_str: 时间字符串（如"14:30"）
            
        Returns:
            datetime: 时间对象
        """
        try:
            # 简化处理：假设是今天的时间
            hour, minute = map(int, time_str.split(':'))
            now = datetime.now()
            return now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        except Exception as e:
            logger.warning(f"时间解析失败: {time_str}, {e}")
            return datetime.now()
    
    def _extract_participants(self, messages: List[WeChatMessage]) -> List[Dict[str, str]]:
        """
        提取参与者列表
        
        Args:
            messages: 消息列表
            
        Returns:
            List[Dict]: 参与者列表
        """
        participants = {}
        
        for message in messages:
            if message.sender not in participants:
                participants[message.sender] = {
                    'name': message.sender,
                    'role': 'sender',
                    'message_count': 0
                }
            participants[message.sender]['message_count'] += 1
        
        return list(participants.values())
    
    def _extract_key_info(self, messages: List[WeChatMessage]) -> Dict:
        """
        提取关键信息
        
        Args:
            messages: 消息列表
            
        Returns:
            Dict: 关键信息
        """
        info = {
            'total_messages': len(messages),
            'amounts': [],
            'times': [],
            'keywords': []
        }
        
        # 提取金额
        for message in messages:
            if message.amount:
                info['amounts'].append({
                    'amount': message.amount,
                    'time': message.timestamp.isoformat(),
                    'sender': message.sender
                })
        
        # 提取时间
        times = [msg.timestamp for msg in messages]
        if times:
            info['times'] = {
                'start': min(times).isoformat(),
                'end': max(times).isoformat(),
                'duration_hours': (max(times) - min(times)).total_seconds() / 3600
            }
        
        # 提取关键词
        keywords = set()
        legal_keywords = ['借款', '还款', '欠款', '转账', '收款', '承诺', '违约', '利息']
        for message in messages:
            for keyword in legal_keywords:
                if keyword in message.content:
                    keywords.add(keyword)
        info['keywords'] = list(keywords)
        
        return info
    
    def _calculate_confidence(self, ocr_result: Dict, messages: List[WeChatMessage]) -> float:
        """
        计算识别置信度
        
        Args:
            ocr_result: OCR识别结果
            messages: 消息列表
            
        Returns:
            float: 置信度（0-1）
        """
        confidence = 0.0
        
        # 1. OCR置信度（40%）
        ocr_confidence = ocr_result.get('confidence', 0.8)
        confidence += ocr_confidence * 0.4
        
        # 2. 消息结构完整性（30%）
        if messages:
            valid_messages = sum(1 for msg in messages if msg.sender and msg.content)
            structure_score = valid_messages / len(messages)
            confidence += structure_score * 0.3
        
        # 3. 关键信息提取（30%）
        has_time = any(msg.timestamp for msg in messages)
        has_sender = any(msg.sender != '未知' for msg in messages)
        has_content = any(msg.content for msg in messages)
        
        info_score = sum([has_time, has_sender, has_content]) / 3
        confidence += info_score * 0.3
        
        return min(confidence, 1.0)
    
    def _create_empty_result(self, image_path: str) -> WeChatOCRResult:
        """创建空结果"""
        return WeChatOCRResult(
            image_id=Path(image_path).stem,
            chat_type='personal',
            participants=[],
            messages=[],
            extracted_info={},
            confidence=0.0
        )
    
    def _get_cached_result(self, evidence_id: int) -> Optional[WeChatOCRResult]:
        """获取缓存的识别结果"""
        try:
            db = next(get_db())
            cache = db.query(WeChatOCRCache).filter(
                WeChatOCRCache.evidence_id == evidence_id
            ).first()
            
            if cache:
                # 更新缓存命中次数
                cache.cache_hit_count += 1
                cache.last_accessed = datetime.utcnow()
                db.commit()
                
                # 构建结果对象
                messages = [WeChatMessage(**msg) for msg in cache.messages]
                return WeChatOCRResult(
                    image_id=str(evidence_id),
                    chat_type=cache.chat_type,
                    participants=cache.participants,
                    messages=messages,
                    extracted_info=cache.extracted_info,
                    confidence=float(cache.confidence)
                )
        except Exception as e:
            logger.error(f"获取缓存失败: {e}")
        
        return None
    
    def _cache_result(self, evidence_id: int, result: WeChatOCRResult):
        """缓存识别结果"""
        try:
            db = next(get_db())
            
            # 检查是否已存在
            existing = db.query(WeChatOCRCache).filter(
                WeChatOCRCache.evidence_id == evidence_id
            ).first()
            
            if existing:
                # 更新现有缓存
                existing.chat_type = result.chat_type
                existing.participants = result.participants
                existing.messages = [msg.dict() for msg in result.messages]
                existing.extracted_info = result.extracted_info
                existing.confidence = result.confidence
            else:
                # 创建新缓存
                cache = WeChatOCRCache(
                    evidence_id=evidence_id,
                    chat_type=result.chat_type,
                    participants=result.participants,
                    messages=[msg.dict() for msg in result.messages],
                    extracted_info=result.extracted_info,
                    confidence=result.confidence,
                    cache_hit_count=0,
                    last_accessed=datetime.utcnow(),
                    created_at=datetime.utcnow()
                )
                db.add(cache)
            
            db.commit()
            logger.info(f"缓存微信OCR结果: evidence_id={evidence_id}")
            
        except Exception as e:
            logger.error(f"缓存结果失败: {e}")
            db.rollback()
    
    def concatenate_screenshots(self, image_paths: List[str]) -> List[WeChatMessage]:
        """
        串联多张微信截图
        
        Args:
            image_paths: 图片路径列表
            
        Returns:
            List[WeChatMessage]: 合并后的消息列表（按时间排序）
        """
        all_messages = []
        
        for image_path in image_paths:
            result = self.recognize_wechat(image_path)
            all_messages.extend(result.messages)
        
        # 按时间排序
        all_messages.sort(key=lambda msg: msg.timestamp)
        
        logger.info(f"串联{len(image_paths)}张截图，共{len(all_messages)}条消息")
        return all_messages
