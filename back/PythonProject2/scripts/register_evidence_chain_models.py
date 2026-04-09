"""
注册证据链闭环管理系统的数据模型
确保所有新模型被SQLAlchemy识别并创建表
"""

import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from api.database import Base, engine, init_db
from api.models.evidence_chain import (
    EvidencePosition,
    CaseTypeKnowledge,
    StandardEvidenceCatalog,
    LegalEntity,
    EvidenceRelation,
    WeChatOCRCache,
    ASRCache,
    PrivacyMaskLog
)
from logger import get_logger

logger = get_logger(__name__)


def register_models():
    """注册所有证据链相关模型"""
    logger.info("=" * 60)
    logger.info("开始注册证据链闭环管理系统数据模型...")
    logger.info("=" * 60)
    
    try:
        # 导入所有模型（确保它们被注册到Base.metadata）
        models = [
            EvidencePosition,
            CaseTypeKnowledge,
            StandardEvidenceCatalog,
            LegalEntity,
            EvidenceRelation,
            WeChatOCRCache,
            ASRCache,
            PrivacyMaskLog
        ]
        
        logger.info(f"[OK] 已导入 {len(models)} 个模型类")
        
        # 列出所有已注册的表
        logger.info("\n已注册的表:")
        for table_name in Base.metadata.tables.keys():
            logger.info(f"  - {table_name}")
        
        # 创建所有表（如果不存在）
        logger.info("\n开始创建数据库表...")
        Base.metadata.create_all(bind=engine)
        logger.info("[OK] 数据库表创建成功")
        
        # 验证表是否创建成功
        from sqlalchemy import inspect
        inspector = inspect(engine)
        existing_tables = inspector.get_table_names()
        
        logger.info("\n数据库中的表:")
        for table_name in existing_tables:
            logger.info(f"  - {table_name}")
        
        # 检查新表是否创建成功
        new_tables = [
            'evidence_positions',
            'case_type_knowledge',
            'standard_evidence_catalog',
            'legal_entities',
            'evidence_relations',
            'wechat_ocr_cache',
            'asr_cache',
            'privacy_mask_logs'
        ]
        
        missing_tables = [t for t in new_tables if t not in existing_tables]
        
        if missing_tables:
            logger.warning(f"\n[WARNING] 以下表未创建成功: {', '.join(missing_tables)}")
        else:
            logger.info("\n[OK] 所有新表创建成功!")
        
        logger.info("=" * 60)
        logger.info("模型注册完成!")
        logger.info("=" * 60)
        
        return True
        
    except Exception as e:
        logger.error(f"[ERROR] 模型注册失败: {e}", exc_info=True)
        return False


if __name__ == "__main__":
    success = register_models()
    sys.exit(0 if success else 1)
