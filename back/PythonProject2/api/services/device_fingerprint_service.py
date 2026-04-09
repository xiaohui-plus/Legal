"""
设备指纹服务
用于管理设备指纹的存储、验证和绑定
"""

from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from api.models import DeviceFingerprint
from logger import get_logger

logger = get_logger(__name__)


class DeviceFingerprintService:
    """设备指纹服务类"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def register_device_fingerprint(self, device_fingerprint: str, user_id: Optional[int] = None, device_info: Optional[Dict[str, Any]] = None) -> DeviceFingerprint:
        """
        注册设备指纹
        
        Args:
            device_fingerprint: 设备指纹值
            user_id: 用户ID（可选，游客模式下为None）
            device_info: 设备信息（可选）
            
        Returns:
            设备指纹对象
        """
        try:
            # 检查设备指纹是否已存在
            existing_fingerprint = self.db.query(DeviceFingerprint).filter(
                DeviceFingerprint.device_fingerprint == device_fingerprint
            ).first()
            
            if existing_fingerprint:
                # 更新现有记录
                existing_fingerprint.last_seen_at = datetime.utcnow()
                existing_fingerprint.is_active = True
                
                # 如果提供了用户ID且当前没有关联用户，则关联用户
                if user_id and not existing_fingerprint.user_id:
                    existing_fingerprint.user_id = user_id
                    logger.info(f"设备指纹 {device_fingerprint[:16]}... 已绑定到用户 {user_id}")
                
                # 更新设备信息
                if device_info:
                    existing_fingerprint.device_info = device_info
                
                self.db.commit()
                logger.info(f"设备指纹 {device_fingerprint[:16]}... 已更新")
                return existing_fingerprint
            
            else:
                # 创建新的设备指纹记录
                new_fingerprint = DeviceFingerprint(
                    device_fingerprint=device_fingerprint,
                    user_id=user_id,
                    device_info=device_info,
                    first_seen_at=datetime.utcnow(),
                    last_seen_at=datetime.utcnow(),
                    is_active=True
                )
                
                self.db.add(new_fingerprint)
                self.db.commit()
                self.db.refresh(new_fingerprint)
                
                logger.info(f"新设备指纹 {device_fingerprint[:16]}... 已注册")
                return new_fingerprint
                
        except Exception as e:
            logger.error(f"注册设备指纹失败: {e}", exc_info=True)
            self.db.rollback()
            raise
    
    def get_device_fingerprint(self, device_fingerprint: str) -> Optional[DeviceFingerprint]:
        """
        获取设备指纹信息
        
        Args:
            device_fingerprint: 设备指纹值
            
        Returns:
            设备指纹对象，如果不存在则返回None
        """
        try:
            fingerprint = self.db.query(DeviceFingerprint).filter(
                DeviceFingerprint.device_fingerprint == device_fingerprint
            ).first()
            
            if fingerprint:
                # 更新最后访问时间
                fingerprint.last_seen_at = datetime.utcnow()
                self.db.commit()
            
            return fingerprint
            
        except Exception as e:
            logger.error(f"获取设备指纹失败: {e}", exc_info=True)
            return None
    
    def bind_device_to_user(self, device_fingerprint: str, user_id: int) -> DeviceFingerprint:
        """
        将设备指纹绑定到用户
        
        Args:
            device_fingerprint: 设备指纹值
            user_id: 用户ID
            
        Returns:
            更新后的设备指纹对象
        """
        try:
            fingerprint = self.get_device_fingerprint(device_fingerprint)
            
            if not fingerprint:
                # 如果设备指纹不存在，先创建
                fingerprint = self.register_device_fingerprint(device_fingerprint, user_id)
            else:
                # 更新用户关联
                fingerprint.user_id = user_id
                fingerprint.last_seen_at = datetime.utcnow()
                self.db.commit()
            
            logger.info(f"设备指纹 {device_fingerprint[:16]}... 已绑定到用户 {user_id}")
            return fingerprint
            
        except Exception as e:
            logger.error(f"绑定设备到用户失败: {e}", exc_info=True)
            raise
    
    def get_user_devices(self, user_id: int) -> list[DeviceFingerprint]:
        """
        获取用户绑定的所有设备
        
        Args:
            user_id: 用户ID
            
        Returns:
            设备指纹列表
        """
        try:
            devices = self.db.query(DeviceFingerprint).filter(
                DeviceFingerprint.user_id == user_id,
                DeviceFingerprint.is_active == True
            ).order_by(DeviceFingerprint.last_seen_at.desc()).all()
            
            return devices
            
        except Exception as e:
            logger.error(f"获取用户设备失败: {e}", exc_info=True)
            return []
    
    def unbind_device(self, device_fingerprint: str, user_id: int) -> bool:
        """
        解除设备与用户的绑定
        
        Args:
            device_fingerprint: 设备指纹值
            user_id: 用户ID
            
        Returns:
            是否成功解除绑定
        """
        try:
            fingerprint = self.db.query(DeviceFingerprint).filter(
                DeviceFingerprint.device_fingerprint == device_fingerprint,
                DeviceFingerprint.user_id == user_id
            ).first()
            
            if fingerprint:
                fingerprint.user_id = None
                self.db.commit()
                logger.info(f"设备指纹 {device_fingerprint[:16]}... 已解除与用户 {user_id} 的绑定")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"解除设备绑定失败: {e}", exc_info=True)
            return False
    
    def deactivate_device(self, device_fingerprint: str) -> bool:
        """
        停用设备指纹
        
        Args:
            device_fingerprint: 设备指纹值
            
        Returns:
            是否成功停用
        """
        try:
            fingerprint = self.db.query(DeviceFingerprint).filter(
                DeviceFingerprint.device_fingerprint == device_fingerprint
            ).first()
            
            if fingerprint:
                fingerprint.is_active = False
                self.db.commit()
                logger.info(f"设备指纹 {device_fingerprint[:16]}... 已停用")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"停用设备失败: {e}", exc_info=True)
            return False
    
    def is_device_bound_to_user(self, device_fingerprint: str, user_id: int) -> bool:
        """
        检查设备是否绑定到指定用户
        
        Args:
            device_fingerprint: 设备指纹值
            user_id: 用户ID
            
        Returns:
            是否绑定
        """
        try:
            fingerprint = self.db.query(DeviceFingerprint).filter(
                DeviceFingerprint.device_fingerprint == device_fingerprint,
                DeviceFingerprint.user_id == user_id,
                DeviceFingerprint.is_active == True
            ).first()
            
            return fingerprint is not None
            
        except Exception as e:
            logger.error(f"检查设备绑定状态失败: {e}", exc_info=True)
            return False


# 静态方法版本（用于直接调用）
def register_device_fingerprint(db: Session, device_fingerprint: str, user_id: Optional[int] = None, device_info: Optional[Dict[str, Any]] = None) -> DeviceFingerprint:
    """静态方法：注册设备指纹"""
    service = DeviceFingerprintService(db)
    return service.register_device_fingerprint(device_fingerprint, user_id, device_info)


def get_device_fingerprint(db: Session, device_fingerprint: str) -> Optional[DeviceFingerprint]:
    """静态方法：获取设备指纹"""
    service = DeviceFingerprintService(db)
    return service.get_device_fingerprint(device_fingerprint)


def bind_device_to_user(db: Session, device_fingerprint: str, user_id: int) -> DeviceFingerprint:
    """静态方法：绑定设备到用户"""
    service = DeviceFingerprintService(db)
    return service.bind_device_to_user(device_fingerprint, user_id)


def get_user_devices(db: Session, user_id: int) -> list[DeviceFingerprint]:
    """静态方法：获取用户设备"""
    service = DeviceFingerprintService(db)
    return service.get_user_devices(user_id)


def unbind_device(db: Session, device_fingerprint: str, user_id: int) -> bool:
    """静态方法：解除设备绑定"""
    service = DeviceFingerprintService(db)
    return service.unbind_device(device_fingerprint, user_id)


def is_device_bound_to_user(db: Session, device_fingerprint: str, user_id: int) -> bool:
    """静态方法：检查设备绑定状态"""
    service = DeviceFingerprintService(db)
    return service.is_device_bound_to_user(device_fingerprint, user_id)