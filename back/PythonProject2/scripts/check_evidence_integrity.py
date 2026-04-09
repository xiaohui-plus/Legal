"""
检查证据数据完整性
"""
import os
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from api.database import get_db
from api.models.personal_center import Evidence

def check_evidence_integrity():
    """检查证据数据完整性"""
    try:
        db = next(get_db())
        
        print("=" * 60)
        print("证据数据完整性检查")
        print("=" * 60)
        
        # 查询所有证据
        evidences = db.query(Evidence).all()
        total_count = len(evidences)
        
        print(f"\n📊 总证据数: {total_count}")
        
        if total_count == 0:
            print("\n⚠️ 数据库中没有证据记录")
            print("   这可能是正常的（如果还没有上传过证据）")
            return
        
        # 统计
        missing_path_count = 0
        missing_file_count = 0
        missing_key_count = 0
        valid_count = 0
        
        print("\n检查详情:")
        print("-" * 60)
        
        for evidence in evidences:
            # 检查文件路径
            if not evidence.file_path:
                print(f"❌ 证据 {evidence.id} 缺少文件路径")
                print(f"   文件名: {evidence.file_name}")
                print(f"   用户ID: {evidence.user_id}")
                missing_path_count += 1
                continue
            
            # 检查文件是否存在
            if not os.path.exists(evidence.file_path):
                print(f"❌ 证据 {evidence.id} 文件不存在")
                print(f"   文件名: {evidence.file_name}")
                print(f"   路径: {evidence.file_path}")
                missing_file_count += 1
                continue
            
            # 检查加密密钥
            if not evidence.encrypted_key or not evidence.encryption_nonce:
                print(f"❌ 证据 {evidence.id} 缺少加密密钥")
                print(f"   文件名: {evidence.file_name}")
                print(f"   encrypted_key: {bool(evidence.encrypted_key)}")
                print(f"   encryption_nonce: {bool(evidence.encryption_nonce)}")
                missing_key_count += 1
                continue
            
            # 检查文件大小
            file_size = os.path.getsize(evidence.file_path)
            if file_size == 0:
                print(f"⚠️ 证据 {evidence.id} 文件大小为0")
                print(f"   文件名: {evidence.file_name}")
                print(f"   路径: {evidence.file_path}")
            
            valid_count += 1
        
        # 输出统计
        print("\n" + "=" * 60)
        print("检查结果:")
        print("=" * 60)
        print(f"✅ 正常证据: {valid_count}")
        print(f"❌ 缺少路径: {missing_path_count}")
        print(f"❌ 文件丢失: {missing_file_count}")
        print(f"❌ 缺少密钥: {missing_key_count}")
        print("=" * 60)
        
        if valid_count == total_count:
            print("✅ 所有证据数据完整！")
        else:
            problem_count = total_count - valid_count
            print(f"⚠️ 发现 {problem_count} 个问题证据")
            print(f"\n建议:")
            if missing_path_count > 0:
                print(f"  - 修复缺少路径的证据记录")
            if missing_file_count > 0:
                print(f"  - 恢复丢失的文件或删除无效记录")
            if missing_key_count > 0:
                print(f"  - 检查加密密钥配置")
        
        db.close()
        
    except Exception as e:
        print(f"\n❌ 检查失败: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    check_evidence_integrity()
