
"""
检查数据库中的证据记录数量
"""

import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api.database import SessionLocal
from api.models.personal_center import Evidence
from sqlalchemy import func

def check_evidence_count():
    """检查数据库中的证据记录数量"""
    print("=" * 60)
    print("检查数据库中的证据记录数量")
    print("=" * 60)
    
    db = SessionLocal()
    try:
        # 查询所有证据记录
        total_count = db.query(Evidence).count()
        print(f"总证据数: {total_count}")
        
        # 查询不同状态的证据数量
        status_counts = db.query(Evidence.ocr_status, func.count(Evidence.id)).group_by(Evidence.ocr_status).all()
        print("\n按状态统计:")
        for status, count in status_counts:
            print(f"  {status or 'None'}: {count}")
        
    finally:
        db.close()

if __name__ == "__main__":
    check_evidence_count()
