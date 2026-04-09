"""
安全与隐私控制服务
"""

import uuid
import hashlib
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import desc
from api.models import User
from api.models.personal_center import LoginDevice, DataExport, Consultation
from passlib.context import CryptContext


# 密码加密上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class SecurityService:
    """安全服务"""
    
    @staticmethod
    def change_password(
        db: Session,
        user_id: int,
        current_password: str,
        new_password: str
    ) -> Dict[str, Any]:
        """
        修改密码
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            current_password: 当前密码
            new_password: 新密码
            
        Returns:
            操作结果
        """
        # 获取用户
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            return {"success": False, "message": "用户不存在"}
        
        # 验证当前密码
        if not pwd_context.verify(current_password, user.hashed_password):
            return {"success": False, "message": "当前密码错误"}
        
        # 更新密码
        user.hashed_password = pwd_context.hash(new_password)
        user.updated_at = datetime.utcnow()
        
        db.commit()
        
        return {"success": True, "message": "密码修改成功"}
    
    @staticmethod
    def get_login_devices(
        db: Session,
        user_id: int
    ) -> List[LoginDevice]:
        """
        获取登录设备列表
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            
        Returns:
            设备列表
        """
        devices = db.query(LoginDevice).filter(
            LoginDevice.user_id == user_id
        ).order_by(desc(LoginDevice.last_active_at)).all()
        
        return devices
    
    @staticmethod
    def logout_device(
        db: Session,
        device_id: str,
        user_id: int
    ) -> bool:
        """
        远程登出设备
        
        Args:
            db: 数据库会话
            device_id: 设备ID
            user_id: 用户ID
            
        Returns:
            是否成功
        """
        device = db.query(LoginDevice).filter(
            LoginDevice.id == device_id,
            LoginDevice.user_id == user_id
        ).first()
        
        if not device:
            return False
        
        # 删除设备记录
        db.delete(device)
        db.commit()
        
        return True
    
    @staticmethod
    def record_login_device(
        db: Session,
        user_id: int,
        device_name: str,
        device_type: str,
        browser: Optional[str] = None,
        os: Optional[str] = None,
        ip_address: Optional[str] = None,
        location: Optional[str] = None,
        is_current: bool = False
    ) -> LoginDevice:
        """
        记录登录设备
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            device_name: 设备名称
            device_type: 设备类型
            browser: 浏览器
            os: 操作系统
            ip_address: IP地址
            location: 位置
            is_current: 是否当前设备
            
        Returns:
            设备记录
        """
        # 如果是当前设备，将其他设备设为非当前
        if is_current:
            db.query(LoginDevice).filter(
                LoginDevice.user_id == user_id,
                LoginDevice.is_current == True
            ).update({"is_current": False})
        
        device = LoginDevice(
            id=str(uuid.uuid4()),
            user_id=user_id,
            device_name=device_name,
            device_type=device_type,
            browser=browser,
            os=os,
            ip_address=ip_address,
            location=location,
            is_current=is_current
        )
        
        db.add(device)
        db.commit()
        db.refresh(device)
        
        return device
    
    @staticmethod
    def enable_privacy_mode(
        db: Session,
        user_id: int,
        mode: str,
        consultation_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        启用隐私模式
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            mode: 隐私模式类型（burn-after-reading, encryption-lock）
            consultation_ids: 咨询ID列表（可选）
            
        Returns:
            操作结果
        """
        if mode == "burn-after-reading":
            # 阅后即焚：标记咨询记录
            if consultation_ids:
                db.query(Consultation).filter(
                    Consultation.id.in_(consultation_ids),
                    Consultation.user_id == user_id
                ).update({"burn_after_reading": True}, synchronize_session=False)
            else:
                # 标记所有咨询
                db.query(Consultation).filter(
                    Consultation.user_id == user_id
                ).update({"burn_after_reading": True}, synchronize_session=False)
            
            db.commit()
            return {"success": True, "message": "阅后即焚模式已启用"}
        
        elif mode == "encryption-lock":
            # 加密锁：标记咨询为加密
            if consultation_ids:
                db.query(Consultation).filter(
                    Consultation.id.in_(consultation_ids),
                    Consultation.user_id == user_id
                ).update({"is_encrypted": True}, synchronize_session=False)
            else:
                db.query(Consultation).filter(
                    Consultation.user_id == user_id
                ).update({"is_encrypted": True}, synchronize_session=False)
            
            db.commit()
            return {"success": True, "message": "加密锁已启用"}
        
        return {"success": False, "message": "不支持的隐私模式"}
    
    @staticmethod
    def disable_privacy_mode(
        db: Session,
        user_id: int,
        mode: str,
        consultation_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        禁用隐私模式
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            mode: 隐私模式类型
            consultation_ids: 咨询ID列表（可选）
            
        Returns:
            操作结果
        """
        if mode == "burn-after-reading":
            if consultation_ids:
                db.query(Consultation).filter(
                    Consultation.id.in_(consultation_ids),
                    Consultation.user_id == user_id
                ).update({"burn_after_reading": False}, synchronize_session=False)
            else:
                db.query(Consultation).filter(
                    Consultation.user_id == user_id
                ).update({"burn_after_reading": False}, synchronize_session=False)
            
            db.commit()
            return {"success": True, "message": "阅后即焚模式已禁用"}
        
        elif mode == "encryption-lock":
            if consultation_ids:
                db.query(Consultation).filter(
                    Consultation.id.in_(consultation_ids),
                    Consultation.user_id == user_id
                ).update({"is_encrypted": False}, synchronize_session=False)
            else:
                db.query(Consultation).filter(
                    Consultation.user_id == user_id
                ).update({"is_encrypted": False}, synchronize_session=False)
            
            db.commit()
            return {"success": True, "message": "加密锁已禁用"}
        
        return {"success": False, "message": "不支持的隐私模式"}
    
    @staticmethod
    def create_data_export(
        db: Session,
        user_id: int
    ) -> DataExport:
        """
        创建数据导出任务
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            
        Returns:
            导出任务记录
        """
        # 创建导出任务
        export = DataExport(
            id=str(uuid.uuid4()),
            user_id=user_id,
            status="processing",
            expires_at=datetime.utcnow() + timedelta(days=7)  # 7天后过期
        )
        
        db.add(export)
        db.commit()
        db.refresh(export)
        
        # TODO: 异步生成数据包
        # 这里应该使用Celery等任务队列
        
        return export
    
    @staticmethod
    def get_export_status(
        db: Session,
        export_id: str,
        user_id: int
    ) -> Optional[DataExport]:
        """
        获取导出状态
        
        Args:
            db: 数据库会话
            export_id: 导出ID
            user_id: 用户ID
            
        Returns:
            导出记录
        """
        export = db.query(DataExport).filter(
            DataExport.id == export_id,
            DataExport.user_id == user_id
        ).first()
        
        return export
    
    @staticmethod
    def delete_account(
        db: Session,
        user_id: int,
        password: str
    ) -> Dict[str, Any]:
        """
        注销账号
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            password: 密码确认
            
        Returns:
            操作结果
        """
        # 获取用户
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            return {"success": False, "message": "用户不存在"}
        
        # 验证密码
        if not pwd_context.verify(password, user.hashed_password):
            return {"success": False, "message": "密码错误"}
        
        # 删除用户（级联删除所有关联数据）
        db.delete(user)
        db.commit()
        
        return {"success": True, "message": "账号已注销"}
    
    @staticmethod
    def verify_real_name(
        db: Session,
        user_id: int,
        real_name: str,
        id_card_number: str
    ) -> Dict[str, Any]:
        """
        实名认证
        
        Args:
            db: 数据库会话
            user_id: 用户ID
            real_name: 真实姓名
            id_card_number: 身份证号
            
        Returns:
            认证结果
        """
        # 获取用户
        user = db.query(User).filter(User.id == user_id).first()
        
        if not user:
            return {"success": False, "message": "用户不存在"}
        
        # TODO: 调用第三方实名认证API
        # 这里简化处理，直接保存
        
        # 保存实名信息（需要先扩展User表）
        # user.real_name = real_name
        # user.id_card_number = id_card_number
        # user.is_verified = True
        
        db.commit()
        
        return {"success": True, "message": "实名认证成功"}
