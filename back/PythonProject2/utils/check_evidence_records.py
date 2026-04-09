
"""
检查数据库中的证据记录
"""

import os
import sys

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from api.database import SessionLocal
from api.models.personal_center import Evidence

def check_evidence_records():
    """检查数据库中的证据记录"""
    print("=" * 60)
    print("检查数据库中的证据记录")
    print("=" * 60)
    
    db = SessionLocal()
    try:
        # 查询所有证据记录
        evidences = db.query(Evidence).all()
        
        print(f"\n总证据数: {len(evidences)}")
        
        for i, evidence in enumerate(evidences, 1):
            print(f"\n--- 证据 {i} ---")
            print(f"ID: {evidence.id}")
            print(f"文件名: {evidence.file_name}")
            print(f"文件类型: {evidence.file_type}")
            print(f"案件ID: {evidence.case_id}")
            print(f"用户ID: {evidence.user_id}")
            print(f"设备指纹: {evidence.device_fingerprint[:30]}..." if evidence.device_fingerprint else "设备指纹: None")
            print(f"上传时间: {evidence.uploaded_at}")
            print(f"状态: {evidence.status}")
        
        # 统计不同设备指纹的证据数量
        print("\n" + "=" * 60)
        print("设备指纹统计")
        print("=" * 60)
        
        fingerprint_counts = {}
        for evidence in evidences:
            fingerprint = evidence.device_fingerprint or "None"
            if fingerprint in fingerprint_counts:
                fingerprint_counts[fingerprint] += 1
            else:
                fingerprint_counts[fingerprint] = 1
        
        for fingerprint, count in fingerprint_counts.items():
            print(f"{fingerprint[:30]}...: {count} 个证据")
        
    finally:
        db.close()

if __name__ == "__main__":
    check_evidence_records()
