"""
数据库版本管理模块
管理向量数据库的版本和更新
"""

import json
import hashlib
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime
from logger import get_logger

logger = get_logger(__name__)


class DBVersionManager:
    """数据库版本管理器"""
    
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.version_file = self.db_path / "version.json"
        self.db_path.mkdir(parents=True, exist_ok=True)
    
    def get_current_version(self) -> Dict[str, Any]:
        """获取当前数据库版本信息"""
        if not self.version_file.exists():
            return {
                "version": "0.0.0",
                "created_at": None,
                "updated_at": None,
                "data_hash": None,
                "record_count": 0,
                "description": "初始版本"
            }
        
        try:
            with open(self.version_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"读取版本文件失败: {e}")
            return self.get_current_version()  # 返回默认版本
    
    def calculate_data_hash(self, data_file: Path) -> str:
        """计算数据文件的哈希值"""
        if not data_file.exists():
            return ""
        
        hasher = hashlib.md5()
        try:
            with open(data_file, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception as e:
            logger.error(f"计算文件哈希失败: {e}")
            return ""
    
    def need_update(self, data_file: Path) -> bool:
        """检查是否需要更新数据库"""
        current_version = self.get_current_version()
        current_hash = current_version.get("data_hash")
        
        if not current_hash:
            logger.info("数据库未初始化，需要创建")
            return True
        
        new_hash = self.calculate_data_hash(data_file)
        if current_hash != new_hash:
            logger.info("数据文件已更新，需要重建数据库")
            return True
        
        # 检查数据库文件是否存在
        if not (self.db_path / "chroma.sqlite3").exists():
            logger.info("数据库文件不存在，需要重建")
            return True
        
        logger.info("数据库已是最新版本")
        return False
    
    def update_version(self, data_file: Path, record_count: int, description: str = ""):
        """更新版本信息"""
        current_version = self.get_current_version()
        
        # 生成新版本号
        version_parts = current_version["version"].split(".")
        try:
            major, minor, patch = map(int, version_parts)
            new_version = f"{major}.{minor}.{patch + 1}"
        except (ValueError, IndexError):
            new_version = "1.0.0"
        
        new_version_info = {
            "version": new_version,
            "created_at": current_version.get("created_at") or datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "data_hash": self.calculate_data_hash(data_file),
            "record_count": record_count,
            "description": description or f"更新到版本 {new_version}"
        }
        
        try:
            with open(self.version_file, 'w', encoding='utf-8') as f:
                json.dump(new_version_info, f, ensure_ascii=False, indent=2)
            logger.info(f"版本信息已更新到 {new_version}")
        except Exception as e:
            logger.error(f"更新版本信息失败: {e}")
    
    def get_version_history(self) -> Dict[str, Any]:
        """获取版本历史（简化版本，只返回当前版本）"""
        return {
            "current": self.get_current_version(),
            "history": []  # 简化实现，不保存历史版本
        }
    
    def backup_database(self) -> Optional[Path]:
        """备份数据库（简化版本）"""
        try:
            current_version = self.get_current_version()
            backup_name = f"backup_{current_version['version']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            backup_path = self.db_path.parent / f"{backup_name}.json"
            
            # 简单备份版本信息
            with open(backup_path, 'w', encoding='utf-8') as f:
                json.dump(current_version, f, ensure_ascii=False, indent=2)
            
            logger.info(f"数据库已备份到: {backup_path}")
            return backup_path
        except Exception as e:
            logger.error(f"备份数据库失败: {e}")
            return None
    
    def cleanup_old_backups(self, keep_count: int = 5):
        """清理旧备份文件"""
        try:
            backup_files = list(self.db_path.parent.glob("backup_*.json"))
            if len(backup_files) > keep_count:
                # 按修改时间排序，删除最旧的文件
                backup_files.sort(key=lambda x: x.stat().st_mtime)
                for old_backup in backup_files[:-keep_count]:
                    old_backup.unlink()
                    logger.info(f"已删除旧备份: {old_backup}")
        except Exception as e:
            logger.error(f"清理备份文件失败: {e}")


if __name__ == "__main__":
    # 测试版本管理器
    print("🔧 测试数据库版本管理器...")
    
    test_db_path = Path("./test_vector_db")
    test_data_file = Path("./laws_knowledge_base.jsonl")
    
    manager = DBVersionManager(test_db_path)
    
    print(f"✅ 当前版本: {manager.get_current_version()}")
    print(f"✅ 需要更新: {manager.need_update(test_data_file)}")
    
    # 清理测试文件
    if test_db_path.exists():
        import shutil
        shutil.rmtree(test_db_path)
    
    print("✅ 版本管理器测试完成")