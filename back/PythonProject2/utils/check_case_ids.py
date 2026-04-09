
"""
检查数据库中的案件ID
"""

import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api.database import SessionLocal
from api.models.personal_center import Evidence

def check_case_ids():
    """检查数据库中的案件ID"""
    print("=" * 60)
    print("检查数据库中的案件ID")
    print("=" * 60)
    
    db = SessionLocal()
    try:
        # 查询所有案件ID
        case_ids = db.query(Evidence.case_id).distinct().all()
        
        print(f"\n不同的案件ID数量: {len(case_ids)}")
        
        for case_id in case_ids:
            count = db.query(Evidence).filter(Evidence.case_id == case_id[0]).count()
            print(f"案件ID: {case_id[0]} - 证据数量: {count}")
        
    finally:
        db.close()

if __name__ == "__main__":
    check_case_ids()
